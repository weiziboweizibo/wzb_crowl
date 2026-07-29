/* ============================================================
 * Crowl - 共享 UI 增强组件
 * 提供所有 Electron 窗口共用的：
 *   1. window.crowlToast(msg, type, opts) - Toast 通知
 *   2. window.crowlConfirm(opts) - Promise 化的确认对话框
 *   3. window.crowlAlert(opts) - Promise 化的提示对话框
 *   4. window.crowlLoading(text, subtext) - 加载遮罩（返回关闭函数）
 *   5. window.crowlHelp(opts) - 帮助/关于面板
 *   6. window.crowlRegisterHelp(opts) - 注册当前页面的帮助内容（自动注入 FAB）
 *
 * 设计风格：浅蓝白配色 · 浅色极简风 · 科技感
 * 自动加载 crowl-ui.css（无需 HTML 引用）
 * ============================================================ */

(function () {
  'use strict';

  // ---------- 自动注入 CSS（仅一次）----------
  function injectStyles() {
    if (document.getElementById('crowl-ui-styles')) return;
    const link = document.createElement('link');
    link.id = 'crowl-ui-styles';
    link.rel = 'stylesheet';
    // 相对当前 HTML 文件路径解析：titlebar.js 与 styles.css 同目录
    // new_studio/*.html 引用 ../frontend/crowl-ui.css
    // legacy/*.html 直接引用 frontend/crowl-ui.css
    // 通过解析当前 script 的 src 来推断路径
    const scripts = document.querySelectorAll('script');
    let found = null;
    for (let i = 0; i < scripts.length; i++) {
      const src = scripts[i].getAttribute('src') || '';
      if (src.indexOf('crowl-ui.js') !== -1) {
        found = src;
        break;
      }
    }
    if (found) {
      // 取相对路径前缀
      link.href = found.replace('crowl-ui.js', 'crowl-ui.css');
    } else {
      // 兜底：相对当前页面（new_studio/*.html 在子目录，需 ../）
      const inSubdir = location.pathname.indexOf('/new_studio/') !== -1 ||
                       location.pathname.indexOf('\\new_studio\\') !== -1;
      link.href = inSubdir ? '../frontend/crowl-ui.css' : 'frontend/crowl-ui.css';
    }
    document.head.appendChild(link);
  }

  // ---------- Toast 系统 ----------
  const TOAST_ICONS = {
    info: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="6.5"/><line x1="8" y1="7" x2="8" y2="11"/><circle cx="8" cy="4.5" r="0.5" fill="currentColor"/></svg>',
    success: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="6.5"/><polyline points="5.5 8 7.5 10 10.5 6"/></svg>',
    warning: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M8 1.5l6.5 11.5h-13L8 1.5z"/><line x1="8" y1="6" x2="8" y2="9.5"/><circle cx="8" cy="12" r="0.5" fill="currentColor"/></svg>',
    error: '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="6.5"/><line x1="5.5" y1="5.5" x2="10.5" y2="10.5"/><line x1="10.5" y1="5.5" x2="5.5" y2="10.5"/></svg>'
  };

  let toastContainer = null;
  function getToastContainer() {
    if (!toastContainer || !document.body.contains(toastContainer)) {
      toastContainer = document.createElement('div');
      toastContainer.className = 'crowl-toast-container';
      document.body.appendChild(toastContainer);
    }
    return toastContainer;
  }

  /**
   * 显示 Toast 通知
   * @param {string} message - 消息内容
   * @param {string} [type=info] - 类型：info/success/warning/error
   * @param {object} [opts] - 选项：{ duration=3000, closable=true, progress=true }
   */
  function crowlToast(message, type, opts) {
    type = type || 'info';
    opts = opts || {};
    const duration = opts.duration != null ? opts.duration : 3200;
    const closable = opts.closable !== false;
    const progress = opts.progress !== false && duration > 0;

    const container = getToastContainer();
    const toast = document.createElement('div');
    toast.className = 'crowl-toast crowl-toast-' + type;
    toast.setAttribute('role', 'status');

    const icon = document.createElement('div');
    icon.className = 'crowl-toast-icon';
    icon.innerHTML = TOAST_ICONS[type] || TOAST_ICONS.info;

    const content = document.createElement('div');
    content.className = 'crowl-toast-content';
    content.textContent = String(message);

    toast.appendChild(icon);
    toast.appendChild(content);

    let closeTimer = null;
    let progressEl = null;
    let removed = false;

    function remove(animate) {
      if (removed) return;
      removed = true;
      if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; }
      if (animate) {
        toast.classList.add('crowl-toast-leaving');
        setTimeout(() => {
          if (toast.parentNode) toast.parentNode.removeChild(toast);
          // 容器空则移除
          if (container.childNodes.length === 0 && container.parentNode) {
            container.parentNode.removeChild(container);
            toastContainer = null;
          }
        }, 180);
      } else {
        if (toast.parentNode) toast.parentNode.removeChild(toast);
      }
    }

    if (closable) {
      const closeBtn = document.createElement('div');
      closeBtn.className = 'crowl-toast-close';
      closeBtn.innerHTML = '<svg viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"><path d="M2 2l6 6M8 2l-6 6"/></svg>';
      closeBtn.addEventListener('click', () => remove(true));
      toast.appendChild(closeBtn);
    }

    if (progress) {
      progressEl = document.createElement('div');
      progressEl.className = 'crowl-toast-progress';
      progressEl.style.animationDuration = duration + 'ms';
      toast.appendChild(progressEl);
    }

    container.appendChild(toast);

    if (duration > 0) {
      closeTimer = setTimeout(() => remove(true), duration);
    }

    // 悬停时暂停进度条
    toast.addEventListener('mouseenter', () => {
      if (progressEl) progressEl.style.animationPlayState = 'paused';
      if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; }
    });
    toast.addEventListener('mouseleave', () => {
      if (progressEl) progressEl.style.animationPlayState = 'running';
      if (duration > 0 && !removed) {
        closeTimer = setTimeout(() => remove(true), 800);
      }
    });

    return { close: () => remove(true) };
  }

  // ---------- 模态对话框 ----------
  function createModal(opts) {
    return new Promise((resolve) => {
      const overlay = document.createElement('div');
      overlay.className = 'crowl-modal-overlay';

      const modal = document.createElement('div');
      modal.className = 'crowl-modal' + (opts.compact ? ' crowl-modal-compact' : '') +
        (opts.tone ? ' crowl-modal-' + opts.tone : '');

      // Header
      const header = document.createElement('div');
      header.className = 'crowl-modal-header';
      const title = document.createElement('div');
      title.className = 'crowl-modal-title';
      title.textContent = opts.title || '提示';
      const closeX = document.createElement('div');
      closeX.className = 'crowl-modal-close';
      closeX.innerHTML = '<svg viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"><path d="M2 2l6 6M8 2l-6 6"/></svg>';
      header.appendChild(title);
      header.appendChild(closeX);
      modal.appendChild(header);

      // Body
      const body = document.createElement('div');
      body.className = 'crowl-modal-body';
      if (opts.iconHtml) {
        const iconRow = document.createElement('div');
        iconRow.className = 'crowl-modal-icon';
        iconRow.innerHTML = opts.iconHtml + '<span>' + escapeHtml(opts.message || '') + '</span>';
        body.appendChild(iconRow);
      } else if (opts.message) {
        const p = document.createElement('p');
        p.textContent = opts.message;
        body.appendChild(p);
      }
      if (opts.html) {
        const div = document.createElement('div');
        div.innerHTML = opts.html;
        body.appendChild(div);
      }
      if (opts.detail) {
        const detail = document.createElement('div');
        detail.style.marginTop = '8px';
        detail.style.fontSize = '12px';
        detail.style.color = 'var(--text-tertiary)';
        detail.style.whiteSpace = 'pre-wrap';
        detail.textContent = opts.detail;
        body.appendChild(detail);
      }
      modal.appendChild(body);

      // Footer
      const footer = document.createElement('div');
      footer.className = 'crowl-modal-footer';
      const buttons = opts.buttons || [
        { text: '确定', value: true, primary: true, tone: 'primary' }
      ];
      buttons.forEach(btn => {
        const b = document.createElement('button');
        b.className = 'btn ' + (btn.primary ? 'btn-primary' :
                              btn.tone === 'danger' ? 'btn-danger' : 'btn-secondary');
        b.textContent = btn.text;
        b.addEventListener('click', () => {
          cleanup();
          resolve(btn.value);
        });
        footer.appendChild(b);
      });
      modal.appendChild(footer);

      // 关闭逻辑
      function cleanup() {
        document.removeEventListener('keydown', onKey);
        if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
      }
      function close(value) {
        cleanup();
        resolve(value);
      }
      closeX.addEventListener('click', () => close(opts.dismissValue != null ? opts.dismissValue : null));
      overlay.addEventListener('click', (e) => {
        if (e.target === overlay && opts.dismissOnOverlay !== false) {
          close(opts.dismissValue != null ? opts.dismissValue : null);
        }
      });

      function onKey(e) {
        if (e.key === 'Escape') {
          e.preventDefault();
          e.stopPropagation();
          close(opts.dismissValue != null ? opts.dismissValue : null);
        } else if (e.key === 'Enter' && opts.enterConfirm) {
          e.preventDefault();
          e.stopPropagation();
          const primary = buttons.find(b => b.primary);
          close(primary ? primary.value : (buttons[0] ? buttons[0].value : true));
        }
      }
      document.addEventListener('keydown', onKey);

      overlay.appendChild(modal);
      document.body.appendChild(overlay);

      // 自动聚焦主按钮
      setTimeout(() => {
        const primaryBtn = footer.querySelector('.btn-primary');
        if (primaryBtn) primaryBtn.focus();
      }, 50);
    });
  }

  /**
   * 确认对话框（Promise）
   * @param {object|string} opts - 字符串或 { title, message, detail, confirmText, cancelText, tone }
   * @returns {Promise<boolean>}
   */
  function crowlConfirm(opts) {
    if (typeof opts === 'string') opts = { message: opts };
    const tone = opts.tone || 'warning';
    const iconMap = {
      warning: '<svg viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M11 2L20 19H2L11 2z"/><line x1="11" y1="9" x2="11" y2="13"/><circle cx="11" cy="16.5" r="0.7" fill="currentColor"/></svg>',
      danger: '<svg viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="9"/><line x1="7.5" y1="7.5" x2="14.5" y2="14.5"/><line x1="14.5" y1="7.5" x2="7.5" y2="14.5"/></svg>',
      info: '<svg viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="9"/><line x1="11" y1="10" x2="11" y2="15"/><circle cx="11" cy="7" r="0.7" fill="currentColor"/></svg>'
    };
    return createModal({
      compact: true,
      tone: tone,
      title: opts.title || '确认操作',
      message: opts.message,
      detail: opts.detail,
      iconHtml: iconMap[tone] || iconMap.warning,
      buttons: [
        { text: opts.cancelText || '取消', value: false, tone: 'secondary' },
        { text: opts.confirmText || '确定', value: true, primary: true, tone: tone === 'danger' ? 'danger' : 'primary' }
      ],
      enterConfirm: true,
      dismissValue: false
    });
  }

  /**
   * 提示对话框（Promise）
   */
  function crowlAlert(opts) {
    if (typeof opts === 'string') opts = { message: opts };
    return createModal({
      compact: true,
      tone: 'info',
      title: opts.title || '提示',
      message: opts.message,
      detail: opts.detail,
      iconHtml: '<svg viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="9"/><line x1="11" y1="10" x2="11" y2="15"/><circle cx="11" cy="7" r="0.7" fill="currentColor"/></svg>',
      buttons: [
        { text: opts.buttonText || '知道了', value: true, primary: true }
      ],
      enterConfirm: true,
      dismissValue: true
    });
  }

  // ---------- 加载遮罩 ----------
  /**
   * 显示加载遮罩
   * @param {string} text - 主文本
   * @param {string} [subtext] - 副文本
   * @returns {function} close() 关闭函数；close.setText(text) 更新文本
   */
  function crowlLoading(text, subtext) {
    const overlay = document.createElement('div');
    overlay.className = 'crowl-loading-overlay';

    const spinner = document.createElement('div');
    spinner.className = 'crowl-loading-spinner';

    const textEl = document.createElement('div');
    textEl.className = 'crowl-loading-text';
    textEl.textContent = text || '处理中...';

    overlay.appendChild(spinner);
    overlay.appendChild(textEl);

    if (subtext) {
      const subEl = document.createElement('div');
      subEl.className = 'crowl-loading-subtext';
      subEl.textContent = subtext;
      overlay.appendChild(subEl);
    }

    document.body.appendChild(overlay);

    function close() {
      if (overlay.parentNode) {
        overlay.style.transition = 'opacity 0.15s ease';
        overlay.style.opacity = '0';
        setTimeout(() => {
          if (overlay.parentNode) overlay.parentNode.removeChild(overlay);
        }, 150);
      }
    }
    close.setText = function (t, st) {
      if (t) textEl.textContent = t;
      const sub = overlay.querySelector('.crowl-loading-subtext');
      if (st) {
        if (!sub) {
          const s = document.createElement('div');
          s.className = 'crowl-loading-subtext';
          s.textContent = st;
          overlay.appendChild(s);
        } else {
          sub.textContent = st;
        }
      }
    };
    return close;
  }

  // ---------- 帮助/关于 ----------
  /**
   * 显示帮助/关于面板
   * @param {object} opts
   *   - title: 标题
   *   - sections: [{ title, body(html), shortcuts: [{action, keys}] }]
   *   - about: { name, version, description, author, links: [{text, url}] }
   */
  function crowlHelp(opts) {
    let html = '';
    if (opts.about) {
      const a = opts.about;
      html += '<div class="crowl-help-section">';
      html += '<div class="crowl-help-section-title">关于</div>';
      html += '<p><strong>' + escapeHtml(a.name || '') + '</strong>';
      if (a.version) html += ' <span style="color:var(--text-tertiary)">v' + escapeHtml(a.version) + '</span>';
      html += '</p>';
      if (a.description) html += '<p style="color:var(--text-secondary)">' + escapeHtml(a.description) + '</p>';
      if (a.author) html += '<p style="color:var(--text-tertiary);font-size:11px">作者：' + escapeHtml(a.author) + '</p>';
      if (a.links && a.links.length) {
        html += '<p style="margin-top:6px">';
        a.links.forEach(l => {
          html += '<a href="' + escapeHtml(l.url) + '" target="_blank" style="margin-right:10px">' + escapeHtml(l.text) + '</a>';
        });
        html += '</p>';
      }
      html += '</div>';
    }
    if (opts.sections) {
      opts.sections.forEach(s => {
        html += '<div class="crowl-help-section">';
        html += '<div class="crowl-help-section-title">' + escapeHtml(s.title || '') + '</div>';
        if (s.body) html += '<div>' + s.body + '</div>';
        if (s.shortcuts && s.shortcuts.length) {
          html += '<div class="crowl-help-shortcut-list">';
          s.shortcuts.forEach(sc => {
            html += '<div class="crowl-help-action">' + escapeHtml(sc.action) + '</div>';
            html += '<div class="crowl-help-keys">' + (sc.keysHtml || escapeHtml(sc.keys || '')) + '</div>';
          });
          html += '</div>';
        }
        html += '</div>';
      });
    }
    return createModal({
      title: opts.title || '帮助',
      html: html,
      buttons: [
        { text: '关闭', value: true, primary: true }
      ],
      dismissValue: true
    });
  }

  // ---------- 帮助内容注册 + FAB 按钮 ----------
  let registeredHelp = null;
  function crowlRegisterHelp(opts) {
    registeredHelp = opts;
    // 等 DOM 就绪后注入 FAB
    function inject() {
      if (document.getElementById('crowl-fab-help')) return;
      const fab = document.createElement('div');
      fab.id = 'crowl-fab-help';
      fab.className = 'crowl-fab-help';
      fab.title = '帮助 (F1)';
      fab.textContent = '?';
      fab.addEventListener('click', () => {
        crowlHelp(registeredHelp);
      });
      document.body.appendChild(fab);
    }
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', inject);
    } else {
      inject();
    }
    // F1 快捷键
    document.addEventListener('keydown', (e) => {
      if (e.key === 'F1') {
        e.preventDefault();
        crowlHelp(registeredHelp);
      }
    });
  }

  // ---------- 工具函数 ----------
  function escapeHtml(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // ---------- 兼容性别名 ----------
  // 若页面已定义 showToast/showConfirm 等，不覆盖
  function defineIfAbsent(name, fn) {
    if (typeof window[name] === 'undefined') {
      window[name] = fn;
    }
  }

  // ---------- 初始化 ----------
  function init() {
    injectStyles();
    // 权威 API
    window.crowlToast = crowlToast;
    window.crowlConfirm = crowlConfirm;
    window.crowlAlert = crowlAlert;
    window.crowlLoading = crowlLoading;
    window.crowlHelp = crowlHelp;
    window.crowlRegisterHelp = crowlRegisterHelp;
    // 兼容别名（仅当未定义时）
    defineIfAbsent('showToast', crowlToast);
    defineIfAbsent('showConfirm', crowlConfirm);
    defineIfAbsent('showAlert', crowlAlert);
    defineIfAbsent('showLoading', crowlLoading);
    defineIfAbsent('showHelp', crowlHelp);

    // 捕获未处理 Promise 错误，统一弹 toast
    window.addEventListener('unhandledrejection', (e) => {
      const reason = e && e.reason;
      const msg = (reason && (reason.message || reason.toString && reason.toString())) || '未知错误';
      console.error('[CrowlUI] 未捕获的 Promise 错误:', reason);
      crowlToast('发生未预期错误：' + msg, 'error', { duration: 6000 });
    });
    // 捕获运行时错误
    window.addEventListener('error', (e) => {
      if (e && e.error) {
        console.error('[CrowlUI] 运行时错误:', e.error);
        crowlToast('运行时错误：' + (e.error.message || '未知'), 'error', { duration: 6000 });
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
