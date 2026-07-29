// 兼容浏览器环境：Node/Electron 模块可选加载
let fs, path, marked;
try {
  fs = require('fs');
  path = require('path');
  marked = require('marked');
} catch (e) {
  console.warn('[Intro] Node/Electron 模块不可用，架构文档渲染将跳过（浏览器环境）');
}

// ================================================================
// 通用工具函数
// ================================================================

// 节流函数：限制高频事件触发频率，降低 CPU 占用
function throttle(fn, wait) {
  let lastTime = 0;
  let timer = null;
  return function (...args) {
    const now = performance.now();
    if (now - lastTime >= wait) {
      lastTime = now;
      fn.apply(this, args);
      if (timer) { clearTimeout(timer); timer = null; }
      return;
    }
    if (!timer) {
      timer = setTimeout(() => {
        lastTime = performance.now();
        fn.apply(this, args);
        timer = null;
      }, wait - (now - lastTime));
    }
  };
}

// ================================================================
// 架构文档渲染
// ================================================================

function renderArchitecture() {
  const container = document.getElementById('markdown-content');
  if (!container) return;
  if (!fs || !path || !marked) {
    container.innerHTML = '<div class="loading">架构文档渲染需 Crowl 环境</div>';
    return;
  }

  const mdPath = path.join(__dirname, 'ARCHITECTURE.md');

  try {
    if (!fs.existsSync(mdPath)) {
      container.innerHTML = `<div class="error">未找到架构文档：${mdPath}</div>`;
      return;
    }
    const mdText = fs.readFileSync(mdPath, 'utf-8');
    container.innerHTML = marked.parse(mdText);
  } catch (err) {
    container.innerHTML = `<div class="error">渲染失败：${err.message}</div>`;
    console.error('[Intro] 渲染 ARCHITECTURE.md 失败:', err);
  }
}

// ================================================================
// 代码结构统计：摘要、饼图、Treemap、文件树
// ================================================================

const LANG_COLORS = [
  '#6c9bcf', '#4a7ab8', '#8bc34a', '#f9a825', '#ef5350',
  '#ab47bc', '#26c6da', '#ff7043', '#78909c', '#66bb6a',
  '#5c6bc0', '#ffa726', '#ec407a', '#42a5f5', '#9ccc65',
  '#26a69a', '#ec407a', '#7e57c2', '#ffca28', '#8d6e63',
];

function pickColor(index) {
  return LANG_COLORS[index % LANG_COLORS.length];
}

function formatNumber(n) {
  return Number(n || 0).toLocaleString('zh-CN');
}

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  let size = bytes / 1024;
  for (const unit of ['KB', 'MB', 'GB', 'TB']) {
    if (size < 1024) return `${size.toFixed(1)} ${unit}`;
    size /= 1024;
  }
  return `${size.toFixed(1)} PB`;
}

let currentStatsMode = localStorage.getItem('crowl_stats_mode') || 'core';

function switchStatsMode(mode) {
  if (mode !== 'core' && mode !== 'full') return;
  currentStatsMode = mode;
  localStorage.setItem('crowl_stats_mode', mode);

  document.querySelectorAll('.stats-mode-btn').forEach(btn => btn.classList.remove('active'));
  const activeBtn = document.getElementById(`mode-${mode}`);
  if (activeBtn) activeBtn.classList.add('active');

  renderCodeStats();
}

async function renderCodeStats() {
  const summaryEl = document.getElementById('stats-summary');
  const pieEl = document.getElementById('lang-pie');
  const treemapEl = document.getElementById('code-treemap');
  const treeEl = document.getElementById('file-tree');

  // 同步按钮状态
  document.querySelectorAll('.stats-mode-btn').forEach(btn => btn.classList.remove('active'));
  const activeBtn = document.getElementById(`mode-${currentStatsMode}`);
  if (activeBtn) activeBtn.classList.add('active');

  // 先显示加载中
  summaryEl.innerHTML = '<div class="loading">正在加载缓存统计数据...</div>';

  const endpoint = currentStatsMode === 'full'
    ? 'http://XXX.XX.XX.XX:8001/stats/code/full'
    : 'http://XXX.XX.XX.XX:8001/stats/code';

  try {
    // 请求缓存数据（快速）
    const response = await fetch(endpoint);
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const stats = await response.json();

    renderSummary(stats, summaryEl);
    renderLangPie(stats.languages || [], pieEl);
    renderTreemap(stats.tree || { name: 'project', type: 'dir', children: {} }, treemapEl);
    renderFileTree(stats.tree || { name: 'project', type: 'dir', children: {} }, treeEl);
  } catch (err) {
    console.error('[Intro] 代码统计加载失败:', err);
    const msg = `<div class="error">加载失败: ${err.message}</div>`;
    summaryEl.innerHTML = msg;
    pieEl.innerHTML = msg;
    treemapEl.innerHTML = msg;
    treeEl.innerHTML = msg;
  }
}

async function refreshStats() {
  const summaryEl = document.getElementById('stats-summary');
  const refreshBtn = document.getElementById('refresh-btn');
  if (refreshBtn) {
    refreshBtn.disabled = true;
    refreshBtn.textContent = '统计中...';
  }
  summaryEl.innerHTML = '<div class="loading">正在重新统计全项目代码（可能需要几分钟）...</div>';

  const endpoint = currentStatsMode === 'full'
    ? 'http://XXX.XX.XX.XX:8001/stats/code/full/refresh'
    : 'http://XXX.XX.XX.XX:8001/stats/code/refresh';

  try {
    const response = await fetch(endpoint);
    if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
    const stats = await response.json();

    renderSummary(stats, summaryEl);
    renderLangPie(stats.languages || [], document.getElementById('lang-pie'));
    renderTreemap(stats.tree || { name: 'project', type: 'dir', children: {} }, document.getElementById('code-treemap'));
    renderFileTree(stats.tree || { name: 'project', type: 'dir', children: {} }, document.getElementById('file-tree'));
  } catch (err) {
    console.error('[Intro] 重新统计失败:', err);
    summaryEl.innerHTML = `<div class="error">重新统计失败: ${err.message}</div>`;
  } finally {
    if (refreshBtn) {
      refreshBtn.disabled = false;
      refreshBtn.textContent = '重新统计';
    }
  }
}

function renderSummary(stats, el) {
  const isFull = stats.mode === 'full';
  const scopeLabel = isFull ? '全项目（含第三方）' : '核心代码';
  const complexityLabel = isFull ? 'lizard 全项目复杂度' : 'lizard 核心复杂度';
  const items = [
    { label: '文件总数', value: formatNumber(stats.total_files), sub: scopeLabel },
    { label: '总行数', value: formatNumber(stats.total_lines), sub: `代码 ${formatNumber(stats.total_code)} 行` },
    { label: '注释行数', value: formatNumber(stats.total_comment), sub: `空行 ${formatNumber(stats.total_blank)}` },
    { label: 'lizard 复杂度', value: formatNumber(stats.total_complexity_lizard), sub: complexityLabel },
    { label: '总大小', value: formatBytes(stats.total_bytes), sub: scopeLabel },
    { label: '语言种类', value: formatNumber((stats.languages || []).length), sub: 'Languages' },
  ];

  if (!stats.scc_available) {
    items.push({ label: 'scc 状态', value: '不可用', sub: '请检查 backend/tools/scc.exe' });
  }
  if (stats.lizard_error) {
    items.push({ label: 'lizard 状态', value: '超时/不可用', sub: stats.lizard_error });
  } else if (!stats.lizard_available) {
    items.push({ label: 'lizard 状态', value: '不可用', sub: '未安装' });
  }

  const cacheInfo = stats.cached
    ? `<div class="cache-info">缓存时间: ${stats.generated_at} <button id="refresh-btn" class="refresh-btn" onclick="refreshStats()">重新统计</button></div>`
    : `<div class="cache-info">实时统计: ${stats.generated_at} <button id="refresh-btn" class="refresh-btn" onclick="refreshStats()">重新统计</button></div>`;

  // 去重详情提示条（小字，仅在存在去重操作时显示）
  const hasDedup = (stats.excluded_zero_complexity > 0) ||
                   (stats.dedup_removed > 0) ||
                   stats.dedup_info;
  const dedupBanner = hasDedup && stats.dedup_info
    ? `<div class="dedup-banner" title="${stats.dedup_info}">🔧 ${stats.dedup_info}</div>`
    : '';

  el.innerHTML = items.map(item => `
    <div class="summary-item">
      <div class="label">${item.label}</div>
      <div class="value">${item.value}</div>
      <div class="sub">${item.sub}</div>
    </div>
  `).join('') + dedupBanner + cacheInfo;
}

// ================================================================
// 语言占比饼图（优化布局，避免文字重合）
// ================================================================

function renderLangPie(languages, el) {
  if (!languages.length) {
    el.innerHTML = '<div class="loading">暂无语言数据</div>';
    return;
  }

  const total = languages.reduce((sum, l) => sum + (l.lines || 0), 0) || 1;
  const sorted = [...languages].sort((a, b) => (b.lines || 0) - (a.lines || 0));
  // 显示所有语言，不合并为"其他"
  const display = sorted;

  const size = 200;
  const radius = size / 2 - 4;
  const center = size / 2;
  let currentAngle = -Math.PI / 2;

  const slices = display.map((lang, i) => {
    const value = lang.lines || 0;
    const ratio = value / total;
    const angle = ratio * Math.PI * 2;
    const start = currentAngle;
    const end = currentAngle + angle;
    currentAngle = end;

    const x1 = center + radius * Math.cos(start);
    const y1 = center + radius * Math.sin(start);
    const x2 = center + radius * Math.cos(end);
    const y2 = center + radius * Math.sin(end);
    const largeArc = angle > Math.PI ? 1 : 0;
    const d = `M ${center} ${center} L ${x1} ${y1} A ${radius} ${radius} 0 ${largeArc} 1 ${x2} ${y2} Z`;
    const color = pickColor(i);

    return { lang, ratio, d, color, value };
  });

  // SVG 饼图
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('width', size);
  svg.setAttribute('height', size);
  svg.setAttribute('viewBox', `0 0 ${size} ${size}`);
  svg.style.flexShrink = '0';

  slices.forEach(slice => {
    const p = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    p.setAttribute('d', slice.d);
    p.setAttribute('fill', slice.color);
    p.setAttribute('stroke', '#fff');
    p.setAttribute('stroke-width', '1.5');
    p.style.cursor = 'pointer';
    p.addEventListener('mouseenter', () => {
      p.setAttribute('opacity', '0.85');
      showTooltip(`<strong>${slice.lang.name}</strong><br>${formatNumber(slice.value)} 行 (${(slice.ratio * 100).toFixed(1)}%)<br>${formatNumber(slice.lang.files || 0)} 文件`);
    });
    p.addEventListener('mouseleave', () => {
      p.setAttribute('opacity', '1');
      hideTooltip();
    });
    svg.appendChild(p);
  });

  // 中心白色圆环（甜甜圈）
  const hole = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
  hole.setAttribute('cx', center);
  hole.setAttribute('cy', center);
  hole.setAttribute('r', radius * 0.5);
  hole.setAttribute('fill', '#fff');
  svg.appendChild(hole);

  // 中心文字
  const text = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  text.setAttribute('x', center);
  text.setAttribute('y', center - 6);
  text.setAttribute('text-anchor', 'middle');
  text.setAttribute('font-size', '10');
  text.setAttribute('fill', '#888');
  text.textContent = '总行数';
  svg.appendChild(text);

  const text2 = document.createElementNS('http://www.w3.org/2000/svg', 'text');
  text2.setAttribute('x', center);
  text2.setAttribute('y', center + 10);
  text2.setAttribute('text-anchor', 'middle');
  text2.setAttribute('font-size', '13');
  text2.setAttribute('font-weight', '700');
  text2.setAttribute('fill', '#1a1a2e');
  // 大数字缩写显示
  text2.textContent = total >= 1000000 ? `${(total / 1000000).toFixed(1)}M` : (total >= 1000 ? `${(total / 1000).toFixed(0)}K` : formatNumber(total));
  svg.appendChild(text2);

  // 图例：表格布局，避免文字重合
  const legend = document.createElement('div');
  legend.className = 'pie-legend';
  legend.innerHTML = `
    <table class="lang-table">
      <thead>
        <tr>
          <th>语言</th>
          <th>行数</th>
          <th>占比</th>
          <th>文件</th>
          <th>复杂度</th>
        </tr>
      </thead>
      <tbody>
        ${display.map((lang, i) => {
          const ratio = total ? ((lang.lines || 0) / total * 100) : 0;
          const complexity = lang.complexity || 0;
          return `
            <tr>
              <td><span class="lang-name"><span class="lang-dot" style="background:${pickColor(i)}"></span>${lang.name}</span></td>
              <td>${formatNumber(lang.lines || 0)}</td>
              <td>${ratio.toFixed(1)}%</td>
              <td>${formatNumber(lang.files || 0)}</td>
              <td>${complexity ? formatNumber(complexity) : '-'}</td>
            </tr>
          `;
        }).join('')}
      </tbody>
    </table>
  `;

  // SVG 包裹容器（居中）
  const svgWrap = document.createElement('div');
  svgWrap.className = 'pie-svg-wrap';
  svgWrap.appendChild(svg);

  el.innerHTML = '';
  el.appendChild(svgWrap);
  el.appendChild(legend);
}

// ================================================================
// 代码面积图（嵌套 Treemap，完全重写 v2）
// 设计：
//   - 面积 = 文件/目录行数
//   - 文件颜色 = lizard 复杂度（绿→黄→红）
//   - 目录颜色 = 深度（灰蓝交替，强对比）
//   - 使用 squarified 算法保证矩形接近正方形
//   - 支持 hover 高亮 + tooltip
//   - 支持 ResizeObserver 响应式重绘
// ================================================================

function getComplexityColor(ccn) {
  if (ccn <= 5)  return '#43a047';
  if (ccn <= 10) return '#7cb342';
  if (ccn <= 15) return '#fb8c00';
  if (ccn <= 20) return '#f4511e';
  return '#c62828';
}

function getDirColor(depth) {
  const colors = ['#CBD5E1', '#BFDBFE', '#93C5FD', '#60A5FA', '#3B82F6', '#1D4ED8'];
  return colors[Math.min(depth, colors.length - 1)];
}

function computeWeight(node) {
  if (!node) return 1;
  if (node.type === 'file') return Math.max(node.lines || 0, 1);
  if (node._weight !== undefined) return node._weight;
  const children = node.children || {};
  const values = Object.values(children);
  const w = values.length ? values.reduce((s, c) => s + computeWeight(c), 0) : 1;
  node._weight = Math.max(w, 1);
  return node._weight;
}

function clearWeightCache(node) {
  if (!node) return;
  delete node._weight;
  delete node._rect;
  const children = node.children || {};
  Object.values(children).forEach(clearWeightCache);
}

// ================================================================
// Treemap 布局算法（Slice-and-Dice，类似 WizTree 风格）
// ================================================================
// 设计：
//   - 每个节点的子节点按权重排序；
//   - 沿当前矩形的长边切分，权重比例分配空间；
//   - 递归到子目录时方向自动交替，形成纵横交错的嵌套矩形；
//   - 相比固定方向堆叠，这种布局更接近图 1 的磁盘可视化风格。

function layoutTreemap(node, x, y, w, h, depth) {
  node._rect = { x, y, w, h };
  node._depth = depth || 0;

  if (node.type === 'file') return;
  const children = node.children || {};
  let childList = Object.values(children).filter(c => c && computeWeight(c) > 0);
  if (!childList.length) return;

  childList.sort((a, b) => computeWeight(b) - computeWeight(a));

  const MAX_DEPTH = 6;
  if ((depth || 0) >= MAX_DEPTH) {
    childList.forEach(c => { c._rect = null; });
    return;
  }

  const pad = Math.min(2 + (depth || 0), 4);
  const innerX = x + pad;
  const innerY = y + pad;
  const innerW = Math.max(w - 2 * pad, 0);
  const innerH = Math.max(h - 2 * pad, 0);

  if (innerW <= 0 || innerH <= 0) {
    childList.forEach(c => { c._rect = null; });
    return;
  }

  sliceDiceLayout(childList, innerX, innerY, innerW, innerH);

  childList.forEach(c => {
    const r = c._rect;
    if (!r || r.w < 3 || r.h < 3) return;
    if (c.type === 'dir') {
      layoutTreemap(c, r.x, r.y, r.w, r.h, (depth || 0) + 1);
    }
  });
}

function sliceDiceLayout(children, x, y, w, h) {
  if (!children || !children.length || w <= 0 || h <= 0) return;

  const totalWeight = children.reduce((s, c) => s + computeWeight(c), 0);
  if (totalWeight <= 0) {
    children.forEach(c => { c._rect = null; });
    return;
  }

  // 沿长边切分：使子矩形尽量接近正方形
  const horizontal = w >= h;
  let cursor = horizontal ? x : y;

  children.forEach(c => {
    const weight = computeWeight(c);
    const ratio = weight / totalWeight;
    if (horizontal) {
      const cw = w * ratio;
      c._rect = { x: cursor, y, w: Math.max(cw, 0), h };
      cursor += cw;
    } else {
      const ch = h * ratio;
      c._rect = { x, y: cursor, w, h: Math.max(ch, 0) };
      cursor += ch;
    }
  });
}

function flattenRects(node, result, depth) {
  depth = depth || 0;
  const r = node._rect;
  if (!r || r.w <= 0 || r.h <= 0) return;
  result.push({ node, rect: r, depth, isFile: node.type === 'file' });
  if (node.type === 'file') return;
  const children = node.children || {};
  Object.values(children).forEach(c => {
    if (c && c._rect) flattenRects(c, result, depth + 1);
  });
}

let treemapCanvas = null;
let treemapRects = [];
let treemapHovered = null;
let treemapResizeObserver = null;

function renderTreemap(tree, el) {
  if (!tree || !tree.children || !Object.keys(tree.children).length) {
    el.innerHTML = '<div class="loading">暂无文件数据</div>';
    return;
  }

  el.innerHTML = '';
  const canvas = document.createElement('canvas');
  canvas.className = 'treemap-canvas';
  el.appendChild(canvas);
  treemapCanvas = canvas;

  const doLayout = (source) => {
    try {
      // 使用容器实际尺寸；若尚未就绪则使用最小兜底尺寸，并通过重试机制稍后刷新
      const wrapW = el.clientWidth || 0;
      const wrapH = el.clientHeight || 0;
      const W = Math.max(wrapW, 100);
      const H = Math.max(wrapH, 100);

      clearWeightCache(tree);
      layoutTreemap(tree, 0, 0, W, H, 0);

      treemapRects = [];
      flattenRects(tree, treemapRects, 0);
      treemapRects = treemapRects.filter(r => r.rect.w >= 2 && r.rect.h >= 2);
      treemapRects.sort((a, b) => a.depth - b.depth);

      // 暴露到全局，便于调试与自动化验证
      window.statsTree = tree;
      window.treemapRects = treemapRects;

      console.log(`[Intro] Treemap layout from "${source}" size=${W}x${H} rects=${treemapRects.length} rootChildren=${Object.keys(tree.children || {}).length}`);
      drawTreemap(canvas, W, H);
      return true;
    } catch (err) {
      console.error('[Intro] Treemap layout error:', err);
      window.__treemapErrors = (window.__treemapErrors || '') + '\n' + err.message;
      return false;
    }
  };

  // 暴露手动重绘入口，便于测试与窗口从隐藏恢复时刷新
  window.redrawTreemap = () => doLayout('manual');

  // 首次渲染：容器尺寸可能尚未就绪，使用多级重试
  const scheduleRetries = () => {
    [0, 50, 150, 300, 600, 1000].forEach(delay => {
      setTimeout(() => doLayout(`retry-${delay}ms`), delay);
    });
  };

  if (document.readyState === 'complete' || document.readyState === 'interactive') {
    requestAnimationFrame(() => doLayout('raf'));
    scheduleRetries();
  } else {
    window.addEventListener('DOMContentLoaded', () => {
      requestAnimationFrame(() => doLayout('dom-ready'));
      scheduleRetries();
    }, { once: true });
  }

  if (treemapResizeObserver) treemapResizeObserver.disconnect();
  if (typeof ResizeObserver !== 'undefined') {
    treemapResizeObserver = new ResizeObserver(() => {
      if (treemapCanvas && treemapCanvas.parentNode) doLayout('resize');
    });
    treemapResizeObserver.observe(el);
  }

  // 鼠标移动事件节流：避免频繁 hit-test 与重绘导致 CPU 占用飙升
  canvas.addEventListener('mousemove', throttle((e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;

    let hit = null;
    for (let i = treemapRects.length - 1; i >= 0; i--) {
      const r = treemapRects[i].rect;
      if (mx >= r.x && mx <= r.x + r.w && my >= r.y && my <= r.y + r.h) {
        if (!hit || treemapRects[i].depth > hit.depth) hit = treemapRects[i];
      }
    }

    if (hit !== treemapHovered) {
      treemapHovered = hit;
      drawTreemap(canvas, canvas.clientWidth || 800, canvas.clientHeight || 560);
    }

    if (hit) {
      const n = hit.node;
      if (hit.isFile) {
        showTooltip(`
          <strong>${escapeHtml(n.relative || n.name)}</strong><br>
          语言: ${escapeHtml(n.language || '-')}<br>
          行数: ${formatNumber(n.lines || 0)} (代码 ${formatNumber(n.code || 0)})<br>
          lizard 复杂度: ${formatNumber(n.complexity || 0)}<br>
          scc 复杂度: ${formatNumber(n.complexity_scc || 0)}<br>
          大小: ${formatBytes(n.bytes || 0)}
        `);
      } else {
        const w = computeWeight(n);
        const childCount = Object.keys(n.children || {}).length;
        showTooltip(`
          <strong>📁 ${escapeHtml(n.name)}</strong><br>
          总行数: ${formatNumber(w)}<br>
          子项: ${childCount}
        `);
      }
    } else {
      hideTooltip();
    }
  }, 16));

  canvas.addEventListener('mouseleave', () => {
    treemapHovered = null;
    hideTooltip();
    drawTreemap(canvas, canvas.clientWidth || 800, canvas.clientHeight || 560);
  });

  canvas.addEventListener('click', (e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    for (let i = treemapRects.length - 1; i >= 0; i--) {
      const r = treemapRects[i].rect;
      if (mx >= r.x && mx <= r.x + r.w && my >= r.y && my <= r.y + r.h) {
        const n = treemapRects[i].node;
        console.log('[Treemap] 点击:', treemapRects[i].isFile ? '文件' : '目录', n.relative || n.name);
        break;
      }
    }
  });
}

function drawTreemap(canvas, W, H) {
  // 限制像素比，避免高分辨率屏幕下 Treemap canvas 过大导致重绘开销过高
  const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
  canvas.width = Math.round(W * dpr);
  canvas.height = Math.round(H * dpr);
  canvas.style.width = `${W}px`;
  canvas.style.height = `${H}px`;

  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  ctx.fillStyle = '#F8FAFC';
  ctx.fillRect(0, 0, W, H);

  if (!treemapRects.length) {
    ctx.fillStyle = '#94A3B8';
    ctx.font = '14px sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('暂无可绘制的数据', W / 2, H / 2);
    ctx.textAlign = 'left';
    return;
  }

  treemapRects.forEach(item => {
    const r = item.rect;
    const n = item.node;
    if (!r || r.w <= 0 || r.h <= 0) return;
    const isHovered = item === treemapHovered;

    if (item.isFile) {
      const ccn = n.complexity || n.complexity_scc || 0;
      ctx.fillStyle = getComplexityColor(ccn);
      ctx.fillRect(r.x, r.y, r.w, r.h);

      if (isHovered) {
        ctx.fillStyle = 'rgba(255, 255, 255, 0.25)';
        ctx.fillRect(r.x, r.y, r.w, r.h);
        ctx.strokeStyle = '#1E293B';
        ctx.lineWidth = 2;
        ctx.strokeRect(r.x + 1, r.y + 1, r.w - 2, r.h - 2);
      } else {
        ctx.strokeStyle = 'rgba(255, 255, 255, 0.5)';
        ctx.lineWidth = 0.5;
        ctx.strokeRect(r.x + 0.25, r.y + 0.25, r.w - 0.5, r.h - 0.5);
      }

      if (r.w > 40 && r.h > 16) {
        ctx.fillStyle = 'rgba(255, 255, 255, 0.95)';
        ctx.font = '10px sans-serif';
        ctx.textBaseline = 'top';
        const name = n.name || (n.relative ? n.relative.split('/').pop() : '');
        const displayName = truncateText(ctx, name, r.w - 6);
        ctx.fillText(displayName, r.x + 3, r.y + 3);
      }
    } else {
      ctx.fillStyle = getDirColor(item.depth);
      ctx.fillRect(r.x, r.y, r.w, r.h);

      if (isHovered) {
        ctx.strokeStyle = '#1E3A8A';
        ctx.lineWidth = 2.5;
        ctx.strokeRect(r.x + 1, r.y + 1, r.w - 2, r.h - 2);
      } else {
        ctx.strokeStyle = 'rgba(30, 58, 138, 0.35)';
        ctx.lineWidth = item.depth === 0 ? 1.5 : 1;
        ctx.strokeRect(r.x + 0.5, r.y + 0.5, r.w - 1, r.h - 1);
      }

      if (r.w > 50 && r.h > 20) {
        ctx.fillStyle = item.depth === 0 ? '#1E293B' : '#FFFFFF';
        const fontSize = item.depth === 0 ? 12 : (item.depth === 1 ? 11 : 10);
        ctx.font = `bold ${fontSize}px sans-serif`;
        ctx.textBaseline = 'top';
        const name = n.name || '';
        const displayName = truncateText(ctx, name, r.w - 8);
        ctx.fillText(displayName, r.x + 4, r.y + 3);

        if (r.w > 90 && r.h > 30) {
          const weight = computeWeight(n);
          ctx.font = '9px sans-serif';
          ctx.fillStyle = item.depth === 0 ? 'rgba(30, 41, 59, 0.6)' : 'rgba(255, 255, 255, 0.85)';
          ctx.textAlign = 'right';
          ctx.fillText(`${formatNumber(weight)} 行`, r.x + r.w - 4, r.y + 3);
          ctx.textAlign = 'left';
        }
      }
    }
  });
}

// 截断文本以适应指定宽度
function truncateText(ctx, text, maxWidth) {
  if (ctx.measureText(text).width <= maxWidth) return text;
  let truncated = text;
  while (truncated.length > 1 && ctx.measureText(truncated + '..').width > maxWidth) {
    truncated = truncated.slice(0, -1);
  }
  return truncated + '..';
}

// ================================================================
// 可折叠文件树（懒加载，避免 4 万文件一次性渲染）
// ================================================================

function createTreeNode(name, node) {
  const li = document.createElement('li');

  if (node.type === 'file') {
    li.className = 'tree-file';
    li.title = node.relative || name;
    const ccn = node.complexity || node.complexity_scc || 0;
    const ccnClass = ccn > 20 ? 'very-high' : (ccn > 10 ? 'high' : '');
    const ccnText = ccn > 0 ? `CCN ${Number(ccn).toFixed(0)}` : '';
    li.innerHTML = `
      <span>📄 ${name}</span>
      <span class="tree-badges">
        <span class="badge-lang">${node.language || '-'}</span>
        <span class="badge-lines">${formatNumber(node.lines || 0)}</span>
        <span class="badge-size">${formatBytes(node.bytes || 0)}</span>
        ${ccnText ? `<span class="badge-ccn ${ccnClass}">${ccnText}</span>` : ''}
      </span>
    `;
    return li;
  }

  // 目录节点
  const children = node.children || {};
  const childKeys = Object.keys(children).sort((a, b) => {
    const ca = children[a].type === 'dir' ? 0 : 1;
    const cb = children[b].type === 'dir' ? 0 : 1;
    if (ca !== cb) return ca - cb;
    return a.localeCompare(b);
  });

  const fileCount = childKeys.filter(k => children[k].type === 'file').length;
  const dirCount = childKeys.filter(k => children[k].type === 'dir').length;
  const summaryParts = [];
  if (dirCount) summaryParts.push(`${dirCount} 目录`);
  if (fileCount) summaryParts.push(`${fileCount} 文件`);
  const summary = summaryParts.length ? `(${summaryParts.join(', ')})` : '';

  const toggle = document.createElement('div');
  toggle.className = 'tree-toggle';
  toggle.innerHTML = `
    <span class="tree-icon">▶</span>
    <span>📁 ${name}</span>
    <span class="tree-meta">${summary}</span>
  `;

  const childUl = document.createElement('ul');
  childUl.className = 'tree-list tree-children collapsed';
  let loaded = false;

  toggle.addEventListener('click', () => {
    // 懒加载：首次展开时才创建子节点
    if (!loaded) {
      loaded = true;
      childKeys.forEach(k => {
        childUl.appendChild(createTreeNode(k, children[k]));
      });
    }
    childUl.classList.toggle('collapsed');
    const icon = toggle.querySelector('.tree-icon');
    icon.textContent = childUl.classList.contains('collapsed') ? '▶' : '▼';
  });

  li.appendChild(toggle);
  li.appendChild(childUl);
  return li;
}

function renderFileTree(tree, el) {
  if (!tree || !tree.children || !Object.keys(tree.children).length) {
    el.innerHTML = '<div class="loading">暂无文件树数据</div>';
    return;
  }

  el.innerHTML = '';
  const rootUl = document.createElement('ul');
  rootUl.className = 'tree-list';
  rootUl.appendChild(createTreeNode(tree.name || 'project', tree));
  el.appendChild(rootUl);
}

// ================================================================
// 全局 Tooltip
// ================================================================

const tooltip = document.getElementById('global-tooltip');

function showTooltip(html) {
  tooltip.innerHTML = html;
  tooltip.style.display = 'block';
}

function hideTooltip() {
  tooltip.style.display = 'none';
}

document.addEventListener('mousemove', (e) => {
  if (tooltip.style.display === 'none') return;
  const x = Math.min(e.clientX + 12, window.innerWidth - 300);
  const y = Math.min(e.clientY + 12, window.innerHeight - 140);
  tooltip.style.left = `${x}px`;
  tooltip.style.top = `${y}px`;
});

// ================================================================
// 代码修改日志：按时间顺序折叠展示
// ================================================================

function renderChangelog() {
  const container = document.getElementById('changelog-container');
  if (!container) return;

  if (!fs || !path) {
    container.innerHTML = '<div class="changelog-empty">代码修改日志渲染需 Crowl 环境</div>';
    return;
  }

  // 代码修改日志目录：pet_ai/代码修改日志/
  // 使用相对于 intro.js 所在目录的路径，确保项目迁移后仍可用
  const changelogDir = path.join(__dirname, '..', '代码修改日志');

  try {
    if (!fs.existsSync(changelogDir)) {
      container.innerHTML = `<div class="changelog-empty">未找到代码修改日志目录：${changelogDir}</div>`;
      return;
    }

    // 读取所有 .md 文件
    const files = fs.readdirSync(changelogDir)
      .filter(name => name.toLowerCase().endsWith('.md'))
      .map(name => {
        const fullPath = path.join(changelogDir, name);
        const stat = fs.statSync(fullPath);
        return {
          name,
          fullPath,
          mtime: stat.mtime.getTime(),
          // 从文件名提取时间戳（格式 YYYY-MM-DD-HH-MM-SS）
          nameTimestamp: parseChangelogTimestamp(name),
        };
      })
      .sort((a, b) => {
        // 优先按文件名时间戳排序（从前向后），无时间戳则按修改时间
        if (a.nameTimestamp && b.nameTimestamp) {
          return a.nameTimestamp - b.nameTimestamp;
        }
        return a.mtime - b.mtime;
      });

    if (!files.length) {
      container.innerHTML = '<div class="changelog-empty">代码修改日志目录为空</div>';
      return;
    }

    container.innerHTML = '';

    // 一键展开/折叠全部控制按钮
    const controlBar = document.createElement('div');
    controlBar.className = 'changelog-control-bar';
    const expandAllBtn = document.createElement('button');
    expandAllBtn.className = 'changelog-expand-all-btn';
    expandAllBtn.textContent = '展开全部';
    expandAllBtn.addEventListener('click', () => {
      const items = container.querySelectorAll('.changelog-item');
      const anyCollapsed = Array.from(items).some(item => !item.classList.contains('expanded'));
      if (anyCollapsed) {
        // 展开全部：未加载的项先加载内容
        items.forEach(item => {
          if (!item.classList.contains('expanded')) {
            item.classList.add('expanded');
            loadChangelogItem(item);
          }
        });
        expandAllBtn.textContent = '折叠全部';
      } else {
        items.forEach(item => item.classList.remove('expanded'));
        expandAllBtn.textContent = '展开全部';
      }
    });
    controlBar.appendChild(expandAllBtn);
    container.appendChild(controlBar);

    files.forEach((file, index) => {
      const item = document.createElement('div');
      item.className = 'changelog-item';
      item.dataset.filePath = file.fullPath;
      // 默认折叠

      const header = document.createElement('div');
      header.className = 'changelog-header';
      // 从文件名中提取可读标题（去掉 .md 扩展名）
      const displayTitle = file.name.replace(/\.md$/i, '');
      header.innerHTML = `
        <span class="changelog-toggle-icon">▶</span>
        <span class="changelog-title">${escapeHtml(displayTitle)}</span>
        <span class="changelog-date-badge">#${index + 1}</span>
      `;

      const body = document.createElement('div');
      body.className = 'changelog-body';
      body.innerHTML = '<div class="loading">点击加载内容...</div>';

      item.appendChild(header);
      item.appendChild(body);
      container.appendChild(item);

      header.addEventListener('click', () => {
        const isExpanded = item.classList.toggle('expanded');
        if (isExpanded) {
          loadChangelogItem(item);
        }
        // 同步更新“展开全部”按钮文字
        updateExpandAllButton(expandAllBtn, container);
      });
    });
  } catch (err) {
    container.innerHTML = `<div class="error">加载代码修改日志失败：${escapeHtml(err.message)}</div>`;
    console.error('[Intro] 加载代码修改日志失败:', err);
  }
}

function loadChangelogItem(item) {
  if (item.dataset.loaded === 'true') return;
  const body = item.querySelector('.changelog-body');
  const filePath = item.dataset.filePath;
  if (!body || !filePath) return;
  try {
    const content = fs.readFileSync(filePath, 'utf-8');
    if (marked) {
      body.innerHTML = marked.parse(content);
    } else {
      body.innerHTML = `<pre>${escapeHtml(content)}</pre>`;
    }
    item.dataset.loaded = 'true';
  } catch (err) {
    body.innerHTML = `<div class="error">读取失败：${escapeHtml(err.message)}</div>`;
  }
}

function updateExpandAllButton(btn, container) {
  const items = container.querySelectorAll('.changelog-item');
  const allExpanded = Array.from(items).every(item => item.classList.contains('expanded'));
  btn.textContent = allExpanded ? '折叠全部' : '展开全部';
}

function parseChangelogTimestamp(filename) {
  // 从文件名 YYYY-MM-DD-HH-MM-SS.md 中提取时间戳
  const match = filename.match(/(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})/);
  if (!match) return null;
  const [_, year, month, day, hour, minute, second] = match.map(Number);
  return new Date(year, month - 1, day, hour, minute, second).getTime();
}

function escapeHtml(text) {
  if (typeof text !== 'string') text = String(text);
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

// ================================================================
// 启动
// ================================================================

// 顺序：代码统计 → 架构说明书 → 代码修改日志
renderCodeStats();
renderArchitecture();
renderChangelog();
