/* ============================================================
 * Crowl - 自定义标题栏脚本
 * 功能：
 *   1. 自动为所有页面注入浅蓝白风格标题栏；
 *   2. 标题栏包含标题文本 + 最小化/最大化/关闭按钮；
 *   3. 按钮通过 IPC 调用主进程控制窗口；
 *   4. 按钮自动被 click-sound.js 覆盖，点击有音效；
 *   5. 标题栏可拖动移动窗口（-webkit-app-region: drag）；
 *   6. 标题栏双击最大化/还原。
 * ============================================================ */

(function () {
  'use strict';

  // 尝试获取 Electron IPC（仅在 Electron 环境中可用）
  let ipcRenderer = null;
  try {
    const nodeRequire = window.nodeRequire || (typeof require === 'function' ? require : null);
    if (nodeRequire) {
      ipcRenderer = nodeRequire('electron').ipcRenderer;
    }
  } catch (e) {
    // 非 Electron 环境（如纯浏览器测试），按钮将无操作
  }

  // SVG 图标
  const ICON_MINIMIZE = '<svg viewBox="0 0 12 12" fill="none"><path d="M2 6h8" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg>';
  const ICON_MAXIMIZE = '<svg viewBox="0 0 12 12" fill="none"><rect x="2.5" y="2.5" width="7" height="7" stroke="currentColor" stroke-width="1.2" rx="1" fill="none"/></svg>';
  const ICON_RESTORE = '<svg viewBox="0 0 12 12" fill="none"><rect x="2" y="3.5" width="6.5" height="6.5" stroke="currentColor" stroke-width="1.2" rx="1" fill="none"/><path d="M4 3.5V2h6v6H8.5" stroke="currentColor" stroke-width="1.2" fill="none" stroke-linejoin="round"/></svg>';
  const ICON_CLOSE = '<svg viewBox="0 0 12 12" fill="none"><path d="M3 3l6 6M9 3l-6 6" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/></svg>';

  function createTitlebar() {
    // 在 iframe 子页面中不注入独立标题栏（由父窗口统一控制）
    if (window.self !== window.top) return;
    if (document.getElementById('crowl-titlebar')) return;

    const titlebar = document.createElement('div');
    titlebar.id = 'crowl-titlebar';
    titlebar.className = 'crowl-titlebar';

    // 标题文本
    const title = document.createElement('div');
    title.className = 'crowl-titlebar-title';
    title.textContent = document.title || 'Crowl';

    // 控制按钮容器
    const controls = document.createElement('div');
    controls.className = 'crowl-titlebar-controls';

    // 最小化按钮
    const minimizeBtn = document.createElement('button');
    minimizeBtn.className = 'crowl-titlebar-btn';
    minimizeBtn.title = '最小化';
    minimizeBtn.innerHTML = ICON_MINIMIZE;
    minimizeBtn.addEventListener('click', () => {
      if (ipcRenderer) ipcRenderer.send('window-minimize');
    });

    // 最大化/还原按钮
    const maximizeBtn = document.createElement('button');
    maximizeBtn.className = 'crowl-titlebar-btn';
    maximizeBtn.title = '最大化/还原';
    maximizeBtn.innerHTML = ICON_MAXIMIZE;
    maximizeBtn.addEventListener('click', () => {
      if (ipcRenderer) ipcRenderer.send('window-maximize-toggle');
    });

    // 关闭按钮
    const closeBtn = document.createElement('button');
    closeBtn.className = 'crowl-titlebar-btn crowl-close titlebar-close';
    closeBtn.title = '关闭';
    closeBtn.setAttribute('data-close', 'true');
    closeBtn.innerHTML = ICON_CLOSE;
    closeBtn.addEventListener('click', () => {
      if (ipcRenderer) ipcRenderer.send('window-close');
    });

    controls.appendChild(minimizeBtn);
    controls.appendChild(maximizeBtn);
    controls.appendChild(closeBtn);

    titlebar.appendChild(title);
    titlebar.appendChild(controls);

    // 标题栏双击最大化/还原
    titlebar.addEventListener('dblclick', (e) => {
      // 排除按钮区域的双击
      if (e.target.closest('.crowl-titlebar-btn')) return;
      if (ipcRenderer) ipcRenderer.send('window-maximize-toggle');
    });

    document.body.appendChild(titlebar);
    document.body.classList.add('with-crowl-titlebar');

    // 顶部感应条：鼠标靠近顶部时显示标题栏
    const trigger = document.createElement('div');
    trigger.className = 'crowl-titlebar-trigger';
    trigger.title = '靠近顶部显示标题栏';
    document.body.appendChild(trigger);

    let hideTimer = null;
    const SHOW_DELAY = 0;
    const HIDE_DELAY = 250;

    function showTitlebar() {
      if (hideTimer) { clearTimeout(hideTimer); hideTimer = null; }
      titlebar.classList.add('visible');
    }

    function hideTitlebar() {
      if (hideTimer) clearTimeout(hideTimer);
      hideTimer = setTimeout(() => {
        titlebar.classList.remove('visible');
      }, HIDE_DELAY);
    }

    trigger.addEventListener('mouseenter', showTitlebar);
    trigger.addEventListener('mouseleave', hideTitlebar);
    titlebar.addEventListener('mouseenter', showTitlebar);
    titlebar.addEventListener('mouseleave', hideTitlebar);

    // 初始化最大化状态
    async function initMaximizedState() {
      if (!ipcRenderer) return;
      try {
        const isMaximized = await ipcRenderer.invoke('window-is-maximized');
        updateMaximizeButton(isMaximized);
      } catch (e) {
        // 忽略
      }
    }

    function updateMaximizeButton(isMaximized) {
      maximizeBtn.innerHTML = isMaximized ? ICON_RESTORE : ICON_MAXIMIZE;
      maximizeBtn.title = isMaximized ? '还原' : '最大化';
    }

    // 监听主进程的最大化状态变化
    if (ipcRenderer) {
      ipcRenderer.on('window-maximized-changed', (event, isMaximized) => {
        updateMaximizeButton(isMaximized);
      });
    }

    initMaximizedState();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', createTitlebar);
  } else {
    createTitlebar();
  }

  // ============================================================
  // 自动加载 Crowl 共享 UI 增强组件（toast/confirm/alert/loading/help）
  // 仅在未引入时加载，避免重复
  // ============================================================
  (function loadCrowlUI() {
    if (window.crowlToast) return; // 已加载
    // 检查是否已有标签
    const existing = document.querySelector('script[data-crowl-ui]');
    if (existing) return;
    // 推断路径：与 titlebar.js 同目录
    let base = '';
    const scripts = document.querySelectorAll('script');
    for (let i = 0; i < scripts.length; i++) {
      const src = scripts[i].getAttribute('src') || '';
      const idx = src.indexOf('titlebar.js');
      if (idx !== -1) {
        base = src.substring(0, idx);
        break;
      }
    }
    if (!base) {
      // 兜底：根据路径推断
      const inSubdir = location.pathname.indexOf('/new_studio/') !== -1 ||
                       location.pathname.indexOf('\\new_studio\\') !== -1;
      base = inSubdir ? '../frontend/' : 'frontend/';
    }
    const s = document.createElement('script');
    s.src = base + 'crowl-ui.js';
    s.setAttribute('data-crowl-ui', '1');
    s.async = false; // 保证顺序执行
    document.head.appendChild(s);
  })();
})();
