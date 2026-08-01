const { app, BrowserWindow, ipcMain, Menu, Tray, dialog, session, screen } = require('electron');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

// ---- 鍏ㄥ眬鐘舵€?----
let settingsWindow;
let chatWindow;
let introWindow;
let monitorWindow;
let visualizationWindow;  // 鍙鍖栫獥鍙?let cloudDriveWindow;   // 缃戠洏绐楀彛
let extensionsWindow;   // 鎵╁睍杞欢闈㈡澘绐楀彛
let petWindow;          // Electron 娓叉煋妯″紡涓嬬殑瑙掕壊绐楀彛
let tray = null;
let ueProcess = null;

// ---- 缃戠洏 runner 璺緞锛堢浉瀵逛簬 __dirname锛岃縼绉诲弸濂斤級----
const CLOUD_DRIVE_RUNNER = path.join(__dirname, 'backend', 'cloud_drive', 'runner.py');
// Python 瑙ｉ噴鍣細浼樺厛浣跨敤椤圭洰鍐?venv锛屽洖閫€鍒扮郴缁?python
const PYTHON_EXE = process.env.PET_PYTHON_EXE || (
  process.platform === 'win32' ? 'python' : 'python3'
);
// ---- 闊充箰涓績 Go 鍚庣妗ユ帴 ----
const { startMusicBackend, stopMusicBackend } = require('./music_bridge');

// ================================================================
// 鐐瑰嚮闊虫晥锛堝師鐢熻彍鍗?绯荤粺鎿嶄綔瑙﹀彂锛?// 涓昏繘绋嬫棤娉曠洿鎺ユ挱鏀鹃煶棰戯紝閫氳繃 IPC 閫氱煡娓叉煋杩涚▼鎾斁
// ================================================================

function playClickSound(win) {
  try {
    // 浼樺厛鍚戣Е鍙戣彍鍗曠殑绐楀彛鍙戦€佹挱鏀捐姹?    if (win && !win.isDestroyed()) {
      win.webContents.send('play-click-sound');
      return;
    }
    // 鍚﹀垯鍚戜换鎰忓彲瑙佺獥鍙ｅ彂閫侊紙鍏滃簳锛?    for (const w of BrowserWindow.getAllWindows()) {
      if (!w.isDestroyed() && w.isVisible()) {
        w.webContents.send('play-click-sound');
        return;
      }
    }
  } catch (e) {
    // 蹇界暐鍙戦€佸け璐ワ紝涓嶅奖鍝嶈彍鍗曞姛鑳?  }
}

// 杩愯妯″紡: 'pet'=浠呰鑹茬獥鍙?鐢卞惎鍔ㄥ櫒璋冪敤), 'ui'=瀹屾暣鎵樼洏+UI(鐙珛杩愯)
const args = process.argv.slice(2);
const isPetMode = args.includes('--mode=pet');

// ================================================================
// UE5 娓叉煋鍣ㄥ瓙杩涚▼绠＄悊
// ================================================================

const UE_EXE_PATH = path.join(__dirname, 'ue_project', 'Dist', 'DesktopPet.exe');

function launchUERenderer() {
  if (!fs.existsSync(UE_EXE_PATH)) {
    console.error('[UE] 鎵撳寘鏂囦欢涓嶅瓨鍦?', UE_EXE_PATH);
    console.error('[UE] 璇峰厛鍦?UE5.8 Editor 涓墽琛?File 鈫?Package Project 鈫?Windows');
    return null;
  }

  if (ueProcess) {
    console.log('[UE] 娓叉煋鍣ㄥ凡鍦ㄨ繍琛? PID:', ueProcess.pid);
    return ueProcess;
  }

  ueProcess = spawn(UE_EXE_PATH, [], {
    stdio: 'ignore',
    detached: true,
    windowsHide: false  // 鏄剧ず UE 绐楀彛锛堥€忔槑瑕嗙洊绐楀彛锛?  });

  ueProcess.unref();  // 璁?UE 杩涚▼鐙珛浜?Electron 鐢熷懡鍛ㄦ湡
  console.log('[UE] 娓叉煋鍣ㄥ凡鍚姩, PID:', ueProcess.pid);

  ueProcess.on('exit', (code) => {
    console.log(`[UE] 娓叉煋鍣ㄩ€€鍑? code: ${code}`);
    ueProcess = null;
  });

  ueProcess.on('error', (err) => {
    console.error('[UE] 鍚姩澶辫触:', err.message);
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
// 绯荤粺鎵樼洏锛堟棤涓荤獥鍙ｆā寮忎笅鐨勬帶鍒朵腑蹇冿級
// ================================================================

function createTray() {
  // 浣跨敤 fox 鍥炬爣锛堝鏋滄病鏈夊垯鐢ㄩ粯璁わ級
  const iconPath = path.join(__dirname, 'icon.png');

  tray = new Tray(iconPath);
  tray.setToolTip('Crowl');

  const trayItems = [];
  if (isPetMode) {
    trayItems.push({
      label: '鏄剧ず瑙掕壊',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); createPetWindow(); }
    });
  }
  trayItems.push(
    {
      label: '鑱婂ぉ',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openChatWindow(); }
    },
    {
      label: '璁剧疆',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openSettingsWindow(); }
    },
    {
      label: '绠€浠?,
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openIntroWindow(); }
    },
    {
      label: '妫€娴嬮潰鏉?,
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openMonitorWindow(); }
    },
    {
      label: '妯″瀷鍙鍖?,
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openVisualizationWindow(); }
    },
    {
      label: '鎵╁睍杞欢',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); openExtensionsWindow(); }
    },
    { type: 'separator' },
    {
      label: '閲嶅惎娓叉煋鍣?,
      click: (menuItem, focusedWindow) => {
        playClickSound(focusedWindow);
        killUERenderer();
        setTimeout(launchUERenderer, 500);
      }
    },
    { type: 'separator' },
    {
      label: '閫€鍑?,
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow); app.quit(); }
    }
  );

  const contextMenu = Menu.buildFromTemplate(trayItems);
  tray.setContextMenu(contextMenu);

  // 鍙屽嚮鎵樼洏鍥炬爣鎵撳紑鑱婂ぉ绐楀彛
  tray.on('double-click', () => openChatWindow());
}

// ================================================================
// Electron 娓叉煋妯″紡瑙掕壊绐楀彛锛堟棤杈规閫忔槑鑳屾櫙锛?// ================================================================

function createPetWindow() {
  if (petWindow && !petWindow.isDestroyed()) {
    // 绐楀彛澶勪簬闅愯棌鐘舵€佹椂鎭㈠鏄剧ず锛岃€岄潪閲嶅鍒涘缓
    if (!petWindow.isVisible()) {
      petWindow.show();
    }
    petWindow.focus();
    return;
  }

  petWindow = new BrowserWindow({
    width: 800,
    height: 1000,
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

  // 瑙掕壊绐楀彛鍙抽敭鑿滃崟鐢?renderer.js 閫氳繃 IPC 'show-context-menu' 瑙﹀彂锛岀粺涓€鍦?IPC 澶勭悊鍣ㄤ腑鏋勫缓
}

// ================================================================
// 璁剧疆绐楀彛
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
// 鑱婂ぉ绐楀彛
// ================================================================

// 鍚屾鑱婂ぉ绐楀彛鐨勫彲璋冩暣澶у皬鐘舵€?// 鏈€澶у寲/鍏ㄥ睆鏃跺畬鍏ㄩ攣瀹氬昂瀵稿苟绉婚櫎杈圭紭 resize 鍏夋爣锛涜繕鍘熷悗鎭㈠鍙皟鏁村ぇ灏?function syncChatWindowResizable() {
  if (!chatWindow || chatWindow.isDestroyed()) return;
  // 鑱婂ぉ绐楀彛姘镐箙涓嶅彲璋冩暣澶у皬锛堝缁堝～鍏呭睆骞曪級锛屽彧闇€纭繚灏哄姝ｇ‘
  fillChatWindowToScreen();
}

// 鐢?setBounds 濉厖灞忓箷宸ヤ綔鍖猴紝鏇夸唬 maximize()銆?// maximize() 浼氳 Windows 杩涘叆鍘熺敓"鏈€澶у寲"鐘舵€侊紝璇ョ姸鎬佽嚜甯?resize 杈规锛?// 鍗充娇 resizable: false 涔熸棤娉曞畬鍏ㄧЩ闄よ竟缂?resize 鍏夋爣锛圗lectron 宸茬煡 bug锛夈€?// setBounds 鍙敼鍙樼獥鍙ｄ綅缃?灏哄锛屼笉鏀瑰彉绐楀彛鐘舵€侊紝閰嶅悎 resizable: false 鍙交搴曟秷闄?resize 鍖哄煙銆?function fillChatWindowToScreen() {
  if (!chatWindow || chatWindow.isDestroyed()) return;
  try {
    const cursorPoint = screen.getCursorScreenPoint();
    const display = screen.getDisplayNearestPoint(cursorPoint) || screen.getPrimaryDisplay();
    chatWindow.setBounds(display.workArea, false);
    console.log(`[CHAT_WINDOW] 濉厖鍒板睆骞曞伐浣滃尯: ${display.workArea.width}x${display.workArea.height} @ (${display.workArea.x},${display.workArea.y})`);
  } catch (e) {
    // 鍏滃簳锛氫娇鐢ㄤ富鏄剧ず鍣?    const primary = screen.getPrimaryDisplay();
    chatWindow.setBounds(primary.workArea, false);
    console.log(`[CHAT_WINDOW] 濉厖鍒颁富灞忓箷宸ヤ綔鍖?鍏滃簳): ${primary.workArea.width}x${primary.workArea.height}`);
  }
}

function openChatWindow() {
  // 鍗曚緥澶嶇敤锛氱獥鍙ｅ凡瀛樺湪鍒欐樉绀哄苟鑱氱劍锛堟敮鎸佷粠闅愯棌鐘舵€佹仮澶嶏級
  if (chatWindow && !chatWindow.isDestroyed()) {
    if (!chatWindow.isVisible()) {
      console.log('[CHAT_WINDOW] 浠庨殣钘忕姸鎬佹仮澶嶆樉绀猴紙SSE 娴佹湭涓柇锛?);
      chatWindow.show();
      fillChatWindowToScreen();
    } else {
      console.log('[CHAT_WINDOW] 绐楀彛宸插彲瑙侊紝鑱氱劍');
    }
    chatWindow.focus();
    chatWindow.moveTop();
    return;
  }

  // 灏哄锛氬師 450x600 鏀惧ぇ涓?225% 瀹?/ 150% 楂?  console.log('[CHAT_WINDOW] 鍒涘缓鏂拌亰澶╃獥鍙?(閫忔槑, 1013x900)');
  chatWindow = new BrowserWindow({
    width: Math.round(450 * 2.25),    // 1013
    height: Math.round(600 * 1.5),    // 900
    resizable: false,                 // 姘镐箙涓嶅彲璋冩暣澶у皬锛氳亰澶╃獥鍙ｅ缁堝～鍏呭睆骞?    frame: false,
    thickFrame: false,               // 绂佺敤绯荤粺杈规璋冩暣鍖哄煙
    transparent: true,               // 閫忔槑鑳屾櫙锛岃妗岄潰/瀹犵墿閫忚繃鏄剧ず
    hasShadow: false,                 // 閫忔槑绐楀彛鍏抽棴绯荤粺闃村奖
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
    console.log('[CHAT_WINDOW] 椤甸潰灏辩华锛屽～鍏呭埌灞忓箷宸ヤ綔鍖?);
    // 涓嶄娇鐢?maximize()锛氬師鐢熸渶澶у寲鐘舵€佷細寮曞叆涓嶅彲绉婚櫎鐨?resize 杈规锛圗lectron 宸茬煡 bug锛?    fillChatWindowToScreen();
    chatWindow.show();
    chatWindow.focus();
    chatWindow.moveTop();
  });
  attachMaximizeListeners(chatWindow);

  // 姘镐箙闃绘 resize锛氱獥鍙ｅ缁堝～鍏呭睆骞曪紝鐢ㄦ埛涓嶉渶瑕佽皟鏁村ぇ灏?  chatWindow.on('will-resize', (e) => {
    e.preventDefault();
  });

  // Windows 缁堟瀬闃叉姢锛氭嫤鎴?WM_NCHITTEST锛屽缁堣繑鍥?HTCLIENT銆?  // 绐楀彛姘镐箙 resizable: false + thickFrame: false锛屼笉瀛樺湪闇€瑕?resize 鐨勫満鏅紝
  // 鍥犳鎶婃墍鏈夎竟缂樺懡涓祴璇曞己鍒惰瘑鍒负瀹㈡埛鍖猴紝褰诲簳娑堥櫎 resize 鍏夋爣銆?  // 涔嬪墠浠呭湪 isMaximized() 鏃惰繑鍥?HTCLIENT锛屼絾鏀圭敤 setBounds 鍚庣獥鍙ｄ笉鍐嶅浜?  // maximized 鐘舵€侊紝瀵艰嚧 hook 杩斿洖 undefined锛孍lectron 榛樿 handler 浠嶇劧杩斿洖
  // resize 鍛戒腑鍖虹爜 鈫?杈圭紭鍑虹幇 resize 鍏夋爣銆?  if (process.platform === 'win32') {
    const WM_NCHITTEST = 0x0084;
    const HTCLIENT = 1;
    chatWindow.hookWindowMessage(WM_NCHITTEST, () => {
      return HTCLIENT;
    });
  }

  // 鐩戝惉鏄剧ず鍣ㄥ垎杈ㄧ巼鍙樺寲锛岄噸鏂板～鍏呭睆骞?  chatWindow.on('restore', () => fillChatWindowToScreen());

  // 娉ㄦ剰锛氳亰澶╃獥鍙ｇ殑鍏抽棴鎸夐挳瀹為檯瑙﹀彂 hide()锛屼笉浼氳Е鍙?'closed' 浜嬩欢
  // 浠呭湪搴旂敤閫€鍑烘垨绐楀彛琚己鍒堕攢姣佹椂鎵嶄細瑙﹀彂 'closed'
  chatWindow.on('closed', () => {
    console.log('[CHAT_WINDOW] 绐楀彛宸查攢姣?);
    chatWindow = null;
  });
}

// ================================================================
// 绠€浠嬬獥鍙?// ================================================================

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
// 妫€娴嬮潰鏉跨獥鍙?// ================================================================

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
// 鍙鍖栫獥鍙ｏ紙妯″瀷宸ヤ綔鍥捐氨锛?// ================================================================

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
// 缃戠洏绐楀彛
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
    console.log('[cloud-drive] 缃戠洏绐楀彛宸叉墦寮€');
  });
  attachMaximizeListeners(cloudDriveWindow);
  cloudDriveWindow.on('closed', () => {
    console.log('[cloud-drive] 缃戠洏绐楀彛宸插叧闂?);
    cloudDriveWindow = null;
  });
}

// ================================================================
// 鎵╁睍杞欢闈㈡澘绐楀彛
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
    console.log('[extensions] 鎵╁睍杞欢闈㈡澘宸叉墦寮€');
  });
  attachMaximizeListeners(extensionsWindow);
  extensionsWindow.on('closed', () => {
    console.log('[extensions] 鎵╁睍杞欢闈㈡澘宸插叧闂?);
    extensionsWindow = null;
  });
}

// ================================================================
// 鏂扮増 Studio 宸ュ叿绐楀彛锛圗lectron 閲嶅啓鐗堬級
// ================================================================

// 澶氬疄渚嬪伐鍏风獥鍙ｇ鐞嗭細toolId 鈫?BrowserWindow
const newStudioWindows = new Map();

// 宸ュ叿鍏冩暟鎹細toolId 鈫?{ title, width, height, minWidth, minHeight }
const NEW_STUDIO_TOOLS = {
  te:    { title: '鏂囨湰缂栬緫鍣?,     width: 1000, height: 680, minWidth: 600, minHeight: 400 },
  cc:    { title: '浠ｇ爜缁熻',       width: 900,  height: 600, minWidth: 560, minHeight: 400 },
  im:    { title: '鍥剧墖鏌ョ湅鍣?,     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  so:    { title: '闊抽鎾斁鍣?,     width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  ma:    { title: '鍑芥暟缁樺埗鍣?,     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  cz:    { title: '7z鍘嬬缉宸ュ叿',     width: 900,  height: 600, minWidth: 520, minHeight: 400 },
  wi:    { title: '缃戠粶娴忚鍣?,     width: 1200, height: 800, minWidth: 720, minHeight: 480 },
  fp:    { title: '鏂囦欢琛屾暟鍘嬬缉',   width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  mu:    { title: '绠€璋辩粯鍒跺櫒',     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  yipin: { title: '闊抽鍒嗗壊',       width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  co:    { title: '浠ｇ爜缂栬緫鍣?,     width: 1200, height: 760, minWidth: 720, minHeight: 480 },
  li:    { title: '琛ㄦ牸缂栬緫鍣?,     width: 1200, height: 760, minWidth: 720, minHeight: 480 },
  db:    { title: '鏁版嵁搴撶鐞嗗櫒',   width: 1200, height: 760, minWidth: 720, minHeight: 480 },
  cl:    { title: '缃戠粶鐖櫕',       width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  pc:    { title: '鐖櫕宸ュ叿',       width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  si:    { title: '鎵弿宸ュ叿',       width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  cg:    { title: '纭欢妫€娴嬪櫒',     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  lp:    { title: '褰曞睆宸ュ叿',       width: 900,  height: 640, minWidth: 520, minHeight: 400 },
  vi:    { title: '瑙嗛甯ф彁鍙?,     width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  ai:    { title: '瀵硅瘽鍔╂墜',       width: 900,  height: 680, minWidth: 520, minHeight: 440 },
  vl:    { title: '瑙嗚璇嗗埆',       width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  at:    { title: '鏈哄櫒瀛︿範璁粌',   width: 1200, height: 760, minWidth: 720, minHeight: 480 },
  bl:    { title: '3D妯″瀷鏌ョ湅鍣?,   width: 1200, height: 800, minWidth: 720, minHeight: 480 },
  ed:    { title: '鐢佃矾璁捐',       width: 1200, height: 800, minWidth: 720, minHeight: 480 },
  sc:    { title: '瀹夊叏鐩戞帶',       width: 1100, height: 720, minWidth: 640, minHeight: 440 },
  bd:    { title: 'B绔欒棰戜笅杞?,    width: 1100, height: 720, minWidth: 720, minHeight: 480 },
  claude:{ title: 'Claude Code',   width: 900,  height: 700, minWidth: 600, minHeight: 480 },
  oc:    { title: 'OpenClaw',      width: 800,  height: 650, minWidth: 520, minHeight: 440 },
  os:    { title: '鎯呮姤妫€绱㈢郴缁?,  width: 1280, height: 800, minWidth: 800, minHeight: 540 },
};

function openNewStudioTool(toolId) {
  if (!NEW_STUDIO_TOOLS[toolId]) {
    console.error('[new-studio] 鏈煡宸ュ叿:', toolId);
    return;
  }

  // 宸叉墦寮€鍒欒仛鐒?  const existing = newStudioWindows.get(toolId);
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
    console.log(`[new-studio] ${meta.title} 绐楀彛宸叉墦寮€ (toolId=${toolId})`);
  });
  attachMaximizeListeners(win);
  win.on('closed', () => {
    console.log(`[new-studio] ${meta.title} 绐楀彛宸插叧闂?(toolId=${toolId})`);
    newStudioWindows.delete(toolId);
  });

  newStudioWindows.set(toolId, win);
}

// ================================================================
// 闊充箰鎾斁鎺у埗 HTTP 鏈嶅姟锛堢鍙?9091锛?// 渚?MCP 闊充箰宸ュ叿璋冪敤锛岄€氳繃 IPC 杞彂鎸囦护鍒?so.html 鎾斁鍣?// ================================================================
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

    const urlObj = new URL(req.url, 'http://127.0.0.1:9091');
    const reqPath = urlObj.pathname;

    let body = '';
    req.on('data', chunk => { body += chunk; });
    req.on('end', () => {
      try {
        const data = body ? JSON.parse(body) : {};
        handleMusicControl(reqPath, data, res);
      } catch (e) {
        respondJSON(res, 400, { ok: false, error: `JSON 瑙ｆ瀽澶辫触: ${e.message}` });
      }
    });
  });

  server.listen(9091, '127.0.0.1', () => {
    console.log('[music-control] 鎾斁鎺у埗鏈嶅姟宸插惎鍔? http://127.0.0.1:9091');
  });

  server.on('error', (err) => {
    console.error('[music-control] 鎾斁鎺у埗鏈嶅姟鍚姩澶辫触:', err.message);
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
    return null; // 绐楀彛姝ｅ湪鎵撳紑锛岃繑鍥?null 琛ㄧず闇€瑕佺瓑寰?  }
  return soWin;
}

function handleMusicControl(reqPath, data, res) {
  // GET 璇锋眰锛堝 /status锛夌洿鎺ュ鐞?  const method = data._method || 'POST';

  switch (reqPath) {
    case '/status': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: true, window_open: false, playing: false });
        return;
      }
      // 閫氳繃 executeJavaScript 鑾峰彇鎾斁鍣ㄧ姸鎬?      soWin.webContents.executeJavaScript(`(function() {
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
          respondJSON(res, 200, { ok: true, window_open: true, error: '鐘舵€佽В鏋愬け璐? });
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
        // 绐楀彛姝ｅ湪鎵撳紑锛岀瓑寰呭姞杞藉畬鎴愬悗鍙戦€?        setTimeout(() => {
          const win = getSoWindow();
          if (win && !win.isDestroyed()) {
            win.webContents.once('did-finish-load', () => {
              win.webContents.send('music:play', data);
            });
          }
        }, 500);
        respondJSON(res, 200, { ok: true, message: '闊充箰涓績姝ｅ湪鎵撳紑锛屾挱鏀捐姹傚凡鎺掗槦' });
        return;
      }
      soWin.webContents.send('music:play', data);
      respondJSON(res, 200, { ok: true, message: '鎾斁鎸囦护宸插彂閫? });
      break;
    }

    case '/stop': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '闊充箰涓績鏈墦寮€' });
        return;
      }
      soWin.webContents.send('music:stop', {});
      respondJSON(res, 200, { ok: true, message: '鍋滄鎾斁鎸囦护宸插彂閫? });
      break;
    }

    case '/pause': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '闊充箰涓績鏈墦寮€' });
        return;
      }
      soWin.webContents.send('music:pause', {});
      respondJSON(res, 200, { ok: true, message: '鏆傚仠鎸囦护宸插彂閫? });
      break;
    }

    case '/resume': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '闊充箰涓績鏈墦寮€' });
        return;
      }
      soWin.webContents.send('music:resume', {});
      respondJSON(res, 200, { ok: true, message: '缁х画鎾斁鎸囦护宸插彂閫? });
      break;
    }

    case '/seek': {
      // data.time: "2:30" 鎴?150锛堢锛?      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '闊充箰涓績鏈墦寮€' });
        return;
      }
      soWin.webContents.send('music:seek', { time: data.time });
      respondJSON(res, 200, { ok: true, message: `璺宠浆鍒?${data.time} 鎸囦护宸插彂閫乣 });
      break;
    }

    case '/next': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '闊充箰涓績鏈墦寮€' });
        return;
      }
      soWin.webContents.send('music:next', {});
      respondJSON(res, 200, { ok: true, message: '涓嬩竴棣栨寚浠ゅ凡鍙戦€? });
      break;
    }

    case '/prev': {
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '闊充箰涓績鏈墦寮€' });
        return;
      }
      soWin.webContents.send('music:prev', {});
      respondJSON(res, 200, { ok: true, message: '涓婁竴棣栨寚浠ゅ凡鍙戦€? });
      break;
    }

    case '/loop_mode': {
      // data.mode: 'all'锛堝垪琛ㄥ惊鐜級 | 'one'锛堝崟鏇插惊鐜級 | 'none'锛堥『搴忔挱鏀撅級
      const soWin = getSoWindow();
      if (!soWin || soWin.isDestroyed()) {
        respondJSON(res, 200, { ok: false, error: '闊充箰涓績鏈墦寮€' });
        return;
      }
      soWin.webContents.send('music:loop_mode', { mode: data.mode });
      const modeName = data.mode === 'all' ? '鍒楄〃寰幆' : data.mode === 'one' ? '鍗曟洸寰幆' : '椤哄簭鎾斁';
      respondJSON(res, 200, { ok: true, message: `鎾斁妯″紡宸茶缃负: ${modeName}` });
      break;
    }

    default:
      respondJSON(res, 404, { ok: false, error: `鏈煡璺緞: ${reqPath}` });
  }
}

// ================================================================
// 搴旂敤鐢熷懡鍛ㄦ湡
// ================================================================

app.whenReady().then(async () => {
  // 鍚姩闊充箰涓績 Go 鍚庣
  try {
    const musicBackendOk = await startMusicBackend();
    if (!musicBackendOk) {
      console.error('[APP] 闊充箰涓績鍚庣鍚姩澶辫触');
    }
  } catch (e) {
    console.error('[APP] 鍚姩闊充箰涓績鍚庣鏃跺嚭閿?', e.message);
  }

  // 鍚姩闊充箰鎾斁鎺у埗 HTTP 鏈嶅姟锛堜緵 MCP 闊充箰宸ュ叿璋冪敤锛?  try {
    startMusicControlServer();
  } catch (e) {
    console.error('[APP] 闊充箰鎾斁鎺у埗鏈嶅姟鍚姩澶辫触:', e.message);
  }

  // ================================================================
  // 鏉冮檺澶勭悊鍣細鍏佽鑱婂ぉ绐楀彛璁块棶楹﹀厠椋庯紙getUserMedia锛?  // 鍏朵粬鏉冮檺鎸夐粯璁ゆ嫆缁濓紝淇濊瘉瀹夊叏
  // ================================================================
  session.defaultSession.setPermissionRequestHandler((webContents, permission, callback) => {
    if (permission === 'media') {
      console.log('[Permission] 鎺堜簣楹﹀厠椋庢潈闄? media');
      callback(true);
    } else {
      console.log(`[Permission] 鎷掔粷鏉冮檺: ${permission}`);
      callback(false);
    }
  });

  // 鍚屾椂澶勭悊鏉冮檺鏍￠獙锛堥伩鍏?already-granted 鐘舵€佽鎷掔粷锛?  session.defaultSession.setPermissionCheckHandler((webContents, permission) => {
    if (permission === 'media') {
      return true;
    }
    return false;
  });

  // 濮嬬粓鍒涘缓绯荤粺鎵樼洏锛堟棤璁哄摢绉嶆ā寮忥級锛屼繚璇佺敤鎴烽殢鏃跺彲閫氳繃鎵樼洏鎺у埗搴旂敤
  createTray();

  if (isPetMode) {
    // 鐢?C++ 鍚姩鍣ㄨ皟鐢細鍒涘缓瑙掕壊绐楀彛
    createPetWindow();
    console.log('[DesktopPet] Electron 瑙掕壊绐楀彛宸插惎鍔紙pet 妯″紡锛屽惈鎵樼洏锛?);
  } else {
    // 鐙珛杩愯锛歎E5 娓叉煋鍣?+ Electron UI
    launchUERenderer();
    console.log('[DesktopPet] 搴旂敤宸插惎鍔?鈥?鎵樼洏 + UE娓叉煋鍣?+ Electron UI');
  }
});

app.on('window-all-closed', () => {
  // pet 妯″紡涓嬭鑹茬獥鍙ｅ叧闂嵆閫€鍑哄簲鐢?  if (isPetMode) {
    app.quit();
    return;
  }
  // UI 妯″紡涓嬫墭鐩樹粛鍦紝涓嶈嚜鍔ㄩ€€鍑?});

app.on('before-quit', () => {
  killUERenderer();
  stopMusicBackend();
});

app.on('activate', () => {
  // macOS dock 鐐瑰嚮鏃舵墦寮€鑱婂ぉ绐楀彛
  if (BrowserWindow.getAllWindows().length === 0) {
    openChatWindow();
  }
});

// ============================================
// IPC - 鏂囦欢瀵硅瘽妗嗭紙渚?new_studio 绛夊伐鍏风獥鍙ｈ皟鐢級
// ============================================
ipcMain.handle('dialog:showOpenDialog', async (event, options) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  try {
    const result = await dialog.showOpenDialog(win || undefined, options);
    return result;
  } catch (e) {
    console.error('[dialog:showOpenDialog] 澶辫触:', e.message);
    return { canceled: true, error: e.message };
  }
});

ipcMain.handle('dialog:showSaveDialog', async (event, options) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  try {
    const result = await dialog.showSaveDialog(win || undefined, options);
    return result;
  } catch (e) {
    console.error('[dialog:showSaveDialog] 澶辫触:', e.message);
    return { canceled: true, error: e.message };
  }
});

// ============================================
// IPC - 绐楀彛鎺у埗
// ============================================
ipcMain.on('close-app', () => app.quit());
ipcMain.on('open-settings', () => openSettingsWindow());
ipcMain.on('open-chat', () => openChatWindow());
ipcMain.on('open-intro', () => openIntroWindow());
ipcMain.on('open-visualization', () => openVisualizationWindow());
ipcMain.on('open-cloud-drive', () => openCloudDriveWindow());
ipcMain.on('open-new-studio-tool', (event, toolId) => {
  console.log(`[new-studio] 鏀跺埌鎵撳紑璇锋眰: ${toolId}`);
  openNewStudioTool(toolId);
});

// ---- 鎵╁睍杞欢锛氬惎鍔?pet 鐩綍涓嬬殑 Python 宸ュ叿 ----
// 宸ュ叿鐩綍锛堢浉瀵逛簬 __dirname锛岃縼绉诲弸濂斤級
const PET_TOOLS_DIR = path.join(__dirname, 'pet');
// 宸茬煡鐨?pet 宸ュ叿鐧藉悕鍗曪紙闃叉浠绘剰鍛戒护鎵ц锛?const PET_TOOLS_WHITELIST = new Set([
  'bl.py', 'co.py', 'cz.py', 'im.py', 'li.py', 'so.py',
  'yipin_ui.py', 'te.py', 'vi.py', 'cl.py', 'at.py', 'ai.py',
  'wi.py', 'ma.py', 'cg.py', 'ed.py', 'lp.py', 'mu.py',
  'pc.py', 'si.py', 'sc.py', 'cc.py', 'vl.py', 'fp.py', 'db.py',
  'main_pet.py', 'start_pet.py'
]);

ipcMain.handle('launch-pet-tool', async (event, toolFile) => {
  // 瀹夊叏妫€鏌ワ細浠呭厑璁哥櫧鍚嶅崟鍐呯殑宸ュ叿
  if (!PET_TOOLS_WHITELIST.has(toolFile)) {
    const msg = `[extensions] 鎷掔粷鎵ц鏈巿鏉冪殑宸ュ叿: ${toolFile}`;
    console.error(msg);
    return { ok: false, error: '鏈巿鏉冪殑宸ュ叿' };
  }

  const toolPath = path.join(PET_TOOLS_DIR, toolFile);
  if (!fs.existsSync(toolPath)) {
    const msg = `[extensions] 宸ュ叿鏂囦欢涓嶅瓨鍦? ${toolPath}`;
    console.error(msg);
    return { ok: false, error: '宸ュ叿鏂囦欢涓嶅瓨鍦? };
  }

  try {
    console.log(`[extensions] 鍚姩 pet 宸ュ叿: ${toolFile} (cwd=${PET_TOOLS_DIR})`);
    const child = spawn(PYTHON_EXE, [toolFile], {
      cwd: PET_TOOLS_DIR,
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
      windowsHide: false,
      detached: false,
      stdio: 'ignore'
    });

    child.on('error', (err) => {
      console.error(`[extensions] 宸ュ叿 ${toolFile} 鍚姩澶辫触:`, err.message);
    });

    child.on('exit', (code) => {
      console.log(`[extensions] 宸ュ叿 ${toolFile} 閫€鍑? code=${code}`);
    });

    return { ok: true, pid: child.pid };
  } catch (e) {
    console.error(`[extensions] 鍚姩宸ュ叿 ${toolFile} 寮傚父:`, e.message);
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
// IPC - 鑷畾涔夋爣棰樻爮绐楀彛鎺у埗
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
  // 鐭殏寤惰繜鍏抽棴绐楀彛锛岃鍓嶇鐐瑰嚮闊虫晥鏈夋椂闂存挱鏀?  setTimeout(() => {
    if (win.isDestroyed()) return;
    // 鑱婂ぉ绐楀彛锛氶殣钘忚€岄潪閿€姣侊紝淇濇寔鍚庡彴 SSE 娴佸紡杩炴帴涓嶆柇寮€
    // 杩欐牱鍏抽棴鍚庢湭瀹屾垚鐨勫璇濅緷鏃у湪鍚庡彴杈撳嚭锛岄噸鏂版墦寮€鏃剁户缁樉绀?    if (win === chatWindow) {
      console.log('[CHAT_WINDOW] 鍏抽棴鎸夐挳瑙﹀彂 hide()锛堜繚鎸?SSE 娴佷笉鏂紑锛?);
      win.hide();
    } else {
      win.close();
    }
  }, 120);
});

// 鏌ヨ绐楀彛鏄惁宸叉渶澶у寲锛堜緵鏍囬鏍忔寜閽浘鏍囧垏鎹級
ipcMain.handle('window-is-maximized', (event) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (!win) return false;
  return win.isMaximized();
});

// 鐩戝惉绐楀彛鏈€澶у寲/杩樺師浜嬩欢锛岄€氱煡娓叉煋杩涚▼鏇存柊鎸夐挳鍥炬爣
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
// IPC - 璁剧疆鍚屾
// ============================================

const defaultSettings = {
  modelScale: 28,
  msaaSamples: 8,
  ssaaMultiplier: 8,
  ambientLightIntensity: 3.5,
  directionalLightIntensity: 2.8,
  fillLightIntensity: 1.8,
  fillColor: 0xaaccff,
  animSpeed: 1.0,
  enableBreath: true,
  enablePassthrough: true,
  showFps: false,
  chatApiUrl: 'http://127.0.0.1:12345/v1',
  chatApiKey: 'lm-studio',
  chatModel: 'qwen3.6@iq4_xs',
  chatTemperature: 0.7,
  fontScale: 1.0,
  serverUrl: 'http://XXX.XX.XX.XX:9000',
  serverApiKey: 'password',
  serverMode: 'auto',
  renderMode: 'threejs'
};

let currentSettings = { ...defaultSettings };

ipcMain.handle('get-settings', () => currentSettings);

ipcMain.on('update-settings', (event, newSettings) => {
  currentSettings = { ...currentSettings, ...newSettings };
  console.log('[璁剧疆] 宸叉洿鏂?', JSON.stringify(newSettings));
  // 骞挎挱璁剧疆鍙樻洿缁欐墍鏈夌獥鍙ｏ紙瑙掕壊绐楀彛 renderer.js 鐩戝惉 'settings-changed'锛?  for (const win of BrowserWindow.getAllWindows()) {
    win.webContents.send('settings-changed', currentSettings);
  }
});

// 瀹炴椂棰勮锛氫笉鎸佷箙鍖栵紝浠呭箍鎾綋鍓嶇紪杈戜腑鐨勮缃€?ipcMain.on('preview-settings', (event, previewSettings) => {
  for (const win of BrowserWindow.getAllWindows()) {
    win.webContents.send('settings-preview', previewSettings);
  }
});

function buildPetContextMenu(win) {
  const isTopmost = win && !win.isDestroyed() && win.isAlwaysOnTop();
  return [
    {
      label: '鑱婂ぉ',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openChatWindow(); }
    },
    {
      label: isTopmost ? '鍙栨秷缃《' : '寮€鍚疆椤?,
      click: (menuItem, focusedWindow) => {
        playClickSound(focusedWindow || win);
        if (win && !win.isDestroyed()) {
          const newTopmost = !win.isAlwaysOnTop();
          win.setAlwaysOnTop(newTopmost);
          console.log(`[PET] 绐楀彛缃《鐘舵€佸垏鎹负: ${newTopmost}`);
        }
      }
    },
    { type: 'separator' },
    {
      label: '鍏抽棴姝ょ獥鍙?,
      click: (menuItem, focusedWindow) => {
        playClickSound(focusedWindow || win);
        // 瑙掕壊绐楀彛鍏抽棴浼氳Е鍙?window-all-closed 瀵艰嚧瀹屽叏閫€鍑猴紝鏀逛负闅愯棌淇濈暀鎵樼洏
        win.hide();
      }
    },
    { type: 'separator' },
    {
      label: '瀹屽叏閫€鍑?,
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); app.quit(); }
    }
  ];
}

function buildDefaultContextMenu(win) {
  const menuItems = [];
  if (isPetMode && win === petWindow) {
    menuItems.push({
      label: '鏄剧ず瑙掕壊',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); createPetWindow(); }
    });
  }
  menuItems.push(
    {
      label: '鑱婂ぉ',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openChatWindow(); }
    },
    {
      label: '璁剧疆',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openSettingsWindow(); }
    },
    {
      label: '绠€浠?,
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openIntroWindow(); }
    },
    {
      label: '妫€娴嬮潰鏉?,
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openMonitorWindow(); }
    },
    {
      label: '鎵╁睍杞欢',
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); openExtensionsWindow(); }
    },
    { type: 'separator' },
    {
      label: '鍏抽棴姝ょ獥鍙?,
      click: (menuItem, focusedWindow) => {
        playClickSound(focusedWindow || win);
        win.close();
      }
    },
    { type: 'separator' },
    {
      label: '瀹屽叏閫€鍑?,
      click: (menuItem, focusedWindow) => { playClickSound(focusedWindow || win); app.quit(); }
    }
  );
  return menuItems;
}

// 鍙抽敭鑿滃崟锛堣亰澶?璁剧疆绐楀彛 + 瑙掕壊绐楀彛锛?ipcMain.on('show-context-menu', (event) => {
  const win = BrowserWindow.fromWebContents(event.sender);
  if (!win) return;

  const menuItems = (win === petWindow) ? buildPetContextMenu(win) : buildDefaultContextMenu(win);
  const menu = Menu.buildFromTemplate(menuItems);

  menu.popup({
    window: win,
    callback: () => {
      // 鑿滃崟鍏抽棴鍚庨€氱煡 renderer 閲嶇疆鍙抽敭鐘舵€?      win.webContents.send('context-menu-closed');
    }
  });
});

// ================================================================
// IPC - 缃戠洏 (cloud_drive)
//
// 浠诲姟绠＄悊锛圱askManager锛夛細
//   - 浠诲姟鐢熷懡鍛ㄦ湡锛歱ending 鈫?running 鈫?paused / completed / failed / stopped
//   - 浠诲姟鍏冩暟鎹寔涔呭寲鍒扮鐩橈紙tasks.json锛夛紝鍏抽棴缃戠洏绐楀彛鍚庝换鍔＄户缁繍琛?//   - 閲嶆柊鎵撳紑绐楀彛鏃堕€氳繃 cloud-drive:task-list 鎷夊彇褰撳墠鎵€鏈変换鍔?//   - 杩涘害/鐘舵€佸彉鏇撮€氳繃 cloud-drive:task-update 浜嬩欢瀹炴椂鎺ㄩ€佺粰绐楀彛
//
// 鍗曟璋冪敤锛坙ist/delete/rename/quota/health锛夛細
//   - 閫氳繃 runCloudDriveRunner 涓€娆℃€?spawn runner.py锛岀瓑寰?stdout 缁撴灉
// ================================================================

// 浠诲姟鎸佷箙鍖栫洰褰曪紙涓?Python 绔?TASK_STATE_DIR 鍚屼竴澶勶級
const TASKS_DIR = path.join(__dirname, 'backend', 'data', 'cloud_drive', 'tasks');
const TASKS_REGISTRY = path.join(TASKS_DIR, 'tasks.json');

/**
 * 浠诲姟绠＄悊鍣細绠＄悊涓婁紶/涓嬭浇浠诲姟鐨勫畬鏁寸敓鍛藉懆鏈? * - 浠诲姟鐘舵€佽法绐楀彛鐢熷懡鍛ㄦ湡鎸佷箙鍖栵紙鍏抽棴缃戠洏绐楀彛鍚庝换鍔＄户缁繍琛岋級
 * - 鏀寔鏆傚仠/鎭㈠/鍋滄/鍒犻櫎/閲嶈瘯
 * - 涓嬭浇鏀寔鏂偣缁紶锛堥€氳繃 runner.py 鐨?--state-file锛? */
class TaskManager {
  constructor() {
    this.tasks = new Map(); // task_id 鈫?task object
    this._ensureDir();
    this._loadRegistry();
  }

  _ensureDir() {
    try {
      if (!fs.existsSync(TASKS_DIR)) {
        fs.mkdirSync(TASKS_DIR, { recursive: true });
      }
    } catch (e) {
      console.error('[cloud-drive:tasks] 鍒涘缓浠诲姟鐩綍澶辫触:', e);
    }
  }

  _loadRegistry() {
    try {
      if (fs.existsSync(TASKS_REGISTRY)) {
        const data = JSON.parse(fs.readFileSync(TASKS_REGISTRY, 'utf8'));
        for (const t of data.tasks || []) {
          // 搴旂敤閲嶅惎鍚庯紝杩愯涓殑浠诲姟杩涚▼宸蹭笉瀛樺湪锛屾爣璁颁负 paused
          if (t.status === 'running') {
            t.status = 'paused';
            t.note = '搴旂敤閲嶅惎鍚庤浆涓烘殏鍋滐紝鍙偣鍑绘仮澶嶇户缁?;
          }
          t.child = null;
          t.child_pid = null;
          this.tasks.set(t.id, t);
        }
        console.log(`[cloud-drive:tasks] 鍔犺浇 ${this.tasks.size} 涓换鍔);
      }
    } catch (e) {
      console.error('[cloud-drive:tasks] 鍔犺浇浠诲姟娉ㄥ唽琛ㄥけ璐?', e);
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
      console.error('[cloud-drive:tasks] 淇濆瓨浠诲姟娉ㄥ唽琛ㄥけ璐?', e);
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
      console.error(`[cloud-drive:tasks] 鍐欐帶鍒舵枃浠跺け璐? ${e.message}`);
    }
  }

  _clearControl(taskId) {
    try {
      const p = this._ctrlFilePath(taskId);
      if (fs.existsSync(p)) fs.unlinkSync(p);
    } catch (e) {}
  }

  /**
   * 鍒涘缓鏂颁换鍔?   * @param {string} type - 'upload' | 'download'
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
   * 鍚姩浠诲姟锛坰pawn runner.py锛?   */
  startTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.child) {
      console.warn(`[cloud-drive:tasks] 浠诲姟 ${taskId} 宸叉湁杩愯涓殑瀛愯繘绋媊);
      return false;
    }

    // 鏋勯€?runner 鍙傛暟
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

    console.log(`[cloud-drive:tasks] 鍚姩浠诲姟 ${taskId}: python ${CLOUD_DRIVE_RUNNER} ${runnerArgs.join(' ')}`);
    let child;
    try {
      child = spawn(PYTHON_EXE, [CLOUD_DRIVE_RUNNER, ...runnerArgs], {
        cwd: __dirname,
        env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
        windowsHide: true,
      });
    } catch (e) {
      console.error(`[cloud-drive:tasks] spawn 澶辫触: ${e.message}`);
      task.status = 'failed';
      task.error = `鏃犳硶鍚姩 Python runner: ${e.message}`;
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
      // 澶勭悊 stderr 娈嬬暀鐨勬渶鍚庝竴琛?      if (stderrBuf.trim()) {
        try {
          const evt = JSON.parse(stderrBuf.trim());
          this._handleEvent(taskId, evt);
        } catch (e) {
          console.log(`[cloud-drive:${taskId}] [runner] ${stderrBuf.trim()}`);
        }
      }

      console.log(`[cloud-drive:${taskId}] runner 閫€鍑?code=${code} signal=${signal || ''}`);

      const t = this.tasks.get(taskId);
      if (!t) return;
      t.child = null;
      t.child_pid = null;

      // 濡傛灉鐘舵€佷粛鏄?running锛堟湭鏀跺埌 completed/paused/stopped/error 浜嬩欢锛?      if (t.status === 'running') {
        if (code === 0) {
          // 灏濊瘯浠?stdout 瑙ｆ瀽缁撴灉
          try {
            const result = JSON.parse(stdoutBuf.trim());
            t.result = result;
            t.status = 'completed';
            t.completed_at = Date.now();
            console.log(`[cloud-drive:${taskId}] 浠诲姟瀹屾垚锛堜粠 stdout 鎺ㄦ柇锛塦);
          } catch (e) {
            t.status = 'failed';
            t.error = 'runner 閫€鍑轰絾鏃犳湁鏁堢粨鏋?;
            console.error(`[cloud-drive:${taskId}] stdout 瑙ｆ瀽澶辫触: ${stdoutBuf.slice(0, 200)}`);
          }
        } else {
          t.status = 'failed';
          t.error = `runner 寮傚父閫€鍑?code=${code}`;
        }
      }
      this._saveRegistry();
      this._notifyWindows(taskId);
    };

    child.on('close', onExit);
    child.on('error', (err) => {
      console.error(`[cloud-drive:${taskId}] 杩涚▼閿欒: ${err.message}`);
      t.status = 'failed';
      t.error = `杩涚▼閿欒: ${err.message}`;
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
        task.note = evt.reason || '宸叉殏鍋?;
        break;
      case 'stopped':
        task.status = 'stopped';
        task.note = evt.reason || '宸插仠姝?;
        break;
      case 'interrupted':
        task.status = 'paused';
        task.note = '杩涚▼琚腑鏂?;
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
        // 绐楀彛鍙兘宸插叧闂?      }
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
    console.log(`[cloud-drive:tasks] 鏆傚仠浠诲姟 ${taskId}锛堝凡鍐欐帶鍒舵枃浠讹級`);
    return true;
  }

  resumeTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.status !== 'paused' && task.status !== 'stopped' && task.status !== 'failed') return false;
    // 娓呯悊鎺у埗鏂囦欢骞堕噸鍚?runner
    this._clearControl(taskId);
    return this.startTask(taskId);
  }

  stopTask(taskId) {
    const task = this.tasks.get(taskId);
    if (!task) return false;
    if (task.status === 'running') {
      this._writeControl(taskId, 'stop');
      // 5 绉掑悗寮烘潃
      setTimeout(() => {
        const t = this.tasks.get(taskId);
        if (t && t.child && t.status === 'running') {
          try { t.child.kill('SIGKILL'); } catch (e) {}
          t.status = 'stopped';
          t.note = '寮哄埗鍋滄';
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
      // 鍏堝仠姝?      this._writeControl(taskId, 'stop');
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
    // 閲嶇疆鐘舵€?    task.status = 'pending';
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
    // 閲嶈瘯鏃舵竻鐞嗙姸鎬佹枃浠讹紙閲嶆柊寮€濮嬶紱涓婁紶鏈潵灏变笉鏀寔缁紶锛屼笅杞戒篃鍙互閫夋嫨浠庡ご寮€濮嬶級
    // 浣嗕笅杞藉鏋滃凡鏈夐儴鍒嗚繘搴︼紝鍙互閫夋嫨缁紶鈥斺€旇繖閲岀粰鐢ㄦ埛淇濈暀杩涘害
    // 绠€鍖栵細澶辫触閲嶈瘯鏃舵竻鐞嗙姸鎬侊紝瀹屽叏閲嶆柊寮€濮?    this._removeTaskFiles(taskId);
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
    /** 娓呯┖鎵€鏈変换鍔★細鍋滄杩愯涓繘绋嬨€佸垹闄や换鍔¤褰曞拰鐘舵€佹枃浠?*/
    const taskIds = Array.from(this.tasks.keys());
    console.log(`[cloud-drive:tasks] 娓呯┖鎵€鏈変换鍔★紝鍏?${taskIds.length} 涓猔);

    // 1. 鍋滄鎵€鏈夎繍琛屼腑浠诲姟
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
      task.note = '涓€閿竻绌虹綉鐩樻椂鍋滄';
    }

    // 2. 娓呯┖鍐呭瓨涓殑浠诲姟鍒楄〃
    this.tasks.clear();

    // 3. 鍒犻櫎浠诲姟鐘舵€佺洰褰曚笅鎵€鏈夋枃浠?    try {
      if (fs.existsSync(TASKS_DIR)) {
        for (const entry of fs.readdirSync(TASKS_DIR)) {
          const fullPath = path.join(TASKS_DIR, entry);
          try {
            fs.unlinkSync(fullPath);
            console.log(`[cloud-drive:tasks] 鍒犻櫎鐘舵€佹枃浠? ${entry}`);
          } catch (e) {
            console.error(`[cloud-drive:tasks] 鍒犻櫎鐘舵€佹枃浠跺け璐?${entry}:`, e.message);
          }
        }
      }
    } catch (e) {
      console.error('[cloud-drive:tasks] 娓呯┖浠诲姟鐘舵€佺洰褰曞け璐?', e.message);
    }

    // 4. 淇濆瓨绌烘敞鍐岃〃
    this._saveRegistry();

    // 5. 閫氱煡鎵€鏈夌獥鍙ｄ换鍔″凡娓呯┖
    this._notifyClearAll();

    return true;
  }

  _notifyClearAll() {
    /** 閫氱煡鎵€鏈夌綉鐩樼獥鍙ｄ换鍔″垪琛ㄥ凡娓呯┖ */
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
 * 閫氱敤缃戠洏 runner 璋冪敤鍣紙鐢ㄤ簬涓€娆℃€у懡浠わ細list/delete/rename/quota/health锛? * @param {string[]} args - 浼犵粰 runner.py 鐨勫弬鏁帮紙涓嶅惈 python 鍜岃剼鏈矾寰勶級
 * @param {string|null} opId - 鎿嶄綔 ID锛堢敤浜庡叧鑱旀棩蹇楋級锛屾棤鏃ュ織闇€姹傚彲浼?null
 * @returns {Promise<object>} - 瑙ｆ瀽鍚庣殑 stdout JSON
 */
function runCloudDriveRunner(args, opId = null) {
  return new Promise((resolve, reject) => {
    const tag = opId ? `[cloud-drive:${opId}]` : '[cloud-drive]';
    const fullArgs = [CLOUD_DRIVE_RUNNER, ...args];
    console.log(`${tag} 鍚姩 runner: ${PYTHON_EXE} ${fullArgs.join(' ')}`);

    let child;
    try {
      child = spawn(PYTHON_EXE, fullArgs, {
        cwd: __dirname,
        env: { ...process.env, PYTHONIOENCODING: 'utf-8' },
        windowsHide: true,
      });
    } catch (e) {
      console.error(`${tag} spawn 澶辫触: ${e.message}`);
      reject(new Error(`鏃犳硶鍚姩 Python runner: ${e.message}`));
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
      // 鎸夎鍒囧垎锛堜繚鐣欎笉瀹屾暣琛屽埌涓嬫锛?      const nlIdx = stderrBuf.lastIndexOf('\n');
      if (nlIdx !== -1) {
        const complete = stderrBuf.slice(0, nlIdx);
        stderrBuf = stderrBuf.slice(nlIdx + 1);
        for (const line of complete.split('\n')) {
          if (!line.trim()) continue;
          stderrLines.push(line);
          // 灏濊瘯瑙ｆ瀽涓?JSON Lines 浜嬩欢
          try {
            const evt = JSON.parse(line);
            if (evt.event === 'error') {
              console.error(`${tag} runner 鎶ラ敊: ${evt.message}`);
              if (evt.traceback) {
                console.error(`${tag} traceback:\n${evt.traceback}`);
              }
            } else if (evt.event === 'log') {
              console.log(`${tag} [${evt.level}] ${evt.message}`);
            }
          } catch (e) {
            // 闈?JSON 琛岀洿鎺ヤ綔涓烘棩蹇楄緭鍑?            console.log(`${tag} [runner] ${line}`);
          }
        }
      }
    });

    child.on('error', (err) => {
      if (exited) return;
      exited = true;
      console.error(`${tag} 杩涚▼閿欒: ${err.message}`);
      reject(new Error(`Python runner 杩涚▼閿欒: ${err.message}`));
    });

    child.on('close', (code, signal) => {
      if (exited) return;
      exited = true;
      console.log(`${tag} runner 閫€鍑?code=${code} signal=${signal || ''}`);

      // 澶勭悊 stderr 娈嬬暀鐨勬渶鍚庝竴琛?      if (stderrBuf.trim()) {
        const line = stderrBuf.trim();
        stderrLines.push(line);
        try {
          const evt = JSON.parse(line);
          if (evt.event === 'error') {
            console.error(`${tag} runner 鎶ラ敊: ${evt.message}`);
          }
        } catch (e) {
          console.log(`${tag} [runner] ${line}`);
        }
      }

      // 瑙ｆ瀽 stdout 鏈€缁堢粨鏋?      const stdoutText = stdoutBuf.trim();
      if (!stdoutText) {
        // 灏濊瘯浠?stderr 涓彁鍙栨渶鍚庝竴涓?error 浜嬩欢锛岀粰鍑烘洿鍙嬪ソ鐨勯敊璇俊鎭?        let lastErrorMsg = null;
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
            // 蹇界暐闈?JSON 琛?          }
        }
        const errDetail = lastErrorMsg
          ? lastErrorMsg
          : (stderrLines.length ? stderrLines.join('\n') : '(鏃?stderr 杈撳嚭)');
        console.error(`${tag} 鏃?stdout 缁撴灉銆俿tderr: ${errDetail}`);
        reject(new Error(`runner 鎵ц澶辫触 (${code}): ${errDetail}`));
        return;
      }

      try {
        resultParsed = JSON.parse(stdoutText);
      } catch (e) {
        console.error(`${tag} stdout 涓嶆槸鍚堟硶 JSON: ${stdoutText}`);
        reject(new Error(`runner 杈撳嚭瑙ｆ瀽澶辫触: ${e.message}`));
        return;
      }

      if (code !== 0) {
        // runner 浠ラ潪闆堕€€鍑猴紝浣嗗凡杈撳嚭缁撴灉锛堜竴鑸槸閮ㄥ垎鎴愬姛锛?        console.warn(`${tag} runner 閫€鍑虹爜闈為浂浣嗗凡杈撳嚭缁撴灉: code=${code}`);
      }
      console.log(`${tag} runner 瀹屾垚: ${JSON.stringify(resultParsed).slice(0, 200)}`);
      resolve(resultParsed);
    });
  });
}

// ============ 鍗曟鍛戒护 IPC锛坙ist/delete/rename/quota/health锛?============

// 鍒楀嚭鎵€鏈夋枃浠?ipcMain.handle('cloud-drive:list', async (event) => {
  console.log('[cloud-drive] 璋冪敤 list');
  try {
    const result = await runCloudDriveRunner(['list']);
    console.log(`[cloud-drive] list 瀹屾垚: count=${result.count || 0}`);
    return result;
  } catch (e) {
    console.error(`[cloud-drive] list 澶辫触: ${e.message}`);
    return { error: e.message, files: [], quota: null, count: 0 };
  }
});

// 鍒犻櫎鏂囦欢
ipcMain.handle('cloud-drive:delete', async (event, fileId) => {
  console.log(`[cloud-drive] 璋冪敤 delete: ${fileId}`);
  if (!fileId) return { error: '缂哄皯鍙傛暟: fileId', deleted: false };
  try {
    const result = await runCloudDriveRunner(['delete', fileId]);
    console.log(`[cloud-drive] delete 瀹屾垚: deleted=${result.deleted}`);
    return result;
  } catch (e) {
    console.error(`[cloud-drive] delete 澶辫触: ${e.message}`);
    return { error: e.message, deleted: false };
  }
});

// 閲嶅懡鍚嶆枃浠?ipcMain.handle('cloud-drive:rename', async (event, fileId, newName) => {
  console.log(`[cloud-drive] 璋冪敤 rename: id=${fileId} 鈫?${newName}`);
  if (!fileId || !newName) return { error: '缂哄皯鍙傛暟: fileId 鎴?newName' };
  try {
    const result = await runCloudDriveRunner(['rename', fileId, newName]);
    console.log(`[cloud-drive] rename 瀹屾垚`);
    return result;
  } catch (e) {
    console.error(`[cloud-drive] rename 澶辫触: ${e.message}`);
    return { error: e.message };
  }
});

// 鏈嶅姟鍣ㄥ仴搴锋鏌?ipcMain.handle('cloud-drive:health', async (event) => {
  console.log('[cloud-drive] 璋冪敤 health');
  try {
    const result = await runCloudDriveRunner(['health']);
    console.log(`[cloud-drive] health 瀹屾垚: status=${result.status || 'unknown'}`);
    return result;
  } catch (e) {
    console.error(`[cloud-drive] health 澶辫触: ${e.message}`);
    return { error: e.message, status: 'error' };
  }
});

// 閫夋嫨鐩綍锛堢敤浜庝笅杞界洰鏍囬€夋嫨锛?ipcMain.handle('cloud-drive:select-directory', async (event) => {
  console.log('[cloud-drive] 璋冪敤 select-directory');
  try {
    const result = await dialog.showOpenDialog({
      title: '閫夋嫨涓嬭浇淇濆瓨浣嶇疆',
      properties: ['openDirectory', 'createDirectory'],
    });
    if (result.canceled || result.filePaths.length === 0) {
      console.log('[cloud-drive] select-directory: 鐢ㄦ埛鍙栨秷');
      return { canceled: true, path: null };
    }
    const selected = result.filePaths[0];
    console.log(`[cloud-drive] select-directory 瀹屾垚: ${selected}`);
    return { canceled: false, path: selected };
  } catch (e) {
    console.error(`[cloud-drive] select-directory 澶辫触: ${e.message}`);
    return { error: e.message, canceled: true, path: null };
  }
});

// ============ 浠诲姟绠＄悊 IPC锛堜笂浼?涓嬭浇浣滀负闀夸换鍔★級 ============

// 涓婁紶鏂囦欢/鏂囦欢澶癸紙鍒涘缓浠诲姟锛岀珛鍗宠繑鍥?task_id锛?ipcMain.handle('cloud-drive:upload', async (event, filePath, filename) => {
  console.log(`[cloud-drive] 璋冪敤 upload: ${filePath}`);
  if (!filePath) {
    return { error: '缂哄皯鍙傛暟: filePath' };
  }
  try {
    const taskId = taskManager.createTask('upload', {
      source_path: filePath,
      filename: filename || filePath.split(/[\\/]/).pop(),
    });
    taskManager.startTask(taskId);
    console.log(`[cloud-drive:${taskId}] upload 浠诲姟宸插垱寤篳);
    return { task_id: taskId };
  } catch (e) {
    console.error(`[cloud-drive] upload 鍒涘缓浠诲姟澶辫触: ${e.message}`);
    return { error: e.message };
  }
});

// 涓嬭浇鏂囦欢锛堝垱寤轰换鍔★紝绔嬪嵆杩斿洖 task_id锛?ipcMain.handle('cloud-drive:download', async (event, fileId, destDir, filename) => {
  console.log(`[cloud-drive] 璋冪敤 download: id=${fileId} 鈫?${destDir}`);
  if (!fileId || !destDir) {
    return { error: '缂哄皯鍙傛暟: fileId 鎴?destDir' };
  }
  try {
    const taskId = taskManager.createTask('download', {
      file_id: fileId,
      dest_dir: destDir,
      filename: filename || fileId,
    });
    taskManager.startTask(taskId);
    console.log(`[cloud-drive:${taskId}] download 浠诲姟宸插垱寤篳);
    return { task_id: taskId };
  } catch (e) {
    console.error(`[cloud-drive] download 鍒涘缓浠诲姟澶辫触: ${e.message}`);
    return { error: e.message };
  }
});

// 鍒楀嚭鎵€鏈変换鍔★紙鐢ㄤ簬缃戠洏绐楀彛鎵撳紑鏃舵媺鍙栧綋鍓嶄换鍔″垪琛級
ipcMain.handle('cloud-drive:task-list', async (event) => {
  return { tasks: taskManager.listTasks() };
});

// 鏆傚仠浠诲姟
ipcMain.handle('cloud-drive:task-pause', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 璋冪敤 task-pause`);
  const ok = taskManager.pauseTask(taskId);
  return { ok };
});

// 鎭㈠浠诲姟
ipcMain.handle('cloud-drive:task-resume', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 璋冪敤 task-resume`);
  const ok = taskManager.resumeTask(taskId);
  return { ok };
});

// 鍋滄浠诲姟
ipcMain.handle('cloud-drive:task-stop', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 璋冪敤 task-stop`);
  const ok = taskManager.stopTask(taskId);
  return { ok };
});

// 鍒犻櫎浠诲姟锛堝悓鏃跺仠姝㈣繍琛屼腑鐨勫瓙杩涚▼锛?ipcMain.handle('cloud-drive:task-delete', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 璋冪敤 task-delete`);
  const ok = taskManager.deleteTask(taskId);
  return { ok };
});

// 閲嶈瘯澶辫触/宸插仠姝㈢殑浠诲姟
ipcMain.handle('cloud-drive:task-retry', async (event, taskId) => {
  console.log(`[cloud-drive:${taskId}] 璋冪敤 task-retry`);
  const ok = taskManager.retryTask(taskId);
  return { ok };
});

// 涓€閿竻绌虹綉鐩橈細鍋滄鎵€鏈変换鍔?+ 娓呯悊鏈湴缂撳瓨 + 娓呯┖鏈嶅姟绔枃浠?ipcMain.handle('cloud-drive:clear-all', async (event, owner = null) => {
  console.log('[cloud-drive] 璋冪敤 clear-all');
  try {
    // 1. 鍋滄骞舵竻绌烘墍鏈変换鍔?    taskManager.clearAll();

    // 2. 璋冪敤 runner clear 娓呯┖鏈嶅姟绔枃浠跺拰鏈湴宸ヤ綔鐩綍涓存椂鏂囦欢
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
    console.error('[cloud-drive] clear-all 澶辫触:', e.message);
    return { ok: false, error: e.message };
  }
});
