/* ============================================================
 * Crowl - 网盘前端逻辑（增强版 v2）
 *
 * 功能：
 *   1. 通过 IPC 调用主进程的 cloud_drive Python runner
 *   2. 支持拖拽上传 + 文件选择
 *   3. 任务化上传/下载：暂停/恢复/停止/删除/重试/断点续传
 *   4. 实时显示：进度、逻辑/物理速度、剩余时间、瓶颈（压缩/网络）
 *   5. 任务跨窗口持久化：关闭网盘窗口任务继续，重开仍显示
 *   6. 文件列表 / 删除 / 重命名 / 下载
 *   7. 服务器健康检查 + 状态显示
 *   8. 所有交互元素带点击音效（由 click-sound.js 自动处理）
 *
 * IPC 协议：
 *   invoke('cloud-drive:list')                                → {files, quota, count}
 *   invoke('cloud-drive:upload', filePath, filename)         → {task_id}
 *   invoke('cloud-drive:download', fileId, destDir, filename) → {task_id}
 *   invoke('cloud-drive:delete', fileId)                      → {deleted, id}
 *   invoke('cloud-drive:rename', fileId, newName)             → {result}
 *   invoke('cloud-drive:health')                              → {status, ...}
 *   invoke('cloud-drive:task-list')                          → {tasks: [...]}
 *   invoke('cloud-drive:task-pause', taskId)                 → {ok}
 *   invoke('cloud-drive:task-resume', taskId)                → {ok}
 *   invoke('cloud-drive:task-stop', taskId)                  → {ok}
 *   invoke('cloud-drive:task-delete', taskId)                → {ok}
 *   invoke('cloud-drive:task-retry', taskId)                 → {ok}
 *   on('cloud-drive:task-update', (e, task) => ...)          // 任务进度/状态变更
 * ============================================================ */

(function () {
  'use strict';

  // 尝试获取 Electron IPC
  let ipcRenderer = null;
  try {
    if (typeof require === 'function') {
      ipcRenderer = require('electron').ipcRenderer;
    }
  } catch (e) {
    console.warn('[cloud_drive] 非 Electron 环境，IPC 不可用');
  }

  // ============ DOM 元素引用 ============
  const $ = (id) => document.getElementById(id);
  const els = {
    serverPill: $('server-pill'),
    serverPillText: $('server-pill-text'),
    refreshBtn: $('refresh-btn'),
    clearBtn: $('clear-btn'),
    uploadBtn: $('upload-btn'),
    uploadZone: $('upload-zone'),
    fileInput: $('file-input'),
    fileList: $('file-list'),
    fileCount: $('file-count'),
    emptyState: $('empty-state'),
    taskPanel: $('task-panel'),
    quotaInfo: $('quota-info'),
    serverInfo: $('server-info'),
    toastContainer: $('toast-container'),
  };

  // ============ 状态 ============
  let state = {
    files: [],
    quota: null,
    healthOk: false,
    tasks: new Map(),       // task_id → task（来自主进程）
    selectedFileId: null,
  };

  // 速度跟踪（每任务一个滑动窗口）
  // task_id → { samples: [{ts, logical, physical}], speed: {logical, physical, remainingTime, bottleneck} }
  let speedTrackers = new Map();

  // ============ 工具函数 ============

  // 获取文件在磁盘上的真实路径（兼容 Electron 新旧 API）
  function getFilePath(file) {
    if (!file) return '';
    try {
      // Electron 32+ 推荐用法
      const electron = require('electron');
      if (electron.webUtils && typeof electron.webUtils.getPathForFile === 'function') {
        return electron.webUtils.getPathForFile(file);
      }
    } catch (e) {
      // ignore
    }
    return file.path || file.name || '';
  }

  function formatBytes(bytes) {
    if (!bytes || bytes < 0) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    let i = 0;
    let v = bytes;
    while (v >= 1024 && i < units.length - 1) {
      v /= 1024;
      i++;
    }
    return `${v.toFixed(i === 0 ? 0 : 2)} ${units[i]}`;
  }

  function formatSpeed(bytesPerSec) {
    if (!bytesPerSec || bytesPerSec < 0) return '0 B/s';
    return formatBytes(bytesPerSec) + '/s';
  }

  function formatDuration(seconds) {
    if (!seconds || seconds < 0 || !isFinite(seconds)) return '--';
    if (seconds < 60) return `${Math.ceil(seconds)}秒`;
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    if (m < 60) return `${m}:${s.toString().padStart(2, '0')}`;
    const h = Math.floor(m / 60);
    const mm = m % 60;
    return `${h}:${mm.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
  }

  function formatDate(ts) {
    if (!ts) return '--';
    const d = new Date(ts * 1000);
    const now = new Date();
    const diff = (now - d) / 1000;
    if (diff < 60) return '刚刚';
    if (diff < 3600) return `${Math.floor(diff / 60)} 分钟前`;
    if (diff < 86400) return `${Math.floor(diff / 3600)} 小时前`;
    if (diff < 2592000) return `${Math.floor(diff / 86400)} 天前`;
    return d.toLocaleDateString('zh-CN');
  }

  function fileIconSvg(filename) {
    const ext = (filename.split('.').pop() || '').toLowerCase();
    let path = '';
    if (['jpg', 'jpeg', 'png', 'gif', 'bmp', 'webp', 'svg'].includes(ext)) {
      path = '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/>';
    } else if (['mp4', 'mkv', 'avi', 'mov', 'webm'].includes(ext)) {
      path = '<rect x="3" y="3" width="18" height="18" rx="2"/><polygon points="10 8 16 12 10 16"/>';
    } else if (['mp3', 'wav', 'flac', 'ogg', 'm4a'].includes(ext)) {
      path = '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>';
    } else if (['zip', 'tar', 'gz', '7z', 'rar'].includes(ext)) {
      path = '<path d="M4 4h16v16H4z"/><path d="M4 8h16M8 4v4M12 4v4M16 4v4"/>';
    } else if (['txt', 'md', 'log'].includes(ext)) {
      path = '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="16" y2="17"/>';
    } else if (filename.endsWith('.tar')) {
      path = '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/>';
    } else {
      path = '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>';
    }
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`;
  }

  function escapeHtml(s) {
    if (s == null) return '';
    return String(s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // ============ Toast 通知 ============

  function showToast(message, type = 'info', duration = 3500) {
    const icons = {
      success: '<svg viewBox="0 0 16 16" fill="none"><path d="M3 8l3.5 3.5L13 4" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>',
      error: '<svg viewBox="0 0 16 16" fill="none"><path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>',
      warning: '<svg viewBox="0 0 16 16" fill="none"><path d="M8 2L1.5 13h13L8 2z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><path d="M8 7v3M8 12v0.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
      info: '<svg viewBox="0 0 16 16" fill="none"><circle cx="8" cy="8" r="7" stroke="currentColor" stroke-width="1.5"/><path d="M8 7v4M8 5v0.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
    };
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `<span class="toast-icon">${icons[type] || icons.info}</span><span class="toast-text">${escapeHtml(message)}</span>`;
    els.toastContainer.appendChild(toast);
    setTimeout(() => {
      toast.classList.add('removing');
      setTimeout(() => {
        if (toast.parentNode) toast.parentNode.removeChild(toast);
      }, 200);
    }, duration);
  }

  // ============ 速度跟踪 ============

  function updateSpeedTracker(task) {
    const p = task.progress || {};
    if (!p.ts) return;
    let tracker = speedTrackers.get(task.id);
    if (!tracker) {
      tracker = { samples: [], speed: null };
      speedTrackers.set(task.id, tracker);
    }
    // 添加采样点
    tracker.samples.push({
      ts: p.ts,
      logical: p.logical_bytes || 0,
      physical: p.physical_bytes || 0,
      cpu_avg: p.cpu_avg || 0,
      phase: p.phase || task.type,
    });
    // 保留最近 10 个采样点（~2 秒）
    if (tracker.samples.length > 10) tracker.samples.shift();
    // 计算速度
    if (tracker.samples.length >= 2) {
      const first = tracker.samples[0];
      const last = tracker.samples[tracker.samples.length - 1];
      const dt = (last.ts - first.ts) / 1000;
      if (dt > 0) {
        const logicalSpeed = Math.max(0, (last.logical - first.logical) / dt);
        const physicalSpeed = Math.max(0, (last.physical - first.physical) / dt);
        const remainingBytes = (p.logical_total || 0) - (p.logical_bytes || 0);
        const remainingTime = logicalSpeed > 0 ? remainingBytes / logicalSpeed : 0;
        // 瓶颈判定：cpu_avg 是多核百分比（800% = 8 核满载）
        const cpuCount = navigator.hardwareConcurrency || 4;
        const cpuMax = cpuCount * 100;
        const cpuRatio = (p.cpu_avg || 0) / cpuMax;
        let bottleneck = 'none';
        if (task.type === 'upload') {
          // 上传：zstd-15 实时压缩 + 上传
          // cpu 高 → 压缩瓶颈；cpu 低但速度慢 → 网络瓶颈
          if (cpuRatio > 0.5) bottleneck = 'compression';
          else if (physicalSpeed > 0) bottleneck = 'network';
        } else {
          // 下载：分阶段
          if (last.phase === 'decompressing') {
            bottleneck = cpuRatio > 0.5 ? 'compression' : 'disk';
          } else {
            bottleneck = 'network';
          }
        }
        tracker.speed = {
          logical: logicalSpeed,
          physical: physicalSpeed,
          remainingTime,
          bottleneck,
        };
      }
    }
  }

  function getSpeedInfo(taskId) {
    return speedTrackers.get(taskId) || { samples: [], speed: null };
  }

  // ============ 任务面板渲染 ============

  function renderTaskPanel() {
    const tasks = Array.from(state.tasks.values());
    if (tasks.length === 0) {
      els.taskPanel.classList.add('hidden');
      els.taskPanel.innerHTML = '';
      return;
    }
    els.taskPanel.classList.remove('hidden');

    // 按 started_at 倒序
    tasks.sort((a, b) => (b.started_at || 0) - (a.started_at || 0));

    // 同步 DOM：移除不存在的任务项，更新/创建存在的
    const existingIds = new Set(Array.from(els.taskPanel.children)
      .map(el => el.getAttribute('data-task-id'))
      .filter(Boolean));
    const newIds = new Set(tasks.map(t => t.id));

    // 移除已不存在的
    for (const id of existingIds) {
      if (!newIds.has(id)) {
        const el = els.taskPanel.querySelector(`[data-task-id="${CSS.escape(id)}"]`);
        if (el) el.remove();
      }
    }

    // 更新或创建
    for (const task of tasks) {
      let item = els.taskPanel.querySelector(`[data-task-id="${CSS.escape(task.id)}"]`);
      if (!item) {
        item = createTaskItem(task);
        els.taskPanel.appendChild(item);
      }
      updateTaskItem(item, task);
    }
  }

  function createTaskItem(task) {
    const item = document.createElement('div');
    item.className = 'task-item';
    item.setAttribute('data-task-id', task.id);
    item.innerHTML = `
      <div class="task-header">
        <span class="task-title">
          <span class="task-type-icon"></span>
          <span class="task-filename"></span>
          <span class="task-type-badge"></span>
          <span class="task-status-badge"></span>
        </span>
        <div class="task-actions"></div>
      </div>
      <div class="task-stats">
        <span class="task-stat task-logical-speed"></span>
        <span class="task-stat task-physical-speed"></span>
        <span class="task-stat task-remaining"></span>
        <span class="task-stat task-bottleneck"></span>
      </div>
      <div class="task-progress">
        <div class="task-progress-bar">
          <div class="task-progress-fill" style="width: 0%"></div>
        </div>
        <span class="task-progress-text"></span>
      </div>
      <div class="task-error" style="display:none"></div>
    `;
    return item;
  }

  function updateTaskItem(item, task) {
    const p = task.progress || {};
    const isUpload = task.type === 'upload';
    const speedInfo = getSpeedInfo(task.id);
    const speed = speedInfo.speed || {};

    // 类型图标
    const typeIcon = item.querySelector('.task-type-icon');
    typeIcon.innerHTML = isUpload
      ? '<svg viewBox="0 0 16 16" fill="none"><path d="M8 11V3M4 7l4-4 4 4M3 13h10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
      : '<svg viewBox="0 0 16 16" fill="none"><path d="M8 1v10M4 7l4 4 4-4M2 14h12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    typeIcon.className = `task-type-icon ${isUpload ? 'upload' : 'download'}`;

    // 文件名
    item.querySelector('.task-filename').textContent = task.filename || task.id;

    // 类型徽章
    const typeBadge = item.querySelector('.task-type-badge');
    typeBadge.textContent = isUpload ? '上传' : '下载';
    typeBadge.className = `task-type-badge ${isUpload ? 'upload' : 'download'}`;

    // 状态徽章
    const statusBadge = item.querySelector('.task-status-badge');
    const statusText = {
      pending: '等待中', running: '运行中', paused: '已暂停',
      completed: '已完成', failed: '失败', stopped: '已停止',
    }[task.status] || task.status;
    statusBadge.textContent = statusText;
    statusBadge.className = `task-status-badge status-${task.status}`;

    // 控制按钮
    const actions = item.querySelector('.task-actions');
    let buttonsHtml = '';
    if (task.status === 'running') {
      buttonsHtml += makeBtn('pause-btn', '暂停',
        '<svg viewBox="0 0 16 16" fill="none"><rect x="4" y="3" width="3" height="10" stroke="currentColor" stroke-width="1.5"/><rect x="9" y="3" width="3" height="10" stroke="currentColor" stroke-width="1.5"/></svg>');
      buttonsHtml += makeBtn('stop-btn', '停止',
        '<svg viewBox="0 0 16 16" fill="none"><rect x="4" y="4" width="8" height="8" stroke="currentColor" stroke-width="1.5"/></svg>');
      buttonsHtml += makeBtn('delete-btn danger', '删除',
        '<svg viewBox="0 0 16 16" fill="none"><path d="M3 4h10M6 4V2h4v2M5 4l1 10h4l1-10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>');
    } else if (task.status === 'paused') {
      buttonsHtml += makeBtn('resume-btn', '恢复',
        '<svg viewBox="0 0 16 16" fill="none"><polygon points="4 3 13 8 4 13" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>');
      buttonsHtml += makeBtn('stop-btn', '停止',
        '<svg viewBox="0 0 16 16" fill="none"><rect x="4" y="4" width="8" height="8" stroke="currentColor" stroke-width="1.5"/></svg>');
      buttonsHtml += makeBtn('delete-btn danger', '删除',
        '<svg viewBox="0 0 16 16" fill="none"><path d="M3 4h10M6 4V2h4v2M5 4l1 10h4l1-10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>');
    } else if (task.status === 'failed' || task.status === 'stopped') {
      buttonsHtml += makeBtn('retry-btn', '重试',
        '<svg viewBox="0 0 16 16" fill="none"><path d="M14 8a6 6 0 1 1-1.76-4.24M14 2v3h-3" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/></svg>');
      buttonsHtml += makeBtn('delete-btn danger', '删除',
        '<svg viewBox="0 0 16 16" fill="none"><path d="M3 4h10M6 4V2h4v2M5 4l1 10h4l1-10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>');
    } else if (task.status === 'completed') {
      buttonsHtml += makeBtn('open-folder-btn', '打开目录',
        '<svg viewBox="0 0 16 16" fill="none"><path d="M2 4h4l2 2h6v8H2z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/></svg>');
      buttonsHtml += makeBtn('delete-btn danger', '清除',
        '<svg viewBox="0 0 16 16" fill="none"><path d="M3 4h10M6 4V2h4v2M5 4l1 10h4l1-10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>');
    }
    actions.innerHTML = buttonsHtml;

    // 进度条
    const pct = p.logical_total > 0
      ? Math.min(100, (p.logical_bytes / p.logical_total) * 100)
      : (p.physical_total > 0 ? Math.min(100, (p.physical_bytes / p.physical_total) * 100) : 0);
    const progressBar = item.querySelector('.task-progress-bar');
    const progressFill = item.querySelector('.task-progress-fill');
    progressBar.className = `task-progress-bar ${task.type} ${task.status === 'failed' ? 'error' : ''}`;
    progressFill.style.width = `${pct}%`;
    const progressText = item.querySelector('.task-progress-text');
    const bytesText = p.logical_total > 0
      ? `${formatBytes(p.logical_bytes)} / ${formatBytes(p.logical_total)}`
      : (p.physical_total > 0 ? `${formatBytes(p.physical_bytes)} / ${formatBytes(p.physical_total)}` : '--');
    progressText.textContent = `${pct.toFixed(1)}% · ${bytesText}`;

    // 速度 / 剩余时间 / 瓶颈（仅 running 状态显示）
    const logicalSpeedEl = item.querySelector('.task-logical-speed');
    const physicalSpeedEl = item.querySelector('.task-physical-speed');
    const remainingEl = item.querySelector('.task-remaining');
    const bottleneckEl = item.querySelector('.task-bottleneck');

    if (task.status === 'running') {
      logicalSpeedEl.innerHTML = `等效: <strong>${formatSpeed(speed.logical || 0)}</strong>`;
      physicalSpeedEl.innerHTML = `物理: <strong>${formatSpeed(speed.physical || 0)}</strong>`;
      remainingEl.innerHTML = `剩余: <strong>${formatDuration(speed.remainingTime || 0)}</strong>`;
      const bottleneckLabels = {
        compression: '瓶颈: <strong class="bottleneck-compression">压缩</strong>',
        network: '瓶颈: <strong class="bottleneck-network">网络</strong>',
        disk: '瓶颈: <strong class="bottleneck-disk">磁盘</strong>',
        none: '瓶颈: <strong class="bottleneck-none">--</strong>',
      };
      bottleneckEl.innerHTML = bottleneckLabels[speed.bottleneck] || bottleneckLabels.none;
    } else {
      logicalSpeedEl.innerHTML = '';
      physicalSpeedEl.innerHTML = '';
      remainingEl.innerHTML = '';
      bottleneckEl.innerHTML = '';
    }

    // 错误显示
    const errorEl = item.querySelector('.task-error');
    if (task.status === 'failed' && task.error) {
      errorEl.textContent = `错误: ${task.error}`;
      errorEl.style.display = 'block';
    } else if (task.note) {
      errorEl.textContent = task.note;
      errorEl.style.display = 'block';
    } else {
      errorEl.style.display = 'none';
    }
  }

  function makeBtn(cls, title, svg) {
    return `<button class="task-btn ${cls}" title="${escapeHtml(title)}">${svg}</button>`;
  }

  // ============ 文件列表渲染 ============

  function renderFileList() {
    const files = state.files;
    els.fileCount.textContent = `${files.length} 个文件`;

    if (files.length === 0) {
      els.fileList.innerHTML = '';
      els.emptyState.style.display = 'flex';
      return;
    }
    els.emptyState.style.display = 'none';

    const html = files.map(f => {
      const isTar = (f.filename || '').endsWith('.tar');
      const ratio = f.ratio || (f.raw_size > 0 ? f.compressed_size / f.raw_size : 0);
      const ratioPct = (ratio * 100).toFixed(1);
      const isSelected = state.selectedFileId === f.id;
      return `
        <div class="file-row ${isSelected ? 'selected' : ''}" data-id="${escapeHtml(f.id)}">
          <div class="file-icon">${fileIconSvg(f.filename || '')}</div>
          <div>
            <div class="file-name" title="${escapeHtml(f.filename)}">${escapeHtml(f.filename)}</div>
            <div class="file-meta">
              ${isTar ? '文件夹 · tar 打包 · ' : ''}SHA: ${escapeHtml((f.sha256 || '').slice(0, 12))}... · 压缩率 ${ratioPct}%
            </div>
          </div>
          <div class="file-cell size">${formatBytes(f.raw_size)}</div>
          <div class="file-cell">${formatBytes(f.compressed_size)}</div>
          <div class="file-cell date">${formatDate(f.upload_time)}</div>
          <div class="file-actions">
            <button class="action-btn download-btn" data-id="${escapeHtml(f.id)}" title="下载">
              <svg viewBox="0 0 16 16" fill="none">
                <path d="M8 1v10M4 7l4 4 4-4M2 14h12" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </button>
            <button class="action-btn rename-btn" data-id="${escapeHtml(f.id)}" title="重命名">
              <svg viewBox="0 0 16 16" fill="none">
                <path d="M11 2l3 3-9 9H2v-3l9-9z" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>
              </svg>
            </button>
            <button class="action-btn danger delete-btn" data-id="${escapeHtml(f.id)}" title="删除">
              <svg viewBox="0 0 16 16" fill="none">
                <path d="M3 4h10M6 4V2h4v2M5 4l1 10h4l1-10" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>
              </svg>
            </button>
          </div>
        </div>
      `;
    }).join('');

    els.fileList.innerHTML = html;
  }

  // ============ API 调用（IPC） ============

  async function refreshList() {
    if (!ipcRenderer) {
      showToast('Electron IPC 不可用', 'error');
      return;
    }
    els.refreshBtn.disabled = true;
    try {
      const result = await ipcRenderer.invoke('cloud-drive:list');
      if (result && result.files) {
        state.files = result.files;
        state.quota = result.quota;
        renderFileList();
        updateQuotaInfo();
        setServerStatus(true);
      } else {
        showToast('刷新失败：响应无效', 'error');
      }
    } catch (e) {
      showToast(`刷新失败: ${e.message}`, 'error');
      setServerStatus(false);
    } finally {
      els.refreshBtn.disabled = false;
    }
  }

  async function checkHealth() {
    if (!ipcRenderer) return;
    try {
      const result = await ipcRenderer.invoke('cloud-drive:health');
      if (result && result.status === 'ok') {
        setServerStatus(true, result);
        els.serverInfo.innerHTML = `服务器：<strong>${escapeHtml(result.server_host || 'XXX.XX.XX.XX')}:${result.server_port || 9000}</strong>`;
      } else {
        setServerStatus(false);
      }
    } catch (e) {
      setServerStatus(false, null, e.message);
    }
  }

  async function loadTasks() {
    if (!ipcRenderer) return;
    try {
      const result = await ipcRenderer.invoke('cloud-drive:task-list');
      state.tasks = new Map();
      for (const t of (result.tasks || [])) {
        state.tasks.set(t.id, t);
        updateSpeedTracker(t);
      }
      renderTaskPanel();
    } catch (e) {
      console.error('[cloud_drive] 加载任务列表失败:', e);
    }
  }

  async function uploadFile(filePath, filename) {
    if (!ipcRenderer) {
      showToast('Electron IPC 不可用', 'error');
      return;
    }
    try {
      const result = await ipcRenderer.invoke('cloud-drive:upload', filePath, filename);
      if (result && result.task_id) {
        showToast(`已开始上传: ${filename || filePath}`, 'info');
      } else {
        showToast(`上传失败: ${result.error || '未知错误'}`, 'error');
      }
    } catch (e) {
      showToast(`上传失败: ${e.message}`, 'error');
    }
  }

  async function downloadFile(fileId, filename) {
    if (!ipcRenderer) {
      showToast('Electron IPC 不可用', 'error');
      return;
    }
    // 选择保存目录
    const destDir = await ipcRenderer.invoke('cloud-drive:select-directory');
    if (!destDir || destDir.canceled || !destDir.path) return;

    try {
      const result = await ipcRenderer.invoke('cloud-drive:download', fileId, destDir.path, filename);
      if (result && result.task_id) {
        showToast(`已开始下载: ${filename || fileId}`, 'info');
      } else {
        showToast(`下载失败: ${result.error || '未知错误'}`, 'error');
      }
    } catch (e) {
      showToast(`下载失败: ${e.message}`, 'error');
    }
  }

  async function deleteFile(fileId, filename) {
    if (!ipcRenderer) return;
    if (!confirm(`确定删除文件 "${filename}" 吗？此操作不可恢复。`)) return;
    try {
      const result = await ipcRenderer.invoke('cloud-drive:delete', fileId);
      if (result && result.deleted) {
        showToast(`已删除: ${filename}`, 'success');
        await refreshList();
      } else {
        showToast('删除失败', 'error');
      }
    } catch (e) {
      showToast(`删除失败: ${e.message}`, 'error');
    }
  }

  async function renameFile(fileId, oldName) {
    if (!ipcRenderer) return;
    const newName = prompt('请输入新文件名：', oldName);
    if (!newName || newName === oldName) return;
    try {
      const result = await ipcRenderer.invoke('cloud-drive:rename', fileId, newName);
      if (result) {
        showToast(`已重命名为: ${newName}`, 'success');
        await refreshList();
      }
    } catch (e) {
      showToast(`重命名失败: ${e.message}`, 'error');
    }
  }

  async function clearAllCloudDrive() {
    if (!ipcRenderer) return;
    const msg =
      '确定要一键清空网盘吗？\n\n' +
      '此操作将：\n' +
      '1. 停止所有正在上传/下载的任务\n' +
      '2. 删除所有上传失败留下的本地缓存\n' +
      '3. 清空服务器上的所有网盘文件\n\n' +
      '此操作不可恢复，请确认。';
    if (!confirm(msg)) return;

    try {
      showToast('正在清空网盘，请稍候...', 'info', 5000);
      const result = await ipcRenderer.invoke('cloud-drive:clear-all');
      if (result && result.ok) {
        // 清空前端状态
        state.tasks.clear();
        speedTrackers.clear();
        els.taskPanel.innerHTML = '';
        els.taskPanel.classList.add('hidden');
        const serverDeleted = (result.server_result && result.server_result.deleted_count) || 0;
        const localCleared = (result.local_cleared && result.local_cleared.length) || 0;
        showToast(
          `网盘已清空：删除服务器文件 ${serverDeleted} 个，清理本地缓存 ${localCleared} 项`,
          'success'
        );
        await refreshList();
      } else {
        showToast(`清空失败: ${result && result.error ? result.error : '未知错误'}`, 'error');
      }
    } catch (e) {
      showToast(`清空失败: ${e.message}`, 'error');
    }
  }

  // ============ 任务控制 ============

  async function pauseTask(taskId) {
    try {
      const r = await ipcRenderer.invoke('cloud-drive:task-pause', taskId);
      if (!r.ok) showToast('暂停失败：任务可能不在运行状态', 'warning');
    } catch (e) {
      showToast(`暂停失败: ${e.message}`, 'error');
    }
  }

  async function resumeTask(taskId) {
    try {
      const r = await ipcRenderer.invoke('cloud-drive:task-resume', taskId);
      if (!r.ok) showToast('恢复失败：任务状态不支持', 'warning');
      else {
        // 清理速度跟踪
        speedTrackers.delete(taskId);
      }
    } catch (e) {
      showToast(`恢复失败: ${e.message}`, 'error');
    }
  }

  async function stopTask(taskId) {
    if (!confirm('确定停止此任务吗？停止后可通过重试重新开始。')) return;
    try {
      const r = await ipcRenderer.invoke('cloud-drive:task-stop', taskId);
      if (!r.ok) showToast('停止失败', 'warning');
    } catch (e) {
      showToast(`停止失败: ${e.message}`, 'error');
    }
  }

  async function deleteTask(taskId) {
    if (!confirm('确定删除此任务记录吗？如任务仍在运行将先停止。')) return;
    try {
      const r = await ipcRenderer.invoke('cloud-drive:task-delete', taskId);
      if (r.ok) {
        state.tasks.delete(taskId);
        speedTrackers.delete(taskId);
        renderTaskPanel();
      } else {
        showToast('删除失败', 'warning');
      }
    } catch (e) {
      showToast(`删除失败: ${e.message}`, 'error');
    }
  }

  async function retryTask(taskId) {
    try {
      const r = await ipcRenderer.invoke('cloud-drive:task-retry', taskId);
      if (!r.ok) showToast('重试失败：仅失败或已停止的任务可重试', 'warning');
      else {
        speedTrackers.delete(taskId);
      }
    } catch (e) {
      showToast(`重试失败: ${e.message}`, 'error');
    }
  }

  function openFolder(task) {
    if (!task || !task.result) return;
    // 下载结果有 path，上传结果没有本地路径
    if (task.type === 'download' && task.result.path) {
      // 用 shell 打开父目录
      try {
        const path = require('path');
        const dir = path.dirname(task.result.path);
        require('electron').shell.openPath(dir);
      } catch (e) {
        showToast(`打开目录失败: ${e.message}`, 'error');
      }
    } else if (task.type === 'upload') {
      showToast('上传任务无本地目录', 'info');
    }
  }

  // ============ UI 更新 ============

  function setServerStatus(online, healthInfo, errorMsg) {
    state.healthOk = online;
    if (online) {
      els.serverPill.classList.remove('offline');
      els.serverPill.classList.add('online');
      els.serverPill.querySelector('.status-dot').classList.remove('status-offline');
      els.serverPill.querySelector('.status-dot').classList.add('status-online');
      els.serverPillText.textContent = '已连接';
    } else {
      els.serverPill.classList.remove('online');
      els.serverPill.classList.add('offline');
      els.serverPill.querySelector('.status-dot').classList.remove('status-online');
      els.serverPill.querySelector('.status-dot').classList.add('status-offline');
      els.serverPillText.textContent = errorMsg ? `未连接: ${errorMsg.slice(0, 30)}` : '未连接';
    }
  }

  function updateQuotaInfo() {
    if (state.quota) {
      const total = state.quota.total_compressed_bytes || 0;
      const count = state.quota.file_count || 0;
      const ratio = state.quota.compression_ratio || 0;
      els.quotaInfo.innerHTML = `已用：<strong>${count} 文件 / ${formatBytes(total)}</strong> · 平均压缩率 ${(ratio * 100).toFixed(1)}%`;
    }
  }

  // ============ 事件绑定 ============

  function bindEvents() {
    // 刷新按钮
    els.refreshBtn.addEventListener('click', () => refreshList());

    // 清空网盘按钮
    els.clearBtn.addEventListener('click', () => clearAllCloudDrive());

    // 上传按钮 - 触发文件选择
    els.uploadBtn.addEventListener('click', () => {
      els.fileInput.click();
    });

    // 上传区点击 - 也触发文件选择
    els.uploadZone.addEventListener('click', () => {
      els.fileInput.click();
    });

    // 文件选择
    els.fileInput.addEventListener('change', (e) => {
      const files = Array.from(e.target.files || []);
      if (files.length === 0) return;
      // 并发上传（每个文件作为独立任务，由 TaskManager 调度）
      for (const f of files) {
        const filePath = getFilePath(f);
        uploadFile(filePath, f.name);
      }
      e.target.value = ''; // 清空以便重复选择同一文件
    });

    // 拖拽上传
    ['dragenter', 'dragover'].forEach(evt => {
      els.uploadZone.addEventListener(evt, (e) => {
        e.preventDefault();
        e.stopPropagation();
        els.uploadZone.classList.add('dragover');
      });
    });
    ['dragleave', 'drop'].forEach(evt => {
      els.uploadZone.addEventListener(evt, (e) => {
        e.preventDefault();
        e.stopPropagation();
        els.uploadZone.classList.remove('dragover');
      });
    });
    els.uploadZone.addEventListener('drop', (e) => {
      const files = Array.from(e.dataTransfer.files || []);
      if (files.length === 0) return;
      for (const f of files) {
        const filePath = getFilePath(f);
        uploadFile(filePath, f.name);
      }
    });

    // 防止整窗口拖拽时浏览器打开文件
    window.addEventListener('dragover', (e) => e.preventDefault());
    window.addEventListener('drop', (e) => e.preventDefault());

    // 文件列表点击事件（事件委托）
    els.fileList.addEventListener('click', (e) => {
      const downloadBtn = e.target.closest('.download-btn');
      const renameBtn = e.target.closest('.rename-btn');
      const deleteBtn = e.target.closest('.delete-btn');
      const row = e.target.closest('.file-row');

      if (downloadBtn) {
        const id = downloadBtn.getAttribute('data-id');
        const file = state.files.find(f => f.id === id);
        if (file) downloadFile(id, file.filename);
        return;
      }
      if (renameBtn) {
        const id = renameBtn.getAttribute('data-id');
        const file = state.files.find(f => f.id === id);
        if (file) renameFile(id, file.filename);
        return;
      }
      if (deleteBtn) {
        const id = deleteBtn.getAttribute('data-id');
        const file = state.files.find(f => f.id === id);
        if (file) deleteFile(id, file.filename);
        return;
      }
      if (row) {
        const id = row.getAttribute('data-id');
        state.selectedFileId = (state.selectedFileId === id) ? null : id;
        renderFileList();
      }
    });

    // 任务面板点击事件（事件委托：暂停/恢复/停止/删除/重试/打开目录）
    els.taskPanel.addEventListener('click', (e) => {
      const btn = e.target.closest('.task-btn');
      if (!btn) return;
      const item = btn.closest('.task-item');
      if (!item) return;
      const taskId = item.getAttribute('data-task-id');
      const task = state.tasks.get(taskId);
      if (!task) return;

      if (btn.classList.contains('pause-btn')) pauseTask(taskId);
      else if (btn.classList.contains('resume-btn')) resumeTask(taskId);
      else if (btn.classList.contains('stop-btn')) stopTask(taskId);
      else if (btn.classList.contains('delete-btn')) deleteTask(taskId);
      else if (btn.classList.contains('retry-btn')) retryTask(taskId);
      else if (btn.classList.contains('open-folder-btn')) openFolder(task);
    });

    // 任务更新事件（IPC）
    if (ipcRenderer) {
      ipcRenderer.on('cloud-drive:task-update', (event, task) => {
        if (!task || !task.id) return;
        state.tasks.set(task.id, task);
        updateSpeedTracker(task);
        // 只更新该任务的 DOM，不重渲染整个面板
        const item = els.taskPanel.querySelector(`[data-task-id="${CSS.escape(task.id)}"]`);
        if (item) {
          updateTaskItem(item, task);
        } else {
          renderTaskPanel();
        }
        // 完成时自动刷新文件列表（上传完成后文件可见）
        if (task.status === 'completed' && task.type === 'upload') {
          setTimeout(refreshList, 500);
        }
      });
    }
  }

  // ============ 周期性 UI 刷新（更新速度/剩余时间显示） ============

  function startUiRefreshTimer() {
    // 每 500ms 重新渲染所有运行中任务的统计信息（保持速度显示流畅）
    setInterval(() => {
      let needRender = false;
      for (const task of state.tasks.values()) {
        if (task.status === 'running') {
          needRender = true;
          // 重新计算速度（基于现有 samples，不添加新样本）
          const tracker = speedTrackers.get(task.id);
          if (tracker && tracker.samples.length >= 2) {
            const first = tracker.samples[0];
            const last = tracker.samples[tracker.samples.length - 1];
            const dt = (last.ts - first.ts) / 1000;
            if (dt > 0) {
              const p = task.progress || {};
              const logicalSpeed = Math.max(0, (last.logical - first.logical) / dt);
              const physicalSpeed = Math.max(0, (last.physical - first.physical) / dt);
              const remainingBytes = (p.logical_total || 0) - (p.logical_bytes || 0);
              tracker.speed = tracker.speed || {};
              tracker.speed.logical = logicalSpeed;
              tracker.speed.physical = physicalSpeed;
              tracker.speed.remainingTime = logicalSpeed > 0 ? remainingBytes / logicalSpeed : 0;
            }
          }
          // 更新 DOM
          const item = els.taskPanel.querySelector(`[data-task-id="${CSS.escape(task.id)}"]`);
          if (item) updateTaskItem(item, task);
        }
      }
    }, 500);
  }

  // ============ 初始化 ============

  function init() {
    bindEvents();
    // 启动时检查服务器健康 + 刷新文件列表 + 加载任务列表
    checkHealth();
    refreshList();
    loadTasks();
    // 每 30 秒自动检查服务器状态
    setInterval(checkHealth, 30000);
    // 启动周期性 UI 刷新
    startUiRefreshTimer();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
