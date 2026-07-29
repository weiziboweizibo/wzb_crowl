// 检测面板：轮询后端 /monitor/system、/monitor/tasks、/metrics/token_speed，
// 渲染资源卡片、GPU详情、进程表、任务列表、错误日志。
const API_BASE = 'http://XXX.XX.XX.XX:8001';
const TASK_POLL_INTERVAL = 250;        // 任务 0.25 秒轮询（高频，保证即时性）
const SYSTEM_POLL_INTERVAL = 1000;     // 系统资源 1 秒轮询

// SVG 图标（内联，极简线性风格）
const ICONS = {
  pet: '<svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><path d="M4 5l2 4-1 4a6 6 0 0 0 10 0l-1-4 2-4-3 1-3 2-3-2-3-1z"/><circle cx="9.5" cy="13" r="1" fill="#4a7ab8"/><circle cx="14.5" cy="13" r="1" fill="#4a7ab8"/></svg>',
  cpu: '<svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v2M15 2v2M9 20v2M15 20v2M2 9h2M2 15h2M20 9h2M20 15h2"/></svg>',
  memory: '<svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><rect x="3" y="8" width="18" height="10" rx="1"/><path d="M7 18v2M11 18v2M15 18v2M7 8V6M11 8V6M15 8V6"/></svg>',
  gpu: '<svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="8" cy="12" r="2"/><circle cx="16" cy="12" r="2"/></svg>',
  disk: '<svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><ellipse cx="12" cy="6" rx="9" ry="3"/><path d="M3 6v12c0 1.7 4 3 9 3s9-1.3 9-3V6"/><path d="M3 12c0 1.7 4 3 9 3s9-1.3 9-3"/></svg>',
  network: '<svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><path d="M2 12h20M12 2v20M5 5l14 14M19 5L5 19"/></svg>',
  vram: '<svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M7 9v6M11 9v6M15 9v6"/></svg>',
};

// 任务类型图标（emoji 简洁直观）
const TASK_ICONS = {
  chat: '💬', chat_stream: '💬', chat_action: '🛠',
  memory_search: '🔍', memory_extract: '🧠',
  code_stats: '📊', stt: '🎤', tts: '🔊',
  deploy: '📦', openclaw: '🦾', mcp_tool: '⚙',
  voice_chat: '🎙', wake_word: '👂',
};
function taskIcon(type) { return TASK_ICONS[type] || '📌'; }

function barClass(percent) {
  if (percent >= 85) return 'bar-red';
  if (percent >= 60) return 'bar-yellow';
  return 'bar-green';
}

function fmt(num, unit = '') {
  if (num === undefined || num === null || isNaN(num)) return '-';
  return Number(num).toFixed(num < 100 ? 1 : 0) + unit;
}

// ---- 系统资源渲染 ----
function renderResources(data) {
  const grid = document.getElementById('resource-grid');
  const sys = data.system || {};
  const gpus = data.gpus || [];
  const gpu0 = data.gpu;
  const bp = data.backend_process || {};
  const pt = data.pet_total || {};
  const cards = [];

  // Crowl 整体（后端 + 所有前端进程汇总）
  const petCpu = pt.cpu_percent || 0;
  const petCpuRaw = pt.cpu_raw_sum || 0;
  const petMem = pt.memory_mb || 0;
  const memTotal = sys.memory_total_mb || 1;
  const petMemPct = memTotal > 0 ? Math.min(petMem / memTotal * 100, 100) : 0;
  cards.push(`
    <div class="resource-card resource-card-highlight">
      <div class="resource-icon">${ICONS.pet}</div>
      <div class="resource-body">
        <div class="resource-label">Crowl 整体（本地）</div>
        <div class="resource-value">${fmt(petCpu, '%')} CPU</div>
        <div class="resource-sub">${fmt(petMem, ' MB')} 内存 · ${pt.process_count || 1} 进程 · 占系统 ${fmt(petMemPct, '%')} 内存 · 原始和 ${fmt(petCpuRaw, '%')}</div>
        <div class="resource-bar"><div class="resource-bar-fill ${barClass(petCpu)}" style="width:${Math.min(petCpu,100)}%"></div></div>
      </div>
    </div>`);

  // CPU
  cards.push(`
    <div class="resource-card">
      <div class="resource-icon">${ICONS.cpu}</div>
      <div class="resource-body">
        <div class="resource-label">CPU（${sys.cpu_count || 0} 核）</div>
        <div class="resource-value">${fmt(sys.cpu_percent, '%')}</div>
        <div class="resource-sub">后端 ${fmt(bp.cpu_percent, '%')} ${sys.load_avg ? '· 负载 ' + sys.load_avg.map(x=>fmt(x)).join(' ') : ''}</div>
        <div class="resource-bar"><div class="resource-bar-fill ${barClass(sys.cpu_percent || 0)}" style="width:${Math.min(sys.cpu_percent||0,100)}%"></div></div>
      </div>
    </div>`);

  // 内存
  cards.push(`
    <div class="resource-card">
      <div class="resource-icon">${ICONS.memory}</div>
      <div class="resource-body">
        <div class="resource-label">内存</div>
        <div class="resource-value">${fmt(sys.memory_percent, '%')}</div>
        <div class="resource-sub">${fmt(sys.memory_used_mb, ' MB')} / ${fmt(sys.memory_total_mb, ' MB')} · 后端 ${fmt(bp.memory_mb, ' MB')}</div>
        <div class="resource-bar"><div class="resource-bar-fill ${barClass(sys.memory_percent || 0)}" style="width:${Math.min(sys.memory_percent||0,100)}%"></div></div>
      </div>
    </div>`);

  // GPU（多设备，显示型号）
  if (gpus.length) {
    gpus.forEach(g => {
      const name = g.name || `GPU ${g.index}`;
      const tempStr = g.temperature != null ? g.temperature + '°C' : '温度未知';
      const fanStr = g.fan_speed != null ? '· 风扇 ' + g.fan_speed + '%' : '';
      const powerStr = g.power_usage_w != null ? '· 功耗 ' + fmt(g.power_usage_w, 'W') + (g.power_limit_w ? '/' + fmt(g.power_limit_w, 'W') : '') : '';
      cards.push(`
        <div class="resource-card">
          <div class="resource-icon">${ICONS.gpu}</div>
          <div class="resource-body">
            <div class="resource-label">${escapeHtml(name)}</div>
            <div class="resource-value">${fmt(g.gpu_percent, '%')} GPU</div>
            <div class="resource-sub">${tempStr} ${fanStr} ${powerStr}</div>
            <div class="resource-bar"><div class="resource-bar-fill ${barClass(g.gpu_percent || 0)}" style="width:${Math.min(g.gpu_percent||0,100)}%"></div></div>
          </div>
        </div>`);
      // 显存
      cards.push(`
        <div class="resource-card">
          <div class="resource-icon">${ICONS.vram}</div>
          <div class="resource-body">
            <div class="resource-label">显存（${escapeHtml(name)}）</div>
            <div class="resource-value">${fmt(g.memory_percent, '%')}</div>
            <div class="resource-sub">${fmt(g.memory_used_mb, ' MB')} / ${fmt(g.memory_total_mb, ' MB')}</div>
            <div class="resource-bar"><div class="resource-bar-fill ${barClass(g.memory_percent || 0)}" style="width:${Math.min(g.memory_percent||0,100)}%"></div></div>
          </div>
        </div>`);
    });
  } else {
    cards.push(`
      <div class="resource-card">
        <div class="resource-icon">${ICONS.gpu}</div>
        <div class="resource-body">
          <div class="resource-label">GPU</div>
          <div class="resource-value" style="font-size:15px;color:#aaa">不可用</div>
          <div class="resource-sub">${data.gpu_error || (data.pynvml_available ? '未检测到 NVIDIA 设备' : '未安装 nvidia-ml-py')}</div>
        </div>
      </div>`);
  }

  // 硬盘
  cards.push(`
    <div class="resource-card">
      <div class="resource-icon">${ICONS.disk}</div>
      <div class="resource-body">
        <div class="resource-label">硬盘</div>
        <div class="resource-value">${fmt(sys.disk_percent, '%')}</div>
        <div class="resource-sub">${(sys.disk_used_mb / 1024).toFixed(1)} GB / ${(sys.disk_total_mb / 1024).toFixed(1)} GB</div>
        <div class="resource-bar"><div class="resource-bar-fill ${barClass(sys.disk_percent || 0)}" style="width:${Math.min(sys.disk_percent||0,100)}%"></div></div>
      </div>
    </div>`);

  // 网络
  cards.push(`
    <div class="resource-card">
      <div class="resource-icon">${ICONS.network}</div>
      <div class="resource-body">
        <div class="resource-label">网络</div>
        <div class="resource-value" style="font-size:16px">${fmt(sys.net_recv_speed_kbps, ' KB/s')}</div>
        <div class="resource-sub">↓ 下载 · ↑ 上传 ${fmt(sys.net_send_speed_kbps, ' KB/s')}</div>
      </div>
    </div>`);

  grid.innerHTML = cards.join('');
}

// ---- 进程列表渲染 ----
function renderProcesses(data) {
  const tbody = document.getElementById('process-tbody');
  const rows = [];

  // 后端进程
  const bp = data.backend_process || {};
  if (bp.pid) {
    rows.push(`
      <tr>
        <td>${escapeHtml(bp.name || 'python')}<div class="process-cmdline">${escapeHtml(bp.cmdline || '')}</div></td>
        <td>${bp.pid}</td>
        <td><span class="badge badge-backend">后端</span></td>
        <td class="num">${fmt(bp.cpu_percent, '%')}</td>
        <td class="num">${fmt(bp.memory_mb, ' MB')}</td>
      </tr>`);
  }

  // 前端进程
  const fps = data.frontend_processes || [];
  const badgeClass = { electron: 'badge-electron', ue5: 'badge-ue5', node: 'badge-node', launcher: 'badge-launcher' };
  const badgeLabel = { electron: 'Electron', ue5: 'UE5', node: 'Node', launcher: '启动器', other: '其他' };
  fps.forEach(p => {
    rows.push(`
      <tr>
        <td>${escapeHtml(p.name || '-')}<div class="process-cmdline">${escapeHtml(p.cmdline || '')}</div></td>
        <td>${p.pid}</td>
        <td><span class="badge ${badgeClass[p.category] || ''}">${badgeLabel[p.category] || p.category}</span></td>
        <td class="num">${fmt(p.cpu_percent, '%')}</td>
        <td class="num">${fmt(p.memory_mb, ' MB')}</td>
      </tr>`);
  });

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-hint">未检测到相关进程</td></tr>';
  } else {
    tbody.innerHTML = rows.join('');
  }
}

// ---- 任务列表渲染（保持原逻辑）----
function renderTasks(data) {
  // 正在执行
  const activeEl = document.getElementById('active-tasks');
  const active = data.active || [];
  document.getElementById('active-count').textContent = active.length ? `(${active.length})` : '';
  if (!active.length) {
    activeEl.innerHTML = '<div class="empty-hint">当前无执行中任务</div>';
  } else {
    activeEl.innerHTML = active.map(t => `
      <div class="task-item">
        <div class="task-type-icon">${taskIcon(t.type)}</div>
        <div class="task-info">
          <div class="task-desc">${escapeHtml(t.description)}</div>
          <div class="task-meta">
            <span class="task-status status-running"><span class="spinner"></span> 运行中</span>
            <span>${t.started_at_str}</span>
            <span>已耗时 ${t.elapsed}s</span>
          </div>
        </div>
      </div>`).join('');
  }

  // 最近完成
  const histEl = document.getElementById('history-tasks');
  const history = data.history || [];
  if (!history.length) {
    histEl.innerHTML = '<div class="empty-hint">暂无已完成任务</div>';
  } else {
    histEl.innerHTML = history.map(t => `
      <div class="task-item">
        <div class="task-type-icon">${taskIcon(t.type)}</div>
        <div class="task-info">
          <div class="task-desc">${escapeHtml(t.description)}</div>
          <div class="task-meta">
            <span class="task-status status-${t.status}">${t.status === 'success' ? '✓ 成功' : '✗ 失败'}</span>
            <span>${t.started_at_str} → ${t.finished_at_str}</span>
            <span>耗时 ${t.duration}s</span>
          </div>
          ${t.result ? `<div class="task-result">${escapeHtml(t.result)}</div>` : ''}
          ${t.error ? `<div class="task-error">${escapeHtml(t.error)}</div>` : ''}
        </div>
      </div>`).join('');
  }

  // 错误日志
  const errEl = document.getElementById('error-list');
  const errors = data.errors || [];
  if (!errors.length) {
    errEl.innerHTML = '<div class="empty-hint">无错误记录</div>';
  } else {
    errEl.innerHTML = errors.map(e => `
      <div class="error-item">
        <div class="error-head">
          <span>${taskIcon(e.task_type)}</span>
          <span>${escapeHtml(e.task_type)}</span>
          <span style="color:#aaa;font-weight:400">${e.time}</span>
        </div>
        <div class="error-msg">${escapeHtml(e.description)}</div>
        <div class="error-msg" style="color:#c62828;margin-top:2px">${escapeHtml(e.error)}</div>
      </div>`).join('');
  }
}

async function pollSystem() {
  try {
    const res = await fetch(`${API_BASE}/monitor/system`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    renderResources(data);
    renderProcesses(data);
    const dot = document.getElementById('conn-dot');
    const text = document.getElementById('conn-text');
    const timeEl = document.getElementById('update-time');
    dot.classList.remove('offline');
    text.textContent = '已连接';
    timeEl.textContent = '· 更新于 ' + (data.timestamp || '');
  } catch (err) {
    const dot = document.getElementById('conn-dot');
    const text = document.getElementById('conn-text');
    const timeEl = document.getElementById('update-time');
    dot.classList.add('offline');
    text.textContent = '连接失败';
    timeEl.textContent = '· ' + err.message;
    console.error('[Monitor] 系统轮询失败:', err);
  }
}

async function pollTasks() {
  try {
    const res = await fetch(`${API_BASE}/monitor/tasks`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderTasks(data);
  } catch (err) {
    console.error('[Monitor] 任务轮询失败:', err);
  }
}

// ---- Token 生成速度轮询 ----
const TOKEN_SPEED_INTERVAL = 1000;

function renderTokenSpeed(data) {
  const grid = document.getElementById('token-speed-grid');
  if (!grid) return;
  const g = data.global || {};
  const models = data.models || {};
  const cards = [];

  // 全局汇总卡片
  const globalValue = g.any_active ? (g.current_speed_wall || 0) : (g.current_speed_total || 0);
  const globalLabel = g.any_active ? '全局实时输出速度' : '全局窗口输出速度';
  cards.push(`
    <div class="resource-card resource-card-highlight">
      <div class="resource-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg></div>
      <div class="resource-body">
        <div class="resource-label">${globalLabel}</div>
        <div class="resource-value">${fmt(globalValue, ' tok/s')}</div>
        <div class="resource-sub">平均 ${fmt(g.avg_speed, ' tok/s')} · 输入 ${fmt(g.current_input_speed, ' tok/s')} · 活跃流 ${g.active_streams || 0}</div>
        <div class="resource-bar"><div class="resource-bar-fill ${barClass(Math.min(globalValue / 10, 100))}" style="width:${Math.min(globalValue / 10, 100)}%"></div></div>
      </div>
    </div>`);

  // 各模型卡片
  for (const [name, m] of Object.entries(models)) {
    const speed = m.is_streaming ? (m.realtime_speed || 0) : (m.current_speed || 0);
    const statusText = m.is_streaming ? '生成中' : (m.is_idle ? '空闲' : '就绪');
    cards.push(`
      <div class="resource-card">
        <div class="resource-icon"><svg viewBox="0 0 24 24" fill="none" stroke="#4a7ab8" stroke-width="2"><rect x="4" y="4" width="16" height="16" rx="2"/><path d="M9 9h6M9 13h6M9 17h4"/></svg></div>
        <div class="resource-body">
          <div class="resource-label">${escapeHtml(name)}</div>
          <div class="resource-value">${fmt(speed, ' tok/s')}</div>
          <div class="resource-sub">窗口 ${fmt(m.window_speed, ' tok/s')} · 平均 ${fmt(m.avg_speed, ' tok/s')} · 调用 ${m.total_calls || 0} · ${statusText}</div>
          <div class="resource-bar"><div class="resource-bar-fill ${barClass(Math.min(speed / 10, 100))}" style="width:${Math.min(speed / 10, 100)}%"></div></div>
        </div>
      </div>`);
  }

  grid.innerHTML = cards.join('');
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text == null ? '' : String(text);
  return div.innerHTML;
}

async function pollTokenSpeed() {
  try {
    const res = await fetch(`${API_BASE}/metrics/token_speed`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    renderTokenSpeed(data);
  } catch (err) {
    const grid = document.getElementById('token-speed-grid');
    if (grid) grid.innerHTML = '<div class="empty-hint">Token 速度获取失败: ' + escapeHtml(err.message) + '</div>';
    console.error('[Monitor] Token 速度轮询失败:', err);
  }
}

// 启动多轮询：系统资源 1s，任务 0.25s，Token 速度 1s
pollSystem();
pollTasks();
pollTokenSpeed();
setInterval(pollSystem, SYSTEM_POLL_INTERVAL);
setInterval(pollTasks, TASK_POLL_INTERVAL);
setInterval(pollTokenSpeed, TOKEN_SPEED_INTERVAL);
