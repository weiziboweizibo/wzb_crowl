/**
 * Crowl 全局字号缩放控制器
 *
 * 功能：
 *   - 从 localStorage 读取用户设置的 --font-scale 值（0.75 ~ 1.50）
 *   - 在页面加载时立即注入 :root style，避免字号闪烁（FOUC）
 *   - 提供全局 API 供设置页面调用：window.crowlFontScale.set(value)
 *   - 监听 storage 事件，实现跨窗口实时同步
 *
 * 用法：
 *   1. 在所有 HTML 页面的 <head> 中引入此文件（尽可能靠前）
 *   2. CSS 中使用 calc(Npx * var(--font-scale)) 定义 font-size
 *   3. settings.html 中通过滑块调用 crowlFontScale.set(value) 修改字号
 */

(function () {
  'use strict';

  var STORAGE_KEY = 'crowl_font_scale';
  var MIN_SCALE = 0.75;
  var MAX_SCALE = 1.50;
  var DEFAULT_SCALE = 1.0;

  /** 读取 localStorage 中的缩放值，带边界保护 */
  function readScale() {
    try {
      var raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return DEFAULT_SCALE;
      var val = parseFloat(raw);
      if (isNaN(val)) return DEFAULT_SCALE;
      return Math.max(MIN_SCALE, Math.min(MAX_SCALE, val));
    } catch (e) {
      return DEFAULT_SCALE;
    }
  }

  /** 将缩放值注入 :root CSS 变量 */
  function applyScale(scale) {
    var root = document.documentElement;
    root.style.setProperty('--font-scale', scale.toFixed(4));
  }

  /** 立即应用（在 DOMContentLoaded 之前调用，避免闪烁） */
  var currentScale = readScale();
  applyScale(currentScale);

  /** 公开 API */
  window.crowlFontScale = {
    /** 设置新的缩放值并持久化 */
    set: function (value) {
      var scale = Math.max(MIN_SCALE, Math.min(MAX_SCALE, parseFloat(value) || DEFAULT_SCALE));
      applyScale(scale);
      try {
        localStorage.setItem(STORAGE_KEY, scale.toFixed(4));
      } catch (e) {
        console.warn('[font-scale] 持久化失败:', e.message);
      }
      // 通知其他监听者（同窗口内）
      window.dispatchEvent(new CustomEvent('crowl-font-scale-change', { detail: { scale: scale } }));
      return scale;
    },

    /** 获取当前缩放值 */
    get: function () {
      return readScale();
    },

    /** 获取允许的范围 */
    range: function () {
      return { min: MIN_SCALE, max: MAX_SCALE, default: DEFAULT_SCALE };
    }
  };

  /** 跨窗口同步：监听 storage 事件 */
  window.addEventListener('storage', function (e) {
    if (e.key === STORAGE_KEY && e.newValue) {
      var scale = parseFloat(e.newValue);
      if (!isNaN(scale)) {
        applyScale(scale);
        window.dispatchEvent(new CustomEvent('crowl-font-scale-change', { detail: { scale: scale } }));
      }
    }
  });
})();
