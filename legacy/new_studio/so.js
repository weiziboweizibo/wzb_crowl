/* ============================================================
 * 音乐中心 - so.js
 * 功能：本地音乐 / 在线搜索 / 服务器歌曲 / 歌单 / 大封面+歌词详情
 * 后端：Go (go-music-dl-main, 9090) + FastAPI (music_sync)
 * ============================================================ */
'use strict';

(function() {
  // ---------- 常量 ----------
  const MUSIC_PORT = 9090;                              // Go 后端端口
  const MUSIC_API = `http://XXX.XX.XX.XX:${MUSIC_PORT}/music`;
  const SERVER_API = 'http://XXX.XX.XX.XX:8000/music_sync'; // FastAPI 服务器歌曲同步

  // 搜索历史常量（需先声明，避免 TDZ）
  const SEARCH_HISTORY_KEY = "password";
  const SEARCH_HISTORY_MAX = 20;
  const PLAY_HISTORY_KEY = "password";
  const PLAY_HISTORY_MAX = 100;

  // ---------- 状态 ----------
  const state = {
    view: 'local',           // local | search | server | collection | history
    viewId: null,            // collection id when view === 'collection'
    backendReady: false,
    collections: [],
    localSongs: [],
    searchResults: [],
    serverSongs: [],
    collectionSongs: [],
    playHistory: loadPlayHistory(),
    queue: [],
    queueIndex: -1,
    currentSong: null,
    playing: false,
    loopMode: 'all',         // all | one | none
    lyricLines: [],
    currentLyricIndex: -1,
    pendingSearch: '',
    searchHistory: loadSearchHistory(),
    addToSong: null,         // 待加入歌单的歌曲
    switchingSource: false,  // 是否正在切换音源
  };

  // ---------- DOM 元素 ----------
  const audioElement = new Audio();
  audioElement.preload = 'metadata';

  // ---------- 工具函数 ----------
  function log(message, level) {
    level = level || 'info';
    const prefix = '[音乐中心]';
    const timestamp = new Date().toLocaleTimeString('zh-CN', { hour12: false });
    const fullMessage = `${prefix} [${timestamp}] [${level.toUpperCase()}] ${message}`;
    const consoleMethod = level === 'error' ? 'error' : (level === 'warn' ? 'warn' : 'log');
    if (typeof console !== 'undefined' && console[consoleMethod]) {
      console[consoleMethod](fullMessage);
    }
    // 显示在状态栏
    const statusText = document.getElementById('statusText');
    if (statusText) {
      statusText.textContent = message;
      if (level === 'error') statusText.style.color = 'var(--error)';
      else if (level === 'success') statusText.style.color = 'var(--success)';
      else statusText.style.color = 'var(--text-tertiary)';
    }
  }

  function escapeHtml(str) {
    if (str == null) return '';
    return String(str).replace(/[&<>"']/g, function(c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function formatTime(seconds) {
    if (!seconds || isNaN(seconds) || !isFinite(seconds)) return '0:00';
    const m = Math.floor(seconds / 60);
    const s = Math.floor(seconds % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
  }

  function formatSize(bytes) {
    if (!bytes) return '-';
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    if (bytes < 1024 * 1024 * 1024) return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
    return (bytes / (1024 * 1024 * 1024)).toFixed(2) + ' GB';
  }

  // ---------- API 请求 ----------
  async function apiGet(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  async function apiPost(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  // ---------- 播放历史 ----------
  function loadPlayHistory() {
    try {
      const raw = localStorage.getItem(PLAY_HISTORY_KEY);
      if (!raw) return [];
      const arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr.filter(function(x) { return x && x.id && x.source; }) : [];
    } catch (e) { return []; }
  }

  function savePlayHistory() {
    try { localStorage.setItem(PLAY_HISTORY_KEY, JSON.stringify(state.playHistory)); }
    catch (e) { /* localStorage 不可用时静默 */ }
  }

  function addPlayHistory(song) {
    if (!song || !song.id || !song.source) return;
    const record = {
      id: song.id,
      source: song.source,
      name: song.name || '未知歌曲',
      artist: song.artist || '-',
      album: song.album || '',
      cover: song.cover || '',
      duration: song.duration || 0,
      bitrate: song.bitrate || '',
      quality: song.quality || '',
      extra: song.extra || {},
      playedAt: Date.now(),
    };
    const idx = state.playHistory.findIndex(function(s) { return s.id === record.id && s.source === record.source; });
    if (idx >= 0) state.playHistory.splice(idx, 1);
    state.playHistory.unshift(record);
    if (state.playHistory.length > PLAY_HISTORY_MAX) {
      state.playHistory.length = PLAY_HISTORY_MAX;
    }
    savePlayHistory();
    log('已记录播放历史: ' + record.name, 'info');
  }

  function clearPlayHistory() {
    state.playHistory = [];
    savePlayHistory();
    log('播放历史已清空', 'info');
    if (state.view === 'history') renderPlayHistoryView();
  }

  function renderPlayHistoryView() {
    const area = document.getElementById('contentArea');
    if (!state.playHistory.length) {
      area.innerHTML = `<div class="mu-empty"><div class="mu-empty-icon">↺</div><div>暂无播放历史</div></div>`;
      return;
    }
    const historyHTML = `
      <div class="mu-search-history">
        <div class="mu-history-header">
          <span class="mu-history-title">最近播放</span>
          <button id="btn-clear-play-history" class="mu-history-clear" title="清空播放历史">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            清空
          </button>
        </div>
      </div>`;
    area.innerHTML = historyHTML + buildSongListHTML(state.playHistory, { actions: ['play', 'add', 'download'] });
  }

  // ---------- 搜索历史 ----------
  function loadSearchHistory() {
    try {
      const raw = localStorage.getItem(SEARCH_HISTORY_KEY);
      if (!raw) return [];
      const arr = JSON.parse(raw);
      return Array.isArray(arr) ? arr.filter(function(x) { return typeof x === 'string' && x; }) : [];
    } catch (e) { return []; }
  }

  function saveSearchHistory() {
    try { localStorage.setItem(SEARCH_HISTORY_KEY, JSON.stringify(state.searchHistory)); }
    catch (e) { /* localStorage 不可用时静默 */ }
  }

  function addSearchHistory(keyword) {
    if (!keyword) return;
    const kw = String(keyword).trim();
    if (!kw) return;
    const idx = state.searchHistory.findIndex(function(k) { return k.toLowerCase() === kw.toLowerCase(); });
    if (idx >= 0) state.searchHistory.splice(idx, 1);
    state.searchHistory.unshift(kw);
    if (state.searchHistory.length > SEARCH_HISTORY_MAX) {
      state.searchHistory.length = SEARCH_HISTORY_MAX;
    }
    saveSearchHistory();
    log(`搜索历史已记录: ${kw}`, 'info');
  }

  function clearSearchHistory() {
    state.searchHistory = [];
    saveSearchHistory();
    log('搜索历史已清空', 'info');
    if (state.view === 'search' && !state.searchResults.length) {
      renderSearchView();
    }
  }

  function renderSearchHistory() {
    if (!state.searchHistory.length) return '';
    const tags = state.searchHistory.map(function(k) {
      return `<button class="mu-history-tag" data-kw="${escapeHtml(k)}" title="${escapeHtml(k)}">${escapeHtml(k)}</button>`;
    }).join('');
    return `
      <div class="mu-search-history">
        <div class="mu-history-header">
          <span class="mu-history-title">搜索历史</span>
          <button id="btn-clear-history" class="mu-history-clear" title="清空历史">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            清空
          </button>
        </div>
        <div class="mu-history-tags">${tags}</div>
      </div>`;
  }

  // ---------- 歌曲标准化 ----------
  function normalizeSong(raw) {
    if (!raw) return null;
    const extra = raw.extra || raw.Extra || {};
    return {
      id: raw.id || raw.Id || '',
      source: raw.source || raw.Source || '',
      name: raw.name || raw.Name || '未知歌曲',
      artist: raw.artist || raw.Artist || '-',
      album: raw.album || raw.Album || '',
      cover: raw.cover || raw.Cover || '',
      duration: raw.duration || raw.Duration || 0,
      bitrate: raw.bitrate || raw.Bitrate || extra.bitrate || extra.Bitrate || '',
      quality: raw.quality || raw.Quality || extra.quality || extra.Quality || '',
      extra: extra,
    };
  }

  function getSongQualityLabel(song) {
    if (!song) return '';
    if (song.quality) return String(song.quality).toUpperCase();
    if (song.bitrate) {
      const b = String(song.bitrate).toLowerCase();
      if (b.includes('flac') || b.includes('lossless')) return '无损';
      if (b.includes('320')) return '320K';
      if (b.includes('192')) return '192K';
      if (b.includes('128')) return '128K';
      // 处理后端返回的纯数字 bitrate（如 321 / 128000）
      const num = parseInt(song.bitrate, 10);
      if (!isNaN(num) && num > 0) {
        const kbps = num >= 1000 ? Math.round(num / 1000) : num;
        if (kbps >= 320) return '320K';
        if (kbps >= 192) return '192K';
        if (kbps >= 128) return '128K';
        return kbps + 'K';
      }
      return song.bitrate;
    }
    return '';
  }

  async function fetchSongQuality(song) {
    if (!song || !song.id || !song.source || song.source === 'server' || song.source === 'local') return null;
    // 只要还没有拿到真实的下载 URL，就继续 inspect，避免“显示 320K 实际下载 128K”
    if (song.extra && song.extra.downloadUrl) return song;
    try {
      const data = await apiGet(`${MUSIC_API}/inspect?id=${encodeURIComponent(song.id)}&source=${encodeURIComponent(song.source)}&duration=${encodeURIComponent(song.duration || 0)}`);
      if (data && data.valid) {
        // inspect 基于真实下载 URL 计算，优先采用，确保“显示即下载”
        if (data.bitrate) {
          song.bitrate = data.bitrate;
          song.quality = '';
        }
        song.extra = song.extra || {};
        song.extra.size = data.size || song.extra.size;
        // 保存 inspect 探测到的真实下载 URL，后续播放/下载复用，避免音质不一致
        if (data.url && song.source !== 'soda') {
          song.extra.downloadUrl = data.url;
        }
        return song;
      }
    } catch (e) {
      // 忽略单个歌曲音质查询失败
    }
    return null;
  }

  async function updateListQuality(songs, itemSelector) {
    if (!songs || !songs.length) return;
    for (let i = 0; i < songs.length; i++) {
      const song = songs[i];
      await fetchSongQuality(song);
      const row = document.querySelector(`${itemSelector}[data-index="${i}"] .mu-song-quality`);
      if (row) {
        const label = getSongQualityLabel(song);
        if (label) row.textContent = label;
      }
    }
  }

  async function updateSearchResultQuality() {
    if (state.view !== 'search' || !state.searchResults.length) return;
    await updateListQuality(state.searchResults, '.mu-song-item');
  }

  function buildCoverUrl(song) {
    if (!song || !song.cover) return '';
    if (song.cover.startsWith('http')) {
      // 使用代理避免防盗链
      return `${MUSIC_API}/cover_proxy?url=${encodeURIComponent(song.cover)}&source=${encodeURIComponent(song.source || '')}`;
    }
    return song.cover;
  }

  function buildStreamUrl(song) {
    if (!song) return '';
    const providedUrl = song.extra && song.extra.downloadUrl ? `&download_url=${encodeURIComponent(song.extra.downloadUrl)}` : '';
    return `${MUSIC_API}/download?id=${encodeURIComponent(song.id)}&source=${encodeURIComponent(song.source)}&name=${encodeURIComponent(song.name || '')}&artist=${encodeURIComponent(song.artist || '')}&album=${encodeURIComponent(song.album || '')}&cover=${encodeURIComponent(song.cover || '')}${providedUrl}&stream=1`;
  }

  function buildDownloadUrl(song) {
    if (!song) return '';
    const providedUrl = song.extra && song.extra.downloadUrl ? `&download_url=${encodeURIComponent(song.extra.downloadUrl)}` : '';
    return `${MUSIC_API}/download?id=${encodeURIComponent(song.id)}&source=${encodeURIComponent(song.source)}&name=${encodeURIComponent(song.name || '')}&artist=${encodeURIComponent(song.artist || '')}&album=${encodeURIComponent(song.album || '')}&cover=${encodeURIComponent(song.cover || '')}${providedUrl}`;
  }

  // ---------- 后端连接 ----------
  async function checkBackend() {
    const dot = document.getElementById('statusDot');
    try {
      dot.className = 'status-dot status-connecting';
      const data = await apiGet(`${MUSIC_API}/healthz`);
      if (data.status === 'ok') {
        state.backendReady = true;
        dot.className = 'status-dot status-online';
        document.getElementById('statusText').textContent = '后端已连接';
        log('后端连接成功', 'success');
        return true;
      }
    } catch (e) {
      state.backendReady = false;
      dot.className = 'status-dot status-offline';
      document.getElementById('statusText').textContent = '后端未连接';
      log('后端连接失败: ' + e.message, 'warn');
    }
    return false;
  }

  // ---------- 视图切换 ----------
  function switchView(view, viewId) {
    state.view = view;
    state.viewId = viewId || null;

    // 更新侧边栏激活状态
    document.querySelectorAll('.mu-nav-item').forEach(function(item) {
      item.classList.toggle('active', item.dataset.view === view && !viewId);
    });
    document.querySelectorAll('.mu-collection-item').forEach(function(item) {
      item.classList.toggle('active', view === 'collection' && item.dataset.id === viewId);
    });

    // 顶栏标题和搜索框
    const titles = { local: '本地音乐', search: '在线搜索', server: '服务器歌曲', collection: '歌单', history: '播放历史' };
    document.getElementById('pageTitle').textContent = viewId ? '' : titles[view] || '';

    const searchBar = document.getElementById('searchBar');
    const searchIcon = document.getElementById('btn-topbar-search');
    if (view === 'search') {
      searchBar.classList.remove('hidden');
      searchIcon.classList.add('hidden');
    } else {
      searchBar.classList.add('hidden');
      searchIcon.classList.remove('hidden');
    }

    // 上传按钮只在本地音乐视图显示
    const uploadBtn = document.getElementById('btn-topbar-upload');
    if (view === 'local') {
      uploadBtn.classList.remove('hidden');
    } else {
      uploadBtn.classList.add('hidden');
    }

    // 渲染内容
    if (view === 'local') renderLocalView();
    else if (view === 'search') renderSearchView();
    else if (view === 'server') renderServerView();
    else if (view === 'collection') renderCollectionView(viewId);
    else if (view === 'history') renderPlayHistoryView();
  }

  // ---------- 本地音乐视图 ----------
  async function loadLocalSongs() {
    try {
      log('加载本地音乐...', 'info');
      const data = await apiGet(`${MUSIC_API}/local_music?refresh=1`);
      state.localSongs = (data.tracks || []).map(normalizeSong);
      log(`加载本地音乐: ${state.localSongs.length} 首`, 'success');
    } catch (e) {
      log('加载本地音乐失败: ' + e.message, 'error');
      state.localSongs = [];
    }
  }

  function renderLocalView() {
    const area = document.getElementById('contentArea');
    if (!state.localSongs.length) {
      area.innerHTML = `<div class="mu-empty"><div class="mu-empty-icon">♪</div><div>本地音乐为空，点击右上角上传按钮添加</div></div>`;
      return;
    }
    area.innerHTML = buildSongListHTML(state.localSongs, { actions: ['play', 'add', 'delete'] });
  }

  // ---------- 在线搜索 ----------
  async function searchMusic(keyword) {
    if (!state.backendReady) {
      log('后端未连接，无法搜索', 'error');
      return;
    }
    if (!keyword) return;
    state.pendingSearch = keyword;
    try {
      log(`开始搜索: ${keyword}`, 'info');
      const data = await apiGet(`${MUSIC_API}/search?q=${encodeURIComponent(keyword)}&format=json`);
      state.searchResults = (data.songs || []).map(normalizeSong);
      log(`搜索完成: ${state.searchResults.length} 首歌曲`, 'success');
      addSearchHistory(keyword);
      renderSearchResults();
    } catch (e) {
      log('搜索失败: ' + e.message, 'error');
      renderEmpty('搜索失败');
    }
  }

  function renderSearchView() {
    const area = document.getElementById('contentArea');
    const historyHTML = renderSearchHistory();
    area.innerHTML = `
      ${historyHTML}
      <div class="mu-empty">
        <div class="mu-empty-icon">♫</div>
        <div>${historyHTML ? '点击历史标签快速重搜，或在上方输入新关键词' : '在上方搜索框输入关键词查找音乐'}</div>
      </div>`;
  }

  function renderSearchResults() {
    const area = document.getElementById('contentArea');
    if (!state.searchResults.length) {
      area.innerHTML = `
        ${renderSearchHistory()}
        <div class="mu-empty"><div class="mu-empty-icon">♫</div><div>未找到相关歌曲</div></div>`;
      return;
    }
    area.innerHTML = buildSongListHTML(state.searchResults, {
      actions: ['play', 'add', 'download'],
      showSource: true,
    });
    // 异步获取并显示音质
    updateSearchResultQuality();
  }

  // ---------- 服务器歌曲 ----------
  async function loadServerSongs() {
    try {
      log('加载服务器歌曲...', 'info');
      const data = await apiGet(`${SERVER_API}/list`);
      state.serverSongs = (data.songs || []).map(function(s) {
        return normalizeSong({
          id: s.filename,
          source: 'server',
          name: s.filename.replace(/\.[^.]+$/, ''),
          artist: '-',
          cover: '',
          duration: s.duration || 0,
          extra: { size: s.size, url: s.url },
        });
      });
      log(`加载服务器歌曲: ${state.serverSongs.length} 首`, 'success');
    } catch (e) {
      log('加载服务器歌曲失败: ' + e.message, 'error');
      state.serverSongs = [];
    }
  }

  function renderServerView() {
    const area = document.getElementById('contentArea');
    if (!state.serverSongs.length) {
      area.innerHTML = `<div class="mu-empty"><div class="mu-empty-icon">☁</div><div>服务器歌曲为空</div></div>`;
      return;
    }
    area.innerHTML = buildSongListHTML(state.serverSongs, {
      actions: ['play', 'add', 'download'],
      showSource: true,
    });
  }

  // ---------- 歌单 ----------
  async function loadCollections() {
    try {
      const data = await apiGet(`${MUSIC_API}/collections?include_imported=1`);
      state.collections = data || [];
      renderCollectionList();
    } catch (e) {
      log('加载歌单列表失败: ' + e.message, 'error');
    }
  }

  function renderCollectionList() {
    const el = document.getElementById('collectionList');
    if (!state.collections.length) {
      el.innerHTML = `<div style="padding:10px;text-align:center;color:var(--text-tertiary);font-size:11px;">暂无歌单</div>`;
      return;
    }
    el.innerHTML = state.collections.map(function(c) {
      return `<div class="mu-collection-item" data-id="${escapeHtml(c.id)}" title="${escapeHtml(c.name)}">
        <span class="mu-collection-name">${escapeHtml(c.name)}</span>
        <span class="mu-collection-count">${c.song_count || 0}</span>
      </div>`;
    }).join('');
  }

  async function renderCollectionView(collectionId) {
    const area = document.getElementById('contentArea');
    area.innerHTML = `<div class="mu-empty"><div class="mu-empty-icon">♫</div><div>加载中...</div></div>`;
    try {
      const data = await apiGet(`${MUSIC_API}/collections/${encodeURIComponent(collectionId)}/songs`);
      const songs = (data || []).map(normalizeSong);
      state.collectionSongs = songs;
      if (!songs.length) {
        area.innerHTML = `<div class="mu-empty"><div class="mu-empty-icon">♫</div><div>歌单为空</div></div>`;
        return;
      }
      area.innerHTML = buildSongListHTML(songs, { actions: ['play', 'add'], showSource: true });
      updateListQuality(songs, '.mu-song-item');
    } catch (e) {
      log('加载歌单曲目失败: ' + e.message, 'error');
      state.collectionSongs = [];
      area.innerHTML = `<div class="mu-empty"><div class="mu-empty-icon">♫</div><div>加载失败</div></div>`;
    }
  }

  // ---------- 歌曲列表 HTML ----------
  function buildSongListHTML(songs, opts) {
    opts = opts || {};
    const actions = opts.actions || ['play'];
    return `<div class="mu-song-list">${songs.map(function(s, i) {
      const coverUrl = buildCoverUrl(s);
      const coverHTML = coverUrl
        ? `<img src="${escapeHtml(coverUrl)}" alt="">`
        : `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`;
      const sourceTag = opts.showSource && s.source
        ? `<span class="mu-song-source">${escapeHtml(s.source)}</span>`
        : '';
      const qualityLabel = getSongQualityLabel(s);
      const qualityTag = `<span class="mu-song-quality" title="音质">${escapeHtml(qualityLabel)}</span>`;
      const durationTag = s.duration
        ? `<span class="mu-song-duration">${formatTime(s.duration)}</span>`
        : '';
      const actionsHTML = actions.map(function(a) {
        if (a === 'play') return `<button class="mu-icon-btn btn-play-song" data-index="${i}" title="播放"><svg viewBox="0 0 24 24" fill="currentColor"><path d="M8 5v14l11-7z"/></svg></button>`;
        if (a === 'add') return `<button class="mu-icon-btn btn-add-fav" data-index="${i}" title="加入歌单"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg></button>`;
        if (a === 'download') return `<button class="mu-icon-btn btn-download-song" data-index="${i}" title="下载"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg></button>`;
        if (a === 'delete') return `<button class="mu-icon-btn btn-delete-local" data-index="${i}" title="删除"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/></svg></button>`;
        return '';
      }).join('');
      return `<div class="mu-song-item" data-index="${i}">
        <div class="mu-song-cover">${coverHTML}</div>
        <div class="mu-song-info">
          <div class="mu-song-name">${escapeHtml(s.name)}</div>
          <div class="mu-song-artist">${escapeHtml(s.artist)}${s.album ? ' · ' + escapeHtml(s.album) : ''}</div>
        </div>
        ${sourceTag}
        ${qualityTag}
        ${durationTag}
        <div class="mu-song-actions">${actionsHTML}</div>
      </div>`;
    }).join('')}</div>`;
  }

  function findSongList() {
    if (state.view === 'local') return state.localSongs;
    if (state.view === 'search') return state.searchResults;
    if (state.view === 'server') return state.serverSongs;
    if (state.view === 'collection') return state.collectionSongs;
    if (state.view === 'history') return state.playHistory;
    return [];
  }

  // ---------- 播放控制 ----------
  async function playSong(song, list, index, allowSwitchSource) {
    if (!song) return;
    allowSwitchSource = allowSwitchSource !== false;
    state.queue = list || [song];
    state.queueIndex = index || 0;
    state.currentSong = song;

    const url = song.source === 'server'
      ? (song.extra && song.extra.url ? song.extra.url : '')
      : buildStreamUrl(song);

    if (!url) {
      log('无法获取播放地址: ' + song.name, 'error');
      return;
    }

    audioElement.src = url;
    try {
      await audioElement.play();
      state.playing = true;
      state.switchingSource = false;
      log('播放: ' + song.name, 'success');
      addPlayHistory(song);
      updatePlayerBar();
      loadLyrics(song);
    } catch (e) {
      state.playing = false;
      updatePlayerBar();
      log('播放失败: ' + e.message, 'error');
      // 尝试切换音源重播（限一次，避免无限循环）
      if (allowSwitchSource && !state.switchingSource && song.source !== 'server' && song.source !== 'local') {
        state.switchingSource = true;
        log('尝试切换音源: ' + song.name, 'warn');
        try {
          const switched = await switchSongSource(song);
          if (switched) {
            // 更新队列中的歌曲
            state.queue[state.queueIndex] = switched;
            state.currentSong = switched;
            await playSong(switched, state.queue, state.queueIndex, false);
            return;
          }
        } catch (err) {
          log('切换音源失败: ' + err.message, 'error');
        }
        state.switchingSource = false;
      }
    }
  }

  async function switchSongSource(song) {
    if (!song || !song.name) return null;
    const url = `${MUSIC_API}/switch_source?name=${encodeURIComponent(song.name)}&artist=${encodeURIComponent(song.artist || '')}&source=${encodeURIComponent(song.source || '')}&duration=${encodeURIComponent(song.duration || 0)}`;
    try {
      const data = await apiGet(url);
      if (data && data.id && data.source) {
        log(`音源已切换: ${song.source} -> ${data.source}`, 'success');
        return normalizeSong(data);
      }
    } catch (e) {
      log('切换音源请求失败: ' + e.message, 'error');
    }
    return null;
  }

  function togglePlay() {
    if (!state.currentSong) {
      const list = findSongList();
      if (list.length) playSong(list[0], list, 0);
      return;
    }
    if (audioElement.paused) {
      audioElement.play().then(function() {
        state.playing = true;
        log('继续播放');
        updatePlayerBar();
      }).catch(function(e) {
        log('播放失败: ' + e.message, 'error');
      });
    } else {
      audioElement.pause();
      state.playing = false;
      log('暂停');
      updatePlayerBar();
    }
  }

  function playPrev() {
    if (!state.queue.length) return;
    let idx = state.queueIndex - 1;
    if (idx < 0) idx = state.queue.length - 1;
    playSong(state.queue[idx], state.queue, idx);
  }

  function playNext() {
    if (!state.queue.length) return;
    let idx;
    if (state.loopMode === 'one') {
      idx = state.queueIndex;
    } else {
      idx = state.queueIndex + 1;
      if (idx >= state.queue.length) {
        if (state.loopMode === 'none') {
          audioElement.pause();
          state.playing = false;
          updatePlayerBar();
          return;
        }
        idx = 0;
      }
    }
    playSong(state.queue[idx], state.queue, idx);
  }

  function toggleLoop() {
    const modes = ['all', 'one', 'none'];
    const idx = modes.indexOf(state.loopMode);
    state.loopMode = modes[(idx + 1) % modes.length];
    const labels = { all: '列表循环', one: '单曲循环', none: '顺序播放' };
    log('循环模式: ' + labels[state.loopMode]);
    updatePlayerBar();
  }

  // ---------- 播放条更新 ----------
  function setPlayerCover(url) {
    const el = document.getElementById('playerCover');
    if (!el) return;
    if (url) {
      el.innerHTML = `<img src="${escapeHtml(url)}" alt="cover">`;
    } else {
      el.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`;
    }
  }

  function setDetailCover(url) {
    const el = document.getElementById('detailCover');
    if (!el) return;
    if (url) {
      el.innerHTML = `<img src="${escapeHtml(url)}" alt="cover">`;
    } else {
      el.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`;
    }
  }

  function updateDetailPanel() {
    const s = state.currentSong;
    const nameEl = document.getElementById('detailName');
    const artistEl = document.getElementById('detailArtist');
    if (nameEl) nameEl.textContent = s ? s.name : '未播放';
    if (artistEl) artistEl.textContent = s ? s.artist : '-';
    setDetailCover(s ? buildCoverUrl(s) : '');
  }

  function updatePlayerBar() {
    const s = state.currentSong;
    document.getElementById('playerName').textContent = s ? s.name : '未播放';
    document.getElementById('playerArtist').textContent = s ? s.artist : '-';
    setPlayerCover(s ? buildCoverUrl(s) : '');

    // 播放按钮图标
    const iconPlay = document.getElementById('icon-play');
    const iconPause = document.getElementById('icon-pause');
    if (state.playing) {
      iconPlay.classList.add('hidden');
      iconPause.classList.remove('hidden');
    } else {
      iconPlay.classList.remove('hidden');
      iconPause.classList.add('hidden');
    }

    // 循环模式
    const loopBtn = document.getElementById('btn-loop');
    if (loopBtn) {
      loopBtn.style.color = state.loopMode === 'one' ? 'var(--primary)' : '';
    }

    // 同步详情面板
    const detailPanel = document.getElementById('detailPanel');
    if (detailPanel && !detailPanel.classList.contains('hidden')) {
      updateDetailPanel();
    }
  }

  // ---------- 播放详情面板 ----------
  function toggleDetailPanel() {
    const panel = document.getElementById('detailPanel');
    if (!panel) return;
    panel.classList.toggle('hidden');
    const opened = !panel.classList.contains('hidden');
    log(`播放详情面板: ${opened ? '打开' : '关闭'}`, 'info');
    if (opened) {
      updateDetailPanel();
      // 面板展开动画 0.25s，等宽度过渡完成后再滚动，避免宽度为 0 时行高计算错误
      const onTransitionEnd = function(e) {
        if (e.propertyName === 'width') {
          panel.removeEventListener('transitionend', onTransitionEnd);
          scrollLyricToActive();
        }
      };
      panel.addEventListener('transitionend', onTransitionEnd);
      // 保险：即使 transitionend 未触发，300ms 后 also 滚动一次
      setTimeout(scrollLyricToActive, 300);
    }
  }

  // ---------- 歌词 ----------
  async function loadLyrics(song) {
    state.lyricLines = [];
    state.currentLyricIndex = -1;
    renderLyrics();
    if (!song || !song.id || !song.source || song.source === 'server') return;

    try {
      const res = await fetch(`${MUSIC_API}/lyric?id=${encodeURIComponent(song.id)}&source=${encodeURIComponent(song.source)}&name=${encodeURIComponent(song.name)}&artist=${encodeURIComponent(song.artist)}`);
      if (!res.ok) return;
      const text = await res.text();
      state.lyricLines = parseLRC(text);
      renderLyrics();
      log(`加载歌词: ${state.lyricLines.length} 行`, 'success');
    } catch (e) {
      log('加载歌词失败: ' + e.message, 'warn');
    }
  }

  function parseLRC(text) {
    const lines = text.split(/\r?\n/);
    const result = [];
    const timeRegex = /\[(\d+):(\d+)(?:\.(\d+))?\]/g;
    lines.forEach(function(line) {
      const text2 = line.replace(timeRegex, '').trim();
      let match;
      timeRegex.lastIndex = 0;
      while ((match = timeRegex.exec(line)) !== null) {
        const min = parseInt(match[1], 10);
        const sec = parseInt(match[2], 10);
        const msStr = match[3] || '0';
        const ms = parseInt(msStr.padEnd(3, '0'), 10);
        const time = min * 60 + sec + ms / 1000;
        result.push({ time: time, text: text2 });
      }
    });
    result.sort(function(a, b) { return a.time - b.time; });
    return result;
  }

  function renderLyrics() {
    const el = document.getElementById('lyricContent');
    if (!el) return;
    if (!state.lyricLines.length) {
      el.innerHTML = `<div class="mu-empty-sm">暂无歌词</div>`;
      return;
    }
    // 上方增加 17 个、下方增加 3 个空白占位行，整体歌词向下移动 7 行（之前 10 行 + 7 行）
    const padTop = Array.from({ length: 17 }, function() {
      return `<div class="mu-lyric-line mu-lyric-pad">&nbsp;</div>`;
    }).join('');
    const padBottom = [0, 1, 2].map(function() {
      return `<div class="mu-lyric-line mu-lyric-pad">&nbsp;</div>`;
    }).join('');
    const linesHTML = state.lyricLines.map(function(l, i) {
      return `<div class="mu-lyric-line" data-index="${i}">${escapeHtml(l.text || ' ')}</div>`;
    }).join('');
    el.innerHTML = padTop + linesHTML + padBottom;
    // 初始滚动到第一行位置
    el.scrollTop = 0;
  }

  function updateLyrics() {
    if (!state.lyricLines.length) return;
    const time = audioElement.currentTime;
    let newIndex = -1;
    for (let i = 0; i < state.lyricLines.length; i++) {
      if (state.lyricLines[i].time <= time) newIndex = i;
      else break;
    }
    if (newIndex !== state.currentLyricIndex) {
      state.currentLyricIndex = newIndex;
      const lines = document.querySelectorAll('.mu-lyric-line');
      lines.forEach(function(el, i) {
        // 跳过 padding 行（它们的索引大于真实歌词索引）
        if (el.classList.contains('mu-lyric-pad')) return;
        const lineDataIndex = parseInt(el.dataset.index, 10);
        el.classList.toggle('active', lineDataIndex === newIndex);
      });
      scrollLyricToActive();
    }
  }

  function scrollLyricToActive() {
    const activeEl = document.querySelector('.mu-lyric-line.active');
    const container = document.getElementById('lyricContent');
    if (!activeEl || !container) return;
    const panel = document.getElementById('detailPanel');
    // 面板隐藏时宽度为 0，歌词行会发生文本折行，导致 offsetHeight 不准，跳过滚动
    if (panel && panel.classList.contains('hidden')) return;
    const containerHeight = container.clientHeight;
    const containerWidth = container.clientWidth;
    if (containerHeight <= 0 || containerWidth <= 0) return;
    const lineHeight = activeEl.offsetHeight;
    const activeOffsetTop = activeEl.offsetTop;
    // 目标：让 active 行位于容器中间偏下（55% 处），避免被顶部 mask 或上方封面遮挡
    // renderLyrics 已在顶部插入 17 行空白占位，整体歌词已显著下移
    const desiredScrollTop = activeOffsetTop - (containerHeight * 0.55) + (lineHeight / 2) - (lineHeight * 7);
    const finalScrollTop = Math.max(0, desiredScrollTop);
    container.scrollTop = finalScrollTop;
    log(`歌词滚动: activeOffsetTop=${activeOffsetTop}, containerHeight=${containerHeight}, scrollTop=${finalScrollTop}`, 'info');
  }

  // ---------- 加入歌单 ----------
  async function openAddToCollectionModal(song) {
    if (!song) return;
    if (!state.collections.length) {
      log('暂无歌单，请先创建歌单', 'warn');
      return;
    }
    state.addToSong = song;

    // 检查每个歌单是否已包含该歌曲
    const collectionStatuses = [];
    for (const c of state.collections) {
      let exists = false;
      try {
        const data = await apiGet(`${MUSIC_API}/collections/${encodeURIComponent(c.id)}/songs`);
        const songs = (data || []).map(normalizeSong);
        exists = songs.some(function(s) { return s.id === song.id && s.source === song.source; });
      } catch (e) {
        // 忽略单个歌单查询失败
      }
      collectionStatuses.push({ collection: c, exists: exists });
    }

    renderAddToCollectionList(collectionStatuses);
    document.getElementById('addToCollectionModal').classList.remove('hidden');
  }

  function renderAddToCollectionList(collectionStatuses) {
    const el = document.getElementById('addToCollectionList');
    if (!el) return;
    if (!collectionStatuses || !collectionStatuses.length) {
      el.innerHTML = '<div style="text-align:center;color:var(--text-tertiary);font-size:12px;padding:20px 0;">暂无歌单</div>';
      return;
    }
    el.innerHTML = collectionStatuses.map(function(item, i) {
      const c = item.collection;
      const existsClass = item.exists ? 'exists' : '';
      const statusHTML = item.exists
        ? '<span class="mu-add-collection-status">已在歌单</span>'
        : '';
      return `<div class="mu-add-collection-item ${existsClass}" data-index="${i}" data-id="${escapeHtml(c.id)}" title="${item.exists ? '该歌曲已在歌单中' : '点击加入歌单'}">
        <span class="mu-add-collection-name">${escapeHtml(c.name)}</span>
        ${statusHTML}
      </div>`;
    }).join('');
  }

  async function addSongToCollection(collectionId, song) {
    if (!collectionId || !song) return;
    try {
      const extra = song.extra || {};
      if (song.bitrate) extra.bitrate = song.bitrate;
      if (song.quality) extra.quality = song.quality;
      await apiPost(`${MUSIC_API}/collections/${encodeURIComponent(collectionId)}/songs`, {
        id: song.id,
        source: song.source,
        name: song.name,
        artist: song.artist,
        cover: song.cover,
        duration: song.duration,
        extra: extra,
      });
      log(`已加入歌单: ${song.name}`, 'success');
      // 刷新歌单列表以更新歌曲数量
      loadCollections();
    } catch (e) {
      log('加入歌单失败: ' + e.message, 'error');
    }
  }

  // ---------- 下载 ----------
  // 下载任务计数器，用于处理多个下载的竞态问题
  let downloadTaskId = 0;

  function getSafeFilename(name) {
    if (!name) return '未命名';
    // 移除文件系统不允许的字符
    return String(name).replace(/[\\/:*?"<>|]/g, '_').trim() || '未命名';
  }

  function detectExtFromContentType(contentType) {
    if (!contentType) return 'mp3';
    const ct = String(contentType).toLowerCase();
    if (ct.includes('flac')) return 'flac';
    if (ct.includes('mp4') || ct.includes('m4a') || ct.includes('audio/mp4')) return 'm4a';
    if (ct.includes('ogg')) return 'ogg';
    if (ct.includes('wav')) return 'wav';
    if (ct.includes('wma')) return 'wma';
    if (ct.includes('mpeg') || ct.includes('mp3')) return 'mp3';
    return 'mp3';
  }

  function parseExtFromContentDisposition(header) {
    if (!header) return '';
    const match = /filename="?([^";]+)"?/.exec(String(header));
    if (match) {
      const ext = match[1].split('.').pop();
      if (ext) return ext;
    }
    return '';
  }

  function updateDownloadProgress(percent, name) {
    const wrap = document.getElementById('downloadProgress');
    const fill = document.getElementById('downloadFilled');
    const percentEl = document.getElementById('downloadPercent');
    const nameEl = document.getElementById('downloadName');
    if (!wrap || !fill || !percentEl || !nameEl) return;
    if (name !== undefined) nameEl.textContent = name;
    fill.style.width = percent + '%';
    percentEl.textContent = Math.round(percent) + '%';
  }

  function showDownloadProgress(name) {
    const wrap = document.getElementById('downloadProgress');
    if (!wrap) return;
    updateDownloadProgress(0, name);
    wrap.classList.remove('hidden');
  }

  function hideDownloadProgress(delay) {
    delay = delay || 0;
    setTimeout(function() {
      const wrap = document.getElementById('downloadProgress');
      if (!wrap) return;
      wrap.classList.add('hidden');
      updateDownloadProgress(0, '-');
    }, delay);
  }

  async function downloadSong(song) {
    if (!song) return;
    if (!state.backendReady) {
      log('后端未连接，无法下载', 'error');
      return;
    }

    const taskId = ++downloadTaskId;
    const displayName = song.name || '未命名';

    // 下载前确保已经 inspect，使用真实下载链接，避免“显示 320K 实际下载 128K”
    if (song.source !== 'server' && song.source !== 'local' && !(song.extra && song.extra.downloadUrl)) {
      log('探测下载链接: ' + displayName, 'info');
      await fetchSongQuality(song);
    }

    const url = buildDownloadUrl(song);

    log('开始下载: ' + displayName, 'info');
    showDownloadProgress(displayName);

    try {
      const response = await fetch(url);
      if (!response.ok) throw new Error('HTTP ' + response.status);

      const contentLength = parseInt(response.headers.get('Content-Length') || '0', 10);
      const reader = response.body.getReader();
      const chunks = [];
      let receivedLength = 0;

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
        receivedLength += value.length;

        // 只有当前任务仍是最新任务时才更新 UI
        if (taskId === downloadTaskId && contentLength > 0) {
          const percent = (receivedLength / contentLength) * 100;
          updateDownloadProgress(percent);
        }
      }

      if (taskId !== downloadTaskId) return; // 已被新任务覆盖

      // 根据响应头确定文件扩展名（优先 Content-Disposition，其次 Content-Type）
      const contentDisposition = response.headers.get('Content-Disposition') || '';
      const contentType = response.headers.get('Content-Type') || '';
      const extFromHeader = parseExtFromContentDisposition(contentDisposition);
      const ext = extFromHeader || detectExtFromContentType(contentType);
      const filename = getSafeFilename(song.name) + '.' + ext;

      // 合并 chunks 为 Blob
      const blob = new Blob(chunks, { type: contentType || 'audio/mpeg' });
      const blobUrl = URL.createObjectURL(blob);

      // 创建隐藏 <a> 触发下载，并指定文件名
      const a = document.createElement('a');
      a.href = blobUrl;
      a.download = filename;
      a.style.display = 'none';
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);

      // 延迟释放 Blob URL
      setTimeout(function() { URL.revokeObjectURL(blobUrl); }, 5000);

      log('下载完成: ' + displayName, 'success');
      updateDownloadProgress(100);
      hideDownloadProgress(1200);
    } catch (e) {
      if (taskId !== downloadTaskId) return;
      log('下载失败: ' + e.message, 'error');
      hideDownloadProgress(1200);
    }
  }

  // ---------- 上传本地音乐 ----------
  function uploadLocalFile(file) {
    const formData = new FormData();
    formData.append('file', file);
    fetch(`${MUSIC_API}/local_music/upload`, { method: 'POST', body: formData })
      .then(function(r) { return r.json(); })
      .then(function(data) {
        log('上传成功: ' + file.name, 'success');
        loadLocalSongs().then(function() {
          if (state.view === 'local') renderLocalView();
        });
      })
      .catch(function(e) {
        log('上传失败: ' + e.message, 'error');
      });
  }

  // ---------- 渲染空状态 ----------
  function renderEmpty(msg) {
    const area = document.getElementById('contentArea');
    area.innerHTML = `<div class="mu-empty"><div class="mu-empty-icon">♫</div><div>${escapeHtml(msg || '空')}</div></div>`;
  }

  // ---------- 事件绑定 ----------
  function bindEvents() {
    // 侧边栏导航
    document.querySelectorAll('.mu-nav-item').forEach(function(item) {
      item.addEventListener('click', function() {
        switchView(item.dataset.view);
      });
    });

    // 搜索按钮
    document.getElementById('searchBtn').addEventListener('click', function() {
      const input = document.getElementById('searchInput');
      const kw = input.value.trim();
      if (kw) searchMusic(kw);
    });
    document.getElementById('searchInput').addEventListener('keydown', function(e) {
      if (e.key === 'Enter') {
        const kw = e.target.value.trim();
        if (kw) searchMusic(kw);
      }
    });

    // 顶栏搜索图标
    document.getElementById('btn-topbar-search').addEventListener('click', function() {
      switchView('search');
      setTimeout(function() { document.getElementById('searchInput').focus(); }, 100);
    });

    // 上传按钮
    document.getElementById('btn-topbar-upload').addEventListener('click', function() {
      document.getElementById('file-upload-local').click();
    });
    document.getElementById('file-upload-local').addEventListener('change', function(e) {
      const files = Array.prototype.slice.call(e.target.files);
      files.forEach(uploadLocalFile);
      e.target.value = '';
    });

    // 新建歌单
    document.getElementById('btn-new-collection').addEventListener('click', function() {
      document.getElementById('newCollectionModal').classList.remove('hidden');
      document.getElementById('newCollectionName').focus();
    });
    document.getElementById('btn-cancel-collection').addEventListener('click', function() {
      document.getElementById('newCollectionModal').classList.add('hidden');
    });
    document.getElementById('btn-create-collection').addEventListener('click', async function() {
      const name = document.getElementById('newCollectionName').value.trim();
      if (!name) return;
      try {
        await apiPost(`${MUSIC_API}/collections`, { name: name });
        log('创建歌单: ' + name, 'success');
        document.getElementById('newCollectionModal').classList.add('hidden');
        document.getElementById('newCollectionName').value = '';
        loadCollections();
      } catch (e) {
        log('创建歌单失败: ' + e.message, 'error');
      }
    });

    // 加入歌单弹窗
    document.getElementById('btn-cancel-add-collection').addEventListener('click', function() {
      document.getElementById('addToCollectionModal').classList.add('hidden');
      state.addToSong = null;
    });
    document.getElementById('addToCollectionList').addEventListener('click', async function(e) {
      const item = e.target.closest('.mu-add-collection-item');
      if (!item || item.classList.contains('exists')) return;
      const collectionId = item.dataset.id;
      if (state.addToSong) {
        await addSongToCollection(collectionId, state.addToSong);
        document.getElementById('addToCollectionModal').classList.add('hidden');
        state.addToSong = null;
      }
    });

    // 歌单列表点击
    document.getElementById('collectionList').addEventListener('click', function(e) {
      const item = e.target.closest('.mu-collection-item');
      if (item) {
        switchView('collection', item.dataset.id);
      }
    });

    // 内容区事件委托
    const contentArea = document.getElementById('contentArea');
    contentArea.addEventListener('click', function(e) {
      // 搜索历史标签
      const historyTag = e.target.closest('.mu-history-tag');
      if (historyTag) {
        const kw = historyTag.dataset.kw;
        if (kw) {
          const input = document.getElementById('searchInput');
          if (input) input.value = kw;
          searchMusic(kw);
        }
        return;
      }
      // 清空搜索历史
      const clearHistBtn = e.target.closest('#btn-clear-history');
      if (clearHistBtn) {
        if (confirm('确定要清空全部搜索历史吗？')) clearSearchHistory();
        return;
      }
      // 清空播放历史
      const clearPlayHistBtn = e.target.closest('#btn-clear-play-history');
      if (clearPlayHistBtn) {
        if (confirm('确定要清空全部播放历史吗？')) clearPlayHistory();
        return;
      }

      const playBtn = e.target.closest('.btn-play-song');
      const addBtn = e.target.closest('.btn-add-fav');
      const dlBtn = e.target.closest('.btn-download-song');
      const deleteBtn = e.target.closest('.btn-delete-local');

      if (playBtn) {
        const list = findSongList();
        const idx = parseInt(playBtn.dataset.index, 10);
        if (list[idx]) playSong(list[idx], list, idx);
        return;
      }
      if (addBtn) {
        const list = findSongList();
        const idx = parseInt(addBtn.dataset.index, 10);
        if (list[idx]) openAddToCollectionModal(list[idx]);
        return;
      }
      if (dlBtn) {
        const list = findSongList();
        const idx = parseInt(dlBtn.dataset.index, 10);
        if (list[idx]) downloadSong(list[idx]);
        return;
      }
      if (deleteBtn) {
        const list = findSongList();
        const idx = parseInt(deleteBtn.dataset.index, 10);
        if (list[idx] && confirm('确定删除: ' + list[idx].name + ' ?')) {
          fetch(`${MUSIC_API}/local_music?id=${encodeURIComponent(list[idx].id)}`, { method: 'DELETE' })
            .then(function() {
              log('删除: ' + list[idx].name, 'success');
              loadLocalSongs().then(function() {
                if (state.view === 'local') renderLocalView();
              });
            })
            .catch(function(e) { log('删除失败: ' + e.message, 'error'); });
        }
        return;
      }
    });

    // 播放器控制
    document.getElementById('btn-play').addEventListener('click', togglePlay);
    document.getElementById('btn-prev').addEventListener('click', playPrev);
    document.getElementById('btn-next').addEventListener('click', playNext);
    document.getElementById('btn-loop').addEventListener('click', toggleLoop);

    // 播放详情面板切换
    document.getElementById('btn-detail-toggle').addEventListener('click', toggleDetailPanel);
    document.getElementById('btn-close-detail').addEventListener('click', toggleDetailPanel);
    const playerInfoClickable = document.getElementById('playerInfoClickable');
    if (playerInfoClickable) {
      playerInfoClickable.addEventListener('dblclick', toggleDetailPanel);
    }

    // 进度条
    const progressBar = document.getElementById('progressBar');
    let isSeeking = false;
    progressBar.addEventListener('input', function(e) {
      isSeeking = true;
      const percent = parseFloat(e.target.value);
      progressBar.style.setProperty('--progress-percent', percent + '%');
      const duration = audioElement.duration;
      if (duration && !isNaN(duration) && isFinite(duration)) {
        const current = (percent / 100) * duration;
        document.getElementById('currentTime').textContent = formatTime(current);
      }
    });
    progressBar.addEventListener('change', function(e) {
      const duration = audioElement.duration;
      if (duration && !isNaN(duration) && isFinite(duration)) {
        audioElement.currentTime = (parseFloat(e.target.value) / 100) * duration;
      }
      isSeeking = false;
    });
    progressBar.addEventListener('mousedown', function() { isSeeking = true; });
    progressBar.addEventListener('mouseup', function() { isSeeking = false; });

    // 音量
    const volumeBar = document.getElementById('volumeBar');
    volumeBar.addEventListener('input', function(e) {
      const vol = parseFloat(e.target.value);
      audioElement.volume = vol;
      const muteBtn = document.getElementById('btn-mute');
      if (muteBtn) {
        muteBtn.style.color = vol === 0 ? 'var(--error)' : '';
      }
    });

    // 静音
    document.getElementById('btn-mute').addEventListener('click', function() {
      audioElement.muted = !audioElement.muted;
      this.style.color = audioElement.muted ? 'var(--error)' : '';
      log(audioElement.muted ? '静音' : '取消静音');
    });

    // 音频事件
    audioElement.addEventListener('timeupdate', function() {
      if (isSeeking) return;
      const current = audioElement.currentTime;
      const duration = audioElement.duration;
      if (duration && !isNaN(duration) && isFinite(duration)) {
        const percent = (current / duration) * 100;
        progressBar.value = percent;
        progressBar.style.setProperty('--progress-percent', percent + '%');
        document.getElementById('currentTime').textContent = formatTime(current);
        document.getElementById('totalTime').textContent = formatTime(duration);
      }
      updateLyrics();
    });

    audioElement.addEventListener('ended', function() {
      log('曲目播放结束');
      playNext();
    });

    audioElement.addEventListener('play', function() {
      state.playing = true;
      updatePlayerBar();
    });

    audioElement.addEventListener('pause', function() {
      state.playing = false;
      updatePlayerBar();
    });

    audioElement.addEventListener('error', async function() {
      const err = audioElement.error;
      let msg = '音频播放错误';
      if (err) {
        const codes = ['', 'MEDIA_ERR_ABORTED', 'MEDIA_ERR_NETWORK', 'MEDIA_ERR_DECODE', 'MEDIA_ERR_SRC_NOT_SUPPORTED'];
        msg = codes[err.code] || '音频播放错误';
      }
      log(msg, 'error');
      state.playing = false;
      updatePlayerBar();

      // 尝试切换音源重播（限一次）
      const song = state.currentSong;
      if (song && !state.switchingSource && song.source !== 'server' && song.source !== 'local') {
        state.switchingSource = true;
        log('尝试切换音源: ' + song.name, 'warn');
        try {
          const switched = await switchSongSource(song);
          if (switched) {
            state.queue[state.queueIndex] = switched;
            state.currentSong = switched;
            await playSong(switched, state.queue, state.queueIndex, false);
            return;
          }
        } catch (err2) {
          log('切换音源失败: ' + err2.message, 'error');
        }
        state.switchingSource = false;
      }
    });

    // 快捷键
    document.addEventListener('keydown', function(e) {
      const tag = e.target.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;
      switch (e.code) {
        case 'Space':
          e.preventDefault();
          togglePlay();
          break;
        case 'ArrowLeft':
          if (e.ctrlKey || e.metaKey) {
            e.preventDefault();
            playPrev();
          } else if (state.currentSong) {
            e.preventDefault();
            audioElement.currentTime = Math.max(0, audioElement.currentTime - 5);
          }
          break;
        case 'ArrowRight':
          if (e.ctrlKey || e.metaKey) {
            e.preventDefault();
            playNext();
          } else if (state.currentSong) {
            e.preventDefault();
            const dur = audioElement.duration || 0;
            audioElement.currentTime = Math.min(dur, audioElement.currentTime + 5);
          }
          break;
        case 'ArrowUp':
          e.preventDefault();
          volumeBar.value = Math.min(1, parseFloat(volumeBar.value) + 0.05);
          audioElement.volume = parseFloat(volumeBar.value);
          break;
        case 'ArrowDown':
          e.preventDefault();
          volumeBar.value = Math.max(0, parseFloat(volumeBar.value) - 0.05);
          audioElement.volume = parseFloat(volumeBar.value);
          break;
      }
    });
  }

  // ---------- 初始化 ----------
  async function init() {
    log('音乐中心初始化...', 'info');

    // 初始音量
    audioElement.volume = 0.8;

    bindEvents();

    // 检查后端
    await checkBackend();
    if (state.backendReady) {
      await Promise.all([loadLocalSongs(), loadCollections()]);
    }

    // 默认显示本地音乐
    switchView('local');

    log('音乐中心初始化完成', 'success');

    // 定期检查后端
    setInterval(checkBackend, 30000);
  }

  // ============================================================
  // IPC 监听：接收来自 MCP 音乐工具的播放控制指令
  // 主进程 (main.js) 的播放控制 HTTP 服务 (端口 9091) 通过 IPC 转发指令
  // ============================================================
  let ipcRenderer = null;
  try {
    ipcRenderer = require('electron').ipcRenderer;
  } catch (e) {
    // 非 Electron 环境（如浏览器直接打开），静默忽略
  }

  if (ipcRenderer) {
    // 播放指定歌曲
    // data: { song: { id, source, name, artist, ... }, list: [...], index: number }
    ipcRenderer.on('music:play', (event, data) => {
      if (!data || !data.song) {
        log('[IPC] music:play 缺少歌曲信息', 'error');
        return;
      }
      const song = normalizeSong(data.song);
      const list = (data.list || []).map(normalizeSong);
      const playList = list.length ? list : [song];
      const playIndex = typeof data.index === 'number' ? data.index : 0;
      log(`[IPC] 收到播放指令: ${song.name} - ${song.artist}`, 'info');
      playSong(song, playList, playIndex);
      // 切换到搜索视图以便看到正在播放的歌曲
      if (playList.length > 1) {
        state.searchResults = playList;
        switchView('search');
      }
    });

    // 停止播放（暂停并重置到开头）
    ipcRenderer.on('music:stop', () => {
      log('[IPC] 收到停止指令', 'info');
      audioElement.pause();
      audioElement.currentTime = 0;
      state.playing = false;
      updatePlayerBar();
    });

    // 暂停
    ipcRenderer.on('music:pause', () => {
      log('[IPC] 收到暂停指令', 'info');
      audioElement.pause();
      state.playing = false;
      updatePlayerBar();
    });

    // 继续播放
    ipcRenderer.on('music:resume', () => {
      log('[IPC] 收到继续播放指令', 'info');
      if (state.currentSong) {
        audioElement.play().then(() => {
          state.playing = true;
          updatePlayerBar();
        }).catch(e => {
          log('[IPC] 继续播放失败: ' + e.message, 'error');
        });
      } else {
        log('[IPC] 没有当前歌曲，无法继续播放', 'warn');
      }
    });

    // 跳转到指定时间（快进/回退）
    // data.time: "2:30" 或 "1:02:30" 或 150（秒）
    ipcRenderer.on('music:seek', (event, data) => {
      if (!data || data.time === undefined) {
        log('[IPC] music:seek 缺少时间参数', 'error');
        return;
      }
      let seconds = 0;
      if (typeof data.time === 'string') {
        const parts = data.time.split(':').map(p => parseInt(p, 10) || 0);
        if (parts.length === 2) {
          seconds = parts[0] * 60 + parts[1];
        } else if (parts.length === 3) {
          seconds = parts[0] * 3600 + parts[1] * 60 + parts[2];
        } else if (parts.length === 1) {
          seconds = parts[0];
        }
      } else if (typeof data.time === 'number') {
        seconds = data.time;
      }
      const duration = audioElement.duration || 0;
      if (duration > 0 && seconds > duration) {
        seconds = duration;
        log(`[IPC] 跳转时间超过时长，已调整为: ${formatTime(seconds)}`, 'warn');
      }
      if (seconds < 0) seconds = 0;
      audioElement.currentTime = seconds;
      log(`[IPC] 跳转到: ${formatTime(seconds)}`, 'info');
      // 如果当前未播放，自动开始播放
      if (!state.playing && state.currentSong) {
        audioElement.play().then(() => {
          state.playing = true;
          updatePlayerBar();
        }).catch(() => {});
      }
    });

    // 下一首
    ipcRenderer.on('music:next', () => {
      log('[IPC] 收到下一首指令', 'info');
      playNext();
    });

    // 上一首
    ipcRenderer.on('music:prev', () => {
      log('[IPC] 收到上一首指令', 'info');
      playPrev();
    });

    // 设置循环模式
    // data.mode: 'all'（列表循环） | 'one'（单曲循环） | 'none'（顺序播放）
    ipcRenderer.on('music:loop_mode', (event, data) => {
      if (!data || !data.mode) {
        log('[IPC] music:loop_mode 缺少模式参数', 'error');
        return;
      }
      const validModes = ['all', 'one', 'none'];
      if (!validModes.includes(data.mode)) {
        log(`[IPC] 无效的循环模式: ${data.mode}`, 'error');
        return;
      }
      state.loopMode = data.mode;
      const labels = { all: '列表循环', one: '单曲循环', none: '顺序播放' };
      log(`[IPC] 循环模式设置为: ${labels[data.mode]}`, 'info');
      updatePlayerBar();
    });

    log('[IPC] 音乐控制 IPC 监听器已注册', 'success');
  }

  // 启动
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
