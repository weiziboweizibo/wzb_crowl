/**
 * 模型工作可视化 - 前端逻辑
 *
 * 功能：
 *  1. SVG 节点图谱渲染（主 Agent 为中心，工具调用为分支）
 *  2. SSE 实时事件流更新（节点添加/更新/完成）
 *  3. 点击节点显示详情面板（任务内容、模型、token/秒、思考/回复内容）
 *  4. 清空功能（重置图谱，保留主 Agent 节点）
 *  5. 拖拽平移和滚轮缩放
 */

const BACKEND_URL = 'http://XXX.XX.XX.XX:8001';

// === 全局状态 ===
const state = {
  nodes: new Map(),      // node_id -> node object
  edges: [],             // [{from, to}]
  mainAgentId: null,
  selectedNodeId: null,
  eventSource: null,
  // 视图变换
  viewTransform: { x: 0, y: 0, scale: 1 },
  // 拖拽状态
  isDragging: false,
  dragStart: { x: 0, y: 0 },
};

// === DOM 元素 ===
const svg = document.getElementById('graph-svg');
const graphContent = document.getElementById('graph-content');
const detailPanel = document.getElementById('detail-panel');
const detailBody = document.getElementById('detail-body');
const detailName = document.getElementById('detail-name');
const detailIcon = document.getElementById('detail-icon');
const detailClose = document.getElementById('detail-close');
const statNodes = document.getElementById('stat-nodes');
const statRunning = document.getElementById('stat-running');
const statDone = document.getElementById('stat-done');

// ============================================
// 图谱布局算法
// ============================================

/**
 * 计算节点位置
 * 采用力导向（Force-Directed）布局，从根本上避免节点重叠：
 *  1. 节点间斥力：所有节点对相互排斥，距离越近斥力越大，保证不重叠。
 *  2. 边引力：有连接的节点之间相互吸引，保持树形结构紧凑。
 *  3. 中心引力：所有节点向画布中心轻微吸引，防止节点飞出屏幕。
 *  4. 主 Agent 固定在画布中心不动。
 *  5. 迭代求解，加入阻尼系数使其收敛。
 *
 * 为保证稳定性，本实现采用增量式迭代：每次 renderGraph 调用布局时
 * 在已有位置基础上继续迭代若干次，而不是从零开始，使节点平滑过渡。
 */
function layoutNodes() {
  if (!state.mainAgentId) return;
  const mainNode = state.nodes.get(state.mainAgentId);
  if (!mainNode) return;

  // 防御性尺寸获取
  const svgWidth = svg.clientWidth || svg.parentElement?.clientWidth || window.innerWidth || 800;
  const svgHeight = svg.clientHeight || svg.parentElement?.clientHeight || window.innerHeight || 600;
  const cx = svgWidth / 2;
  const cy = svgHeight / 2;

  // 节点半径配置
  const NODE_RADIUS = {
    main_agent: 42,
    sub_agent: 34,
    tool: 26,
  };
  function getRadius(node) {
    return NODE_RADIUS[node.type] || NODE_RADIUS.tool;
  }

  // 初始化位置（仅未设置时）
  const nodeIds = Array.from(state.nodes.keys());
  for (const id of nodeIds) {
    const node = state.nodes.get(id);
    if (typeof node.x !== 'number' || typeof node.y !== 'number' || isNaN(node.x) || isNaN(node.y)) {
      // 在中心附近随机散布，避免初始重叠
      const angle = Math.random() * 2 * Math.PI;
      const r = 80 + Math.random() * 120;
      node.x = cx + r * Math.cos(angle);
      node.y = cy + r * Math.sin(angle);
    }
  }

  // 主 Agent 固定在中心
  mainNode.x = cx;
  mainNode.y = cy;

  // 力导向参数
  const REPULSION = 60000;        // 斥力强度（越大节点间距越大）
  const ATTRACTION = 0.02;        // 边引力强度（较弱，避免把节点拉得太近）
  const CENTER_GRAVITY = 0.008;   // 中心引力强度（较弱，避免压扁布局）
  const DAMPING = 0.85;           // 阻尼系数（越小收敛越快但可能不稳定）
  const MAX_DISPLACEMENT = 40;    // 单次迭代最大位移，防止震荡
  const MIN_DISTANCE = 1;         // 防止除零
  const IDEAL_EDGE_LENGTH = 140;  // 边的理想长度，引力按此长度调节

  // 构建边集合（双向）
  const edgeSet = new Set();
  for (const edge of state.edges) {
    edgeSet.add(edge.from + '|' + edge.to);
    edgeSet.add(edge.to + '|' + edge.from);
  }

  // 力导向迭代
  const ITERATIONS = 300;
  const forces = new Map();
  for (const id of nodeIds) forces.set(id, { x: 0, y: 0 });

  for (let iter = 0; iter < ITERATIONS; iter++) {
    // 重置力
    for (const id of nodeIds) {
      forces.set(id, { x: 0, y: 0 });
    }

    // 计算斥力（所有节点对）
    for (let i = 0; i < nodeIds.length; i++) {
      const idA = nodeIds[i];
      const a = state.nodes.get(idA);
      for (let j = i + 1; j < nodeIds.length; j++) {
        const idB = nodeIds[j];
        const b = state.nodes.get(idB);
        let dx = a.x - b.x;
        let dy = a.y - b.y;
        let dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < MIN_DISTANCE) {
          // 完全重叠时给随机方向
          dx = (Math.random() - 0.5) * 2;
          dy = (Math.random() - 0.5) * 2;
          dist = MIN_DISTANCE;
        }
        // 斥力大小 = REPULSION / dist^2
        const repulsion = REPULSION / (dist * dist);
        const fx = (dx / dist) * repulsion;
        const fy = (dy / dist) * repulsion;
        forces.get(idA).x += fx;
        forces.get(idA).y += fy;
        forces.get(idB).x -= fx;
        forces.get(idB).y -= fy;
      }
    }

    // 计算边引力（基于理想长度的弹簧模型）
    for (const edge of state.edges) {
      const a = state.nodes.get(edge.from);
      const b = state.nodes.get(edge.to);
      if (!a || !b) continue;
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dist = Math.sqrt(dx * dx + dy * dy) || MIN_DISTANCE;
      // 弹簧引力：距离小于理想长度时引力为正（拉近），大于时为负（推远）
      // 使用 Hooke 定律：F = k * (dist - ideal)
      const displacement = dist - IDEAL_EDGE_LENGTH;
      const attraction = ATTRACTION * displacement;
      const fx = (dx / dist) * attraction;
      const fy = (dy / dist) * attraction;
      forces.get(edge.from).x += fx;
      forces.get(edge.from).y += fy;
      forces.get(edge.to).x -= fx;
      forces.get(edge.to).y -= fy;
    }

    // 计算中心引力（主 Agent 除外）
    for (const id of nodeIds) {
      if (id === state.mainAgentId) continue;
      const node = state.nodes.get(id);
      const dx = cx - node.x;
      const dy = cy - node.y;
      forces.get(id).x += dx * CENTER_GRAVITY;
      forces.get(id).y += dy * CENTER_GRAVITY;
    }

    // 应用力，更新位置
    for (const id of nodeIds) {
      if (id === state.mainAgentId) continue; // 主 Agent 固定
      const node = state.nodes.get(id);
      const f = forces.get(id);
      // 阻尼
      let dx = f.x * DAMPING * 0.01;
      let dy = f.y * DAMPING * 0.01;
      // 限制单次位移
      const disp = Math.sqrt(dx * dx + dy * dy);
      if (disp > MAX_DISPLACEMENT) {
        dx = (dx / disp) * MAX_DISPLACEMENT;
        dy = (dy / disp) * MAX_DISPLACEMENT;
      }
      node.x += dx;
      node.y += dy;

      // 限制在画布边界内
      const margin = getRadius(node) + 10;
      node.x = Math.max(margin, Math.min(svgWidth - margin, node.x));
      node.y = Math.max(margin, Math.min(svgHeight - margin, node.y));
    }
  }

  // 主 Agent 再次固定到中心（防止被引力拉偏）
  mainNode.x = cx;
  mainNode.y = cy;

  // 后处理：对仍重叠的节点对进行强制分离
  // 力导向布局在密集场景下可能残留少量重叠，这里做最终的硬性分离
  const SEPARATION_ITERATIONS = 30;
  for (let sepIter = 0; sepIter < SEPARATION_ITERATIONS; sepIter++) {
    let anyOverlap = false;
    for (let i = 0; i < nodeIds.length; i++) {
      const idA = nodeIds[i];
      const a = state.nodes.get(idA);
      const rA = getRadius(a);
      for (let j = i + 1; j < nodeIds.length; j++) {
        const idB = nodeIds[j];
        const b = state.nodes.get(idB);
        const rB = getRadius(b);
        const minDist = rA + rB + 12; // 节点间至少留 12px 间隙
        let dx = a.x - b.x;
        let dy = a.y - b.y;
        let dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < minDist) {
          anyOverlap = true;
          if (dist < MIN_DISTANCE) {
            // 完全重叠：给随机方向
            const ang = Math.random() * 2 * Math.PI;
            dx = Math.cos(ang);
            dy = Math.sin(ang);
            dist = MIN_DISTANCE;
          }
          // 沿连线方向分离两节点，各移动一半差距
          const overlap = (minDist - dist) / 2 + 1;
          const ux = dx / dist;
          const uy = dy / dist;
          // 主 Agent 不移动
          if (idA === state.mainAgentId) {
            b.x -= ux * overlap * 2;
            b.y -= uy * overlap * 2;
          } else if (idB === state.mainAgentId) {
            a.x += ux * overlap * 2;
            a.y += uy * overlap * 2;
          } else {
            a.x += ux * overlap;
            a.y += uy * overlap;
            b.x -= ux * overlap;
            b.y -= uy * overlap;
          }
          // 限制在画布边界内
          const marginA = rA + 10;
          a.x = Math.max(marginA, Math.min(svgWidth - marginA, a.x));
          a.y = Math.max(marginA, Math.min(svgHeight - marginA, a.y));
          const marginB = rB + 10;
          b.x = Math.max(marginB, Math.min(svgWidth - marginB, b.x));
          b.y = Math.max(marginB, Math.min(svgHeight - marginB, b.y));
        }
      }
    }
    if (!anyOverlap) break; // 无重叠则提前结束
  }

  // 主 Agent 最终固定到中心
  mainNode.x = cx;
  mainNode.y = cy;
}

// ============================================
// SVG 渲染
// ============================================

function renderGraph() {
  layoutNodes();

  let html = '';

  // 渲染边（连线）
  for (const edge of state.edges) {
    const fromNode = state.nodes.get(edge.from);
    const toNode = state.nodes.get(edge.to);
    if (!fromNode || !toNode) continue;

    const isActive = toNode.status === 'running';
    // 使用贝塞尔曲线连接节点
    const dx = toNode.x - fromNode.x;
    const dy = toNode.y - fromNode.y;
    const midX = (fromNode.x + toNode.x) / 2;
    const midY = (fromNode.y + toNode.y) / 2;

    html += `<line
      class="edge-line ${isActive ? 'active' : ''}"
      x1="${fromNode.x}" y1="${fromNode.y}"
      x2="${toNode.x}" y2="${toNode.y}"
      marker-end="url(#arrowhead)"
    />`;
  }

  // 渲染节点
  for (const [id, node] of state.nodes) {
    const isMain = node.type === 'main_agent';
    const isSubAgent = node.type === 'sub_agent';
    const isTool = node.type === 'tool';

    // 节点半径
    let radius = 28;
    if (isMain) radius = 40;
    else if (isSubAgent) radius = 32;
    else if (isTool) radius = 24;

    // 节点类名（将 main_agent 等下划线映射为 CSS 连字符写法）
    let nodeClass = `node-group node-${node.type.replace(/_/g, '-')} ${node.status}`;

    // 节点显示名称
    const displayName = isMain ? '主 Agent' : (isSubAgent ? `子 Agent` : (node.name || ''));
    const subLabel = node.model ? node.model : (node.status === 'running' ? '运行中...' : '');

    // 选中状态
    const isSelected = state.selectedNodeId === id;
    const selectedStroke = isSelected ? `stroke-width="3" stroke="#3B82F6"` : '';

    // 工具节点名称支持最多两行显示，避免截断
    let nameSvg = '';
    if (isMain) {
      nameSvg = '<text class="node-label" y="-2" style="font-size:13px;">主 Agent</text>';
    } else if (isSubAgent) {
      nameSvg = '<text class="node-label" y="-2">子Agent</text>';
    } else {
      const lines = wrapText(displayName, 10, 2);
      const lineHeight = 11;
      const startY = -((lines.length - 1) * lineHeight) / 2;
      nameSvg = lines.map((line, idx) =>
        `<text class="node-label" y="${startY + idx * lineHeight}">${escapeHtml(line)}</text>`
      ).join('');
    }

    // 子标签（模型/状态）
    const subLabelSvg = subLabel
      ? `<text class="node-sublabel" y="${isMain || isSubAgent ? 14 : 16}">${escapeHtml(subLabel.substring(0, 18))}</text>`
      : '';

    // 运行中光环（使用 SVG animate，颜色写死避免变量失效）
    const runningRing = node.status === 'running'
      ? `<circle r="${radius + 4}" fill="none" stroke="#93C5FD" stroke-width="1.5" opacity="0.5">
           <animate attributeName="r" values="${radius + 4};${radius + 10};${radius + 4}" dur="2s" repeatCount="indefinite" />
           <animate attributeName="opacity" values="0.5;0;0.5" dur="2s" repeatCount="indefinite" />
         </circle>`
      : '';
    const errorMark = node.status === 'error'
      ? '<text class="node-sublabel" y="2" style="fill:#EF4444;font-size:14px;">✕</text>'
      : '';

    html += `<g class="${nodeClass}" data-node-id="${id}" transform="translate(${node.x}, ${node.y})">
      <circle class="node-circle" r="${radius}" ${selectedStroke} />
      ${nameSvg}
      ${subLabelSvg}
      ${runningRing}
      ${errorMark}
    </g>`;
  }

  graphContent.innerHTML = html;

  // 绑定节点点击事件
  document.querySelectorAll('.node-group').forEach(g => {
    g.addEventListener('click', (e) => {
      e.stopPropagation();
      const nodeId = g.getAttribute('data-node-id');
      selectNode(nodeId);
    });
  });

  updateStats();
  applyViewTransform();
}

function applyViewTransform() {
  const { x, y, scale } = state.viewTransform;
  graphContent.setAttribute('transform', `translate(${x}, ${y}) scale(${scale})`);
}

function updateStats() {
  let running = 0, done = 0;
  for (const node of state.nodes.values()) {
    if (node.status === 'running') running++;
    else if (node.status === 'done' || node.status === 'error') done++;
  }
  statNodes.textContent = state.nodes.size;
  statRunning.textContent = running;
  statDone.textContent = done;
}

// ============================================
// 事件处理
// ============================================

function handleSSEEvent(event) {
  const type = event.type;

  if (type === 'snapshot') {
    // 初始快照：加载完整图谱
    const graph = event.graph;
    state.nodes.clear();
    state.edges = [];
    for (const node of graph.nodes) {
      state.nodes.set(node.id, node);
    }
    state.edges = graph.edges || [];
    state.mainAgentId = graph.main_agent_id;
    renderGraph();
    return;
  }

  if (type === 'node_added') {
    const node = event.node;
    state.nodes.set(node.id, node);
    if (event.edge) {
      state.edges.push(event.edge);
    }
    renderGraph();
    return;
  }

  if (type === 'node_updated') {
    const node = event.node;
    if (state.nodes.has(node.id)) {
      state.nodes.set(node.id, node);
    }
    // 如果当前选中的节点被更新，刷新详情面板
    if (state.selectedNodeId === node.id) {
      renderDetail(node.id);
    }
    updateStats();
    return;
  }

  if (type === 'node_completed') {
    const node = event.node;
    if (state.nodes.has(node.id)) {
      state.nodes.set(node.id, node);
    }
    renderGraph();
    // 如果当前选中的节点完成，刷新详情面板
    if (state.selectedNodeId === node.id) {
      renderDetail(node.id);
    }
    return;
  }

  if (type === 'graph_cleared') {
    state.nodes.clear();
    state.edges = [];
    state.selectedNodeId = null;
    hideDetail();
    if (event.main_node) {
      state.nodes.set(event.main_node.id, event.main_node);
      state.mainAgentId = event.main_node.id;
    }
    renderGraph();
    return;
  }

  if (type === 'heartbeat') {
    // 心跳，忽略
    return;
  }
}

// ============================================
// SSE 连接
// ============================================

function connectSSE() {
  if (state.eventSource) {
    state.eventSource.close();
  }

  try {
    const url = `${BACKEND_URL}/visualization/events`;
    // 使用 fetch + ReadableStream 实现 SSE（支持自定义 header）
    fetch(url, {
      method: 'GET',
      headers: {
        'Accept': 'text/event-stream',
        'Cache-Control': 'no-cache',
      },
    }).then(response => {
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      function pump() {
        reader.read().then(({ done, value }) => {
          if (done) {
            console.log('[viz] SSE 连接已关闭，3秒后重连...');
            setTimeout(connectSSE, 3000);
            return;
          }
          buffer += decoder.decode(value, { stream: true });
          // 按 \n\n 切分事件
          const parts = buffer.split('\n\n');
          buffer = parts.pop() || '';
          for (const part of parts) {
            const lines = part.split('\n');
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                try {
                  const event = JSON.parse(line.substring(6));
                  handleSSEEvent(event);
                } catch (e) {
                  console.error('[viz] 解析 SSE 事件失败:', e);
                }
              }
            }
          }
          pump();
        }).catch(err => {
          console.error('[viz] SSE 读取错误:', err);
          setTimeout(connectSSE, 3000);
        });
      }
      pump();
    }).catch(err => {
      console.error('[viz] SSE 连接失败:', err);
      setTimeout(connectSSE, 3000);
    });
  } catch (e) {
    console.error('[viz] SSE 初始化失败:', e);
    setTimeout(connectSSE, 3000);
  }
}

// ============================================
// 详情面板
// ============================================

function selectNode(nodeId) {
  state.selectedNodeId = nodeId;
  renderDetail(nodeId);
  showDetail();
  renderGraph(); // 重新渲染以显示选中状态
}

function showDetail() {
  detailPanel.classList.remove('hidden');
}

function hideDetail() {
  detailPanel.classList.add('hidden');
  state.selectedNodeId = null;
  renderGraph();
}

function renderDetail(nodeId) {
  const node = state.nodes.get(nodeId);
  if (!node) {
    detailBody.innerHTML = '<div class="empty-state"><div class="empty-state-text">节点不存在</div></div>';
    return;
  }

  // 节点图标颜色
  const iconColors = {
    main_agent: '#3B82F6',
    sub_agent: '#60A5FA',
    tool: '#94A3B8',
  };
  detailIcon.style.background = iconColors[node.type] || '#94A3B8';
  detailName.textContent = node.name || '未知节点';

  // 计算耗时
  let elapsed = '运行中';
  if (node.start_time && node.end_time) {
    elapsed = `${(node.end_time - node.start_time).toFixed(1)}s`;
  } else if (node.start_time) {
    elapsed = `${(Date.now() / 1000 - node.start_time).toFixed(1)}s`;
  }

  // 状态徽章
  const statusBadge = `<span class="detail-status-badge ${node.status}">
    ${node.status === 'running' ? '● 运行中' : node.status === 'done' ? '✓ 已完成' : '✕ 错误'}
  </span>`;

  // 生命周期条
  let lifeBarWidth = 30;
  let lifeBarClass = '';
  if (node.status === 'running') {
    lifeBarWidth = 50;
    lifeBarClass = 'running';
  } else if (node.status === 'done') {
    lifeBarWidth = 100;
  } else if (node.status === 'error') {
    lifeBarWidth = 100;
  }

  const startTimeStr = node.start_time ? formatTime(node.start_time) : '--';
  const endTimeStr = node.end_time ? formatTime(node.end_time) : '--';

  let html = `
    <div class="detail-section">
      <div class="detail-section-title">状态</div>
      <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
        ${statusBadge}
        <span style="font-size: 12px; color: var(--text-tertiary);">耗时: ${elapsed}</span>
      </div>
      <div class="detail-lifecycle">
        <span style="font-size: 11px;">${startTimeStr}</span>
        <div class="lifecycle-bar">
          <div class="lifecycle-bar-fill ${lifeBarClass}" style="width: ${lifeBarWidth}%;"></div>
        </div>
        <span style="font-size: 11px;">${endTimeStr}</span>
      </div>
    </div>
  `;

  // 基本信息网格
  const metaItems = [];
  metaItems.push({ label: '类型', value: getTypeName(node.type) });
  if (node.model) metaItems.push({ label: '模型', value: node.model });
  if (node.depth !== undefined) metaItems.push({ label: '深度', value: node.depth });
  if (node.steps !== undefined) metaItems.push({ label: '步骤数', value: node.steps });
  if (node.token_speed !== undefined && node.token_speed !== null) {
    metaItems.push({ label: 'Token/秒', value: node.token_speed.toFixed(1) });
  }
  if (node.context_usage !== undefined && node.context_usage !== null) {
    metaItems.push({ label: '上下文占用', value: `${(node.context_usage * 100).toFixed(1)}%` });
  }

  if (metaItems.length > 0) {
    html += `<div class="detail-section">
      <div class="detail-section-title">基本信息</div>
      <div class="detail-meta-grid">
        ${metaItems.map(m => `
          <div class="detail-meta-item">
            <div class="detail-meta-label">${m.label}</div>
            <div class="detail-meta-value">${escapeHtml(String(m.value))}</div>
          </div>
        `).join('')}
      </div>
    </div>`;
  }

  // 任务内容
  if (node.task) {
    html += `<div class="detail-section">
      <div class="detail-section-title">任务内容</div>
      <div class="detail-content">${escapeHtml(node.task)}</div>
    </div>`;
  }

  // 参数详情（仅工具节点）
  if (node.args && Object.keys(node.args).length > 0) {
    const argsStr = JSON.stringify(node.args, null, 2);
    html += `<div class="detail-section">
      <div class="detail-section-title">调用参数</div>
      <div class="detail-content" style="font-family: var(--font-mono); font-size: 12px;">${escapeHtml(argsStr)}</div>
    </div>`;
  }

  // 思考内容
  if (node.thinking) {
    html += `<div class="detail-section">
      <div class="detail-section-title">思考过程</div>
      <div class="detail-content thinking">${escapeHtml(node.thinking)}</div>
    </div>`;
  }

  // 回复内容
  if (node.reply) {
    html += `<div class="detail-section">
      <div class="detail-section-title">回复内容</div>
      <div class="detail-content reply">${escapeHtml(node.reply)}</div>
    </div>`;
  }

  // 使用的工具列表
  if (node.tools_used && node.tools_used.length > 0) {
    html += `<div class="detail-section">
      <div class="detail-section-title">使用工具</div>
      <div class="tools-list">
        ${node.tools_used.map(t => `<span class="tool-tag">${escapeHtml(t)}</span>`).join('')}
      </div>
    </div>`;
  }

  // 错误信息
  if (node.error) {
    html += `<div class="detail-section">
      <div class="detail-section-title">错误信息</div>
      <div class="detail-content" style="border-left: 3px solid var(--error); color: var(--error);">${escapeHtml(node.error)}</div>
    </div>`;
  }

  detailBody.innerHTML = html;
}

// ============================================
// 工具函数
// ============================================

function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = String(str);
  return div.innerHTML;
}

/**
 * 按指定长度拆分为多行文本
 * @param {string} text 原始文本
 * @param {number} maxLen 每行最大字符数
 * @param {number} maxLines 最大行数
 * @returns {string[]} 分行后的文本数组
 */
function wrapText(text, maxLen, maxLines) {
  if (!text) return [''];
  const lines = [];
  let remaining = String(text).trim();
  while (remaining.length > 0 && lines.length < maxLines) {
    const chunk = remaining.substring(0, maxLen);
    lines.push(chunk);
    remaining = remaining.substring(maxLen);
  }
  if (remaining.length > 0 && lines.length > 0) {
    const last = lines[lines.length - 1];
    lines[lines.length - 1] = last.substring(0, maxLen - 1) + '…';
  }
  return lines;
}

function formatTime(ts) {
  const d = new Date(ts * 1000);
  return d.toLocaleTimeString('zh-CN', { hour12: false }) + '.' + String(d.getMilliseconds()).padStart(3, '0').substring(0, 2);
}

function getTypeName(type) {
  const names = {
    main_agent: '主 Agent',
    sub_agent: '子 Agent',
    tool: '工具调用',
  };
  return names[type] || type;
}

// ============================================
// 交互：拖拽平移和缩放
// ============================================

svg.addEventListener('mousedown', (e) => {
  if (e.target.closest('.node-group')) return; // 点击节点不触发拖拽
  state.isDragging = true;
  state.dragStart = { x: e.clientX - state.viewTransform.x, y: e.clientY - state.viewTransform.y };
  svg.style.cursor = 'grabbing';
});

window.addEventListener('mousemove', (e) => {
  if (!state.isDragging) return;
  state.viewTransform.x = e.clientX - state.dragStart.x;
  state.viewTransform.y = e.clientY - state.dragStart.y;
  applyViewTransform();
});

window.addEventListener('mouseup', () => {
  state.isDragging = false;
  svg.style.cursor = 'grab';
});

svg.addEventListener('wheel', (e) => {
  e.preventDefault();
  const delta = e.deltaY > 0 ? 0.9 : 1.1;
  const newScale = Math.max(0.3, Math.min(3, state.viewTransform.scale * delta));
  state.viewTransform.scale = newScale;
  applyViewTransform();
});

// 点击空白处取消选中
svg.addEventListener('click', (e) => {
  if (e.target.closest('.node-group')) return;
  if (state.selectedNodeId) {
    hideDetail();
  }
});

// ============================================
// 按钮事件
// ============================================

document.getElementById('btn-clear').addEventListener('click', async () => {
  if (!window.crowlConfirm) {
    if (!confirm('确定要清空图谱吗？除主 Agent 节点外的所有节点将被删除。')) return;
  } else {
    const ok = await crowlConfirm({
      title: '清空图谱',
      message: '确定要清空图谱吗？',
      detail: '除主 Agent 节点外的所有节点将被删除，从头开始绘制。类似删除记忆功能。',
      confirmText: '清空',
      cancelText: '取消',
      tone: 'danger',
    });
    if (!ok) return;
  }

  try {
    const resp = await fetch(`${BACKEND_URL}/visualization/clear`, { method: 'POST' });
    if (resp.ok) {
      if (window.crowlToast) crowlToast('图谱已清空', 'success');
    }
  } catch (e) {
    console.error('[viz] 清空失败:', e);
    if (window.crowlToast) crowlToast('清空失败: ' + e.message, 'error');
  }
});

document.getElementById('btn-fit').addEventListener('click', () => {
  state.viewTransform = { x: 0, y: 0, scale: 1 };
  applyViewTransform();
  renderGraph();
});

detailClose.addEventListener('click', hideDetail);

// ============================================
// 窗口大小变化时重新渲染
// ============================================

window.addEventListener('resize', () => {
  renderGraph();
});

// ============================================
// 初始化
// ============================================

function init() {
  // 获取初始图谱状态
  fetch(`${BACKEND_URL}/visualization/graph`)
    .then(r => r.json())
    .then(graph => {
      state.nodes.clear();
      state.edges = [];
      for (const node of graph.nodes) {
        state.nodes.set(node.id, node);
      }
      state.edges = graph.edges || [];
      state.mainAgentId = graph.main_agent_id;
      renderGraph();
    })
    .catch(err => {
      console.error('[viz] 获取图谱失败:', err);
    });

  // 连接 SSE
  connectSSE();
}

// 注册帮助内容
if (window.crowlRegisterHelp) {
  crowlRegisterHelp({
    title: '模型工作可视化',
    sections: [
      {
        title: '基本操作',
        body: '点击节点查看详情。拖拽空白处平移图谱。滚轮缩放。',
        shortcuts: [
          { key: '点击节点', desc: '查看节点详情' },
          { key: '拖拽', desc: '平移图谱' },
          { key: '滚轮', desc: '缩放图谱' },
        ],
      },
      {
        title: '节点说明',
        body: '蓝色大圆为主 Agent，中圆为子 Agent，小圆为工具调用。运行中的节点会高亮呼吸，完成的节点变灰。',
      },
    ],
  });
}

init();
