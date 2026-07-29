/* ============================================================
 * Crowl - 全局点击音效（超低延迟版）
 * 音效文件：assets/click_button.ogg
 * 规则：
 *   1. 指针按下（pointerdown）时播放一次；
 *   2. 指针松开（pointerup）时若与按下间隔 >= 500ms 再播放一次；
 *   3. 若按下与松开间隔 < 500ms，则只在按下时播放一次，松开不再播放；
 *   4. 覆盖所有可交互元素：button、.btn、链接、开关、分段按钮、
 *      文件树节点、role="button"、具有 cursor:pointer 或 onclick 的元素等；
 *   5. 关闭按钮（.window-close、.titlebar-close、[data-close]）也播放音效；
 *   6. 使用事件委托自动捕获动态新增元素，无需 MutationObserver；
 *   7. 右键菜单弹出时（contextmenu 事件）也播放一次音效。
 *
 * 超低延迟实现：
 *   - 页面加载后立即初始化 Web Audio API AudioContext；
 *   - 优先使用 Node.js fs 读取本地音频文件，避免 file:// fetch 延迟；
 *   - 预解码并缓存 AudioBuffer，播放时直接创建 BufferSourceNode；
 *   - 首次 pointerdown 前若 AudioContext 处于 suspended，自动 resume；
 *   - 保留 <audio> 克隆作为终极降级方案。
 * ============================================================ */

(function () {
  'use strict';

  const SOUND_SRC = 'assets/click_button.ogg';
  const MIN_RELEASE_INTERVAL_MS = 500;
  const VOLUME = 0.45;

  // 预加载主音频对象（降级方案）
  const baseAudio = new Audio(SOUND_SRC);
  baseAudio.preload = 'auto';
  baseAudio.volume = VOLUME;

  // Web Audio API 低延迟缓存
  let audioCtx = null;
  let clickBuffer = null;
  let bufferReady = false;
  let bufferLoadPromise = null;
  let preloadStarted = false;

  // 暴露内部状态供调试/测试使用
  window.__clickSound = {
    get audioCtx() { return audioCtx; },
    get clickBuffer() { return clickBuffer; },
    get bufferReady() { return bufferReady; },
    get preloadStarted() { return preloadStarted; },
    play: playClickSound
  };

  function initAudioContext() {
    if (audioCtx) return;
    try {
      const AudioContextClass = window.AudioContext || window.webkitAudioContext;
      if (!AudioContextClass) return;
      audioCtx = new AudioContextClass();
    } catch (e) {
      console.warn('[click-sound] AudioContext 初始化失败:', e);
    }
  }

  // 尝试通过 Node.js fs 读取音频文件（Electron 环境最快最稳）
  function readAudioFileByFs() {
    return new Promise((resolve, reject) => {
      try {
        const nodeRequire = window.nodeRequire || (typeof require === 'function' ? require : null);
        if (typeof nodeRequire !== 'function') {
          reject(new Error('require unavailable'));
          return;
        }
        const fs = nodeRequire('fs');
        const path = nodeRequire('path');

        // 音频文件位于项目 legacy/assets/click_button.ogg
        // 当前脚本位于 legacy/frontend/click-sound.js
        // 优先使用 document.currentScript.src 推导，否则回退到 __dirname
        let candidates = [];
        if (document.currentScript && document.currentScript.src) {
          const scriptDir = path.dirname(document.currentScript.src.replace('file:///', ''));
          candidates.push(path.join(scriptDir, '..', 'assets', 'click_button.ogg'));
        }
        if (typeof __dirname !== 'undefined') {
          candidates.push(path.join(__dirname, '..', 'assets', 'click_button.ogg'));
          // 兼容某些打包场景：脚本位于 frontend/ 子目录
          candidates.push(path.join(__dirname, 'assets', 'click_button.ogg'));
        }
        // 基于页面路径兜底（支持 new_studio/co.html 等子目录页面）
        if (typeof window !== 'undefined' && window.location && window.location.href) {
          const pageDir = path.dirname(window.location.href.replace('file:///', ''));
          candidates.push(path.join(pageDir, '..', 'assets', 'click_button.ogg'));
          candidates.push(path.join(pageDir, 'assets', 'click_button.ogg'));
        }

        let filePath = null;
        for (const candidate of candidates) {
          if (fs.existsSync(candidate)) {
            filePath = candidate;
            break;
          }
        }

        if (!filePath) {
          reject(new Error('audio file not found, tried: ' + candidates.join('; ')));
          return;
        }

        const data = fs.readFileSync(filePath);
        resolve(data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength));
      } catch (e) {
        reject(e);
      }
    });
  }

  function decodeAudioData(arrayBuffer) {
    return new Promise((resolve, reject) => {
      if (!audioCtx) {
        reject(new Error('AudioContext not available'));
        return;
      }
      audioCtx.decodeAudioData(
        arrayBuffer,
        (buf) => resolve(buf),
        (err) => reject(err || new Error('decodeAudioData failed'))
      );
    });
  }

  function loadClickBuffer() {
    if (bufferReady && clickBuffer) return Promise.resolve(clickBuffer);
    if (bufferLoadPromise) return bufferLoadPromise;

    preloadStarted = true;
    bufferLoadPromise = new Promise((resolve, reject) => {
      initAudioContext();
      if (!audioCtx) {
        reject(new Error('AudioContext not available'));
        return;
      }

      // 优先使用 fs 读取，回退到 fetch
      readAudioFileByFs()
        .then((arrayBuf) => decodeAudioData(arrayBuf))
        .then((buf) => {
          clickBuffer = buf;
          bufferReady = true;
          resolve(buf);
        })
        .catch((err) => {
          console.warn('[click-sound] fs 读取音效失败，尝试 fetch:', err);
          fetch(SOUND_SRC, { mode: 'no-cors' })
            .then((r) => r.arrayBuffer())
            .then((arrayBuf) => decodeAudioData(arrayBuf))
            .then((buf) => {
              clickBuffer = buf;
              bufferReady = true;
              resolve(buf);
            })
            .catch((err2) => {
              console.warn('[click-sound] 预解码音效失败:', err2);
              reject(err2);
            });
        });
    });

    return bufferLoadPromise;
  }

  // 预加载入口：页面加载后尽早初始化
  function ensureReady() {
    if (!preloadStarted) {
      loadClickBuffer().catch(() => {});
    }
    if (audioCtx && audioCtx.state === 'suspended') {
      audioCtx.resume().catch(() => {});
    }
  }

  function playClickSound() {
    ensureReady();

    // 优先使用 Web Audio API 低延迟播放
    if (audioCtx && clickBuffer) {
      try {
        const source = audioCtx.createBufferSource();
        const gain = audioCtx.createGain();
        source.buffer = clickBuffer;
        gain.gain.value = VOLUME;
        source.connect(gain);
        gain.connect(audioCtx.destination);
        // 下一帧播放，确保 AudioContext 已恢复
        source.start(audioCtx.currentTime);
        return;
      } catch (e) {
        // 回退到 <audio>
      }
    }

    // 降级方案：克隆 <audio> 节点
    const sound = baseAudio.cloneNode();
    sound.volume = VOLUME;
    const playPromise = sound.play();
    if (playPromise && typeof playPromise.catch === 'function') {
      playPromise.catch(() => {
        // 浏览器自动播放策略或文件缺失时静默失败，不阻塞交互
      });
    }
  }

  // 记录每个指针按下目标最近一次 pointerdown 的时间戳
  const pressTimes = new WeakMap();

  // 明确触发音效的 CSS 选择器（白名单）
  const CLICKABLE_SELECTOR = [
    'button',
    '.btn',
    '[role="button"]',
    'input[type="submit"]',
    'input[type="button"]',
    'input[type="reset"]',
    'input[type="checkbox"]',
    'input[type="radio"]',
    'a[href]',
    '.switch-slider',
    '.seg-group label',
    '.tree-toggle',
    '.tree-file',
    '[onclick]',
    '[data-click-sound]',
    // 关闭按钮相关
    '.window-close',
    '.titlebar-close',
    '[data-close]',
    '[aria-label*="关闭"]',
    '[title*="关闭"]'
  ].join(', ');

  // 黑名单：即使命中选择器也不播放音效的特例
  const BLACKLIST_SELECTOR = [
    'input[type="text"]',
    'input[type="password"]',
    'input[type="number"]',
    'input[type="email"]',
    'input[type="url"]',
    'input[type="search"]',
    'input[type="date"]',
    'input[type="time"]',
    'input[type="datetime-local"]',
    'textarea',
    'select',
    '[contenteditable="true"]',
    '[data-no-click-sound]'
  ].join(', ');

  // 判断元素或其祖先是否为可交互元素
  function getClickableTarget(target) {
    if (!target || target.nodeType !== Node.ELEMENT_NODE) return null;

    // 黑名单优先：输入框、文本域等不播放音效
    if (target.closest(BLACKLIST_SELECTOR)) return null;

    // 白名单：明确匹配选择器的元素
    const explicit = target.closest(CLICKABLE_SELECTOR);
    if (explicit) return explicit;

    // 通用检测：计算样式 cursor === 'pointer'
    let el = target;
    let depth = 0;
    while (el && el.nodeType === Node.ELEMENT_NODE && depth < 10) {
      if (typeof getComputedStyle === 'function') {
        const style = getComputedStyle(el);
        if (style && style.cursor === 'pointer') return el;
      }
      el = el.parentElement;
      depth++;
    }

    return null;
  }

  function onPointerDown(event) {
    if (event.button !== 0 && event.button !== undefined) return; // 仅响应主键
    const target = getClickableTarget(event.target);
    if (!target) return;

    pressTimes.set(target, Date.now());
    playClickSound();
  }

  function onPointerUp(event) {
    if (event.button !== 0 && event.button !== undefined) return;
    const target = getClickableTarget(event.target);
    if (!target) return;

    const pressTime = pressTimes.get(target);
    pressTimes.delete(target);

    if (!pressTime) return;
    if (Date.now() - pressTime >= MIN_RELEASE_INTERVAL_MS) {
      playClickSound();
    }
  }

  function onPointerLeave(event) {
    const target = getClickableTarget(event.target);
    if (!target) return;
    pressTimes.delete(target);
  }

  // 右键菜单弹出时播放音效
  function onContextMenu() {
    playClickSound();
  }

  function init() {
    // 尽早初始化音频上下文并预解码
    loadClickBuffer().catch(() => {});

    // 使用捕获阶段事件委托，自动覆盖动态新增元素及内部子元素
    document.addEventListener('pointerdown', onPointerDown, true);
    document.addEventListener('pointerup', onPointerUp, true);
    document.addEventListener('pointerleave', onPointerLeave, true);
    document.addEventListener('contextmenu', onContextMenu, true);

    // 监听主进程的播放请求
    try {
      const nodeRequire = window.nodeRequire || (typeof require === 'function' ? require : null);
      if (typeof nodeRequire === 'function') {
        const { ipcRenderer } = nodeRequire('electron');
        ipcRenderer.on('play-click-sound', () => {
          playClickSound();
        });
      }
    } catch (e) {
      // 非 Electron 环境或 require 不可用时静默忽略
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
