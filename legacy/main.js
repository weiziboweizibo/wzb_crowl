const { app, BrowserWindow, ipcMain, Menu, Tray, dialog, session } = require('electron');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

// ---- 全局状态 ----
let settingsWindow;
let chatWindow;
let introWindow;
let monitorWindow;
let visualizationWindow;  // 可视化窗口
let cloudDriveWindow;   // 网盘窗口
let extensionsWindow;   // 扩展软件面板窗口
let petWindow;          // Electron 渲染模式下的角色窗口
let tray = null;
let ueProcess = null;

// ---- 网盘 runner 路径（相对于 __dirname，迁移友好）----
const CLOUD_DRIVE_RUNNER = path.join(__dirname, 'backend', 'cloud_drive', 'runner.py');
// Python 解释器：优先使用项目内 venv，回退到系统 python
const PYTHON_EXE = process.env.PET_PYTHON_EXE || (
  process.platform === 'win32' ? 'python' : 'python3'
);
// ---- 音乐中心 Go 后端桥接 ----
const { startMusicBackend, stopMusicBackend } = require('./music_bridge');

// ================================================================
// 点击音效（原生菜单/系统操作触发）
// 主进程无法直接播放音频，通过 IPC 通知渲染进程播放
// ================================================================

function playClickSound(win) {
  try {
    // 优先向触发菜单的窗口发送播放请求
    if (win && !win.isDestroyed()) {
      win.webContents.send('play-click-sound');
      return;
    }
    // 否则向任意可见窗口发送（兜底）
    for (const w of BrowserWindow.getAllWindows()) {
      if (!w.isDestroyed() && w.isVisible()) {
        w.webContents.send('play-click-sound');
        return;
      }
    }
  } catch (e) {
    // 忽略发送失败，不影响菜单功能
  }
}

// 运行模式: 'pet'=仅角色窗口(由启动器调用), 'ui'=完整托盘+UI(独立运行)
const args = process.argv.slice(2);
const isPetMode = args.includes('--mode=pet');

// ================================================================
// UE5 渲染器子进程管理
// ================================================================

const UE_EXE_PATH = path.join(__dirname, 'ue_project', 'Dist', 'DesktopPet.exe');

function launchUERenderer() {
  if (!fs.existsSync(UE_EXE_PATH)) {
    console.error('[UE] 打包文件不存在:', UE_EXE_PATH);
    console.error('[UE] 请先在 UE5.8 Editor 中执行 File → Package Project → Windows');
    return null;
  }

  if (ueProcess) {
    console.log('[UE] 渲染器已在运行, PID:', ueProcess.pid);
    return ueProcess;
  }

  ueProcess = spawn(UE_EXE_PATH, [], {
    stdio: 'ignore',
    detached: true,
    windowsHide: false  // 显示 UE 窗口（透明覆盖窗口）
  });

  ueProcess.unref();  // 让 UE 进程独立于 Electron 生命周期
  console.log('[UE] 渲染器已启动, PID:', ueProcess.pid);

  ueProcess.on('exit', (code) => {
    console.log(`[UE] 渲染器退出, code: ${code}`);
    ueProcess = null;
  });

  ueProcess.on('error', (err) => {
    console.error('[UE] 启动失败:', err.message);
    ueProcess = null;
  });

  return ueProcess;
}

function killUERenderer() {
  if (ueProcess) {
    try { process.kill(ueProcess.pid); } catch (e) {}
    ueProcess = null;
  }
}

// ================================================================
// 系统托盘（无主窗口模式下的控制中心）
// ================================================================

function createTray() {
  // 使用 fox 图标（如果没有则用默认）
  const iconPath = path.join(__dirname, 'icon.png');

  tray = new Tray(iconPath);
  tray.setToolTip('Crowl');

  const trayItems = [];
  if (isPetMode) {
    trayItems.push({
      label: '显示角色',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); createPetWindow(); }
    });
  }
  trayItems.push(
    {
      label: '聊天',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openChatWindow(); }
    },
    {
      label: '设置',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openSettingsWindow(); }
    },
    {
      label: '简介',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openIntroWindow(); }
    },
    {
      label: '检测面板',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openMonitorWindow(); }
    },
    {
      label: '模型可视化',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openVisualizationWindow(); }
    },
    {
      label: '扩展软件',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openExtensionsWindow(); }
    },
    { type: 'separator' },
    {
      label: '重启渲染器',
      click: (menuItem, focusedWindow) => {
        playClickSound(focusedWindow);
        killUERenderer();
        setTimeout(launchUERenderer, 500);
      }
    },
    { type: 'separator' },
    {
      label: '退出',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); app.quit(); }
    }
  );

  const contextMenu = Menu.buildFromTemplate(trayItems);
  tray.setContextMenu(contextMenu);

  // 双击托盘图标打开聊天窗口
  tray.on('double-click', () => openChatWindow());
}

// ================================================================
// Electron 渲染模式角色窗口（无边框透明背景）
// ================================================================

function createPetWindow() {
  if (petWindow && !petWindow.isDestroyed()) {
    // 窗口处于隐藏状态时恢复显示，而非重复创建
    if (!petWindow.isVisible()) {
      petWindow.show();
    }
    petWindow.focus();
    return;
  }

  petWindow = new BrowserWindow({
    width: 400,
    height: 500,
    resizable: false,
    minimizable: false,
    maximizable: false,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    backgroundColor: '#00000000',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      enableRemoteModule: true
    },
    icon: path.join(__dirname, 'icon.png')
  });

  petWindow.loadFile('index.html');
  petWindow.setIgnoreMouseEvents(false);

  petWindow.on('closed', () => { petWindow = null; });

  // 角色窗口右键菜单由 renderer.js 通过 IPC 'show-context-menu' 触发，统一在 IPC 处理器中构建
}

// ================================================================
// 设置窗口
// ================================================================

function openSettingsWindow() {
  if (settingsWindow && !settingsWindow.isDestroyed()) {
    settingsWindow.focus();
    return;
  }

  settingsWindow = new BrowserWindow({
    width: 420,
    height: 580,
    resizable: false,
    minimizable: true,
    maximizable: false,
    frame: false,
    backgroundColor: '#f5f7fa',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      enableRemoteModule: true
    },
    icon: path.join(__dirname, 'icon.png')
  });

  settingsWindow.loadFile('settings.html');
  settingsWindow.once('ready-to-show', () => {
    settingsWindow.show();
    settingsWindow.focus();
    settingsWindow.moveTop();
  });
  attachMaximizeListeners(settingsWindow);
  settingsWindow.on('closed', () => { settingsWindow = null; });
}

// ================================================================
// 聊天窗口
// ================================================================

function openChatWindow() {
  // 单例复用：窗口已存在则显示并聚焦（支持从隐藏状态恢复）
  if (chatWindow && !chatWindow.isDestroyed()) {
    if (!chatWindow.isVisible()) {
      console.log('[CHAT_WINDOW] 从隐藏状态恢复显示（SSE 流未中断）');
      chatWindow.show();
    } else {
      console.log('[CHAT_WINDOW] 窗口已可见，聚焦');
    }
    chatWindow.focus();
    chatWindow.moveTop();
    return;
  }

  // 尺寸：原 450x600 放大为 225% 宽 / 150% 高
  console.log('[CHAT_WINDOW] 创建新聊天窗口 (透明, 1013x900)');
  chatWindow = new BrowserWindow({
    width: Math.round(450 * 2.25),    // 1013
    height: Math.round(600 * 1.5),    // 900
    resizable: true,
    minWidth: Math.round(360 * 2.25), // 810
    minHeight: Math.round(400 * 1.5), // 600
    frame: false,
    transparent: true,               // 透明背景，让桌面/宠物透过显示
    // transparent: true 时不要设置 backgroundColor，否则 Windows 上可能不透明
    hasShadow: false,                 // 透明窗口关闭系统阴影，由内嵌卡片自行绘制
    webPreferences: {
      nodeIntegration: true,
      nodeIntegrationInSubFrames: true,
      contextIsolation: false,
      offscreen: false
    },
    icon: path.join(__dirname, 'icon.png')
  });

  chatWindow.loadFile('chat.html');
  chatWindow.once('ready-to-show', () => {
    console.log('[CHAT_WINDOW] 页面就绪，显示窗口');
    chatWindow.show();
    chatWindow.focus();
    chatWindow.moveTop();
  });
  attachMaximizeListeners(chatWindow);
  // 注意：聊天窗口的关闭按钮实际触发 hide()，不会触发 'closed' 事件
  // 仅在应用退出或窗口被强制销毁时才会触发 'closed'
  chatWindow.on('closed', () => {
    console.log('[CHAT_WINDOW] 窗口已销毁');
    chatWindow = null;
  });
}

// ================================================================
// 简介窗口
// ================================================================

function openIntroWindow() {
  if (introWindow && !introWindow.isDestroyed()) {
    introWindow.focus();
    return;
  }

  introWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    resizable: true,
    minWidth: 800,
    minHeight: 600,
    frame: false,
    backgroundColor: '#f5f7fa',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      enableRemoteModule: true
    },
    icon: path.join(__dirname, 'icon.png')
  });

  introWindow.loadFile('intro.html');
  introWindow.once('ready-to-show', () => {
    introWindow.maximize();
    introWindow.show();
    introWindow.focus();
    introWindow.moveTop();
  });
  attachMaximizeListeners(introWindow);
  introWindow.on('closed', () => { introWindow = null; });
}

// ================================================================
// 检测面板窗口
// ================================================================

function openMonitorWindow() {
  if (monitorWindow && !monitorWindow.isDestroyed()) {
    monitorWindow.focus();
    return;
  }

  monitorWindow = new BrowserWindow({
    width: 1200,
    height: 800,
    resizable: true,
    minWidth: 800,
    minHeight: 600,
    frame: false,
    backgroundColor: '#f5f7fa',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      enableRemoteModule: true
    },
    icon: path.join(__dirname, 'icon.png')
  });

  monitorWindow.loadFile('monitor.html');
  monitorWindow.once('ready-to-show', () => {
    monitorWindow.maximize();
    monitorWindow.show();
    monitorWindow.focus();
    monitorWindow.moveTop();
  });
  attachMaximizeListeners(monitorWindow);
  monitorWindow.on('closed', () => { monitorWindow = null; });
}

// ================================================================
// 可视化窗口（模型工作图谱）
// ================================================================

function openVisualizationWindow() {
  if (visualizationWindow && !visualizationWindow.isDestroyed()) {
    visualizationWindow.focus();
    return;
  }

  visualizationWindow = new BrowserWindow({
    width: 1400,
    height: 900,
    resizable: true,
    minWidth: 900,
    minHeight: 600,
    frame: false,
    backgroundColor: '#f5f7fa',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      enableRemoteModule: true
    },
    icon: path.join(__dirname, 'icon.png')
  });

  visualizationWindow.loadFile('visualization.html');
  visualizationWindow.once('ready-to-show', () => {
    visualizationWindow.maximize();
    visualizationWindow.show();
    visualizationWindow.focus();
    visualizationWindow.moveTop();
  });
  attachMaximizeListeners(visualizationWindow);
  visualizationWindow.on('closed', () => { visualizationWindow = null; });
}

// ================================================================
// 网盘窗口
// ================================================================

function openCloudDriveWindow() {
  if (cloudDriveWindow && !cloudDriveWindow.isDestroyed()) {
    cloudDriveWindow.focus();
    return;
  }

  cloudDriveWindow = new BrowserWindow({
    width: 1000,
    height: 680,
    resizable: true,
    minWidth: 720,
    minHeight: 480,
    frame: false,
    backgroundColor: '#f5f7fa',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      enableRemoteModule: true
    },
    icon: path.join(__dirname, 'icon.png')
  });

  cloudDriveWindow.loadFile('cloud_drive.html');
  cloudDriveWindow.once('ready-to-show', () => {
    cloudDriveWindow.show();
    cloudDriveWindow.focus();
    cloudDriveWindow.moveTop();
    console.log('[cloud-drive] 网盘窗口已打开');
  });
  attachMaximizeListeners(cloudDriveWindow);
  cloudDriveWindow.on('closed', () => {
    console.log('[cloud-drive] 网盘窗口已关闭');
    cloudDriveWindow = null;
  });
}

// ================================================================
// 扩展软件面板窗口
// ================================================================

function openExtensionsWindow() {
  if (extensionsWindow && !extensionsWindow.isDestroyed()) {
    extensionsWindow.focus();
    return;
  }

  extensionsWindow = new BrowserWindow({
    width: 640,
    height: 520,
    resizable: true,
    minWidth: 480,
    minHeight: 360,
    frame: false,
    backgroundColor: '#f5f7fa',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      enableRemoteModule: true
    },
    icon: path.join(__dirname, 'icon.png')
  });

  extensionsWindow.loadFile('extensions.html');
  extensionsWindow.once('ready-to-show', () => {
    extensionsWindow.show();
    extensionsWindow.focus();
    extensionsWindow.moveTop();
    console.log('[extensions] 扩展软件面板已打开');
  });
  attachMaximizeListeners(extensionsWindow);
  extensionsWindow.on('closed', () => {
    console.log('[extensions] 扩展软件面板已关闭');
    extensionsWindow = null;
  });
}

// ================================================================
// 新版 Studio 工具窗口（Electron 重写版）
// ================================================================

// 多实例工具窗口管理：toolId → BrowserWindow
const newStudioWindows = new Map();

// 工具元数据：toolId → { title, width, height, minWidth, minHeight }
const NEW_STUDIO_TOOLS = {
  te:    { title: '文本编辑器',     width: 1000, height: 680, minWidth: 600, minHeight: 400 },
  cc:    { title: '代码统计',       width: 900,  height: 600, minWidth: 560, minHeight: 400 },
  im:    { title: '图片查看器',     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  so:    { title: '音频播放器',     width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  ma:    { title: '函数绘制器',     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  cz:    { title: '7z压缩工具',     width: 900,  height: 600, minWidth: 520, minHeight: 400 },
  wi:    { title: '网络浏览器',     width: 1200, height: 800, minWidth: 720, minHeight: 480 },
  fp:    { title: '文件行数压缩',   width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  mu:    { title: '简谱绘制器',     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  yipin: { title: '音频分割',       width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  co:    { title: '代码编辑器',     width: 1200, height: 760, minWidth: 720, minHeight: 480 },
  li:    { title: '表格编辑器',     width: 1200, height: 760, minWidth: 720, minHeight: 480 },
  db:    { title: '数据库管理器',   width: 1200, height: 760, minWidth: 720, minHeight: 480 },
  cl:    { title: '网络爬虫',       width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  pc:    { title: '爬虫工具',       width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  si:    { title: '扫描工具',       width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  cg:    { title: '硬件检测器',     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  lp:    { title: '录屏工具',       width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  vi:    { title: '视频帧提取',     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  ai:    { title: '对话助手',       width: 900,  height: 680, minWidth: 520, minHeight: 440 },
  vl:    { title: '视觉识别',       width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  at:    { title: '机器学习训练',   width: 1200, height: 760, minWidth: 720, minHeight: 480 },
  bl:    { title: '3D模型查看器',   width: 1200, height: 800, minWidth: 720, minHeight: 480 },
  ed:    { title: '电路设计',       width: 1200, height: 800, minWidth: 720, minHeight: 480 },
  sc:    { title: '安全监控',       width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  bd:    { title: 'B站视频下载',    width: 1100, height: 720, minWidth: 720, minHeight: 480 },
  claude:{ title: 'Claude Code',   width: 900,  height: 700, minWidth: 600, minHeight: 480 },
  oc:    { title: 'OpenClaw',      width: 800,  height: 650, minWidth: 520, minHeight: 440 },
  os:    { title: '情报检索系统',  width: 1280, height: 800, minWidth: 800, minHeight: 540 },
};

function openNewStudioTool(toolId) {
  if (!NEW_STUDIO_TOOLS[toolId]) {
    console.error('[new-studio] 未知工具:', toolId);
    return;
  }

  // 已打开则聚焦
  const existing = newStudioWindows.get(toolId);
  if (existing && !existing.isDestroyed()) {
    existing.focus();
    existing.moveTop();
    return;
  }

  const meta = NEW_STUDIO_TOOLS[toolId];
  const win = new BrowserWindow({
    width: meta.width,
    height: meta.height,
    minWidth: meta.minWidth,
    minHeight: meta.minHeight,
    resizable: true,
    frame: false,
    backgroundColor: '#f5f7fa',
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
      enableRemoteModule: true
    },
    icon: path.join(__dirname, 'icon.png')
  });

  win.loadFile(path.join('new_studio', `${toolId}.html`));
  win.once('ready-to-show', () => {
    win.show();
    win.focus();
    win.moveTop();
    console.log(`[new-studio] ${meta.title} 窗口已打开 (toolId=${toolId})`);
  });
  attachMaximizeListeners(win);
  win.on('closed', () => {
    console.log(`[new-studio] ${meta.title} 窗口已关闭 (toolId=${toolId})`);
    newStudioWindows.delete(toolId);
  });

  newStudioWindows.set(toolId, win);
}

// ================================================================
// 音乐播放控制 HTTP 服务（端口 9091）
// 供 MCP 音乐工具调用，通过 IPC 转发指令到 so.html 播放器
// ================================================================
const http = require('http');

function startMusicControlServer() {
  const server = http.createServer((req, res) => {
    // CORS
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');

    if (req.method === 'OPTIONS') {
      res.writeHead(204);
      res.end();
      return;
    }

    const urlObj = new URL(req.url, 'http://XXX.XX.XX.XX:9091');
    const reqPath = urlObj.pathname;

    let body = '';
    req.on('data', chunk => { body += chunk; });
    req.on('end', () => {
      try {
        const data = body ? JSON.parse(body) : {};
        handleMusicControl(reqPath, data, res);
      } catch (e) {
        respondJSON(res, 400, { ok: false, error: `JSON 解析失败: ${e.message}` });
      }
    });
  });

  server.listen(9091, 'XXX.XX.XX.XX', () => {
    console.log('[music-control] 播放控制服务已启动: http://XXX.XX.XX.XX:9091');
  });

  server.on('error', (err) => {
    console.error('[music-control] 播放控制服务启动失败:', err.message);
  });
}

function respondJSON(res, status, data) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(data));
}

function getSoWindow() {
  return newStudioWindows.get('so');
}

function ensureSoWindow() {
  let soWin = getSoWindow();
  if (!soWin || soWin.isDestroyed()) {
    openNewStudioTool('so');
    return null; // 窗口正在打开，返回 null 表示需要等待
  }
  return soWin;
}

function handleMusicControl(reqPath, data, res) {
  // GET 请求（如 /status）直接处理
  const method = data._method || 'POST';

  switch (reqPath) {
    case '/status': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: true, window_open: false, playing: false });
        return;
      }
      // 通过 executeJavaScript 获取播放器状态
      soWin.webContents.executeJavaScript(`(function() {
        try {
          return JSON.stringify({
            playing: state.playing,
            currentSong: state.currentSong ? {
              name: state.currentSong.name,
              artist: state.currentSong.artist,
              source: state.currentSong.source,
              duration: state.currentSong.duration
            } : null,
            currentTime: audioElement.currentTime || 0,
            duration: audioElement.duration || 0,
            loopMode: state.loopMode,
            queueLength: state.queue.length,
            queueIndex: state.queueIndex
          });
        } catch(e) {
          return JSON.stringify({ error: e.message });
        }
      })()`).then(result => {
        try {
          const parsed = JSON.parse(result);
          respondJSON(res, 200, { ok: true, window_open: true, ...parsed });
        } catch (e) {
          respondJSON(res, 200, { ok: true, window_open: true, error: '状态解析失败' });
        }
      }).catch(err => {
        respondJSON(res, 200, { ok: true, window_open: true, error: err.message });
      });
      break;
    }

    case '/play': {
      // data: { song: {id, source, name, artist, ...}, list: [...], index: number }
      const soWin = ensureSoWindow();
      if (!soWin) {
        // 窗口正在打开，等待加载完成后发送
        setTimeout(() => {
          const win = getSoWindow();
          if (win && !win.isDestroyed()) {
            win.webContents.once('did-finish-load', () => {
              win.webContents.send('music:play', data);
            });
          }
        }, 500);
        respondJSON(res, 200, { ok: true, message: '音乐中心正在打开，播放请求已排队' });
        return;
      }
      soWin.webContents.send('music:play', data);
      respondJSON(res, 200, { ok: true, message: '播放指令已发送' });
      break;
    }

    case '/stop': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '音乐中心未打开' });
        return;
      }
      soWin.webContents.send('music:stop', {});
      respondJSON(res, 200, { ok: true, message: '停止播放指令已发送' });
      break;
    }

    case '/pause': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '音乐中心未打开' });
        return;
      }
      soWin.webContents.send('music:pause', {});
      respondJSON(res, 200, { ok: true, message: '暂停指令已发送' });
      break;
    }

    case '/resume': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '音乐中心未打开' });
        return;
      }
      soWin.webContents.send('music:resume', {});
      respondJSON(res, 200, { ok: true, message: '继续播放指令已发送' });
      break;
    }

    case '/seek': {
      // data.time: "2:30" 或 150（秒）
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '音乐中心未打开' });
        return;
      }
      soWin.webContents.send('music:seek', { time: data.time });
      respondJSON(res, 200, { ok: true, message: `跳转到 ${data.time} 指令已发送` });
      break;
    }

    case '/next': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '音乐中心未打开' });
        return;
      }
      soWin.webContents.send('music:next', {});
      respondJSON(res, 200, { ok: true, message: '下一首指令已发送' });
      break;
    }

    case '/prev': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '音乐中心未打开' });
        return;
      }
      soWin.webContents.send('music:prev', {});
      respondJSON(res, 200, { ok: true, message: '上一首指令已发送' });
      break;
    }

    case '/loop_mode': {
      // data.mode: 'all'（列表循环） | 'one'（单曲循环） | 'none'（顺序播放）
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '音乐中心未打开' });
        return;
      }
      soWin.webContents.send('music:loop_mode', { mode: data.mode });
      const modeName = data.mode === 'all' ? '列表循环' : data.mode === 'one' ? '单曲循环' : '顺序播放';
      respondJSON(res, 200, { ok: true, message: `播放模式已设置为: ${modeName}` });
      break;
    }

    default:
      respondJSON(res, 404, { ok: false, error: `未知路径: ${reqPath}` });
  }
}

// ================================================================
// 应用生命周期
// ================================================================

app.whenReady().then(async () => {
  // 启动音乐中心 Go 后端
  try {
    const musicBackendOk = await startMusicBackend();
    if (!musicBackendOk) {
      console.error('[APP] 音乐中心后端启动失败');
    }
  } catch (e) {
    console.error('[APP] 启动音乐中心后端时出错:', e.message);
  }

  // 启动音乐播放控制 HTTP 服务（供 MCP 音乐工具调用）
  try {
    startMusicControlServer();
  } catch (e) {
    console.error('[APP] 音乐播放控制服务启动失败:', e.message);
  }

  // ================================================================
  // 权限处理器：允许聊天窗口访问麦克风（getUserMedia）
  // 其他权限按默认拒绝，保证安全
  // ================================================================
  session.defaultSession.setPermissionRequestHandler((webContents, permission, callback) => {
    if (permission === 'media') {
      console.log('[Permission] 授予麦克风权限: media');
      callback(true);
    } else {
      console.log(`[Permission] 拒绝权限: ${permission}`);
      callback(false);
    }
  });

  // 同时处理权限校验（避免 already-granted 状态被拒绝）
  session.defaultSession.setPermissionCheckHandler((webContents, permission) => {
    if (permission === 'media') {
      return true;
    }
    return false;
  });

  // 始终创建系统托盘（无论哪种模式），保证用户随时可通过托盘控制应用
  createTray();

  if (isPetMode) {
    // 由 C++ 启动器调用：创建角色窗口
    createPetWindow();
    console.log('[DesktopPet] Electron 角色窗口已启动（pet 模式，含托盘）');
  } else {
    // 独立运行：UE5 渲染器 + Electron UI
    launchUERenderer();
    console.log('[DesktopPet] 应用已启动 — 托盘 + UE渲染器 + Electron UI');
  }
});

app.on('window-all-closed', () => {
  // pet 模式下角色窗口关闭即退出应用
  if (isPetMode) {
    app.quit();
    return;
  }
  // UI 模式下托盘仍在，不自动退出
});

app.on('before-quit', () => {
  killUERenderer();
  stopMusicBackend();
});

app.on('activate', () => {
  // macOS dock 点击时打开聊天窗口
  if (BrowserWindow.getAllWindows().length === 0) {
    openChatWindow();
  }
});

// ============================================
// IPC - 文件对话框（供 new_studio 等工具窗口调用）
// ============================================
ipcMain.handle('dialog:showOpenDialog', async (event, options) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  try {
    const result = await dialog.showOpenDialog(win || undefined, options);
    return result;
  } catch (e) {
    console.error('[dialog:showOpenDialog] 失败:', e.message);
    return { canceled: true, error: e.message };
  }
});

ipcMain.handle('dialog:showSaveDialog', async (event, options) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  try {
    const result = await dialog.showSaveDialog(win || undefined, options);
    return result;
  } catch (e) {
    console.error('[dialog:showSaveDialog] 失败:', e.message);
    return { canceled: true, error: e.message };
  }
});

// ============================================
// IPC - 窗口控制
// ============================================
ipcMain.on('close-app', () => app.quit());
ipcMain.on('open-settings', () => openSettingsWindow());
ipcMain.on('open-chat', () => openChatWindow());
ipcMain.on('open-intro', () => openIntroWindow());
ipcMain.on('open-visualization', () => openVisualizationWindow());
ipcMain.on('open-cloud-drive', () => openCloudDriveWindow());
ipcMain.on('open-new-studio-tool', (event, toolId) => {
  console.log(`[new-studio] 收到打开请求: ${toolId}`);
  openNewStudioTool(toolId);
});

// ---- 扩展软件：启动 pet 目录下的 Python 工具 ----
// 工具目录（相对于 __dirname，迁移友好）
const PET_TOOLS_DIR = path.join(__dirname, 'pet');
// 已知的 pet 工具白名单（防止任意命令执行）
const PET_TOOLS_WHITELIST = new Set([
  'bl.py', 'co.py', 'cz.py', 'im.py', 'li.py', 'so.py',
  'yipin_ui.py', 'te.py', 'vi.py', 'cl.py', 'at.py', 'ai.py',
  'wi.py', 'ma.py', 'cg.py', 'ed.py', 'lp.py', 'mu.py',
  'pc.py', 'si.py', 'sc.py', 'cc.py', 'vl.py', 'fp.py', 'db.py',
  'main_pet.py', 'start_pet.py'
]);

ipcMain.handle('launch-pet-tool', async (event, toolFile) => {
  // 安全检查：仅允许白名单内的工具
  if (!PET_TOOLS_WHITELIST.has(toolFile)) {
    const msg = `[extensions] 拒绝执行未授权的工具: ${toolFile}`;
    console.error(msg);
    return { ok: false, error: '未授权的工具' };
  }

  const toolPath = path.join(PET_TOOLS_DIR, toolFile);
  if (!fs.existsSync(toolPath)) {
    const msg = `[extensions] 工具文件不存在: ${toolPath}`;
    console.error(msg);
    return { ok: false, error: '工具文件不存在' };
  }

  try {
    console.log(`[extensions] 启动 pet 工具: ${toolFile} (cwd=${PET_TOOLS_DIR})`);
    const child = spawn(PYTHON_EXE, [toolFile], {
      cwd: PET_TOOLS_DIR,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
      windowsHide: false,
      detached: false,
      stdio: 'ignore'
    });

    child.on('error', (err) => {
      console.error(`[extensions] 工具 ${toolFile} 启动失败:`, err.message);
    });

    child.on('exit', (code) => {
      console.log(`[extensions] 工具 ${toolFile} 退出, code=${code}`);
    });

    return { ok: true, pid: child.pid };
  } catch (e) {
    console.error(`[extensions] 启动工具 ${toolFile} 异常:`, e.message);
    return { ok: false, error: e.message };
  }
});

ipcMain.on('move-window', (event, dx, dy) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (win) {
    const [x, y] = win.getPosition();
    win.setPosition(x + dx, y + dy);
  }
});

ipcMain.on('set-ignore-mouse-events', (event, ignore, options) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (win) win.setIgnoreMouseEvents(ignore, options);
});

// ============================================
// IPC - 自定义标题栏窗口控制
// ============================================

ipcMain.on('window-minimize', (event) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (win) win.minimize();
});

ipcMain.on('window-maximize-toggle', (event) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (!win) return;
  if (win.isMaximizable()) {
    if (win.isMaximized()) {
      win.unmaximize();
    } else {
      win.maximize();
    }
  }
});

ipcMain.on('window-close', (event) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (!win) return;
  // 短暂延迟关闭窗口，让前端点击音效有时间播放
  setTimeout(() => {
    if (win.isDestroyed()) return;
    // 聊天窗口：隐藏而非销毁，保持后台 SSE 流式连接不断开
    // 这样关闭后未完成的对话依旧在后台输出，重新打开时继续显示
    if (win === chatWindow) {
      console.log('[CHAT_WINDOW] 关闭按钮触发 hide()（保持 SSE 流不断开）');
      win.hide();
    } else {
      win.close();
    }
  }, 120);
});

// 查询窗口是否已最大化（供标题栏按钮图标切换）
ipcMain.handle('window-is-maximized', (event) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (!win) return false;
  return win.isMaximized();
});

// 监听窗口最大化/还原事件，通知渲染进程更新按钮图标
function attachMaximizeListeners(win) {
  if (!win) return;
  win.on('maximize', () => {
    if (!win.isDestroyed()) win.webContents.send('window-maximized-changed', true);
  });
  win.on('unmaximize', () => {
    if (!win.isDestroyed()) win.webContents.send('window-maximized-changed', false);
  });
}

// ============================================
// IPC - 设置同步
// ============================================

const defaultSettings = {
  modelScale: 28,
  ambientLightIntensity: 3.5,
  directionalLightIntensity: 2.8,
  fillLightIntensity: 1.8,
  msaaSamples: 8,
  ssaaMultiplier: 8, // 兼容旧字段，与 msaaSamples 保持一致
  chatApiUrl: 'http://XXX.XX.XX.XX:12345/v1',
  chatApiKey: 'password',
  chatModel: 'qwen3.6@iq4_xs'
};

let currentSettings = { ...defaultSettings };

ipcMain.handle('get-settings', () => currentSettings);

ipcMain.on('update-settings', (event, newSettings) => {
  currentSettings = { ...currentSettings, ...newSettings };
  console.log('[设置] 已更新:', JSON.stringify(newSettings));
  // 广播设置变更给所有窗口（角色窗口 renderer.js 监听 'settings-changed'）
  for (const win of BrowserWindow.getAllWindows()) {
    win.webContents.send('settings-changed', currentSettings);
  }
});

function buildPetContextMenu(win) {
  const isTopmost = win && !win.isDestroyed() && win.isAlwaysOnTop();
  return [
    {
      label: '聊天',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openChatWindow(); }
    },
    {
      label: isTopmost ? '取消置顶' : '开启置顶',
      click: (menuItem, focusedWindow) => {
        playClickSound(focusedWindow || win);
        if (win && !win.isDestroyed()) {
          const newTopmost = !win.isAlwaysOnTop();
          win.setAlwaysOnTop(newTopmost);
          console.log(`[PET] 窗口置顶状态切换为: ${newTopmost}`);
        }
      }
    },
    { type: 'separator' },
    {
      label: '关闭此窗口',
      click: (menuItem, focusedWindow) => {
        playClickSound(focusedWindow || win);
        // 角色窗口关闭会触发 window-all-closed 导致完全退出，改为隐藏保留托盘
        win.hide();
      }
    },
    { type: 'separator' },
    {
      label: '完全退出',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); app.quit(); }
    }
  ];
}

function buildDefaultContextMenu(win) {
  const menuItems = [];
  if (isPetMode && win === petWindow) {
    menuItems.push({
      label: '显示角色',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); createPetWindow(); }
    });
  }
  menuItems.push(
    {
      label: '聊天',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openChatWindow(); }
    },
    {
      label: '设置',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openSettingsWindow(); }
    },
    {
      label: '简介',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openIntroWindow(); }
    },
    {
      label: '检测面板',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openMonitorWindow(); }
    },
    {
      label: '扩展软件',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openExtensionsWindow(); }
    },
    { type: 'separator' },
    {
      label: '关闭此窗口',
      click: (menuItem, focusedWindow) => {
        playClickSound(focusedWindow || win);
        win.close();
      }
    },
    { type: 'separator' },
    {
      label: '完全退出',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); app.quit(); }
    }
  );
  return menuItems;
}

// 右键菜单（聊天/设置窗口 + 角色窗口）
ipcMain.on('show-context-menu', (event) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (!win) return;

  const menuItems = (win === petWindow) ? buildPetContextMenu(win) : buildDefaultContextMenu(win);
  const menu = Menu.buildFromTemplate(menuItems);

  menu.popup({
    window: win,
    callback: () => {
      // 菜单关闭后通知 renderer 重置右键状态
      win.webContents.send('context-menu-closed');
    }
  });
});

// ================================================================
// IPC - 网盘 (cloud_drive)
//
// 任务管理（TaskManager）：
//   - 任务生命周期：pending → running → paused / completed / failed / stopped
//   - 任务元数据持久化到磁盘（tasks.json），关闭网盘窗口后任务继续运行
//   - 重新打开窗口时通过 cloud-drive:task-list 拉取当前所有任务
//   - 进度/状态变更通过 cloud-drive:task-update 事件实时推送给窗口
//
// 单次调用（list/delete/rename/quota/health）：
//   - 通过 runCloudDriveRunner 一次性 spawn runner.py，等待 stdout 结果
// ================================================================

// 任务持久化目录（与 Python 端 TASK_STATE_DIR 同一处）
const TASKS_DIR = path.join(__dirname, 'backend', 'data', 'cloud_drive', 'tasks');
const TASKS_REGISTRY = path.join(TASKS_DIR, 'tasks.json');

/**
 * 任务管理器：管理上传/下载任务的完整生命周期
 * - 任务状态跨窗口生命周期持久化（关闭网盘窗口后任务继续运行）
 * - 支持暂停/恢复/停止/删除/重试
 * - 下载支持断点续传（通过 runner.py 的 --state-file）
 */
class TaskManager {
  constructor() {
    this.tasks = new Map(); // task_id → task object
    this._ensureDir();
    this._loadRegistry();
  }

  _ensureDir() {
    try {
      if (!fs.existsSync(TASKS_DIR)) {
        fs.mkdirSync(TASKS_DIR, { recursive: true });
      }
    } catch (e) {
      console.error('[cloud-drive:tasks] 创建任务目录失败:', e);
    }
  }

  _loadRegistry() {
    try {
      if (fs.existsSync(TASKS_REGISTRY)) {
        const data = JSON.parse(fs.readFileSync(TASKS_REGISTRY, 'utf8'));
        for (const t of data.tasks || []) {
          // 应用重启后，运行中的任务进程已不存在，标记为 paused
          if (t.status === 'running') {
            t.status = 'paused';
            t.note = '应用重启后转为暂停，可点击恢复继续';
          }
          t.child = null;
          t.child_pid = null;
          this.tasks.set(t.id, t);
        }
        console.log(`[cloud-drive:tasks] 加载 ${this.tasks.size} 个任务`);
      }
    } catch (e) {
      console.error('[cloud-drive:tasks] 加载任务注册表失败:', e);
    }
  }

  _saveRegistry() {
    try {
      this._ensureDir();
      const tasks = Array.from(this.tasks.values()).map(t => ({
        id: t.id, type: t.type, status: t.status,
        filename: t.filename, file_id: t.file_id,
        source_path: t.source_path, dest_dir: t.dest_dir,
        started_at: t.started_at, completed_at: t.completed_at,
        last_progress_ts: t.last_progress_ts,
        progress: t.progress, error: t.error, result: t.result,
        note: t.note,
      }));
      const tmp = TASKS_REGISTRY + '.tmp';
      fs.writeFileSync(tmp, JSON.stringify({ tasks }, null, 2));
      fs.renameSync(tmp, TASKS_REGISTRY);
    } catch (e) {
      console.error('[cloud-drive:tasks] 保存任务注册表失败:', e);
    }
  }

  _stateFilePath(taskId) {
    return path.join(TASKS_DIR, `${taskId}.json`);
  }

  _ctrlFilePath(taskId) {
    return path.join(TASKS_DIR, `${taskId}.ctrl`);
  }

  _writeControl(taskId, action) {
    try {
      this._ensureDir();
      fs.writeFileSync(this._ctrlFilePath(taskId), JSON.stringify({ action }));
    } catch (e) {
      console.error(`[cloud-drive:tasks] 写控制文件失败: ${e.message}`);
    }
  }

  _clearControl(taskId) {
    try {
      const p = this._ctrlFilePath(taskId);
      if (fs.existsSync(p)) fs.unlinkSync(p);
    } catch (e) {}
  }

  /**
   * 创建新任务
   * @param {string} type - 'upload' | 'download'
   * @param {object} params - {filename, file_id, source_path, dest_dir}
   * @returns {string} task_id
   */
  createTask(type, params) {
    const taskId = `task_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    const task = {
      id: taskId,
      type,
      status: 'pending',
      filename: params.filename || '',
      file_id: params.file_id || null,
      source_path: params.source_path || null,
      dest_dir: params.dest_dir || null,
      started_at: Date.now(),
      completed_at: null,
      last_progress_ts: 0,
      progress: {
        phase: type,
        logical_bytes: 0, logical_total: 0,
        physical_bytes: 0, physical_total: 0,
        cpu_percent: 0, cpu_avg: 0,
        ts: 0,
      },
      error: null,
      result: null,
      child: null,
      child_pid: null,
    };
    this.tasks.set(taskId, task);
    this._saveRegistry();
    return taskId;
  }

  /**
   * 启动任务（spawn runner.py）
   */
  startTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.child) {
      console.warn(`[cloud-drive:tasks] 任务 ${taskId} 已有运行中的子进程`);
      return false;
    }

    // 构造 runner 参数
    const runnerArgs = ['--task-id', taskId];
    if (task.type === 'download') {
      runnerArgs.push('--state-file', this._stateFilePath(taskId));
    }
    runnerArgs.push(task.type);
    if (task.type === 'upload') {
      runnerArgs.push(task.source_path);
    } else if (task.type === 'download') {
      runnerArgs.push(task.file_id, task.dest_dir);
    }

    task.status = 'running';
    task.error = null;
    task.note = null;
    task.started_at = Date.now();
    this._clearControl(taskId);
    this._saveRegistry();

    console.log(`[cloud-drive:tasks] 启动任务 ${taskId}: python ${CLOUD_DRIVE_RUNNER} ${runnerArgs.join(' ')}`);
    let child;
    try {
      child = spawn(PYTHON_EXE, [CLOUD_DRIVE_RUNNER, ...runnerArgs], {
        cwd: __dirname,
        env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
        windowsHide: true,
      });
    } catch (e) {
      console.error(`[cloud-drive:tasks] spawn 失败: ${e.message}`);
      task.status = 'failed';
      task.error = `无法启动 Python runner: ${e.message}`;
      this._saveRegistry();
      this._notifyWindows(taskId);
      return false;
    }

    task.child = child;
    task.child_pid = child.pid;
    this._attachChild(taskId, child);
    this._notifyWindows(taskId);
    return true;
  }

  _attachChild(taskId, child) {
    const task = this.tasks.get(taskId);
    if (!task) return;

    let stderrBuf = '';
    let stdoutBuf = '';

    child.stdout.on('data', (chunk) => {
      stdoutBuf += chunk.toString('utf8');
    });

    child.stderr.on('data', (chunk) => {
      stderrBuf += chunk.toString('utf8');
      const nlIdx = stderrBuf.lastIndexOf('\n');
      if (nlIdx !== -1) {
        const complete = stderrBuf.slice(0, nlIdx);
        stderrBuf = stderrBuf.slice(nlIdx + 1);
        for (const line of complete.split('\n')) {
          if (!line.trim()) continue;
          try {
            const evt = JSON.parse(line);
            this._handleEvent(taskId, evt);
          } catch (e) {
            console.log(`[cloud-drive:${taskId}] [runner] ${line}`);
          }
        }
      }
    });

    const onExit = (code, signal) => {
      // 处理 stderr 残留的最后一行
      if (stderrBuf.trim()) {
        try {
          const evt = JSON.parse(stderrBuf.trim());
          this._handleEvent(taskId, evt);
        } catch (e) {
          console.log(`[cloud-drive:${taskId}] [runner] ${stderrBuf.trim()}`);
        }
      }

      console.log(`[cloud-drive:${taskId}] runner 退出 code=${code} signal=${signal || ''}`);

      const t = this.tasks.get(taskId);
      if (!t) return;
      t.child = null;
      t.child_pid = null;

      // 如果状态仍是 running（未收到 completed/paused/stopped/error 事件）
      if (t.status === 'running') {
        if (code === 0) {
          // 尝试从 stdout 解析结果
          try {
            const result = JSON.parse(stdoutBuf.trim());
            t.result = result;
            t.status = 'completed';
            t.completed_at = Date.now();
            console.log(`[cloud-drive:${taskId}] 任务完成（从 stdout 推断）`);
          } catch (e) {
            t.status = 'failed';
            t.error = 'runner 退出但无有效结果';
            console.error(`[cloud-drive:${taskId}] stdout 解析失败: ${stdoutBuf.slice(0, 200)}`);
          }
        } else {
          t.status = 'failed';
          t.error = `runner 异常退出 code=${code}`;
        }
      }
      this._saveRegistry();
      this._notifyWindows(taskId);
    };

    child.on('close', onExit);
    child.on('error', (err) => {
      console.error(`[cloud-drive:${taskId}] 进程错误: ${err.message}`);
      t.status = 'failed';
      t.error = `进程错误: ${err.message}`;
      t.child = null;
      t.child_pid = null;
      this._saveRegistry();
      this._notifyWindows(taskId);
    });
  }

  _handleEvent(taskId, evt) {
    const task = this.tasks.get(taskId);
    if (!task) return;

    switch (evt.event) {
      case 'started':
        task.status = 'running';
        if (evt.filename) task.filename = evt.filename;
        break;
      case 'progress':
        task.progress = {
          phase: evt.phase || task.progress.phase,
          logical_bytes: evt.logical_bytes || 0,
          logical_total: evt.logical_total || 0,
          physical_bytes: evt.physical_bytes || 0,
          physical_total: evt.physical_total || 0,
          cpu_percent: evt.cpu_percent || 0,
          cpu_avg: evt.cpu_avg || 0,
          ts: evt.ts || Date.now(),
        };
        task.last_progress_ts = Date.now();
        break;
      case 'log':
        console.log(`[cloud-drive:${taskId}] [${evt.level}] ${evt.message}`);
        break;
      case 'error':
        task.status = 'failed';
        task.error = evt.message;
        if (evt.traceback) console.error(`[cloud-drive:${taskId}] traceback:\n${evt.traceback}`);
        break;
      case 'completed':
        task.status = 'completed';
        task.result = evt.result;
        task.completed_at = Date.now();
        break;
      case 'paused':
        task.status = 'paused';
        task.note = evt.reason || '已暂停';
        break;
      case 'stopped':
        task.status = 'stopped';
        task.note = evt.reason || '已停止';
        break;
      case 'interrupted':
        task.status = 'paused';
        task.note = '进程被中断';
        break;
    }
    this._saveRegistry();
    this._notifyWindows(taskId);
  }

  _notifyWindows(taskId) {
    if (cloudDriveWindow && !cloudDriveWindow.isDestroyed()) {
      try {
        const task = this.tasks.get(taskId);
        if (task) {
          cloudDriveWindow.webContents.send('cloud-drive:task-update', this._publicTask(task));
        }
      } catch (e) {
        // 窗口可能已关闭
      }
    }
  }

  _publicTask(t) {
    return {
      id: t.id, type: t.type, status: t.status,
      filename: t.filename, file_id: t.file_id,
      source_path: t.source_path, dest_dir: t.dest_dir,
      started_at: t.started_at, completed_at: t.completed_at,
      last_progress_ts: t.last_progress_ts,
      progress: t.progress, error: t.error, result: t.result,
      note: t.note,
    };
  }

  pauseTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.status !== 'running') return false;
    this._writeControl(taskId, 'pause');
    console.log(`[cloud-drive:tasks] 暂停任务 ${taskId}（已写控制文件）`);
    return true;
  }

  resumeTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.status !== 'paused' && task.status !== 'stopped' && task.status !== 'failed') return false;
    // 清理控制文件并重启 runner
    this._clearControl(taskId);
    return this.startTask(taskId);
  }

  stopTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.status === 'running') {
      this._writeControl(taskId, 'stop');
      // 5 秒后强杀
      setTimeout(() => {
        const t = this.tasks.get(taskId);
        if (t && t.child && t.status === 'running') {
          try { t.child.kill('SIGKILL'); } catch (e) {}
          t.status = 'stopped';
          t.note = '强制停止';
          this._saveRegistry();
          this._notifyWindows(taskId);
        }
      }, 5000);
    } else {
      task.status = 'stopped';
      this._saveRegistry();
      this._notifyWindows(taskId);
    }
    return true;
  }

  deleteTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.child) {
      // 先停止
      this._writeControl(taskId, 'stop');
      setTimeout(() => {
        if (task.child) {
          try { task.child.kill('SIGKILL'); } catch (e) {}
        }
        this._removeTaskFiles(taskId);
        this.tasks.delete(taskId);
        this._saveRegistry();
        this._notifyWindows(taskId);
      }, 5000);
    } else {
      this._removeTaskFiles(taskId);
      this.tasks.delete(taskId);
      this._saveRegistry();
      this._notifyWindows(taskId);
    }
    return true;
  }

  _removeTaskFiles(taskId) {
    try {
      const stateFile = this._stateFilePath(taskId);
      if (fs.existsSync(stateFile)) fs.unlinkSync(stateFile);
      const ctrlFile = this._ctrlFilePath(taskId);
      if (fs.existsSync(ctrlFile)) fs.unlinkSync(ctrlFile);
    } catch (e) {}
  }

  retryTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.status !== 'failed' && task.status !== 'stopped') return false;
    // 重置状态
    task.status = 'pending';
    task.error = null;
    task.result = null;
    task.note = null;
    task.completed_at = null;
    task.progress = {
      phase: task.type,
      logical_bytes: 0, logical_total: 0,
      physical_bytes: 0, physical_total: 0,
      cpu_percent: 0, cpu_avg: 0,
      ts: 0,
    };
    // 重试时清理状态文件（重新开始；上传本来就不支持续传，下载也可以选择从头开始）
    // 但下载如果已有部分进度，可以选择续传——这里给用户保留进度
    // 简化：失败重试时清理状态，完全重新开始
    this._removeTaskFiles(taskId);
    this._saveRegistry();
    return this.startTask(taskId);
  }

  listTasks() {
    return Array.from(this.tasks.values()).map(t => this._publicTask(t));
  }

  getTask(taskId) {
    const t = this.tasks.get(taskId);
    return t ? this._publicTask(t) : null;
  }

  clearAll() {
    /** 清空所有任务：停止运行中进程、删除任务记录和状态文件 */
    const taskIds = Array.from(this.tasks.keys());
    console.log(`[cloud-drive:tasks] 清空所有任务，共 ${taskIds.length} 个`);

    // 1. 停止所有运行中任务
    for (const taskId of taskIds) {
      const task = this.tasks.get(taskId);
      if (!task) continue;
      if (task.status === 'running' && task.child) {
        this._writeControl(taskId, 'stop');
        try {
          task.child.kill('SIGKILL');
        } catch (e) {}
      }
      task.status = 'stopped';
      task.note = '一键清空网盘时停止';
    }

    // 2. 清空内存中的任务列表
    this.tasks.clear();

    // 3. 删除任务状态目录下所有文件
    try {
      if (fs.existsSync(TASKS_DIR)) {
        for (const entry of fs.readdirSync(TASKS_DIR)) {
          const fullPath = path.join(TASKS_DIR, entry);
          try {
            fs.unlinkSync(fullPath);
            console.log(`[cloud-drive:tasks] 删除状态文件: ${entry}`);
          } catch (e) {
            console.error(`[cloud-drive:tasks] 删除状态文件失败 ${entry}:`, e.message);
          }
        }
      }
    } catch (e) {
      console.error('[cloud-drive:tasks] 清空任务状态目录失败:', e.message);
    }

    // 4. 保存空注册表
    this._saveRegistry();

    // 5. 通知所有窗口任务已清空
    this._notifyClearAll();

    return true;
  }

  _notifyClearAll() {
    /** 通知所有网盘窗口任务列表已清空 */
    for (const win of BrowserWindow.getAllWindows()) {
      if (!win.isDestroyed()) {
        try {
          win.webContents.send('cloud-drive:tasks-cleared');
        } catch (e) {}
      }
    }
  }
}

const taskManager = new TaskManager();

/**
 * 通用网盘 runner 调用器（用于一次性命令：list/delete/rename/quota/health）
 * @param {string[]} args - 传给 runner.py 的参数（不含 python 和脚本路径）
 * @param {string|null} opId - 操作 ID（用于关联日志），无日志需求可传 null
 * @returns {Promise<object>} - 解析后的 stdout JSON
 */
function runCloudDriveRunner(args, opId = null) {
  return new Promise((resolve, reject) => {
    const tag = opId ? `[cloud-drive:${opId}]` : '[cloud-drive]';
    const fullArgs = [CLOUD_DRIVE_RUNNER, ...args];
    console.log(`${tag} 启动 runner: ${PYTHON_EXE} ${fullArgs.join(' ')}`);

    let child;
    try {
      child = spawn(PYTHON_EXE, fullArgs, {
        cwd: __dirname,
        env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
        windowsHide: true,
      });
    } catch (e) {
      console.error(`${tag} spawn 失败: ${e.message}`);
      reject(new Error(`无法启动 Python runner: ${e.message}`));
      return;
    }

    let stdoutBuf = '';
    let stderrBuf = '';
    let stderrLines = [];
    let resultParsed = null;
    let exited = false;

    child.stdout.on('data', (chunk) => {
      stdoutBuf += chunk.toString('utf8');
    });

    child.stderr.on('data', (chunk) => {
      stderrBuf += chunk.toString('utf8');
      // 按行切分（保留不完整行到下次）
      const nlIdx = stderrBuf.lastIndexOf('\n');
      if (nlIdx !== -1) {
        const complete = stderrBuf.slice(0, nlIdx);
        stderrBuf = stderrBuf.slice(nlIdx + 1);
        for (const line of complete.split('\n')) {
          if (!line.trim()) continue;
          stderrLines.push(line);
          // 尝试解析为 JSON Lines 事件
          try {
            const evt = JSON.parse(line);
            if (evt.event === 'error') {
              console.error(`${tag} runner 报错: ${evt.message}`);
              if (evt.traceback) {
                console.error(`${tag} traceback:\n${evt.traceback}`);
              }
            } else if (evt.event === 'log') {
              console.log(`${tag} [${evt.level}] ${evt.message}`);
            }
          } catch (e) {
            // 非 JSON 行直接作为日志输出
            console.log(`${tag} [runner] ${line}`);
          }
        }
      }
    });

    child.on('error', (err) => {
      if (exited) return;
      exited = true;
      console.error(`${tag} 进程错误: ${err.message}`);
      reject(new Error(`Python runner 进程错误: ${err.message}`));
    });

    child.on('close', (code, signal) => {
      if (exited) return;
      exited = true;
      console.log(`${tag} runner 退出 code=${code} signal=${signal || ''}`);

      // 处理 stderr 残留的最后一行
      if (stderrBuf.trim()) {
        const line = stderrBuf.trim();
        stderrLines.push(line);
        try {
          const evt = JSON.parse(line);
          if (evt.event === 'error') {
            console.error(`${tag} runner 报错: ${evt.message}`);
          }
        } catch (e) {
          console.log(`${tag} [runner] ${line}`);
        }
      }

      // 解析 stdout 最终结果
      const stdoutText = stdoutBuf.trim();
      if (!stdoutText) {
        // 尝试从 stderr 中提取最后一个 error 事件，给出更友好的错误信息
        let lastErrorMsg = null;
        for (let i = stderrLines.length - 1; i >= 0; i--) {
          try {
            const evt = JSON.parse(stderrLines[i]);
            if (evt.event === 'error' && evt.message) {
              lastErrorMsg = evt.message;
              if (evt.traceback) {
                console.error(`${tag} runner traceback:\n${evt.traceback}`);
              }
              break;
            }
          } catch (e) {
            // 忽略非 JSON 行
          }
        }
        const errDetail = lastErrorMsg
          ? lastErrorMsg
          : (stderrLines.length ? stderrLines.join('\n') : '(无 stderr 输出)');
        console.error(`${tag} 无 stdout 结果。stderr: ${errDetail}`);
        reject(new Error(`runner 执行失败 (${code}): ${errDetail}`));
        return;
      }

      try {
        resultParsed = JSON.parse(stdoutText);
      } catch (e) {
        console.error(`${tag} stdout 不是合法 JSON: ${stdoutText}`);
        reject(new Error(`runner 输出解析失败: ${e.message}`));
        return;
      }

      if (code !== 0) {
        // runner 以非零退出，但已输出结果（一般是部分成功）
        console.warn(`${tag} runner 退出码非零但已输出结果: code=${code}`);
      }
      console.log(`${tag} runner 完成: ${JSON.stringify(resultParsed).slice(0, 200)}`);
      resolve(resultParsed);
    });
  });
}

// ============ 单次命令 IPC（list/delete/rename/quota/health） ============

// 列出所有文件
ipcMain.handle('cloud-drive:list', async (event) => {
  console.log('[cloud-drive] 调用 list');
  try {
    const result = await runCloudDriveRunner(['list']);
    console.log(`[cloud-drive] list 完成: count=${result.count || 0}`);
    return result;
  } catch (e) {
    console.error(`[cloud-drive] list 失败: ${e.message}`);
    return { error: e.message, files: [], quota: null, count: 0 };
  }
});

// 删除文件
ipcMain.handle('cloud-drive:delete', async (event, fileId) => {
  console.log(`[cloud-drive] 调用 delete: ${fileId}`);
  if (!fileId) return { error: '缺少参数: fileId', deleted: false };
  try {
    const result = await runCloudDriveRunner(['delete', fileId]);
    console.log(`[cloud-drive] delete 完成: deleted=${result.deleted}`);
    return result;
  } catch (e) {
    console.error(`[cloud-drive] delete 失败: ${e.message}`);
    return { error: e.message, deleted: false };
  }
});

// 重命名文件
ipcMain.handle('cloud-drive:rename', async (event, fileId, newName) => {
  console.log(`[cloud-drive] 调用 rename: id=${fileId} → ${newName}`);
  if (!fileId || !newName) return { error: '缺少参数: fileId 或 newName' };
  try {
    const result = await runCloudDriveRunner(['rename', fileId, newName]);
    console.log(`[cloud-drive] rename 完成`);
    return result;
  } catch (e) {
    console.error(`[cloud-drive] rename 失败: ${e.message}`);
    return { error: e.message };
  }
});

// 服务器健康检查
ipcMain.handle('cloud-drive:health', async (event) => {
  console.log('[cloud-drive] 调用 health');
  try {
    const result = await runCloudDriveRunner(['health']);
    console.log(`[cloud-drive] health 完成: status=${result.status || 'unknown'}`);
    return result;
  } catch (e) {
    console.error(`[cloud-drive] health 失败: ${e.message}`);
    return { error: e.message, status: 'error' };
  }
});

// 选择目录（用于下载目标选择）
ipcMain.handle('cloud-drive:select-directory', async (event) => {
  console.log('[cloud-drive] 调用 select-directory');
  try {
    const result = await dialog.showOpenDialog({
      title: '选择下载保存位置',
      properties: ['openDirectory', 'createDirectory'],
    });
    if (result.canceled || result.filePaths.length === 0) {
      console.log('[cloud-drive] select-directory: 用户取消');
      return { canceled: true, path: null };
    }
    const selected = result.filePaths[0];
    console.log(`[cloud-drive] select-directory 完成: ${selected}`);
    return { canceled: false, path: selected };
  } catch (e) {
    console.error(`[cloud-drive] select-directory 失败: ${e.message}`);
    return { error: e.message, canceled: true, path: null };
  }
});

// ============ 任务管理 IPC（上传/下载作为长任务） ============

// 上传文件/文件夹（创建任务，立即返回 task_id）
ipcMain.handle('cloud-drive:upload', async (event, filePath, filename) => {
  console.log(`[cloud-drive] 调用 upload: ${filePath}`);
  if (!filePath) {
    return { error: '缺少参数: filePath' };
  }
  try {
    const taskId = taskManager.createTask('upload', {
      source_path: filePath,
      filename: filename || filePath.split(/[\\/]/).pop(),
    });
    taskManager.startTask(taskId);
    console.log(`[cloud-drive:${taskId}] upload 任务已创建`);
    return { task_id: taskId };
  } catch (e) {
    console.error(`[cloud-drive] upload 创建任务失败: ${e.message}`);
    return { error: e.message };
  }
});

// 下载文件（创建任务，立即返回 task_id）
ipcMain.handle('cloud-drive:download', async (event, fileId, destDir, filename) => {
  console.log(`[cloud-drive] 调用 download: id=${fileId} → ${destDir}`);
  if (!fileId || !destDir) {
    return { error: '缺少参数: fileId 或 destDir' };
  }
  try {
    const taskId = taskManager.createTask('download', {
      file_id: fileId,
      dest_dir: destDir,
      filename: filename || fileId,
    });
    taskManager.startTask(taskId);
    console.log(`[cloud-drive:${taskId}] download 任务已创建`);
    return { task_id: taskId };
  } catch (e) {
    console.error(`[cloud-drive] download 创建任务失败: ${e.message}`);
    return { error: e.message };
  }
});

// 列出所有任务（用于网盘窗口打开时拉取当前任务列表）
ipcMain.handle('cloud-drive:task-list', async (event) => {
  return { tasks: taskManager.listTasks() };
});

// 暂停任务
ipcMain.handle('cloud-drive:task-pause', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 调用 task-pause`);
  const ok = taskManager.pauseTask(taskId);
  return { ok };
});

// 恢复任务
ipcMain.handle('cloud-drive:task-resume', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 调用 task-resume`);
  const ok = taskManager.resumeTask(taskId);
  return { ok };
});

// 停止任务
ipcMain.handle('cloud-drive:task-stop', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 调用 task-stop`);
  const ok = taskManager.stopTask(taskId);
  return { ok };
});

// 删除任务（同时停止运行中的子进程）
ipcMain.handle('cloud-drive:task-delete', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 调用 task-delete`);
  const ok = taskManager.deleteTask(taskId);
  return { ok };
});

// 重试失败/已停止的任务
ipcMain.handle('cloud-drive:task-retry', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 调用 task-retry`);
  const ok = taskManager.retryTask(taskId);
  return { ok };
});

// 一键清空网盘：停止所有任务 + 清理本地缓存 + 清空服务端文件
ipcMain.handle('cloud-drive:clear-all', async (event, owner = null) => {
  console.log('[cloud-drive] 调用 clear-all');
  try {
    // 1. 停止并清空所有任务
    taskManager.clearAll();

    // 2. 调用 runner clear 清空服务端文件和本地工作目录临时文件
    const args = ['clear'];
    if (owner) args.push(owner);
    const result = await runCloudDriveRunner(args, 'clear');

    return {
      ok: true,
      tasks_cleared: true,
      server_result: result.server || {},
      local_cleared: result.local_cleared || [],
    };
  } catch (e) {
    console.error('[cloud-drive] clear-all 失败:', e.message);
    return { ok: false, error: e.message };
  }
});
