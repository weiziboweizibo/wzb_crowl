const { ipcRenderer } = require('electron');

// ---- 本地后端地址（用于查询服务器连接状态）----
const BACKEND_URL = 'http://XXX.XX.XX.XX:8001';

// ---- 默认值（与 main.js defaultSettings 保持一致）----
const DEFAULTS = {
  modelScale: 28,
  msaaSamples: 8,
  ambientLightIntensity: 3.5,
  directionalLightIntensity: 2.8,
  fillLightIntensity: 1.8,
  fillColor: 0xaaccff,
  animSpeed: 1.0,
  enableBreath: true,
  enablePassthrough: true,
  showFps: false,
  chatApiUrl: 'http://XXX.XX.XX.XX:12345/v1',
  chatApiKey: 'password',
  chatModel: 'qwen3.6@iq4_xs',
  chatTemperature: 0.7
};

// ---- 服务器配置默认值 ----
const SERVER_DEFAULTS = {
  serverUrl: 'http://XXX.XX.XX.XX:9000',
  serverApiKey: 'password',
  serverMode: 'auto',     // auto / remote / local
  renderMode: 'threejs'   // threejs / ue5
};

// ---- 服务器状态轮询定时器 ----
let serverStatusPollTimer = null;

// ---- 从 localStorage 读取服务器配置（持久化）----
function loadServerConfig() {
  try {
    const raw = localStorage.getItem('pet_server_config');
    if (!raw) return { ...SERVER_DEFAULTS };
    const parsed = JSON.parse(raw);
    return { ...SERVER_DEFAULTS, ...parsed };
  } catch (e) {
    return { ...SERVER_DEFAULTS };
  }
}

// ---- 保存服务器配置到 localStorage ----
function persistServerConfig(cfg) {
  try {
    localStorage.setItem('pet_server_config', JSON.stringify(cfg));
  } catch (e) {
    console.warn('[Settings] 服务器配置持久化失败:', e.message);
  }
}

// ---- 初始化设置值 ----
async function init() {
  const settings = await ipcRenderer.invoke('get-settings');
  if (!settings) return;

  setVal('modelScale', settings.modelScale ?? DEFAULTS.modelScale);
  setVal('modelScaleVal', settings.modelScale ?? DEFAULTS.modelScale, v => v);

  setVal('msaaSamples', settings.msaaSamples ?? settings.ssaaMultiplier ?? DEFAULTS.msaaSamples);

  setVal('ambientLight', settings.ambientLightIntensity ?? DEFAULTS.ambientLightIntensity);
  setVal('ambientLightVal', settings.ambientLightIntensity ?? DEFAULTS.ambientLightIntensity, v => v.toFixed(1));

  setVal('dirLight', settings.directionalLightIntensity ?? DEFAULTS.directionalLightIntensity);
  setVal('dirLightVal', settings.directionalLightIntensity ?? DEFAULTS.directionalLightIntensity, v => v.toFixed(1));

  setVal('fillLight', settings.fillLightIntensity ?? DEFAULTS.fillLightIntensity);
  setVal('fillLightVal', settings.fillLightIntensity ?? DEFAULTS.fillLightIntensity, v => v.toFixed(1));

  // 补光颜色单选
  const fillColor = settings.fillColor ?? DEFAULTS.fillColor;
  const radio = document.querySelector(`input[name="fillColor"][value="${fillColor}"]`);
  if (radio) radio.checked = true;

  setVal('animSpeed', settings.animSpeed ?? DEFAULTS.animSpeed);
  setVal('animSpeedVal', settings.animSpeed ?? DEFAULTS.animSpeed, v => v.toFixed(1));

  setChecked('enableBreath', settings.enableBreath ?? DEFAULTS.enableBreath);
  setChecked('enablePassthrough', settings.enablePassthrough ?? DEFAULTS.enablePassthrough);
  setChecked('showFps', settings.showFps ?? DEFAULTS.showFps);

  setVal('chatApiUrl', settings.chatApiUrl ?? DEFAULTS.chatApiUrl);
  setVal('chatApiKey', settings.chatApiKey ?? DEFAULTS.chatApiKey);
  setVal('chatModel', settings.chatModel ?? DEFAULTS.chatModel);

  setVal('chatTemp', settings.chatTemperature ?? DEFAULTS.chatTemperature);
  setVal('chatTempVal', settings.chatTemperature ?? DEFAULTS.chatTemperature, v => v.toFixed(2));

  // 服务器配置 & 渲染模式（优先使用 IPC 返回值，其次 localStorage）
  const persisted = loadServerConfig();
  setVal('serverUrl', settings.serverUrl ?? persisted.serverUrl ?? SERVER_DEFAULTS.serverUrl);
  setVal('serverApiKey', settings.serverApiKey ?? persisted.serverApiKey ?? SERVER_DEFAULTS.serverApiKey);
  setRadio('serverMode', settings.serverMode ?? persisted.serverMode ?? SERVER_DEFAULTS.serverMode);
  setRadio('renderMode', settings.renderMode ?? persisted.renderMode ?? SERVER_DEFAULTS.renderMode);

  setupRangeListeners();

  // 启动服务器状态轮询
  startServerStatusPoll();
}

// 工具：设置 input 值
function setVal(id, value, fmt) {
  const el = document.getElementById(id);
  if (!el) return;
  el.value = value;
  const fmtEl = document.getElementById(id + 'Val') || document.getElementById(id.replace('Light', 'LightVal').replace('Temp', 'TempVal'));
  if (fmtEl && fmt) fmtEl.textContent = fmt(value);
}
function setChecked(id, value) {
  const el = document.getElementById(id);
  if (el) el.checked = !!value;
}
// 工具：设置单选按钮选中
function setRadio(name, value) {
  const radio = document.querySelector(`input[name="${name}"][value="${value}"]`);
  if (radio) radio.checked = true;
}
// 工具：读取单选按钮值
function getRadio(name) {
  const radio = document.querySelector(`input[name="${name}"]:checked`);
  return radio ? radio.value : null;
}

function setupRangeListeners() {
  const pairs = [
    ['modelScale', 'modelScaleVal', v => v],
    ['ambientLight', 'ambientLightVal', v => v.toFixed(1)],
    ['dirLight', 'dirLightVal', v => v.toFixed(1)],
    ['fillLight', 'fillLightVal', v => v.toFixed(1)],
    ['animSpeed', 'animSpeedVal', v => v.toFixed(1)],
    ['chatTemp', 'chatTempVal', v => v.toFixed(2)]
  ];
  for (const [id, valId, fmt] of pairs) {
    const el = document.getElementById(id);
    const valEl = document.getElementById(valId);
    if (!el || !valEl) continue;
    el.addEventListener('input', () => { valEl.textContent = fmt(el.value); });
  }
}

// ---- 保存设置（包含服务器配置 & 渲染模式）----
window.saveSettings = function () {
  // 读取补光颜色单选
  const fillRadio = document.querySelector('input[name="fillColor"]:checked');
  // 读取服务器配置
  const serverCfg = {
    serverUrl: document.getElementById('serverUrl').value.trim() || SERVER_DEFAULTS.serverUrl,
    serverApiKey: document.getElementById('serverApiKey').value.trim() || SERVER_DEFAULTS.serverApiKey,
    serverMode: getRadio('serverMode') || SERVER_DEFAULTS.serverMode,
    renderMode: getRadio('renderMode') || SERVER_DEFAULTS.renderMode
  };
  // 持久化到 localStorage（便于其他窗口读取）
  persistServerConfig(serverCfg);

  const newSettings = {
    modelScale: parseFloat(document.getElementById('modelScale').value),
    msaaSamples: parseInt(document.getElementById('msaaSamples').value),
    ssaaMultiplier: parseInt(document.getElementById('msaaSamples').value), // 兼容
    ambientLightIntensity: parseFloat(document.getElementById('ambientLight').value),
    directionalLightIntensity: parseFloat(document.getElementById('dirLight').value),
    fillLightIntensity: parseFloat(document.getElementById('fillLight').value),
    fillColor: fillRadio ? parseInt(fillRadio.value) : 0xaaccff,
    animSpeed: parseFloat(document.getElementById('animSpeed').value),
    enableBreath: document.getElementById('enableBreath').checked,
    enablePassthrough: document.getElementById('enablePassthrough').checked,
    showFps: document.getElementById('showFps').checked,
    chatApiUrl: document.getElementById('chatApiUrl').value.trim(),
    chatApiKey: document.getElementById('chatApiKey').value.trim(),
    chatModel: document.getElementById('chatModel').value.trim(),
    chatTemperature: parseFloat(document.getElementById('chatTemp').value),
    // 新增：服务器配置 & 渲染模式
    serverUrl: serverCfg.serverUrl,
    serverApiKey: serverCfg.serverApiKey,
    serverMode: serverCfg.serverMode,
    renderMode: serverCfg.renderMode
  };
  ipcRenderer.send('update-settings', newSettings);

  // 视觉反馈
  const btn = document.querySelector('.btn-primary');
  btn.textContent = '已保存!';
  setTimeout(() => { btn.textContent = '保存并应用'; }, 1200);
};

// ---- 单独保存服务器配置按钮 ----
window.saveServerConfig = async function () {
  const btn = document.getElementById('serverSaveBtn');
  const msg = document.getElementById('serverSaveMsg');
  if (!btn || !msg) return;
  btn.disabled = true;
  msg.textContent = '保存中...';
  msg.className = 'save-msg';
  try {
    const serverCfg = {
      serverUrl: document.getElementById('serverUrl').value.trim() || SERVER_DEFAULTS.serverUrl,
      serverApiKey: document.getElementById('serverApiKey').value.trim() || SERVER_DEFAULTS.serverApiKey,
      serverMode: getRadio('serverMode') || SERVER_DEFAULTS.serverMode,
      renderMode: getRadio('renderMode') || SERVER_DEFAULTS.renderMode
    };
    // 1. 持久化到 localStorage
    persistServerConfig(serverCfg);
    // 2. 通过 IPC 发送给主进程（让其他窗口也能读到）
    ipcRenderer.send('update-settings', serverCfg);
    msg.textContent = '已保存 · 配置已生效';
    msg.className = 'save-msg ok';
    // 刷新状态
    updateServerStatus();
  } catch (e) {
    msg.textContent = '保存失败: ' + e.message;
    msg.className = 'save-msg err';
  } finally {
    btn.disabled = false;
  }
};

// ---- 测试服务器连接 ----
window.testServerConnection = async function () {
  const btn = document.getElementById('serverTestBtn');
  const msg = document.getElementById('serverSaveMsg');
  if (!btn || !msg) return;
  btn.disabled = true;
  const originalText = btn.textContent;
  btn.textContent = '测试中...';
  msg.textContent = '';
  msg.className = 'save-msg';
  const url = document.getElementById('serverUrl').value.trim();
  if (!url) {
    msg.textContent = '请先填写服务器地址';
    msg.className = 'save-msg err';
    btn.disabled = false;
    btn.textContent = originalText;
    return;
  }
  const t0 = Date.now();
  try {
    // 尝试访问服务器根路径或 /health
    const targetUrl = url.endsWith('/') ? url + 'health' : url + '/health';
    const res = await fetch(targetUrl, {
      method: 'GET',
      headers: { 'X-API-Key': document.getElementById('serverApiKey').value.trim() }
    });
    const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
    if (res.ok) {
      msg.textContent = `连接成功 · HTTP ${res.status} · ${elapsed}s`;
      msg.className = 'save-msg ok';
    } else {
      msg.textContent = `服务器响应 · HTTP ${res.status} · ${elapsed}s`;
      msg.className = 'save-msg err';
    }
  } catch (e) {
    msg.textContent = '连接失败: ' + e.message;
    msg.className = 'save-msg err';
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
};

// ---- 服务器状态轮询 ----
function startServerStatusPoll() {
  stopServerStatusPoll();
  updateServerStatus();
  // 每 5 秒刷新一次服务器状态
  serverStatusPollTimer = setInterval(updateServerStatus, 5000);
}

function stopServerStatusPoll() {
  if (serverStatusPollTimer) {
    clearInterval(serverStatusPollTimer);
    serverStatusPollTimer = null;
  }
}

// ---- 查询服务器连接状态 ----
async function updateServerStatus() {
  const dot = document.getElementById('serverStatusDot');
  const text = document.getElementById('serverStatusText');
  const badge = document.getElementById('serverStatusBadge');
  if (!dot || !text || !badge) return;
  try {
    const res = await fetch(`${BACKEND_URL}/settings/backend_status`, { cache: 'no-store' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    dot.className = 'server-status-dot';
    if (!data.remote_enabled) {
      dot.classList.add('warning');
      text.textContent = `远程已禁用 · 本地: ${data.local_model || '本地模型'}`;
      badge.textContent = '本地';
      badge.className = 'server-status-badge warning';
    } else if (data.remote_available && data.active_backend === 'remote') {
      dot.classList.add('online');
      text.textContent = `远程在线 · ${data.remote_host || ''}:${data.remote_port || ''} · ${data.remote_model || ''}`;
      badge.textContent = '在线';
      badge.className = 'server-status-badge online';
    } else {
      dot.classList.add('offline');
      text.textContent = `远程不可达，回退本地 · ${data.local_model || ''}（目标: ${data.remote_host || ''}:${data.remote_port || ''}）`;
      badge.textContent = '降级';
      badge.className = 'server-status-badge offline';
    }
  } catch (e) {
    dot.className = 'server-status-dot offline';
    text.textContent = '本地后端未响应（' + e.message + '）';
    badge.textContent = '离线';
    badge.className = 'server-status-badge offline';
  }
}

// ---- 恢复默认 ----
window.resetDefaults = function () {
  setVal('modelScale', DEFAULTS.modelScale);
  setVal('modelScaleVal', DEFAULTS.modelScale, v => v);
  setVal('msaaSamples', DEFAULTS.msaaSamples);
  setVal('ambientLight', DEFAULTS.ambientLightIntensity);
  setVal('ambientLightVal', DEFAULTS.ambientLightIntensity, v => v.toFixed(1));
  setVal('dirLight', DEFAULTS.directionalLightIntensity);
  setVal('dirLightVal', DEFAULTS.directionalLightIntensity, v => v.toFixed(1));
  setVal('fillLight', DEFAULTS.fillLightIntensity);
  setVal('fillLightVal', DEFAULTS.fillLightIntensity, v => v.toFixed(1));
  const fillRadio = document.querySelector(`input[name="fillColor"][value="${DEFAULTS.fillColor}"]`);
  if (fillRadio) fillRadio.checked = true;
  setVal('animSpeed', DEFAULTS.animSpeed);
  setVal('animSpeedVal', DEFAULTS.animSpeed, v => v.toFixed(1));
  setChecked('enableBreath', DEFAULTS.enableBreath);
  setChecked('enablePassthrough', DEFAULTS.enablePassthrough);
  setChecked('showFps', DEFAULTS.showFps);
  setVal('chatApiUrl', DEFAULTS.chatApiUrl);
  setVal('chatApiKey', DEFAULTS.chatApiKey);
  setVal('chatModel', DEFAULTS.chatModel);
  setVal('chatTemp', DEFAULTS.chatTemperature);
  setVal('chatTempVal', DEFAULTS.chatTemperature, v => v.toFixed(2));
  // 服务器配置 & 渲染模式恢复默认
  setVal('serverUrl', SERVER_DEFAULTS.serverUrl);
  setVal('serverApiKey', SERVER_DEFAULTS.serverApiKey);
  setRadio('serverMode', SERVER_DEFAULTS.serverMode);
  setRadio('renderMode', SERVER_DEFAULTS.renderMode);
};

init();
