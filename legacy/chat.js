const chatArea = document.getElementById('chatArea');
const inputBox = document.getElementById('inputBox');
const sendBtn = document.getElementById('sendBtn');
const typingEl = document.getElementById('typing');

const BACKEND_URL = 'http://127.0.0.1:8001';
const DEVICE_ID = 'default-device';

// ---- API 璇锋眰澶达紙缁熶竴鎼哄甫璁惧 ID锛?---
function apiHeaders(extra = {}) {
  return { 'X-Device-Id': DEVICE_ID, ...extra };
}

// ---- 鏃堕棿鎴冲綊涓€鍖栧伐鍏凤紙鍏ㄥ眬澶嶇敤锛?---
// 鍚庣鍙兘杩斿洖绉掔骇/姣绾?epoch銆両SO 瀛楃涓叉垨鏁板瓧瀛楃涓诧紝缁熶竴杞负姣绾?epoch銆?function normalizeTs(ts) {
  if (ts === null || ts === undefined || ts === '') return null;
  if (ts instanceof Date) return ts.getTime();
  if (typeof ts === 'string') {
    const trimmed = ts.trim();
    // 绾暟瀛楀瓧绗︿覆锛堝彲鑳藉惈灏忔暟鐐癸級锛氱绾ф垨姣绾?epoch
    if (/^-?\d+(\.\d+)?$/.test(trimmed)) {
      const num = parseFloat(trimmed);
      if (isNaN(num)) return null;
      return num < 1e12 ? num * 1000 : num;
    }
    // ISO / RFC 鏃ユ湡瀛楃涓?    const parsed = Date.parse(trimmed);
    return isNaN(parsed) ? null : parsed;
  }
  if (typeof ts === 'number') {
    if (isNaN(ts) || ts === 0) return null;
    return ts < 1e12 ? ts * 1000 : ts;
  }
  return null;
}

// 浠庡巻鍙叉秷鎭璞℃彁鍙栧彲鎺掑簭鏃堕棿锛堟绉掔骇 epoch锛夈€?function _msgTime(msg) {
  if (!msg) return 0;
  const ts = normalizeTs(msg.timestamp) || normalizeTs(msg.created_at) || 0;
  return ts;
}

// ---- 宸︿晶鏍忓鑸?----
function sidebarNav(target) {
  // 瑙嗗浘闈㈡澘鏄犲皠锛氭墍鏈夊鑸洰鏍囬兘鍦ㄥ悓涓€绐楀彛鍐呭垏鎹紝涓嶅啀寮瑰嚭鐙珛绐楀彛
  const panelMap = {
    'chat': 'chat-panel',
    'visualization': 'visualization-panel',
    'monitor': 'monitor-panel',
    'intro': 'intro-panel',
    'extensions': 'extensions-panel',
    'settings': 'settings-panel',
  };

  const panelId = panelMap[target];
  if (panelId && document.getElementById(panelId)) {
    // 闅愯棌鎵€鏈夎鍥鹃潰鏉?    document.querySelectorAll('.view-panel').forEach(panel => {
      panel.classList.remove('active');
    });
    // 闅愯棌鎵€鏈夊姩鎬佸伐鍏烽潰鏉?    document.querySelectorAll('.dynamic-tool-panel').forEach(panel => {
      panel.classList.remove('active');
    });
    // 闅愯棌鍔ㄦ€佸伐鍏烽潰鏉垮鍣?    const panelsContainer = document.getElementById('dynamicToolPanels');
    if (panelsContainer) panelsContainer.classList.remove('active');
    // 鏄剧ず鐩爣闈㈡澘
    const targetPanel = document.getElementById(panelId);
    targetPanel.classList.add('active');

    // 鍒锋柊 iframe锛堥櫎鑱婂ぉ澶栵級锛岀‘淇濇瘡娆″垏鎹㈤兘鏄渶鏂扮姸鎬?    const iframe = targetPanel.querySelector('iframe');
    if (iframe && iframe.dataset.src && iframe.src !== iframe.dataset.src) {
      iframe.src = iframe.dataset.src;
    }
  }

  // 鏇存柊宸︿晶鏍忔縺娲荤姸鎬?  document.querySelectorAll('.sidebar-nav-item').forEach(item => {
    item.classList.remove('active');
  });
  document.querySelectorAll('.dynamic-tool-tab').forEach(tab => {
    tab.classList.remove('active');
  });
  if (event && event.currentTarget) {
    event.currentTarget.classList.add('active');
  }

  // 娉ㄦ剰锛氫笉鍐嶅彂閫?IPC 鎵撳紑鐙珛绐楀彛锛屾墍鏈夎鍥鹃兘鍦ㄥ綋鍓嶈亰澶╃獥鍙ｅ唴鍒囨崲
  console.log(`[sidebar] 鍒囨崲鍒? ${target}`);
}

// ---- 鍔ㄦ€佹墿灞曡蒋浠舵爣绛剧鐞?----
const openTools = new Map(); // toolId -> { tabEl, panelEl, toolName }

function openToolInChat(toolId, toolName) {
  console.log(`[tool] 鍐呭祵鎵撳紑鎵╁睍杞欢: ${toolName} (${toolId})`);

  // 濡傛灉宸叉墦寮€锛岀洿鎺ユ縺娲?  if (openTools.has(toolId)) {
    activateToolTab(toolId);
    return;
  }

  const tabsContainer = document.getElementById('dynamicToolTabs');
  const panelsContainer = document.getElementById('dynamicToolPanels');
  if (!tabsContainer || !panelsContainer) {
    console.error('[tool] 鍔ㄦ€佸伐鍏峰鍣ㄦ湭鎵惧埌锛屽欢杩熼噸璇?);
    setTimeout(() => openToolInChat(toolId, toolName), 100);
    return;
  }

  // 鍒涘缓鏍囩
  const tabEl = document.createElement('div');
  tabEl.className = 'dynamic-tool-tab';
  tabEl.id = `tool-tab-${toolId}`;
  tabEl.title = toolName;
  tabEl.innerHTML = `
    <div class="dynamic-tool-tab-info" onclick="activateToolTab('${toolId}')">
      <span class="dynamic-tool-tab-icon">馃洜</span>
      <span class="dynamic-tool-tab-label">${escapeHtml(toolName)}</span>
    </div>
    <span class="dynamic-tool-tab-close" onclick="closeToolTab('${toolId}', event)" title="鍏抽棴">脳</span>
  `;
  tabsContainer.appendChild(tabEl);

  // 鍒涘缓闈㈡澘
  const panelEl = document.createElement('div');
  panelEl.className = 'dynamic-tool-panel';
  panelEl.id = `tool-panel-${toolId}`;
  panelEl.innerHTML = `<iframe src="new_studio/${toolId}.html" data-src="new_studio/${toolId}.html" title="${escapeHtml(toolName)}"></iframe>`;
  panelsContainer.appendChild(panelEl);

  openTools.set(toolId, { tabEl, panelEl, toolName });

  // 婵€娲绘柊鎵撳紑鐨勫伐鍏?  activateToolTab(toolId);
}

function activateToolTab(toolId) {
  const tool = openTools.get(toolId);
  if (!tool) return;

  // 闅愯棌鎵€鏈夊浐瀹氶潰鏉?  document.querySelectorAll('.view-panel').forEach(panel => {
    panel.classList.remove('active');
  });
  // 闅愯棌鍏朵粬鍔ㄦ€佸伐鍏烽潰鏉?  document.querySelectorAll('.dynamic-tool-panel').forEach(panel => {
    panel.classList.remove('active');
  });
  // 鏄剧ず褰撳墠宸ュ叿闈㈡澘
  tool.panelEl.classList.add('active');
  // 纭繚闈㈡澘瀹瑰櫒澶勪簬婵€娲荤姸鎬?  const panelsContainer = document.getElementById('dynamicToolPanels');
  if (panelsContainer) panelsContainer.classList.add('active');

  // 鏇存柊鏍囩婵€娲荤姸鎬?  document.querySelectorAll('.sidebar-nav-item').forEach(item => {
    item.classList.remove('active');
  });
  document.querySelectorAll('.dynamic-tool-tab').forEach(tab => {
    tab.classList.remove('active');
  });
  tool.tabEl.classList.add('active');

  // 纭繚 iframe 宸插姞杞?  const iframe = tool.panelEl.querySelector('iframe');
  if (iframe && iframe.dataset.src && iframe.src !== iframe.dataset.src) {
    iframe.src = iframe.dataset.src;
  }

  console.log(`[tool] 鍒囨崲鍒版墿灞曡蒋浠? ${tool.toolName} (${toolId})`);
}

function closeToolTab(toolId, event) {
  if (event) event.stopPropagation();
  const tool = openTools.get(toolId);
  if (!tool) return;

  // 濡傛灉鍏抽棴鐨勬槸褰撳墠婵€娲荤殑锛屽厛鍒囨崲鍥炶亰澶╅潰鏉?  if (tool.tabEl.classList.contains('active')) {
    document.querySelectorAll('.view-panel').forEach(panel => panel.classList.remove('active'));
    document.querySelectorAll('.dynamic-tool-panel').forEach(panel => panel.classList.remove('active'));
    const panelsContainer = document.getElementById('dynamicToolPanels');
    if (panelsContainer) panelsContainer.classList.remove('active');
    document.getElementById('chat-panel').classList.add('active');
    document.querySelectorAll('.sidebar-nav-item').forEach(item => item.classList.remove('active'));
    document.querySelector('.sidebar-nav-item[onclick="sidebarNav(\'chat\')"]').classList.add('active');
  }

  // 绉婚櫎 DOM
  tool.tabEl.remove();
  tool.panelEl.remove();
  openTools.delete(toolId);

  console.log(`[tool] 鍏抽棴鎵╁睍杞欢: ${toolId}`);
}

function escapeHtml(text) {
  if (!text) return '';
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

// 鐩戝惉 iframe 涓墿灞曡蒋浠堕潰鏉垮彂鏉ョ殑鎵撳紑宸ュ叿娑堟伅
window.addEventListener('message', (event) => {
  const data = event.data;
  if (!data || data.type !== 'crowl-open-tool') return;
  if (data.toolId && data.toolName) {
    openToolInChat(data.toolId, data.toolName);
  }
});

// ---- 鏈湴鏃堕棿鏍煎紡鍖栵紙YYYY-MM-DD HH:MM:SS锛?---
function formatLocalDateTime(date) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

// ---- Markdown 娓叉煋锛堝熀浜?marked + KaTeX锛屾敮鎸佸畬鏁?Markdown 璇硶鍜屾暟瀛﹀叕寮忥級----
// 鍏ㄥ眬鍏紡鍗犱綅绗﹁鏁板櫒锛堥伩鍏嶅娆¤皟鐢?renderMarkdown 鏃跺崰浣嶇鍐茬獊锛?let _mathPlaceholderCounter = 0;

function renderMarkdown(text) {
  if (!text) return '';

  // 鍏滃簳锛氬鏋?marked 鎴?katex 鏈姞杞斤紝闄嶇骇鍒拌交閲忔鍒欏疄鐜?  if (typeof marked === 'undefined' || typeof katex === 'undefined') {
    console.warn('[renderMarkdown] marked 鎴?katex 鏈姞杞斤紝闄嶇骇鍒拌交閲忔覆鏌?);
    return _renderMarkdownLite(text);
  }

  try {
    // 绗?1 姝ワ細鎶藉彇鏁板鍏紡锛岀敤鍗犱綅绗︽浛鎹?    // 蹇呴』鍦?marked 瑙ｆ瀽涔嬪墠澶勭悊锛屽惁鍒?$ 浼氳 marked 褰撲綔鍏朵粬璇硶澶勭悊
    const mathStore = [];
    const sessionIdx = ++_mathPlaceholderCounter;

    function stashMath(match, expr, displayMode) {
      const idx = mathStore.length;
      mathStore.push({ expr: expr.trim(), displayMode: displayMode, raw: match });
      // 浣跨敤 Unicode 绉佺敤鍖哄瓧绗︿綔涓哄崰浣嶇锛岄伩鍏嶄笌浠讳綍鏂囨湰鍐茬獊
      return '\uE000MATH' + sessionIdx + '_' + idx + '_' + (displayMode ? 'D' : 'I') + '\uE001';
    }

    let processed = text;

    // 鍧楃骇鍏紡锛?$...$$锛堝厑璁歌法琛岋級
    processed = processed.replace(/\$\$([\s\S]+?)\$\$/g, (m, expr) => stashMath(m, expr, true));
    // 鍧楃骇鍏紡锛歕[...\]锛圠aTeX 椋庢牸锛屽厑璁歌法琛岋級
    processed = processed.replace(/\\\[([\s\S]+?)\\\]/g, (m, expr) => stashMath(m, expr, true));
    // 琛屽唴鍏紡锛?...$锛堜笉璺ㄨ锛屼笖 $ 鍚庝笉鑳界揣璺熺┖鐧斤紝$ 鍓嶄笉鑳芥槸鍙嶆枩鏉狅級
    // 鎺掗櫎 $ 鍚庣揣璺熺┖鐧芥垨琛屽熬锛屼互鍙婁环鏍煎満鏅紙濡?$5锛?    processed = processed.replace(/(^|[^\\$])\$([^\n$][^\n$]*?[^\n$\\])\$(?!\d)/g, (m, pre, expr) => {
      // 閬垮厤璇尮閰嶈揣甯侊紙濡?$5.99锛夊拰绌虹殑 $$
      if (expr.length < 1) return m;
      return pre + stashMath(m, expr, false);
    });
    // 琛屽唴鍏紡锛歕(...\)锛圠aTeX 椋庢牸锛?    processed = processed.replace(/\\\(([^\\\n]+?)\\\)/g, (m, expr) => stashMath(m, expr, false));

    // 绗?2 姝ワ細閰嶇疆 marked
    // 浣跨敤鍚屾妯″紡锛堝紓姝ュ叧闂級锛岄伩鍏嶆祦寮忔覆鏌撴椂鐨勬椂搴忛棶棰?    if (!marked._petAiConfigured && typeof marked.setOptions === 'function') {
      marked.setOptions({
        gfm: true,           // GitHub Flavored Markdown锛堣〃鏍笺€佸垹闄ょ嚎銆佷换鍔″垪琛級
        breaks: true,        // 鍗曟崲琛岃浆 <br>锛堥€傞厤鑱婂ぉ鍦烘櫙锛?        headerIds: false,    // 涓嶄负鏍囬鐢熸垚 id锛堥伩鍏嶉噸澶?id 璀﹀憡锛?        mangle: false,       // 涓嶈浆涔夐偖绠?        smartLists: true,    // 鏅鸿兘鍒楄〃
        smartypants: false,  // 涓嶈浆涔夊紩鍙凤紙淇濇寔鍘熸枃锛?      });
      marked._petAiConfigured = true;
    }

    // 绗?3 姝ワ細鐢?marked 瑙ｆ瀽 Markdown
    let html = marked.parse(processed);

    // 绗?4 姝ワ細鎶婃暟瀛﹀叕寮忓崰浣嶇鏇挎崲涓?KaTeX 娓叉煋缁撴灉
    mathStore.forEach((item, i) => {
      const placeholderD = '\uE000MATH' + sessionIdx + '_' + i + '_D\uE001';
      const placeholderI = '\uE000MATH' + sessionIdx + '_' + i + '_I\uE001';
      let rendered = '';
      try {
        rendered = katex.renderToString(item.expr, {
          displayMode: item.displayMode,
          throwOnError: false,      // 鍑洪敊鏃舵樉绀哄師鍏紡锛屼笉鎶涘紓甯?          output: 'html',           // HTML 杈撳嚭锛堟瘮 mathml 鍏煎鎬уソ锛?          strict: 'ignore',         // 瀹藉妯″紡锛屼笉寮哄埗涓ユ牸璇硶
          trust: false,             // 瀹夊叏锛氫笉淇′换杈撳叆锛堥槻姝?XSS锛?          macros: {                 // 甯哥敤瀹忓畾涔?            '\\R': '\\mathbb{R}',
            '\\N': '\\mathbb{N}',
            '\\Z': '\\mathbb{Z}',
            '\\Q': '\\mathbb{Q}',
            '\\C': '\\mathbb{C}',
          },
        });
      } catch (e) {
        console.warn('[renderMarkdown] KaTeX 娓叉煋澶辫触:', e.message, '鍏紡:', item.expr);
        // 娓叉煋澶辫触鏃跺洖閫€涓轰唬鐮佸舰寮忔樉绀哄師鍏紡锛屼究浜庢帓鏌?        const escaped = item.expr
          .replace(/&/g, '&amp;')
          .replace(/</g, '&lt;')
          .replace(/>/g, '&gt;');
        rendered = '<code class="katex-error" title="' + e.message + '">' + escaped + '</code>';
      }
      html = html.split(placeholderD).join(rendered);
      html = html.split(placeholderI).join(rendered);
    });

    return html;
  } catch (e) {
    console.error('[renderMarkdown] 娓叉煋澶辫触锛岄檷绾у埌杞婚噺瀹炵幇:', e);
    return _renderMarkdownLite(text);
  }
}

// ---- 杞婚噺 Markdown 娓叉煋锛堥檷绾ф柟妗堬紝褰?marked/katex 涓嶅彲鐢ㄦ椂浣跨敤锛?---
function _renderMarkdownLite(text) {
  if (!text) return '';
  let html = text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
  html = html.replace(/```(\w*)\n?([\s\S]*?)```/g, '<pre><code class="lang-$1">$2</code></pre>');
  html = html.replace(/`([^`\n]+)`/g, '<code>$1</code>');
  html = html.replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
  html = html.replace(/\*([^*\n]+)\*/g, '<em>$1</em>');
  html = html.replace(/\n/g, '<br>');
  return html;
}

// ---- 椤甸潰鍔犺浇鏃朵粠鍚庣鎭㈠鍘嗗彶 ----
async function loadHistory() {
  try {
    // 閲嶆柊鍔犺浇鍓嶅厛娓呯┖褰撳墠鐣岄潰涓殑鍘嗗彶娑堟伅锛岄伩鍏嶉噸澶嶈拷鍔犳垨椤哄簭閿欎贡
    const existing = chatArea.querySelectorAll('.msg-user, .msg-bot, .task-reminder');
    existing.forEach(m => m.remove());

    // 绂佺敤娴忚鍣ㄧ紦瀛橈紝纭繚娓呯┖璁板繂鍚庝笉浼氳鍒版棫鍘嗗彶
    const res = await fetch(`${BACKEND_URL}/chat/history`, {
      headers: apiHeaders(),
      cache: 'no-store',
    });
    if (!res.ok) return;
    const data = await res.json();
    // 鍚庣杩斿洖 messages 瀛楁锛屽吋瀹规棫鐗?history 瀛楁
    const history = data.messages || data.history || [];
    if (history.length === 0) return;

    // 鍏煎涓嶅悓鍚庣鐗堟湰锛氭湁鐨勮繑鍥?created_at DESC锛堟渶鏂板湪鍓嶏級锛屾湁鐨勮繑鍥?ASC锛堟渶鏃у湪鍓嶏級銆?    // 缁熶竴鎸夌湡瀹炲垱寤烘椂闂达紙timestamp / created_at锛夋搴忔帓鍒楋紝鏃堕棿鐩稿悓鍒欐寜 id 鍗囧簭銆?    const sortedHistory = history.slice().sort((a, b) => {
      const ta = _msgTime(a);
      const tb = _msgTime(b);
      if (ta !== tb) return ta - tb;
      const ia = typeof a.id === 'number' ? a.id : 0;
      const ib = typeof b.id === 'number' ? b.id : 0;
      return ia - ib;
    });

    // 鍏抽敭锛氬厛鎶?typing 鎸囩ず鍣ㄧЩ鍒?chatArea 鏈熬銆?    // addMessage / createBotMessageElement 浣跨敤 insertBefore(el, typingEl)
    // 鎻掑叆鏂版秷鎭€傝嫢 typingEl 鍦ㄦ渶鍓嶉潰锛屾瘡娆℃彃鍏ラ兘浼氳窇鍒版渶鍓嶉潰锛屽鑷?    // 鍘嗗彶娑堟伅椤哄簭瀹屽叏棰犲€掞紙鏈€鏂版秷鎭湪鏈€涓婇潰锛夈€傛妸瀹冪Щ鍒版湯灏惧悗锛?    // insertBefore 绛変环浜?appendChild锛屽嵆鍙寜 sortedHistory 椤哄簭姝ｇ‘娓叉煋銆?    if (typingEl) {
      chatArea.appendChild(typingEl);
    }

    for (const msg of sortedHistory) {
      // 浠庡巻鍙叉秷鎭噸寤哄厓淇℃伅锛氫紭鍏堜娇鐢ㄦ湇鍔＄淇濆瓨鐨勫畬鏁?usage锛?      // 缂哄け鏃跺吋瀹规棫鏁版嵁锛堝彧鏈?tokens_used锛夈€?      let meta = msg.meta || null;
      if (!meta && (msg.completion_tokens || msg.prompt_tokens || msg.tokens_used)) {
        const total = msg.tokens_used || ((msg.prompt_tokens || 0) + (msg.completion_tokens || 0));
        meta = {
          usage: {
            prompt_tokens: msg.prompt_tokens || 0,
            completion_tokens: msg.completion_tokens || 0,
            total_tokens: total,
          }
        };
      }
      // 淇锛氬厓淇℃伅鏃堕棿蹇呴』浣跨敤鏈嶅姟绔瓨鍌ㄧ殑鐪熷疄鍒涘缓鏃堕棿锛岃€屼笉鏄鎴风褰撳墠鏃堕棿銆?      // 鏃犺鏄惁鏈?token/usage锛岄兘涓哄綋鍓嶆秷鎭垱寤烘渶灏?meta 浠ヤ繚鐣欑湡瀹炴椂闂存埑锛?      // 閬垮厤 addMessageMeta 鍥犵己灏?timestamp 鑰屽洖閫€鍒?Date.now()銆?      const msgTs = msg.timestamp || msg.created_at || null;
      if (!meta) {
        meta = {};
      }
      meta.timestamp = msgTs;
      if (msg.role === 'user') {
        // 鑻ュ巻鍙茬敤鎴锋秷鎭寘鍚浘鐗囷紝浣跨敤甯﹀浘鐗囩殑娓叉煋鏂瑰紡
        if (msg.images && msg.images.length > 0) {
          addMessageWithImages(msg.content, msg.images, msgTs);
        } else {
          addMessage(msg.content, 'user', msgTs);
        }
      } else if (msg.role === 'assistant') {
        // 浼樺厛浣跨敤 timeline 鏍煎紡
        if (msg.timeline && msg.timeline.length > 0) {
          addBotMessageFromTimeline(msg.timeline, msg.error, null, meta);
        } else if (msg.thinking !== undefined || msg.tool_calls !== undefined || msg.tools !== undefined || msg.reply !== undefined) {
          // 鍏煎 display_record 鏍煎紡锛氬悗绔瓨鍌ㄤ负 content/thinking/tool_calls锛?          // 娓叉煋鏃堕渶瑕佽浆鎹负 addBotMessageFromRecord 璁よ瘑鐨?reply/tools
          addBotMessageFromRecord({
            thinking: msg.thinking,
            tools: msg.tool_calls || msg.tools,
            reply: msg.reply || msg.content,
            content: msg.content,
            error: msg.error,
            meta: meta,
          });
        } else {
          // 鍏煎鏈€鏃ф牸寮忥細浠?content 涓В鏋?<think> 鏍囩
          const thinkMatch = msg.content.match(/<think>([\s\S]*?)<\/think>/);
          const thinkContent = thinkMatch ? thinkMatch[1].trim() : '';
          const replyText = msg.content.replace(/<think>[\s\S]*?<\/think>\s*/, '').trim();
          addBotMessage(replyText, thinkContent, meta);
        }
      }
    }
  } catch (err) {
    console.warn('鍔犺浇鍘嗗彶澶辫触:', err.message);
  }
}

// ---- 浠?timeline 鏁扮粍娓叉煋鍘嗗彶娑堟伅 ----
// messageEl 鍙€夛細浼犲叆宸插垱寤哄ソ鐨?.msg-bot 鍏冪礌锛堢敤浜庢祴璇曟垨澶栭儴鎺у埗锛夛紝鍚﹀垯鑷姩鍒涘缓
// meta 鍙€夛細鐪熷疄 token usage / 鑰楁椂 / 妯″瀷淇℃伅
function addBotMessageFromTimeline(timeline, error, messageEl, meta) {
  const ts = meta ? (meta.timestamp || meta.created_at) : null;
  const el = messageEl || createBotMessageElement(ts);
  const processBody = el.querySelector('.process-body');
  const replySection = el.querySelector('.reply-section');
  let processCount = 0;

  for (const item of timeline) {
    if (item.type === 'reply') {
      replySection.appendChild(createTimelineBlock(item));
    } else if (item.type === 'tool') {
      // 宸ュ叿鍧椾娇鐢ㄦ柊鐨?appendToolBlock锛堝甫鎶樺彔/灞曞紑鍔熻兘锛?      const block = appendToolBlock(processBody, item.name, item.args);
      // 鍘嗗彶娑堟伅鐨勫伐鍏峰凡缁忓畬鎴愶紝绔嬪嵆鏍囪涓哄畬鎴愮姸鎬?      if (item.result !== null && item.result !== undefined) {
        completeToolBlock(block, item.result, (item.result && item.result.error) ? item.result.error : null, item.sub_timeline);
      } else {
        completeToolBlock(block, null, '鏃犵粨鏋?, item.sub_timeline);
      }
      processCount++;
    } else if (item.type === 'thinking') {
      // 鍘嗗彶鎬濊€冨潡涔熶娇鐢ㄥ彲鎶樺彔鐨?appendTimelineBlock锛屼繚鎸佷笌娴佸紡涓€鑷?      const block = appendTimelineBlock(processBody, 'thinking');
      block.querySelector('.tl-body').textContent = item.content || '';
      processCount++;
    } else {
      processBody.appendChild(createTimelineBlock(item));
      processCount++;
    }
  }
  if (error) {
    const errDiv = document.createElement('div');
    errDiv.className = 'tl-error';
    errDiv.textContent = '鉂?' + error;
    processBody.appendChild(errDiv);
    processCount++;
  }

  // 鍘嗗彶娑堟伅榛樿鎶樺彔杩囩▼鍖?  if (processCount > 0) {
    showProcessSection(el);
    updateProcessTitle(el, processCount);
    collapseProcess(el);
  } else {
    // 娌℃湁鎬濊€?宸ュ叿璋冪敤锛岄殣钘忚繃绋嬪尯
    el.querySelector('.process-section').style.display = 'none';
  }

  // 杩藉姞鐪熷疄鍏冧俊鎭?  if (meta) addMessageMeta(el, meta);
}

// ---- 鍒涘缓鍗曚釜 timeline 鍧楋紙鐢ㄤ簬鍘嗗彶娓叉煋锛屼粎鐢ㄤ簬 thinking 鍜?reply锛?---
function createTimelineBlock(item) {
  const block = document.createElement('div');
  block.className = 'tl-block tl-' + item.type;

  const header = document.createElement('div');
  header.className = 'tl-header';

  if (item.type === 'thinking') {
    header.innerHTML = '<span class="tl-icon">馃挱</span> 鎬濊€?;
  } else if (item.type === 'reply') {
    header.innerHTML = '<span class="tl-icon">馃挰</span> 鍥炲';
  }
  block.appendChild(header);

  const body = document.createElement('div');
  body.className = 'tl-body';
  body.innerHTML = renderMarkdown(item.content || '');
  block.appendChild(body);
  return block;
}

// ---- 鍏煎鏃?display_record 鏍煎紡锛堟棤 timeline 瀛楁锛?---
function addBotMessageFromRecord(record) {
  const timeline = [];
  if (record.thinking) {
    // 澶氳疆鎬濊€冪敤 --- 鍒嗛殧锛屾瘡娈典綔涓轰竴涓?thinking 鍧?    const parts = record.thinking.split('\n\n---\n\n');
    for (const p of parts) {
      if (p.trim()) timeline.push({ type: 'thinking', content: p });
    }
  }
  for (const tool of (record.tools || [])) {
    timeline.push({ type: 'tool', name: tool.name, args: tool.args, result: tool.result });
  }
  if (record.reply) {
    timeline.push({ type: 'reply', content: record.reply });
  }
  if (timeline.length > 0) {
    addBotMessageFromTimeline(timeline, record.error, null, record.meta);
  } else {
    addBotMessage(record.content || '', '', record.meta);
  }
}

// ---- 鍙戦€佹秷鎭?----
let isStreaming = false;
let abortController = null; // 鐢ㄤ簬鎵嬪姩缁堟瀵硅瘽娴?
// ---- 鍥剧墖杈撳叆澶勭悊 ----
let pendingImages = []; // {dataUrl, name, size}
const MAX_IMAGES = 5;
const MAX_IMAGE_SIZE = 4 * 1024 * 1024; // 4MB

const imageFileInput = document.getElementById('imageFileInput');
const imagePreviewBar = document.getElementById('imagePreviewBar');

// 鏂囦欢閫夋嫨
imageFileInput.addEventListener('change', (e) => {
  const files = Array.from(e.target.files || []);
  for (const f of files) {
    addImageFile(f);
  }
  imageFileInput.value = ''; // 鍏佽閲嶅閫夊悓涓€鏂囦欢
});

// 绮樿创鍥剧墖
inputBox.addEventListener('paste', (e) => {
  const items = e.clipboardData?.items;
  if (!items) return;
  for (const item of items) {
    if (item.type.startsWith('image/')) {
      e.preventDefault();
      const file = item.getAsFile();
      if (file) addImageFile(file);
    }
  }
});

// 鎷栨斁鍥剧墖
inputBox.addEventListener('dragover', (e) => {
  e.preventDefault();
  inputBox.style.borderColor = 'var(--info)';
});
inputBox.addEventListener('dragleave', () => {
  inputBox.style.borderColor = '';
});
inputBox.addEventListener('drop', (e) => {
  e.preventDefault();
  inputBox.style.borderColor = '';
  const files = Array.from(e.dataTransfer?.files || []);
  for (const f of files) {
    if (f.type.startsWith('image/')) {
      addImageFile(f);
    }
  }
});

function addImageFile(file) {
  if (!file.type.startsWith('image/')) return;
  if (pendingImages.length >= MAX_IMAGES) {
    alert(`鏈€澶氬彧鑳戒笂浼?${MAX_IMAGES} 寮犲浘鐗嘸);
    return;
  }
  if (file.size > MAX_IMAGE_SIZE) {
    alert(`鍥剧墖 "${file.name}" 瓒呰繃 ${MAX_IMAGE_SIZE / 1024 / 1024}MB 闄愬埗`);
    return;
  }
  const reader = new FileReader();
  reader.onload = (ev) => {
    pendingImages.push({
      dataUrl: ev.target.result,
      name: file.name,
      size: file.size,
    });
    renderImagePreviews();
  };
  reader.readAsDataURL(file);
}

function removeImage(index) {
  pendingImages.splice(index, 1);
  renderImagePreviews();
}

function renderImagePreviews() {
  if (pendingImages.length === 0) {
    imagePreviewBar.classList.remove('show');
    imagePreviewBar.innerHTML = '';
    return;
  }
  imagePreviewBar.classList.add('show');
  imagePreviewBar.innerHTML = pendingImages.map((img, i) => `
    <div class="image-preview-item">
      <img src="${img.dataUrl}" alt="${escapeHtml(img.name)}">
      <button class="image-preview-remove" onclick="removeImage(${i})">&times;</button>
    </div>
  `).join('');
}

function extractBase64Images() {
  // 浠?dataUrl 涓彁鍙栫函 base64 鍜?mime type
  return pendingImages.map(img => {
    const match = img.dataUrl.match(/^data:(image\/\w+);base64,(.*)$/);
    if (match) {
      return { mime: match[1], base64: match[2] };
    }
    return { mime: 'image/png', base64: img.dataUrl };
  });
}

async function sendMessage() {
  // 瀵硅瘽杩涜涓細鍙戦€侀敭鍙樹负鍋滄閿紝鐐瑰嚮鍒欐墜鍔ㄧ粓姝㈠璇?  if (isStreaming) {
    stopStreaming();
    return;
  }

  const text = inputBox.value.trim();
  const hasImages = pendingImages.length > 0;
  if (!text && !hasImages) return;

  // 鐢ㄦ埛鍙戦€佹柊娑堟伅鏃跺仠姝㈡鍦ㄨ繘琛岀殑 TTS 鎾斁
  if (window.voiceStopTTS) {
    window.voiceStopTTS();
  }

  // 鏄剧ず鐢ㄦ埛娑堟伅锛堝惈鍥剧墖缂╃暐鍥撅級锛岃褰曠湡瀹炲彂閫佹椂闂存埑
  const nowTs = Date.now();
  if (hasImages) {
    addMessageWithImages(text, pendingImages, nowTs);
  } else {
    addMessage(text, 'user', nowTs);
  }
  inputBox.value = '';
  // 骞虫粦杩囨浮鍥炴渶灏忛珮搴︼紝閬垮厤楂樺害绐佸彉閫犳垚瑙嗚鍗￠】
  adjustTextareaHeight();
  // 鐢ㄦ埛鍙戦€佹柊娑堟伅鏃跺己鍒舵粴鍔ㄥ埌搴曢儴
  forceScrollToBottom();

  // 鎻愬彇鍥剧墖 base64
  const images = hasImages ? extractBase64Images() : [];
  // 娓呯┖寰呭彂閫佸浘鐗?  pendingImages = [];
  renderImagePreviews();

  await sendActionMessage(text, images);
}

function addMessageWithImages(text, images, timestamp) {
  const el = document.createElement('div');
  el.className = 'msg msg-user';

  let html = '';
  if (text) {
    html += '<div>' + escapeHtml(text) + '</div>';
  }
  if (images && images.length > 0) {
    html += '<div style="display:flex;gap:4px;margin-top:6px;flex-wrap:wrap;">';
    for (const img of images) {
      // 鍏煎寰呭彂閫侀瑙堟牸寮?{ dataUrl } 涓庡巻鍙茶褰曟牸寮?{ mime, base64 }
      const src = img.dataUrl || (img.base64 ? `data:${img.mime || 'image/png'};base64,${img.base64}` : '');
      if (src) {
        html += `<img src="${src}" style="width:80px;height:80px;object-fit:cover;border-radius:6px;">`;
      }
    }
    html += '</div>';
  }
  el.innerHTML = html;
  // 淇濈暀娑堟伅鐪熷疄鏃堕棿鎴冲埌 dataset
  const ts = normalizeTs(timestamp);
  if (ts) {
    el.dataset.timestamp = String(ts);
  }
  // 鎻掑叆鍒?typing 鎸囩ず鍣ㄤ箣鍓嶏紝淇濊瘉鐢ㄦ埛娑堟伅濮嬬粓浣嶄簬鍔╂墜鍥炲涔嬪墠
  chatArea.insertBefore(el, typingEl);
  scrollToBottom();
}

// ---- MCP 鐘舵€佺伅锛氬伐鍏疯皟鐢ㄦ椂缁胯壊鍛煎惛闂儊 ----
function setMcpToolActive(active) {
  const dot = document.getElementById('mcpDot');
  if (!dot) return;
  if (active) {
    dot.classList.add('mcp-tool-active');
  } else {
    dot.classList.remove('mcp-tool-active');
  }
}

// ---- 鍏ㄥ眬浜嬩欢濮旀墭锛氬鐞嗘墍鏈?.tl-header 鐨勭偣鍑绘姌鍙?灞曞紑 ----
// 浣跨敤浜嬩欢濮旀墭纭繚鍔ㄦ€佺敓鎴愩€佹祦寮忔洿鏂般€佸巻鍙插姞杞界殑鍧楅兘鑳芥纭搷搴旂偣鍑?// 瑕嗙洊 thinking 鍧楋紙toggle collapsed锛夊拰 tool 鍧楋紙toggle expanded锛?document.addEventListener('click', (e) => {
  // 鏌ユ壘鏈€杩戠殑 .tl-header 绁栧厛锛堢偣鍑?header 鍐呯殑瀛愬厓绱犱篃鑳借Е鍙戯級
  const header = e.target.closest('.tl-header');
  if (!header) return;

  // 鏌ユ壘鎵€灞炵殑 .tl-block
  const block = header.closest('.tl-block');
  if (!block) return;

  // 蹇界暐 reply 鍧楋紙鍥炲鍧椾笉鍙姌鍙狅級
  if (block.classList.contains('tl-reply')) return;

  // 蹇界暐 header 鍐呯殑鎸夐挳鐐瑰嚮锛堝纭鍒犻櫎鎸夐挳锛?  if (e.target.closest('button')) return;

  // thinking 鍧楋細toggle collapsed 绫?  if (block.classList.contains('tl-thinking')) {
    block.classList.toggle('collapsed');
    e.stopPropagation();
    return;
  }

  // tool 鍧楋細toggle expanded 绫?  if (block.classList.contains('tl-tool')) {
    block.classList.toggle('expanded');
    e.stopPropagation();
    return;
  }
});

// ---- 鎶樺彔杈呭姪鍑芥暟 ----
function showProcessSection(el) {
  el.querySelector('.process-section').style.display = '';
}

function collapseProcess(el) {
  const body = el.querySelector('.process-body');
  const arrow = el.querySelector('.process-arrow');
  body.style.display = 'none';
  arrow.textContent = '鈻?;
  el.querySelector('.process-section').classList.add('collapsed');
}

function expandProcess(el) {
  const body = el.querySelector('.process-body');
  const arrow = el.querySelector('.process-arrow');
  body.style.display = '';
  arrow.textContent = '鈻?;
  el.querySelector('.process-section').classList.remove('collapsed');
}

function updateProcessTitle(el, count) {
  el.querySelector('.process-title').textContent =
    '鎬濊€冭繃绋嬩笌宸ュ叿璋冪敤 (' + count + ')';
}

// ---- 杩藉姞 timeline 鍧楀埌瀹瑰櫒 ----
// thinking/tool 榛樿鎶樺彔锛宺eply 濮嬬粓灞曞紑
function appendTimelineBlock(timelineEl, type) {
  const block = document.createElement('div');
  block.className = 'tl-block tl-' + type + (type === 'thinking' ? ' collapsed' : '');

  const header = document.createElement('div');
  header.className = 'tl-header';
  if (type === 'thinking') {
    header.innerHTML =
      '<span class="tl-toggle">鈻?/span>' +
      '<span class="tl-icon">馃挱</span> 鎬濊€?;
  } else if (type === 'tool') {
    header.innerHTML = '<span class="tl-icon">馃敡</span> 宸ュ叿璋冪敤';
  } else if (type === 'reply') {
    header.innerHTML = '<span class="tl-icon">馃挰</span> 鍥炲';
  }
  block.appendChild(header);

  const body = document.createElement('div');
  body.className = 'tl-body';
  block.appendChild(body);

  // 鐐瑰嚮鎶樺彔/灞曞紑鐢卞叏灞€浜嬩欢濮旀墭澶勭悊锛坉ocument.addEventListener锛夛紝
  // 姝ゅ涓嶅啀缁戝畾 per-element click 鐩戝惉鍣紝閬垮厤涓庝簨浠跺鎵橀噸澶?toggle 瀵艰嚧澶辨晥

  timelineEl.appendChild(block);
  return block;
}

// ---- 宸ュ叿璋冪敤鍧楋細鍒涘缓甯︽姌鍙?灞曞紑鍔熻兘鐨勫伐鍏峰潡 ----
// 榛樿鎶樺彔锛岀偣鍑?header 鍙睍寮€鏌ョ湅璇︾粏淇℃伅锛堝弬鏁般€佺粨鏋溿€佽繘搴︽潯銆佸厓淇℃伅锛?function appendToolBlock(timelineEl, toolName, args) {
  const block = document.createElement('div');
  block.className = 'tl-block tl-tool';

  // ---- Header锛堝缁堝彲瑙侊級锛氬浘鏍?+ 宸ュ叿鍚?+ 绠€瑕佸弬鏁?+ 鐘舵€佸窘绔?----
  const header = document.createElement('div');
  header.className = 'tl-header';

  // 鏋勯€犵畝瑕佸弬鏁版憳瑕侊紙鐢ㄤ簬 header 鏄剧ず锛?  let summary = '';
  try {
    const argsObj = typeof args === 'string' ? JSON.parse(args) : (args || {});
    // 浼樺厛鏄剧ず鏈夋剰涔夌殑瀛楁
    const keys = ['path', 'file_path', 'command', 'task', 'message', 'url', 'query', 'first_message', 'text'];
    for (const k of keys) {
      if (argsObj[k] !== undefined) {
        let v = String(argsObj[k]);
        if (v.length > 40) v = v.slice(0, 37) + '...';
        summary = k + '=' + v;
        break;
      }
    }
    if (!summary) {
      // 娌℃湁鍖归厤瀛楁锛屾樉绀哄弬鏁版暟閲?      const argKeys = Object.keys(argsObj);
      if (argKeys.length === 0) summary = '鏃犲弬鏁?;
      else if (argKeys.length === 1) summary = argKeys[0];
      else summary = argKeys.length + ' 涓弬鏁?;
    }
  } catch (e) {
    summary = '';
  }

  header.innerHTML =
    '<span class="tl-toggle">鈻?/span>' +
    '<span class="tl-icon">馃敡</span>' +
    '<span class="tl-tool-name">' + escapeHtml(toolName || '宸ュ叿') + '</span>' +
    '<span class="tl-tool-summary">' + escapeHtml(summary) + '</span>' +
    '<span class="tl-tool-status running"><span class="tl-spinner" style="width:8px;height:8px;border-width:1.5px;"></span>鎵ц涓?/span>';
  block.appendChild(header);

  // ---- Body锛堥粯璁ら殣钘忥紝灞曞紑鍚庢樉绀猴級锛氳繘搴︽潯 + 鍙傛暟璇︽儏 + 宓屽瀵硅瘽 + 缁撴灉 + 鍏冧俊鎭?----
  const body = document.createElement('div');
  body.className = 'tl-body';

  // 杩涘害鏉★紙鎵ц涓樉绀猴級
  const progressDiv = document.createElement('div');
  progressDiv.className = 'tl-tool-progress show';
  progressDiv.innerHTML = '<div class="tl-tool-progress-bar"></div>';
  body.appendChild(progressDiv);

  // 鍙傛暟璇︽儏
  const argsDiv = document.createElement('div');
  argsDiv.className = 'tl-tool-args';
  argsDiv.innerHTML = '<span class="tl-tool-args-label">鍙傛暟:</span>' + escapeHtml(JSON.stringify(args || {}, null, 2));
  body.appendChild(argsDiv);

  // 宓屽瀵硅瘽鍖猴紙鐢ㄤ簬灞曠ず宸ュ叿鍐呴儴妯″瀷鐨勬€濊€冦€佸瓙宸ュ叿璋冪敤銆佸洖澶嶏級
  const nestedDiv = document.createElement('div');
  nestedDiv.className = 'tl-nested-process timeline';
  body.appendChild(nestedDiv);

  // 缁撴灉鍗犱綅锛堝伐鍏疯繑鍥炲悗濉厖锛?  const resultDiv = document.createElement('div');
  resultDiv.className = 'tl-tool-result';
  resultDiv.innerHTML = '<span class="tl-spinner"></span>绛夊緟缁撴灉...';
  body.appendChild(resultDiv);

  // 鍏冧俊鎭紙鑰楁椂銆佺姸鎬佺瓑锛屽伐鍏峰畬鎴愬悗濉厖锛?  const metaDiv = document.createElement('div');
  metaDiv.className = 'tl-tool-meta';
  metaDiv.style.display = 'none';
  body.appendChild(metaDiv);

  block.appendChild(body);

  // 鐐瑰嚮鎶樺彔/灞曞紑鐢卞叏灞€浜嬩欢濮旀墭澶勭悊锛坉ocument.addEventListener锛夛紝
  // 姝ゅ涓嶅啀缁戝畾 per-element click 鐩戝惉鍣紝閬垮厤涓庝簨浠跺鎵橀噸澶?toggle 瀵艰嚧澶辨晥

  // 璁板綍寮€濮嬫椂闂达紝鐢ㄤ簬璁＄畻鑰楁椂
  block._toolStartTime = Date.now();

  timelineEl.appendChild(block);
  return block;
}

// ---- 娓叉煋宓屽瀛?timeline锛堝伐鍏峰唴閮ㄦā鍨嬬殑鎬濊€冦€佸瓙宸ュ叿璋冪敤銆佸洖澶嶏級----
// 杩斿洖鍒涘缓鐨勫瓙鍧楁暟缁勶紝渚夸簬鍚庣画杩藉姞鏇存柊
// 鍏煎涓ょ瀛愪簨浠舵牸寮忥細
//   - 娴佸紡瀹炴椂鏍煎紡锛歵hinking / tool_start / tool_result / reply
//   - 鍘嗗彶褰掓。鏍煎紡锛歵hinking / tool锛堝惈 result/sub_timeline锛? reply
function renderSubTimeline(container, subTimeline) {
  if (!container || !subTimeline || subTimeline.length === 0) return [];
  const blocks = [];
  let pendingTool = null; // 绛夊緟 tool_result 鐨?tool_start 鍧?  for (const item of subTimeline) {
    if (!item || !item.type) continue;
    if (item.type === 'thinking') {
      const block = appendTimelineBlock(container, 'thinking');
      block.querySelector('.tl-body').textContent = item.content || '';
      blocks.push(block);
    } else if (item.type === 'reply') {
      const block = appendTimelineBlock(container, 'reply');
      block.querySelector('.tl-body').innerHTML = renderMarkdown(item.content || '');
      blocks.push(block);
    } else if (item.type === 'tool') {
      const block = appendToolBlock(container, item.name, item.args);
      if (item.result !== undefined && item.result !== null) {
        const err = (item.result && item.result.error) ? item.result.error : null;
        completeToolBlock(block, item.result, err, item.sub_timeline);
      }
      blocks.push(block);
    } else if (item.type === 'tool_start') {
      pendingTool = appendToolBlock(container, item.name, item.args);
      blocks.push(pendingTool);
    } else if (item.type === 'tool_result') {
      const targetBlock = pendingTool || container.querySelector('.tl-tool:last-child');
      if (targetBlock) {
        const err = (item.result && item.result.error) ? item.result.error : null;
        completeToolBlock(targetBlock, item.result, err);
      }
      pendingTool = null;
    }
  }
  return blocks;
}

// ---- 灏嗗崟鏉″瓙浜嬩欢杩藉姞鍒扮埗宸ュ叿鍧楃殑宓屽瀵硅瘽鍖猴紙鏀寔娴佸紡锛?---
function appendSubEvent(parentToolBlock, subEvent, state) {
  if (!parentToolBlock || !subEvent || !subEvent.type) return;
  const container = parentToolBlock.querySelector('.tl-nested-process');
  if (!container) return;

  const type = subEvent.type;

  // ---- 宓屽娴佸紡娓叉煋鑺傛祦锛堥伩鍏嶆瘡涓?token 閲嶆覆鏌撳鑷村崱椤匡級----
  if (!state._replyRAF) state._replyRAF = 0;
  if (!state._thinkingRAF) state._thinkingRAF = 0;
  function scheduleNestedReply() {
    if (state._replyRAF) return;
    state._replyRAF = requestAnimationFrame(() => {
      state._replyRAF = 0;
      if (state.replyBlock) {
        const b = state.replyBlock.querySelector('.tl-body');
        // 宓屽瀛?Agent 娴佸紡闃舵涔熺敤绾枃鏈紝缁撴潫鏃跺啀娓叉煋 Markdown
        if (b) b.textContent = state.replyText;
      }
    });
  }
  function scheduleNestedThinking() {
    if (state._thinkingRAF) return;
    state._thinkingRAF = requestAnimationFrame(() => {
      state._thinkingRAF = 0;
      if (state.thinkingBlock) {
        const b = state.thinkingBlock.querySelector('.tl-body');
        if (b) b.textContent = state.thinkingText;
      }
    });
  }
  function flushNested() {
    if (state._replyRAF) { cancelAnimationFrame(state._replyRAF); state._replyRAF = 0; }
    if (state.replyBlock) {
      const b = state.replyBlock.querySelector('.tl-body');
      // 瀛?Agent 娴佺粨鏉熸椂涓€娆℃€ф覆鏌?Markdown
      if (b) b.innerHTML = renderMarkdown(state.replyText);
    }
    if (state._thinkingRAF) { cancelAnimationFrame(state._thinkingRAF); state._thinkingRAF = 0;
      if (state.thinkingBlock) {
        const b = state.thinkingBlock.querySelector('.tl-body');
        if (b) b.textContent = state.thinkingText;
      }
    }
  }

  // === 瀛?Agent 鐢熷懡鍛ㄦ湡浜嬩欢 ===
  if (type === 'lifecycle') {
    const action = subEvent.action;
    if (action === 'start') {
      // 瀛?Agent 寮€濮嬶細鍒涘缓涓€涓瓙 Agent 宸ュ叿鍧?      flushNested();
      state.thinkingBlock = null;
      state.thinkingText = '';
      state.replyBlock = null;
      state.replyText = '';
      const agentName = `瀛?Agent (${subEvent.model || 'qwen3.6'})`;
      state.toolBlock = appendToolBlock(container, agentName, {
        task: subEvent.task || '',
        model: subEvent.model || 'qwen3.6',
      });
    } else if (action === 'end') {
      // 瀛?Agent 瀹屾垚锛氬畬鎴愬綋鍓嶅伐鍏峰潡
      flushNested();
      const targetBlock = state.toolBlock || container.querySelector('.tl-tool:last-child');
      if (targetBlock) {
        const result = {
          reply: state.replyText || '',
          steps: subEvent.steps || 0,
          elapsed: subEvent.elapsed || 0,
          model: subEvent.model || 'qwen3.6',
          tools_used: subEvent.tools_used || [],
        };
        completeToolBlock(targetBlock, result, null);
      }
      state.toolBlock = null;
    } else if (action === 'error') {
      flushNested();
      const targetBlock = state.toolBlock || container.querySelector('.tl-tool:last-child');
      if (targetBlock) {
        completeToolBlock(targetBlock, { error: subEvent.error || '鏈煡閿欒' }, subEvent.error || '鏈煡閿欒');
      }
      state.toolBlock = null;
    }
    return;
  }

  // === 娴佸紡鎬濊€冪墖娈碉紙瀛?Agent 鐨?thinking_chunk锛?===
  if (type === 'thinking_chunk') {
    if (!state.thinkingBlock) {
      state.thinkingBlock = appendTimelineBlock(container, 'thinking');
      state.thinkingText = '';
    }
    state.thinkingText += subEvent.content || '';
    scheduleNestedThinking();
    return;
  }

  // === 娴佸紡鍥炲鐗囨锛堝瓙 Agent 鐨?reply_chunk锛?===
  if (type === 'reply_chunk') {
    if (!state.replyBlock) {
      state.replyBlock = appendTimelineBlock(container, 'reply');
      state.replyText = '';
    }
    state.replyText += subEvent.content || '';
    scheduleNestedReply();
    return;
  }

  // === 瀹屾暣鎬濊€冿紙鍏煎鏃ф牸寮忥級 ===
  if (type === 'thinking') {
    if (!state.thinkingBlock) {
      state.thinkingBlock = appendTimelineBlock(container, 'thinking');
      state.thinkingText = '';
    }
    state.thinkingText += subEvent.content || '';
    scheduleNestedThinking();
    return;
  }

  // === 瀹屾暣鍥炲锛堝吋瀹规棫鏍煎紡锛?===
  if (type === 'reply') {
    if (!state.replyBlock) {
      state.replyBlock = appendTimelineBlock(container, 'reply');
      state.replyText = '';
    }
    state.replyText += subEvent.content || '';
    scheduleNestedReply();
    return;
  }

  // === 宸ュ叿璋冪敤寮€濮?===
  if (type === 'tool_start') {
    // 鏂扮殑瀛愬伐鍏疯皟鐢ㄥ紑濮嬶紝閲嶇疆鎬濊€?鍥炲鍧楋紙瀛愬伐鍏烽棿涓嶅悎骞讹級
    state.thinkingBlock = null;
    state.thinkingText = '';
    state.replyBlock = null;
    state.replyText = '';
    state.toolBlock = appendToolBlock(container, subEvent.name, subEvent.args);
    return;
  }

  // === 宸ュ叿璋冪敤缁撴灉 ===
  if (type === 'tool_result') {
    const targetBlock = state.toolBlock || container.querySelector('.tl-tool:last-child');
    if (targetBlock) {
      const err = (subEvent.result && subEvent.result.error) ? subEvent.result.error : null;
      completeToolBlock(targetBlock, subEvent.result, err);
    }
    state.toolBlock = null;
    return;
  }

  // === 瀛愪簨浠讹紙宓屽瀛愪簨浠讹紝濡傚瓙 Agent 鍐呴儴鐨勫伐鍏峰瓙浜嬩欢锛?===
  if (type === 'sub_event') {
    // 閫掑綊澶勭悊宓屽瀛愪簨浠?    const innerEvent = subEvent.event || {};
    if (innerEvent.type) {
      appendSubEvent(parentToolBlock, innerEvent, state);
    }
    return;
  }
}

// ---- 宸ュ叿璋冪敤瀹屾垚锛氭洿鏂扮姸鎬併€佸～鍏呯粨鏋溿€佸仠姝㈣繘搴︽潯 ----
function completeToolBlock(block, result, errorMsg, subTimeline) {
  if (!block) return;

  // 闅愯棌杩涘害鏉?  const progressDiv = block.querySelector('.tl-tool-progress');
  if (progressDiv) progressDiv.classList.remove('show');

  // 鏇存柊鐘舵€佸窘绔?  const statusEl = block.querySelector('.tl-tool-status');
  if (statusEl) {
    if (errorMsg) {
      statusEl.className = 'tl-tool-status error';
      statusEl.textContent = '澶辫触';
    } else {
      statusEl.className = 'tl-tool-status done';
      statusEl.textContent = '鉁?瀹屾垚';
    }
  }

  // 濉厖缁撴灉
  const resultDiv = block.querySelector('.tl-tool-result');
  if (resultDiv) {
    if (errorMsg) {
      resultDiv.innerHTML = '<span class="tl-tool-result-label" style="color:#b91c1c;">閿欒:</span>' + escapeHtml(errorMsg);
    } else {
      const resultStr = result ? JSON.stringify(result, null, 2) : '(鏃犺繑鍥?';
      const truncated = resultStr.length > 500 ? resultStr.slice(0, 500) + '\n... (缁撴灉宸叉埅鏂紝鍏?' + resultStr.length + ' 瀛楃)' : resultStr;
      resultDiv.innerHTML = '<span class="tl-tool-result-label">缁撴灉:</span>' + escapeHtml(truncated);
    }
  }

  // 娓叉煋宓屽瀛?timeline锛堜紭鍏堜娇鐢ㄤ紶鍏ョ殑 subTimeline锛屽吋瀹?result.sub_timeline锛?  const nestedContainer = block.querySelector('.tl-nested-process');
  const effectiveSubTimeline = subTimeline || (result && result.sub_timeline);
  if (nestedContainer && effectiveSubTimeline && effectiveSubTimeline.length > 0) {
    renderSubTimeline(nestedContainer, effectiveSubTimeline);
  }

  // 濉厖鍏冧俊鎭?  const metaDiv = block.querySelector('.tl-tool-meta');
  if (metaDiv) {
    const duration = block._toolStartTime ? (Date.now() - block._toolStartTime) : 0;
    const durationStr = duration < 1000 ? duration + 'ms' : (duration / 1000).toFixed(2) + 's';
    metaDiv.style.display = 'flex';
    metaDiv.innerHTML =
      '<span>鈴?鑰楁椂: ' + durationStr + '</span>' +
      '<span>馃摝 绫诲瀷: ' + (errorMsg ? 'error' : (result && typeof result === 'object' ? 'json' : typeof result)) + '</span>';
  }
}

// 鎵嬪姩缁堟姝ｅ湪杩涜鐨勫璇濇祦
function stopStreaming() {
  if (!isStreaming) return;
  if (abortController) {
    abortController.abort();
    abortController = null;
  }
  // 鍋滄 TTS
  if (window.voiceStopTTS) {
    window.voiceStopTTS();
  }
  // MCP 鎸囩ず鐏浣?  setMcpToolActive(false);
}

// 鎶婂彂閫佹寜閽垏鎹负"鍋滄"澶栬
function setSendButtonMode(mode) {
  if (!sendBtn) return;
  if (mode === 'stop') {
    sendBtn.classList.add('stop-mode');
    sendBtn.innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="6" y="6" width="12" height="12" rx="2"/></svg>';
    sendBtn.title = '鍋滄鐢熸垚';
    sendBtn.disabled = false;
  } else {
    sendBtn.classList.remove('stop-mode');
    sendBtn.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>';
    sendBtn.title = '鍙戦€?;
    sendBtn.disabled = false;
  }
}

// SSE 娴佸紡鎺ユ敹锛氭€濊€冩祦 + 鍥炲娴?+ 宸ュ叿璋冪敤锛堟椂闂寸嚎鎺掔増锛?async function sendActionMessage(text, images) {
  isStreaming = true;
  abortController = new AbortController();
  setSendButtonMode('stop');

  // 鍒涘缓鍗犱綅姘旀场
  const el = createBotMessageElement();
  el.classList.add('tool-active');
  const processBody = el.querySelector('.process-body');
  const replySection = el.querySelector('.reply-section');

  let currentThinkingBlock = null;   // 褰撳墠鎬濊€冨潡
  let currentThinkingText = '';      // 褰撳墠鎬濊€冨潡鐨勭疮绉枃鏈?  let currentReplyBlock = null;      // 褰撳墠鍥炲鍧?  let currentReplyText = '';         // 褰撳墠鍥炲鍧楃殑绱Н鏂囨湰
  let currentToolBlock = null;       // 褰撳墠宸ュ叿鍧楋紙鐢ㄤ簬杩藉姞瀛愪簨浠讹級
  let currentToolName = '';          // 褰撳墠宸ュ叿鍚?
  // ---- 娴佸紡娓叉煋鑺傛祦 ----
  // 闂锛氭瘡涓?token 閮借Е鍙?innerHTML/textContent 閲嶆覆鏌擄紝闀垮洖澶嶆椂 O(n虏) 鍗￠】
  // 鏂规锛氱疮绉枃鏈紝姣忓抚鏈€澶氭覆鏌撲竴娆★紙rAF 鍚堝苟锛?  let replyRenderRAF = 0;   // 0 琛ㄧず鏃犲緟鎵ц
  let thinkingRenderRAF = 0;
  function scheduleReplyRender() {
    if (replyRenderRAF) return;
    replyRenderRAF = requestAnimationFrame(() => {
      replyRenderRAF = 0;
      if (currentReplyBlock) {
        const body = currentReplyBlock.querySelector('.tl-body');
        // 娴佸紡闃舵鐩存帴鍐欏叆绾枃鏈紝閬垮厤姣忓抚閲嶆柊瑙ｆ瀽 Markdown 瀵艰嚧 O(n虏) 鍗￠】
        if (body) body.textContent = currentReplyText;
      }
      scrollToBottom();
    });
  }
  function scheduleThinkingRender() {
    if (thinkingRenderRAF) return;
    thinkingRenderRAF = requestAnimationFrame(() => {
      thinkingRenderRAF = 0;
      if (currentThinkingBlock) {
        const body = currentThinkingBlock.querySelector('.tl-body');
        if (body) body.textContent = currentThinkingText;
      }
    });
  }
  function flushPendingRenders() {
    // 寮哄埗鍒锋柊寰呮覆鏌撳唴瀹癸紙鐢ㄤ簬娴佺粨鏉?閿欒鏃讹級
    if (replyRenderRAF) {
      cancelAnimationFrame(replyRenderRAF);
      replyRenderRAF = 0;
    }
    if (currentReplyBlock) {
      const body = currentReplyBlock.querySelector('.tl-body');
      // 娴佺粨鏉熸椂涓€娆℃€ф覆鏌?Markdown锛屼繚璇佹渶缁堟牸寮忔纭?      if (body) body.innerHTML = renderMarkdown(currentReplyText);
    }
    if (thinkingRenderRAF) {
      cancelAnimationFrame(thinkingRenderRAF);
      thinkingRenderRAF = 0;
      if (currentThinkingBlock) {
        const body = currentThinkingBlock.querySelector('.tl-body');
        if (body) body.textContent = currentThinkingText;
      }
    }
  }
  // 宓屽瀛愪簨浠舵祦鐘舵€侊紙宸ュ叿鍐呴儴妯″瀷鐨勬€濊€冦€佸瓙宸ュ叿璋冪敤銆佸洖澶嶏級
  let nestedState = {
    thinkingBlock: null,
    thinkingText: '',
    replyBlock: null,
    replyText: '',
    toolBlock: null,
  };
  let processCount = 0;              // 杩囩▼鍖哄潡鏁伴噺锛堟€濊€?宸ュ叿锛?
  try {
    const reqBody = {
      message: text || '璇风湅杩欏紶鍥剧墖',
      enable_tools: true,
      timestamp: formatLocalDateTime(new Date()),
    };
    if (images && images.length > 0) {
      reqBody.images = images;
    }
    const res = await fetch(`${BACKEND_URL}/chat/action`, {
      method: 'POST',
      headers: apiHeaders({ 'Content-Type': 'application/json' }),
      body: JSON.stringify(reqBody),
      signal: abortController ? abortController.signal : undefined,
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split('\n\n');
      buffer = lines.pop();

      for (const line of lines) {
        if (!line.startsWith('data: ')) continue;
        let data;
        try { data = JSON.parse(line.slice(6)); }
        catch (e) { continue; }

        if (data.status) {
          // 鍚庣鐘舵€佷簨浠讹紙濡傛湰鍦?fallback 鎻愮ず锛夛細浠ョ伆鑹插皬瀛楀睍绀哄湪杩囩▼鍖?          showProcessSection(el);
          const statusBlock = appendTimelineBlock(processBody, 'thinking');
          statusBlock.querySelector('.tl-body').innerHTML =
            '<span style="color:#888;font-size:12px;">馃攧 ' + escapeHtml(data.message || data.status) + '</span>';
          processCount++;
          updateProcessTitle(el, processCount);

        } else if (data.thinking_chunk) {
          // 鎬濊€冩祦寮忕墖娈碉細杩藉姞鍒板綋鍓嶆€濊€冨潡锛堝湪杩囩▼鍖猴紝杩囩▼鍖轰繚鎸佹姌鍙犵姸鎬侊級
          if (!currentThinkingBlock) {
            showProcessSection(el);
            // 涓嶅己鍒?expandProcess锛岃繃绋嬪尯榛樿鎶樺彔锛岀敤鎴峰彲鐐瑰嚮灞曞紑
            currentThinkingBlock = appendTimelineBlock(processBody, 'thinking');
            currentThinkingText = '';
            processCount++;
            updateProcessTitle(el, processCount);
          }
          currentThinkingText += data.thinking_chunk;
          // 鑺傛祦娓叉煋锛氭瘡甯ф渶澶氭洿鏂颁竴娆?DOM锛岄伩鍏嶉珮棰?token 瀵艰嚧鍗￠】
          scheduleThinkingRender();

        } else if (data.thinking) {
          // 瀹屾暣鎬濊€冩枃鏈紙涓€杞粨鏉燂級锛氭洿鏂板綋鍓嶆€濊€冨潡锛屽叧闂綋鍓嶅潡
          if (currentThinkingBlock) {
            currentThinkingBlock.querySelector('.tl-body').textContent = data.thinking;
          } else {
            showProcessSection(el);
            // 涓嶅己鍒?expandProcess锛岃繃绋嬪尯榛樿鎶樺彔
            currentThinkingBlock = appendTimelineBlock(processBody, 'thinking');
            currentThinkingBlock.querySelector('.tl-body').textContent = data.thinking;
            processCount++;
            updateProcessTitle(el, processCount);
          }
          currentThinkingBlock = null;
          currentThinkingText = '';

        } else if (data.tool_calling) {
          // 鍗冲皢璋冪敤宸ュ叿锛氬叧闂綋鍓嶆€濊€冨潡锛屽垱寤哄伐鍏峰潡锛堝湪杩囩▼鍖猴紝榛樿鎶樺彔锛?          currentThinkingBlock = null;
          currentThinkingText = '';
          // 鍚姩 MCP 缁胯壊鍛煎惛闂儊
          setMcpToolActive(true);
          showProcessSection(el);
          // 杩囩▼鍖轰繚鎸佹姌鍙犵姸鎬侊紙鐢ㄦ埛鍙墜鍔ㄥ睍寮€鏌ョ湅锛?          // 涓嶅己鍒?expandProcess锛岃鐢ㄦ埛鑷鍐冲畾鏄惁鏌ョ湅
          currentToolBlock = appendToolBlock(processBody, data.tool_calling, data.args);
          currentToolName = data.tool_calling || '';
          // 閲嶇疆宓屽瀛愪簨浠剁姸鎬?          nestedState = {
            thinkingBlock: null,
            thinkingText: '',
            replyBlock: null,
            replyText: '',
            toolBlock: null,
          };
          processCount++;
          updateProcessTitle(el, processCount);

        } else if (data.sub_event) {
          // 宸ュ叿鍐呴儴瀛愪簨浠舵祦锛氭覆鏌撳埌褰撳墠宸ュ叿鍧楃殑宓屽瀵硅瘽鍖?          appendSubEvent(currentToolBlock, data.sub_event, nestedState);

        } else if (data.tool_result !== undefined) {
          // 宸ュ叿杩斿洖锛氭洿鏂板綋鍓嶅伐鍏峰潡锛堝繀椤讳娇鐢?currentToolBlock锛岄伩鍏嶅祵濂楀瓙宸ュ叿鍧楀共鎵帮級
          const targetToolBlock = currentToolBlock;
          if (targetToolBlock) {
            const result = data.tool_result;
            const errorMsg = (result && result.error) ? result.error : null;
            completeToolBlock(targetToolBlock, result, errorMsg);
            // 褰撳墠宸ュ叿宸插畬鎴愶紝娓呯┖寮曠敤
            currentToolBlock = null;
            currentToolName = '';

            // 妫€娴嬫槸鍚﹂渶瑕佺敤鎴风‘璁わ紙濡?delete_file锛夛細鍦?body 涓拷鍔犵‘璁?UI
            if (result && result.needs_confirmation) {
              // 鑷姩灞曞紑璇ュ伐鍏峰潡浠ユ樉绀虹‘璁?UI
              targetToolBlock.classList.add('expanded');

              const body = targetToolBlock.querySelector('.tl-body');
              const confirmDiv = document.createElement('div');
              confirmDiv.className = 'tl-confirm-area';
              confirmDiv.style.marginTop = '6px';
              confirmDiv.style.padding = '8px';
              confirmDiv.style.background = 'var(--error-light, #fee2e2)';
              confirmDiv.style.borderRadius = '6px';
              confirmDiv.style.fontSize = '12px';

              const msgDiv = document.createElement('div');
              msgDiv.style.color = 'var(--error, #ef4444)';
              msgDiv.style.marginBottom = '8px';
              msgDiv.textContent = '鈿?' + (result.message || '闇€瑕佺‘璁ゅ垹闄ゆ搷浣?);
              confirmDiv.appendChild(msgDiv);

              if (result.type === 'directory' && result.file_count !== undefined) {
                const infoDiv = document.createElement('div');
                infoDiv.style.color = '#666';
                infoDiv.style.marginBottom = '8px';
                infoDiv.textContent = `鐩綍鍚?${result.file_count} 涓枃浠讹紝澶у皬 ${result.total_size_bytes || 0} 瀛楄妭`;
                confirmDiv.appendChild(infoDiv);
              } else if (result.total_size_bytes !== undefined) {
                const infoDiv = document.createElement('div');
                infoDiv.style.color = '#666';
                infoDiv.style.marginBottom = '8px';
                infoDiv.textContent = `鏂囦欢澶у皬: ${result.total_size_bytes} 瀛楄妭`;
                confirmDiv.appendChild(infoDiv);
              }

              const btnRow = document.createElement('div');
              btnRow.style.display = 'flex';
              btnRow.style.gap = '8px';

              const confirmBtn = document.createElement('button');
              confirmBtn.textContent = '纭鍒犻櫎';
              confirmBtn.style.cssText = 'padding:5px 14px;border:1px solid #ef4444;background:#fff;color:#ef4444;border-radius:6px;cursor:pointer;font-size:12px;';
              confirmBtn.onclick = async () => {
                confirmBtn.disabled = true;
                confirmBtn.textContent = '鍒犻櫎涓?..';
                try {
                  const res = await fetch(`${BACKEND_URL}/tools/confirm`, {
                    method: 'POST',
                    headers: apiHeaders({ 'Content-Type': 'application/json' }),
                    body: JSON.stringify({
                      tool_name: 'delete_file',
                      arguments: { path: result.path, confirm: true },
                    }),
                  });
                  const r = await res.json();
                  if (r.error) {
                    confirmDiv.innerHTML = '<span style="color:#ef4444;">鍒犻櫎澶辫触: ' + escapeHtml(r.error) + '</span>';
                  } else if (r.deleted) {
                    confirmDiv.innerHTML = '<span style="color:#10b981;">鉁?宸插垹闄? ' + escapeHtml(r.path) + '</span>';
                  } else {
                    confirmDiv.innerHTML = '<span>缁撴灉: ' + escapeHtml(JSON.stringify(r)) + '</span>';
                  }
                } catch (e) {
                  confirmDiv.innerHTML = '<span style="color:#ef4444;">璇锋眰澶辫触: ' + escapeHtml(e.message) + '</span>';
                }
              };
              btnRow.appendChild(confirmBtn);

              const cancelBtn = document.createElement('button');
              cancelBtn.textContent = '鍙栨秷';
              cancelBtn.style.cssText = 'padding:5px 14px;border:1px solid #d1d5db;background:#fff;color:#6b7280;border-radius:6px;cursor:pointer;font-size:12px;';
              cancelBtn.onclick = () => {
                confirmDiv.innerHTML = '<span style="color:#6b7280;">宸插彇娑堝垹闄?/span>';
              };
              btnRow.appendChild(cancelBtn);

              confirmDiv.appendChild(btnRow);
              body.appendChild(confirmDiv);
            }
          }

        } else if (data.reply_chunk) {
          // 鍥炲娴佸紡鐗囨锛堝姞鍒板洖澶嶅尯锛屽缁堟樉绀猴級
          if (!currentReplyBlock) {
            currentReplyBlock = appendTimelineBlock(replySection, 'reply');
            currentReplyText = '';
          }
          currentReplyText += data.reply_chunk;
          // 鑺傛祦娓叉煋锛氭瘡甯ф渶澶氶噸鏂拌В鏋?markdown 涓€娆★紝閬垮厤闀垮洖澶嶆椂 O(n虏) 鍗￠】
          scheduleReplyRender();
          // 鎺ㄩ€佸埌 TTS 闃熷垪锛堝彧鎾斁鍥炲锛屼笉鎾斁鎬濊€?宸ュ叿璋冪敤锛?          if (window.voicePushReplyChunk) {
            window.voicePushReplyChunk(data.reply_chunk);
          }

        } else if (data.reply) {
          // 鏈€缁堝畬鏁村洖澶?          flushPendingRenders();  // 鍏堝埛鏂板緟娓叉煋鍐呭锛岄伩鍏?rAF 鍥炶皟瑕嗙洊鏈€缁堟枃鏈?          if (currentReplyBlock) {
            currentReplyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(data.reply);
          } else {
            currentReplyBlock = appendTimelineBlock(replySection, 'reply');
            currentReplyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(data.reply);
          }
          currentReplyBlock = null;
          currentReplyText = '';

        } else if (data.error) {
          flushPendingRenders();  // 鍒锋柊鏈€鏂板唴瀹瑰悗鍐嶆樉绀洪敊璇?          const block = appendTimelineBlock(replySection, 'reply');
          block.querySelector('.tl-body').innerHTML =
            '<span style="color:#d33">鉂?' + escapeHtml(data.error) + '</span>';
          el.classList.remove('tool-active');
          setMcpToolActive(false);
          // 娴佺粨鏉燂細鎶樺彔杩囩▼鍖?          if (processCount > 0) collapseProcess(el);
          // 閿欒鏃跺仠姝?TTS
          if (window.voiceStopTTS) {
            window.voiceStopTTS();
          }
          isStreaming = false;
          abortController = null;
          setSendButtonMode('send');
          return;

        } else if (data.done) {
          // 鏀跺埌缁撴潫淇″彿锛氱敤娓呮礂鍚庣殑瀹屾暣鍥炲瑕嗙洊鏄剧ず锛堝墺绂?<action> 鏍囩锛?          flushPendingRenders();  // 纭繚娴佸紡绱Н鐨勬枃鏈凡娓叉煋
          if (data.final_reply && currentReplyBlock) {
            currentReplyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(data.final_reply);
          }
          // 杩藉姞鐪熷疄鍏冧俊鎭紙token/s銆乼oken 鏁般€佽€楁椂锛?          addMessageMeta(el, {
            usage: data.usage,
            elapsed_sec: data.elapsed_sec,
            model: data.model,
            backend: data.backend,
          });
          // 娴佺粨鏉燂細瀹屾垚 TTS 鍓╀綑鏂囨湰澶勭悊
          if (window.voiceFinalizeTTS) {
            window.voiceFinalizeTTS();
          }
          break;
        }
        scrollToBottom();
      }
    }

    // 娴佺粨鏉?    el.classList.remove('tool-active');
    setMcpToolActive(false);
    // 涓€杞璇濆畬鎴愶細鎶樺彔杩囩▼鍖猴紙濡傛灉鏈夋€濊€?宸ュ叿璋冪敤锛?    if (processCount > 0) collapseProcess(el);

  } catch (err) {
    // 鐢ㄦ埛涓诲姩缁堟锛圓bortError锛夋椂鏄剧ず鍋滄鎻愮ず锛屽叾浠栧紓甯告樉绀洪敊璇?    const isAborted = err.name === 'AbortError';
    el.classList.remove('tool-active');
    setMcpToolActive(false);
    if (isAborted) {
      const block = appendTimelineBlock(replySection, 'reply');
      block.querySelector('.tl-body').innerHTML =
        '<span style="color:#999">鈴?宸插仠姝㈢敓鎴?/span>';
    } else {
      console.error('鎿嶄綔璇锋眰澶辫触:', err);
      const block = appendTimelineBlock(replySection, 'reply');
      block.querySelector('.tl-body').innerHTML =
        '<span style="color:#d33">[寮傚父] ' + escapeHtml(err.message) + '</span>';
    }
    if (processCount > 0) collapseProcess(el);
  } finally {
    isStreaming = false;
    abortController = null;
    setSendButtonMode('send');
    scrollToBottom();
  }
}

// ---- 娑堟伅DOM鎿嶄綔 ----

function addMessage(text, type, timestamp) {
  const div = document.createElement('div');
  div.className = 'msg msg-' + type;
  div.innerHTML = type === 'bot' ? renderMarkdown(text) : escapeHtml(text);
  // 淇濈暀娑堟伅鐪熷疄鏃堕棿鎴冲埌 dataset锛屼緵鍚庣画鎺掑簭鏍￠獙鍜屽厓淇℃伅鍥為€€浣跨敤
  const ts = normalizeTs(timestamp);
  if (ts) {
    div.dataset.timestamp = String(ts);
  }
  // 闃插尽锛氱‘淇?typing 鎸囩ず鍣ㄥ湪 chatArea 涓紝閬垮厤 insertBefore 鎶涘紓甯?  if (!chatArea.contains(typingEl)) {
    chatArea.appendChild(typingEl);
  }
  chatArea.insertBefore(div, typingEl);
  scrollToBottom();
}

function createBotMessageElement(timestamp) {
  const div = document.createElement('div');
  div.className = 'msg msg-bot';
  div.innerHTML = `
    <div class="process-section" style="display:none;">
      <div class="process-toggle">
        <span class="process-arrow">鈻?/span>
        <span class="process-title">鎬濊€冭繃绋嬩笌宸ュ叿璋冪敤</span>
      </div>
      <div class="process-body timeline"></div>
    </div>
    <div class="reply-section"></div>
    <div class="message-meta"></div>
  `;
  // 淇濈暀娑堟伅鐪熷疄鏃堕棿鎴冲埌 dataset锛屼緵 addMessageMeta 鍥為€€浣跨敤
  const ts = normalizeTs(timestamp);
  if (ts) {
    div.dataset.timestamp = String(ts);
  }
  // 闃插尽锛氱‘淇?typing 鎸囩ず鍣ㄥ湪 chatArea 涓紝閬垮厤 insertBefore 鎶涘紓甯?  if (!chatArea.contains(typingEl)) {
    chatArea.appendChild(typingEl);
  }
  chatArea.insertBefore(div, typingEl);
  scrollToBottom();

  // 鐐瑰嚮鍒囨崲鎶樺彔
  const toggle = div.querySelector('.process-toggle');
  toggle.addEventListener('click', () => {
    const body = div.querySelector('.process-body');
    if (body.style.display === 'none') {
      expandProcess(div);
    } else {
      collapseProcess(div);
    }
  });

  return div;
}

function addBotMessage(replyText, thinkText, meta) {
  const ts = meta ? (meta.timestamp || meta.created_at) : null;
  const el = createBotMessageElement(ts);
  if (thinkText) {
    const processBody = el.querySelector('.process-body');
    showProcessSection(el);
    const block = appendTimelineBlock(processBody, 'thinking');
    block.querySelector('.tl-body').textContent = thinkText;
    updateProcessTitle(el, 1);
    collapseProcess(el);
  }
  const replySection = el.querySelector('.reply-section');
  const block = appendTimelineBlock(replySection, 'reply');
  block.querySelector('.tl-body').innerHTML = renderMarkdown(replyText);
  if (meta) addMessageMeta(el, meta);
}

// ---- 鍦?bot 娑堟伅鏈熬杩藉姞鐪熷疄鍏冧俊鎭紙妯″瀷銆乼oken/s銆乼oken 鏁般€佽€楁椂銆佹椂闂淬€佸鍒讹級----
function addMessageMeta(el, meta) {
  if (!el || !meta) return;
  const container = el.querySelector('.message-meta');
  if (!container) return;

  const usage = meta.usage || {};
  const elapsed = typeof meta.elapsed_sec === 'number' ? meta.elapsed_sec : 0;
  const model = meta.model || '';
  const backend = meta.backend || '';
  const promptTokens = usage.prompt_tokens || 0;
  let completionTokens = usage.completion_tokens || 0;
  let totalTokens = usage.total_tokens || 0;
  // 鍥炲瀹屾垚鏃堕棿鎴筹細浼樺厛浣跨敤 meta.timestamp锛屽吋瀹?meta.created_at锛?  // 鑻?meta 涓兘娌℃湁锛屽垯灏濊瘯浠庢秷鎭厓绱?dataset 涓鍙栵紙鍘嗗彶娑堟伅鍒涘缓鏃跺啓鍏ワ級銆?  // 鍙湁褰撴墍鏈夋潵婧愰兘鏃犳晥鏃讹紝鎵嶅洖閫€鍒板綋鍓嶆椂闂达紙娴佸紡鏂版秷鎭棤鍘嗗彶鏃堕棿鎴筹級銆?  let replyTs = normalizeTs(meta.timestamp)
    || normalizeTs(meta.created_at)
    || normalizeTs(el.dataset.timestamp)
    || Date.now();

  // 闃插尽锛氭煇浜涙儏鍐典笅 LM Studio 鏈繑鍥?completion_tokens锛屼絾 total 鍜?prompt 瀛樺湪锛?  // 姝ゆ椂鐢?total - prompt 浼扮畻鏈鍥炲鐢熸垚鐨?token 鏁帮紝閬垮厤鏄剧ず鎴愨€滅疮璁℃€绘暟鈥濄€?  if (completionTokens === 0 && totalTokens > 0 && promptTokens > 0 && totalTokens > promptTokens) {
    completionTokens = totalTokens - promptTokens;
  }

  // 鍏滃簳锛氫粠 bot 娑堟伅鍥炲鏂囨湰闀垮害浼扮畻鏈鐢熸垚 token 鏁帮紙1 token 鈮?4 瀛楃锛夛紝
  // 閬垮厤 completion_tokens 涓?0 鏃堕€€鑰屾樉绀哄寘鍚畬鏁翠笂涓嬫枃鐨?total_tokens銆?  if (completionTokens === 0) {
    const replyEl = el.querySelector('.reply-section .tl-body');
    const replyText = replyEl ? (replyEl.textContent || '') : '';
    if (replyText.length > 0) {
      completionTokens = Math.max(1, Math.round(replyText.length / 4));
      if (totalTokens === 0) {
        totalTokens = promptTokens + completionTokens;
      }
    }
  }

  // token/s锛氫娇鐢ㄨ緭鍑?token / 鑰楁椂锛堢湡瀹炴暟鎹級
  const tokPerSec = (elapsed > 0 && completionTokens > 0) ? (completionTokens / elapsed) : 0;

  const modelLabel = model || (backend === 'local' ? '鏈湴妯″瀷' : '杩滅▼妯″瀷');
  const backendIcon = backend === 'local'
    ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>'
    : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17.5 19c0-1.7-1.3-3-3-3h-5c-1.7 0-3 1.3-3 3"/><path d="M17.5 19H19a2 2 0 0 0 2-2v-5a2 2 0 0 0-2-2h-1"/><path d="M6.5 10H5a2 2 0 0 0-2 2v5a2 2 0 0 0 2 2h1.5"/><circle cx="12" cy="10" r="3"/></svg>';

  function fmtNum(n) {
    return (Number(n) || 0).toLocaleString();
  }
  function fmtDuration(s) {
    return s < 1 ? (s * 1000).toFixed(0) + 'ms' : s.toFixed(2) + 's';
  }
  function fmtTime(ts) {
    const d = new Date(ts);
    const hh = String(d.getHours()).padStart(2, '0');
    const mm = String(d.getMinutes()).padStart(2, '0');
    return `${hh}:${mm}`;
  }

  const svgLightning = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>';
  const svgChart = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>';
  const svgClock = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>';
  const svgTime = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>';
  const svgCopy = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';

  const items = [];
  if (modelLabel) {
    items.push(`<span class="meta-item" title="妯″瀷 / 鍚庣"><span class="meta-icon">${backendIcon}</span>${escapeHtml(modelLabel)}</span>`);
  }
  if (tokPerSec > 0) {
    items.push(`<span class="meta-item" title="鐢熸垚閫熷害"><span class="meta-icon">${svgLightning}</span>${tokPerSec.toFixed(1)} tok/s</span>`);
  }
  // 鍏冧俊鎭細浼樺厛鏄剧ず鏈鍥炲鐢熸垚鐨?token 鏁帮紙completion_tokens锛夛紝
  // tooltip 灞曠ず瀹屾暣 breakdown锛岄伩鍏嶇敤鎴锋妸鍖呭惈鍘嗗彶 prompt 鐨?total_tokens 璇綋鎴愮疮璁℃暟銆?  if (completionTokens > 0) {
    items.push(`<span class="meta-item" title="鏈鐢熸垚 ${fmtNum(completionTokens)} tokens | 鎻愮ず璇?${fmtNum(promptTokens)} | 鏈璇锋眰鎬昏 ${fmtNum(totalTokens)} tokens"><span class="meta-icon">${svgChart}</span>${fmtNum(completionTokens)} tokens</span>`);
  } else if (totalTokens > 0) {
    // 浠呮湁 total_tokens锛堝鍘嗗彶璁板綍鍙繚瀛樹簡 total锛夋椂锛屾樉绀轰负鈥滄湰娆¤姹傛€昏鈥?    items.push(`<span class="meta-item" title="鏈璇锋眰鎬昏 ${fmtNum(totalTokens)} tokens"><span class="meta-icon">${svgChart}</span>${fmtNum(totalTokens)} tokens</span>`);
  }
  if (elapsed > 0) {
    items.push(`<span class="meta-item" title="鍝嶅簲鑰楁椂"><span class="meta-icon">${svgClock}</span>${fmtDuration(elapsed)}</span>`);
  }
  // 鍥炲鏃堕棿 00:00
  items.push(`<span class="meta-item" title="鍥炲鏃堕棿"><span class="meta-icon">${svgTime}</span>${fmtTime(replyTs)}</span>`);

  if (items.length === 0) return;
  container.style.display = 'flex';
  const copyBtnId = 'copyBtn_' + Math.random().toString(36).slice(2, 9);
  container.innerHTML = items.join('') +
    `<button class="meta-copy-btn" id="${copyBtnId}" title="澶嶅埗鍥炲"><span class="meta-icon">${svgCopy}</span></button>`;
  // 缁戝畾澶嶅埗浜嬩欢
  const copyBtn = container.querySelector('#' + copyBtnId);
  if (copyBtn) {
    copyBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      copyBotReply(el);
    });
  }
}

// ---- 澶嶅埗 AI 鍥炲鏂囨湰鍒板壀璐存澘 ----
function copyBotReply(el) {
  if (!el) return;
  const replyBody = el.querySelector('.reply-section .tl-body');
  const text = replyBody ? (replyBody.textContent || '') : '';
  if (!text) return;
  navigator.clipboard.writeText(text).then(() => {
    showCopyToast('宸插鍒跺洖澶?);
  }).catch((err) => {
    console.warn('澶嶅埗澶辫触:', err);
    // fallback
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try {
      document.execCommand('copy');
      showCopyToast('宸插鍒跺洖澶?);
    } catch (e) {
      showCopyToast('澶嶅埗澶辫触');
    }
    document.body.removeChild(ta);
  });
}

function showCopyToast(message) {
  if (typeof crowlToast === 'function') {
    crowlToast(message);
  } else {
    const toast = document.createElement('div');
    toast.textContent = message;
    toast.style.cssText = 'position:fixed;bottom:80px;left:50%;transform:translateX(-50%);background:rgba(59,130,246,0.9);color:#fff;padding:8px 16px;border-radius:20px;font-size:13px;z-index:10000;backdrop-filter:blur(4px);';
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 1500);
  }
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ---- 鏅鸿兘婊氬姩锛氱敤鎴蜂富鍔ㄥ悜涓婃粴鍔ㄦ椂涓嶅己鍒舵粴鍒板簳閮?----
// _userPinnedToBottom 涓?true 琛ㄧず鐢ㄦ埛"璐村簳"锛堝簲璇ヨ嚜鍔ㄦ粴鍔級锛涗负 false 琛ㄧず鐢ㄦ埛涓诲姩鍚戜笂鐪嬩簡
let _userPinnedToBottom = true;

// 鐩戝惉 chatArea 鐨勬粴鍔ㄤ簨浠讹紝鍒ゆ柇鐢ㄦ埛鏄惁鍦ㄥ簳閮ㄩ檮杩?chatArea.addEventListener('scroll', () => {
  const threshold = 60; // 璺濆簳閮?60px 鍐呰涓?璐村簳"
  const distanceFromBottom = chatArea.scrollHeight - chatArea.scrollTop - chatArea.clientHeight;
  _userPinnedToBottom = distanceFromBottom <= threshold;
}, { passive: true });

// 婊氬姩 rAF 浠ょ墝锛岄伩鍏嶉珮棰戜簨浠跺爢绉涓緟鎵ц婊氬姩鍥炶皟
let _scrollRAF = 0;

function scrollToBottom() {
  // 鍙湁鐢ㄦ埛褰撳墠鍦ㄥ簳閮ㄩ檮杩戞椂鎵嶈嚜鍔ㄦ粴鍔紝閬垮厤鎵撴柇鐢ㄦ埛鍚戜笂鏌ョ湅鍘嗗彶
  if (!_userPinnedToBottom) return;
  if (_scrollRAF) return;
  _scrollRAF = requestAnimationFrame(() => {
    _scrollRAF = 0;
    chatArea.scrollTop = chatArea.scrollHeight;
  });
}

// 寮哄埗婊氬姩鍒板簳閮紙鐢ㄤ簬鐢ㄦ埛鍙戦€佹柊娑堟伅绛夊満鏅級
function forceScrollToBottom() {
  _userPinnedToBottom = true;
  if (_scrollRAF) {
    cancelAnimationFrame(_scrollRAF);
    _scrollRAF = 0;
  }
  _scrollRAF = requestAnimationFrame(() => {
    _scrollRAF = 0;
    chatArea.scrollTop = chatArea.scrollHeight;
  });
}

// ---- 杈撳叆妗嗛珮搴﹁嚜閫傚簲锛堝己鍒堕噸鎺掔‘淇?scrollHeight 鍑嗙‘锛屽苟闄愬埗鏈€澶ч珮搴︼級----
function adjustTextareaHeight() {
  const currentHeight = inputBox.offsetHeight;
  inputBox.style.height = 'auto';
  // 寮哄埗閲嶆帓锛屼娇 scrollHeight 鍩轰簬 auto 楂樺害閲嶆柊璁＄畻
  void inputBox.offsetHeight;
  const maxHeight = 360;
  const target = Math.min(inputBox.scrollHeight, maxHeight);
  // 鍥炲埌褰撳墠楂樺害浣滀负 transition 璧风偣
  inputBox.style.height = currentHeight + 'px';
  void inputBox.offsetHeight; // 鍐嶆寮哄埗閲嶆帓锛岀‘淇濇祻瑙堝櫒璁板綍 transition 璧风偣
  requestAnimationFrame(() => {
    inputBox.style.height = target + 'px';
  });
}

inputBox.addEventListener('input', adjustTextareaHeight);
window.addEventListener('DOMContentLoaded', adjustTextareaHeight);

inputBox.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

// ---- 鍙充晶鏍忔竻绌鸿蹇嗗瓙鑿滃崟 ----
function toggleRightSidebarClearSub() {
  const sub = document.getElementById('rightSidebarClearSub');
  if (sub) sub.classList.toggle('show');
}

function closeRightSidebarClearSub() {
  const sub = document.getElementById('rightSidebarClearSub');
  if (sub) sub.classList.remove('show');
}

// 鐐瑰嚮澶栭儴鍏抽棴鍙充晶鏍忔竻绌鸿蹇嗗瓙鑿滃崟锛堜繚鐣欏吋瀹规棫鍑芥暟鍚嶏級
function closeChatHeaderMenu() {
  closeRightSidebarClearSub();
}

// 鐐瑰嚮澶栭儴鍏抽棴鍙充晶鏍忓瓙鑿滃崟
document.addEventListener('click', function(e) {
  const sidebar = document.getElementById('rightSidebar');
  if (sidebar && !sidebar.contains(e.target)) {
    closeRightSidebarClearSub();
  }
});

// ---- 娓呯┖鐭湡璁板繂锛堝璇濆巻鍙?+ token usage锛屼繚鐣欓暱鏈熻蹇嗭級----
async function clearShortTerm() {
  if (isStreaming) return;
  closeChatHeaderMenu();

  if (!confirm('纭畾瑕佹竻绌虹煭鏈熻蹇嗗悧锛焅n锛堝璇濆巻鍙插皢琚竻绌猴紝闀挎湡璁板繂淇濈暀锛?)) return;

  try {
    console.log('[clear] 娓呯┖鐭湡璁板繂璇锋眰');
    const res = await fetch(`${BACKEND_URL}/chat/clear`, { method: 'POST', headers: apiHeaders() });
    const result = await res.json().catch(() => ({}));
    console.log('[clear] 娓呯┖鐭湡璁板繂鍝嶅簲:', res.status, result);
    if (res.ok) {
      // 娓呯┖瀵硅瘽娑堟伅鐨勫悓鏃讹紝涔熸竻闄ゅ畾鏃朵换鍔℃彁閱掞紙绯荤粺鎻愮ず + bot 鍥炲锛?      const msgs = chatArea.querySelectorAll('.msg-user, .msg-bot, .task-reminder');
      msgs.forEach(m => m.remove());
      addMessage('鐭湡璁板繂宸叉竻绌猴紙闀挎湡璁板繂淇濈暀锛?, 'system');
      checkContextUsage();
      // 閲嶆柊鍔犺浇鍘嗗彶纭鏈嶅姟鍣ㄥ凡娓呯┖
      await loadHistory();
      console.log('[clear] 鐭湡璁板繂娓呯┖鍚庡巻鍙查噸杞藉畬鎴?);
    } else {
      console.error('娓呯┖鐭湡璁板繂澶辫触:', res.status, result);
      addMessage(`娓呯┖鐭湡璁板繂澶辫触: ${result.message || res.status}`, 'system');
    }
  } catch (err) {
    console.error('娓呯┖鐭湡璁板繂澶辫触:', err);
    addMessage('娓呯┖鐭湡璁板繂澶辫触: ' + err.message, 'system');
  }
}

// ---- 娓呯┖鍏ㄩ儴璁板繂锛堝璇濆巻鍙?+ 闀挎湡璁板繂锛?---
async function clearAllMemory() {
  if (isStreaming) return;
  closeChatHeaderMenu();

  if (!confirm('纭畾瑕佹竻绌哄叏閮ㄨ蹇嗗悧锛焅n\n杩欏皢姘镐箙鍒犻櫎锛歕n鈥?鎵€鏈夊璇濆巻鍙瞈n鈥?鎵€鏈夐暱鏈熻蹇嗭紙ChromaDB锛塡n\n姝ゆ搷浣滀笉鍙挙閿€锛?)) return;

  try {
    console.log('[clear] 娓呯┖鍏ㄩ儴璁板繂璇锋眰');
    const res = await fetch(`${BACKEND_URL}/memory/clear-all`, { method: 'DELETE', headers: apiHeaders() });
    const result = await res.json().catch(() => ({}));
    console.log('[clear] 娓呯┖鍏ㄩ儴璁板繂鍝嶅簲:', res.status, result);
    if (res.ok) {
      // 娓呯┖瀵硅瘽娑堟伅鐨勫悓鏃讹紝涔熸竻闄ゅ畾鏃朵换鍔℃彁閱掞紙绯荤粺鎻愮ず + bot 鍥炲锛?      const msgs = chatArea.querySelectorAll('.msg-user, .msg-bot, .task-reminder');
      msgs.forEach(m => m.remove());
      addMessage('鍏ㄩ儴璁板繂宸叉竻绌?, 'system');
      checkContextUsage();
      // 閲嶆柊鍔犺浇鍘嗗彶纭鏈嶅姟鍣ㄥ凡娓呯┖
      await loadHistory();
      console.log('[clear] 鍏ㄩ儴璁板繂娓呯┖鍚庡巻鍙查噸杞藉畬鎴?);
    } else {
      console.error('娓呯┖鍏ㄩ儴璁板繂澶辫触:', res.status, result);
      addMessage(`娓呯┖鍏ㄩ儴璁板繂澶辫触: ${result.message || res.status}`, 'system');
    }
  } catch (err) {
    console.error('娓呯┖鍏ㄩ儴璁板繂澶辫触:', err);
    addMessage('娓呯┖鍏ㄩ儴璁板繂澶辫触: ' + err.message, 'system');
  }
}

// ---- MCP 鏈嶅姟鍋ュ悍鐘舵€佽疆璇?----
let lastMcpData = null;
let mcpStatusUpdateTime = null;

async function checkMcpStatus() {
  try {
    const res = await fetch(`${BACKEND_URL}/health/mcp`, { cache: 'no-store', headers: apiHeaders() });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    updateMcpStatus(data);
  } catch (err) {
    updateMcpStatus({ status: 'offline', mcp_ready: false, message: '鍚庣鏈繛鎺? });
  }
}

function updateMcpStatus(data) {
  const dot = document.getElementById('mcpDot');
  const text = document.getElementById('mcpText');
  const box = document.getElementById('mcpStatus');
  const progress = document.getElementById('mcpProgress');
  const progressBar = document.getElementById('mcpProgressBar');
  if (!dot || !text || !box) return;

  // 缂撳瓨鏈€鏂版暟鎹紝渚涜鎯呭脊绐椾娇鐢?  lastMcpData = data;
  mcpStatusUpdateTime = new Date();

  // 淇濆瓨宸ュ叿璋冪敤涓殑鍛煎惛闂儊鐘舵€侊紙杞涓嶅簲鎵撴柇锛?  const wasToolActive = dot.classList.contains('mcp-tool-active');

  const stage = data.stage || (data.mcp_ready ? 'ready' : 'unavailable');
  const init = data.init || {};

  if (data.mcp_ready) {
    dot.className = 'status-dot ok';
  } else if (stage === 'error') {
    dot.className = 'status-dot error';
  } else if (['idle', 'starting_server', 'initializing', 'fetching_tools'].includes(stage)) {
    dot.className = 'status-dot init';
  } else {
    dot.className = 'status-dot error';
  }

  // 宸ュ叿璋冪敤涓繚鎸佺豢鑹插懠鍚搁棯鐑侊紙瑕嗙洊姝ｅ父鐘舵€佹樉绀猴級
  if (wasToolActive && data.mcp_ready) {
    dot.classList.add('mcp-tool-active');
  }

  if (data.mcp_ready) {
    // 姝ｅ父鐘舵€佷笉鍐嶆樉绀哄伐鍏锋暟閲忥紝浠呮樉绀?MCP 灏辩华"锛岃鎯呰鐐规寜寮圭獥
    text.textContent = 'MCP 灏辩华';
    if (progress) progress.classList.remove('show');
  } else if (stage === 'error') {
    text.textContent = 'MCP 澶辫触';
    if (progress) progress.classList.remove('show');
  } else if (['idle', 'starting_server', 'initializing', 'fetching_tools'].includes(stage)) {
    const pct = data.progress || 0;
    const stageText = {
      idle: '绛夊緟涓?,
      starting_server: '鍚姩瀛愯繘绋?,
      initializing: '寤虹珛杩炴帴',
      fetching_tools: '鎷夊彇宸ュ叿'
    }[stage] || '鍒濆鍖栦腑';
    text.textContent = `${stageText} ${pct}%`;
    if (progress) progress.classList.add('show');
    if (progressBar) progressBar.style.width = pct + '%';
  } else {
    text.textContent = 'MCP 鏈氨缁?;
    if (progress) progress.classList.remove('show');
  }

  box.title = '鐐瑰嚮鏌ョ湅 MCP 妗岄潰鎿嶄綔鏈嶅姟璇︽儏';

  // 寮圭獥鎵撳紑鏃跺疄鏃跺埛鏂板唴瀹?  const mcpModalOverlay = document.getElementById('mcpModalOverlay');
  if (mcpModalOverlay && mcpModalOverlay.classList.contains('show')) {
    renderMcpModal(data);
  }
}

// ---- MCP 璇︽儏寮圭獥 ----
function openMcpModal() {
  const overlay = document.getElementById('mcpModalOverlay');
  overlay.classList.add('show');
  // 鎵撳紑鏃剁珛鍗崇敤缂撳瓨鏁版嵁娓叉煋锛屽苟瑙﹀彂涓€娆″埛鏂?  if (lastMcpData) renderMcpModal(lastMcpData);
  checkMcpStatus();
}

function closeMcpModal(event) {
  // 鐐瑰嚮閬僵灞傛垨鍏抽棴鎸夐挳閮戒細鏀跺埌浜嬩欢锛涚偣鍑诲唴瀹瑰尯宸查樆姝㈠啋娉?  if (!event || event.target.id === 'mcpModalOverlay' || event.target.classList.contains('mcp-modal-close')) {
    document.getElementById('mcpModalOverlay').classList.remove('show');
  }
}

function toggleMcpToolItem(el) {
  const item = el.closest('.mcp-tool-item');
  if (item) item.classList.toggle('expanded');
}

// 鏍煎紡鍖栨椂闂存埑涓哄彲璇荤浉瀵规椂闂?function formatRelativeTime(ts) {
  if (!ts || ts <= 0) return '浠庢湭';
  const diff = (Date.now() / 1000) - ts;
  if (diff < 0) return '鍒氬垰';
  if (diff < 60) return Math.floor(diff) + ' 绉掑墠';
  if (diff < 3600) return Math.floor(diff / 60) + ' 鍒嗛挓鍓?;
  if (diff < 86400) return Math.floor(diff / 3600) + ' 灏忔椂鍓?;
  return Math.floor(diff / 86400) + ' 澶╁墠';
}

function renderMcpModal(data) {
  const init = data.init || {};
  const stage = data.stage || (data.mcp_ready ? 'ready' : 'unavailable');

  // 鐘舵€佹憳瑕?  const statusEl = document.getElementById('mcpDetailStatus');
  if (data.mcp_ready) {
    statusEl.textContent = '灏辩华';
    statusEl.className = 'mcp-summary-value ok';
  } else if (stage === 'error') {
    statusEl.textContent = '澶辫触';
    statusEl.className = 'mcp-summary-value error';
  } else if (['idle', 'starting_server', 'initializing', 'fetching_tools'].includes(stage)) {
    statusEl.textContent = '鍒濆鍖栦腑';
    statusEl.className = 'mcp-summary-value init';
  } else {
    statusEl.textContent = '鏈氨缁?;
    statusEl.className = 'mcp-summary-value error';
  }

  const stageText = {
    ready: '宸插氨缁?,
    idle: '绛夊緟涓?,
    starting_server: '鍚姩瀛愯繘绋?,
    initializing: '寤虹珛杩炴帴',
    fetching_tools: '鎷夊彇宸ュ叿',
    error: '鍒濆鍖栧け璐?,
    unavailable: '涓嶅彲鐢?
  }[stage] || stage;
  document.getElementById('mcpDetailStage').textContent = stageText;
  document.getElementById('mcpDetailToolCount').textContent = (data.tools_count ?? 0) + ' 涓?;
  document.getElementById('mcpDetailProgress').textContent = (data.progress ?? init.progress ?? 0) + '%';
  document.getElementById('mcpDetailElapsed').textContent =
    typeof init.elapsed === 'number' ? init.elapsed.toFixed(1) + 's' : '--';
  document.getElementById('mcpDetailUpdated').textContent =
    mcpStatusUpdateTime ? mcpStatusUpdateTime.toLocaleTimeString() : '--';

  // 璋冪敤棰戠巼姹囨€诲尯
  const callStats = data.call_stats || {};
  const totalCalls = callStats.total_calls || 0;
  const uniqueTools = callStats.unique_tools || 0;
  const uptimeSec = callStats.uptime_seconds || 0;
  const uptimeStr = uptimeSec >= 3600
    ? (uptimeSec / 3600).toFixed(1) + ' 灏忔椂'
    : uptimeSec >= 60
      ? (uptimeSec / 60).toFixed(1) + ' 鍒嗛挓'
      : uptimeSec.toFixed(0) + ' 绉?;
  const callsPerMin = uptimeSec > 0 ? (totalCalls / (uptimeSec / 60)).toFixed(2) : '0';
  const totalErrors = (callStats.tools || []).reduce((sum, t) => sum + (t.errors || 0), 0);

  const totalCallsEl = document.getElementById('mcpDetailTotalCalls');
  const activeToolsEl = document.getElementById('mcpDetailActiveTools');
  const errorsEl = document.getElementById('mcpDetailErrors');
  const uptimeEl = document.getElementById('mcpDetailUptime');
  const rateEl = document.getElementById('mcpDetailRate');
  if (totalCallsEl) totalCallsEl.textContent = totalCalls + ' 娆?;
  if (activeToolsEl) activeToolsEl.textContent = uniqueTools + ' / ' + (data.tools_count ?? 0);
  if (errorsEl) {
    errorsEl.textContent = totalErrors + ' 娆?;
    errorsEl.className = 'mcp-summary-value' + (totalErrors > 0 ? ' error' : ' ok');
  }
  if (uptimeEl) uptimeEl.textContent = uptimeStr;
  if (rateEl) rateEl.textContent = callsPerMin + ' 娆?鍒?;

  // 宸ュ叿鍋ュ悍鐘舵€佹眹鎬?  const toolHealth = data.tool_health || {};
  const healthSummary = data.health_summary || {};
  const totalTools = data.tools_count ?? Object.keys(toolHealth).length;
  const okCount = healthSummary.ok ?? 0;
  const errorCount = healthSummary.error ?? 0;
  const skippedCount = healthSummary.skipped ?? 0;
  const unknownCount = totalTools - okCount - errorCount - skippedCount;

  const healthOkEl = document.getElementById('mcpHealthOk');
  const healthErrorEl = document.getElementById('mcpHealthError');
  const healthSkippedEl = document.getElementById('mcpHealthSkipped');
  const healthUnknownEl = document.getElementById('mcpHealthUnknown');
  const healthCheckedAtEl = document.getElementById('mcpHealthCheckedAt');

  if (healthOkEl) healthOkEl.textContent = okCount;
  if (healthErrorEl) healthErrorEl.textContent = errorCount;
  if (healthSkippedEl) healthSkippedEl.textContent = skippedCount;
  if (healthUnknownEl) healthUnknownEl.textContent = Math.max(0, unknownCount);
  if (healthCheckedAtEl) {
    // 鍙栨渶杩戜竴娆℃鏌ユ椂闂?    let latestCheck = 0;
    Object.values(toolHealth).forEach(h => {
      if (h && h.checked_at && h.checked_at > latestCheck) latestCheck = h.checked_at;
    });
    healthCheckedAtEl.textContent = latestCheck ? formatRelativeTime(latestCheck) : '--';
  }

  // 閿欒淇℃伅
  const errorBox = document.getElementById('mcpDetailErrorBox');
  const err = data.error || init.error;
  if (err) {
    errorBox.textContent = '閿欒锛? + err;
    errorBox.style.display = 'block';
  } else {
    errorBox.style.display = 'none';
  }

  // 宸ュ叿鍒楄〃锛堝甫璇︽儏 + 璋冪敤棰戠巼 + 鍋ュ悍鐘舵€侊級
  const toolsContainer = document.getElementById('mcpDetailTools');

  // 娓叉煋鍓嶈褰曞綋鍓嶅凡灞曞紑鐨勫伐鍏峰悕闆嗗悎锛堝熀浜?data-tool-name 灞炴€э紝璺ㄩ噸娓叉煋绋冲畾锛?  const expandedNames = new Set();
  toolsContainer.querySelectorAll('.mcp-tool-item.expanded').forEach(item => {
    const n = item.getAttribute('data-tool-name');
    if (n) expandedNames.add(n);
  });

  const toolsDetail = data.tools_detail || [];
  if (!toolsDetail.length) {
    toolsContainer.innerHTML = `<div class="mcp-empty-state">鏆傛棤鍙敤宸ュ叿${data.mcp_ready ? '' : '锛堟湇鍔″皻鏈氨缁級'}</div>`;
  } else {
    toolsContainer.innerHTML = toolsDetail.map((tool) => {
      const rawName = tool.name || '鏈懡鍚嶅伐鍏?;
      const name = escapeHtml(rawName);
      const desc = escapeHtml(tool.description || '鏆傛棤鎻忚堪');
      const params = JSON.stringify(tool.parameters || {}, null, 2);
      const st = tool.stats;
      const hasStats = st && st.count > 0;
      const count = hasStats ? st.count : 0;
      const avgMs = hasStats ? st.avg_duration_ms : 0;
      const lastMs = hasStats ? st.last_duration_ms : 0;
      const errs = hasStats ? st.errors : 0;
      const lastCalled = hasStats ? st.last_called : 0;
      const lastSummary = hasStats ? (st.last_result_summary || '') : '';

      // 鍋ュ悍鐘舵€?      const health = tool.health || { status: 'unknown', message: '鐘舵€佹湭鐭? };
      const healthStatus = health.status || 'unknown';
      const healthTextMap = {
        ok: '姝ｅ父',
        error: '寮傚父',
        skipped: '璺宠繃',
        unknown: '鏈鏌?
      };
      const healthText = healthTextMap[healthStatus] || healthStatus;
      const healthTitle = `鍋ュ悍鐘舵€侊細${healthText}${health.message ? '\n' + health.message : ''}${health.duration_ms ? '\n鑰楁椂锛? + health.duration_ms + 'ms' : ''}`;

      // 澶撮儴鍙充笂瑙掔殑绠€鐭粺璁℃爣绛?      const badge = hasStats
        ? `<span class="mcp-tool-badge${errs > 0 ? ' has-error' : ''}" title="璋冪敤 ${count} 娆?/ 骞冲潎 ${avgMs}ms / 閿欒 ${errs} 娆?>${count}脳 路 ${avgMs}ms${errs > 0 ? ' 路 ' + errs + 'err' : ''}</span>`
        : `<span class="mcp-tool-badge never" title="浠庢湭璋冪敤">鏈皟鐢?/span>`;

      // 灞曞紑鍚庢鏂囦腑鐨勭粺璁¤鎯?      const statsBlock = hasStats ? `
        <div class="mcp-tool-stats">
          <div class="mcp-tool-stats-title">璋冪敤棰戠巼涓庣粺璁?/div>
          <div class="mcp-tool-stats-grid">
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">璋冪敤娆℃暟</div>
              <div class="mcp-stat-value">${count}</div>
            </div>
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">骞冲潎鑰楁椂</div>
              <div class="mcp-stat-value">${avgMs} ms</div>
            </div>
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">鏈€杩戣€楁椂</div>
              <div class="mcp-stat-value">${lastMs} ms</div>
            </div>
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">閿欒娆℃暟</div>
              <div class="mcp-stat-value${errs > 0 ? ' err' : ''}">${errs}</div>
            </div>
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">鏈€杩戣皟鐢?/div>
              <div class="mcp-stat-value">${escapeHtml(formatRelativeTime(lastCalled))}</div>
            </div>
          </div>
          ${lastSummary ? `
            <div class="mcp-stat-result">
              <div class="mcp-stat-label">鏈€杩戠粨鏋滄憳瑕侊細</div>
              <pre>${escapeHtml(lastSummary)}</pre>
            </div>` : ''}
        </div>` : `
        <div class="mcp-tool-stats">
          <div class="mcp-tool-stats-title">璋冪敤棰戠巼涓庣粺璁?/div>
          <div class="mcp-stat-empty">璇ュ伐鍏峰皻鏈璋冪敤</div>
        </div>`;

      // 鍋ュ悍鐘舵€佸潡
      const healthBlock = `
        <div class="mcp-tool-health">
          <div class="mcp-tool-health-title">鍋ュ悍鐘舵€?/div>
          <div class="mcp-tool-health-row">
            <span class="mcp-tool-health-dot ${healthStatus}"></span>
            <span class="mcp-tool-health-status ${healthStatus}">${healthText}</span>
          </div>
          ${health.duration_ms ? `<div class="mcp-tool-health-meta">妫€鏌ヨ€楁椂锛?{health.duration_ms} ms</div>` : ''}
          ${health.checked_at ? `<div class="mcp-tool-health-meta">妫€鏌ユ椂闂达細${escapeHtml(formatRelativeTime(health.checked_at))}</div>` : ''}
          ${health.message ? `<div class="mcp-tool-health-message">${escapeHtml(health.message)}</div>` : ''}
        </div>`;

      // 鏍囪鏄惁搴斿睍寮€锛堝熀浜庡伐鍏峰悕锛?      const expandedClass = expandedNames.has(rawName) ? ' expanded' : '';

      return `
        <div class="mcp-tool-item${expandedClass}" data-tool-name="${escapeHtml(rawName)}">
          <div class="mcp-tool-header" onclick="toggleMcpToolItem(this)" title="${escapeHtml(healthTitle)}">
            <span class="mcp-tool-health-dot ${healthStatus}"></span>
            <span class="mcp-tool-name">${name}</span>
            ${badge}
            <span class="mcp-tool-toggle"></span>
          </div>
          <div class="mcp-tool-body">
            <div class="mcp-tool-desc">${desc}</div>
            ${healthBlock}
            ${statsBlock}
            <div class="mcp-tool-params">
              <div class="mcp-tool-params-title">鍙傛暟 schema锛?/div>
              <pre>${escapeHtml(params)}</pre>
            </div>
          </div>
        </div>
      `;
    }).join('');
  }

  // 鍒濆鍖栨棩蹇?  const logEl = document.getElementById('mcpDetailInitLog');
  const msg = data.message || init.message || '鏆傛棤鏃ュ織';
  logEl.textContent = msg;
}

// 鐐瑰嚮 MCP 鐘舵€佹爮鎵撳紑璇︽儏寮圭獥 + 涓嬭浇鑱婂ぉ璁板綍鎸夐挳缁戝畾
document.addEventListener('DOMContentLoaded', () => {
  const mcpStatus = document.getElementById('mcpStatus');
  if (mcpStatus) {
    mcpStatus.addEventListener('click', openMcpModal);
  }
  const downloadChatBtn = document.getElementById('downloadChatBtn');
  if (downloadChatBtn) {
    downloadChatBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      downloadChatHistory();
    });
  }
});

// ---- 涓婁笅鏂囧崰鐢ㄧ巼 ----
let lastContextData = null;
let lastLongTermMemory = null;     // 闀挎湡璁板繂鍒楄〃 {memories: [...]}
let lastMemoryStats = null;        // 闀挎湡璁板繂缁熻 {total_memories, by_type, enabled, ...}

async function checkContextUsage() {
  try {
    const res = await fetch(`${BACKEND_URL}/chat/context`, { cache: 'no-store', headers: apiHeaders() });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    lastContextData = data;
    updateContextButton(data);
    // 寮圭獥鎵撳紑鏃跺疄鏃跺埛鏂板唴瀹?    const contextModalOverlay = document.getElementById('contextModalOverlay');
    if (contextModalOverlay && contextModalOverlay.classList.contains('show')) {
      renderContextModal(data);
    }
  } catch (err) {
    console.warn('鑾峰彇涓婁笅鏂囧崰鐢ㄧ巼澶辫触:', err.message);
  }
}

// 寮傛鑾峰彇闀挎湡璁板繂鍒楄〃鍜岀粺璁★紙涓嶉樆濉炰富涓婁笅鏂囧埛鏂帮級
async function checkLongTermMemory() {
  try {
    const [listRes, statsRes] = await Promise.all([
      fetch(`${BACKEND_URL}/memory/list?limit=50`, { cache: 'no-store', headers: apiHeaders() }),
      fetch(`${BACKEND_URL}/memory/stats`, { cache: 'no-store', headers: apiHeaders() })
    ]);
    if (listRes.ok) lastLongTermMemory = await listRes.json();
    if (statsRes.ok) lastMemoryStats = await statsRes.json();
    // 寮圭獥鎵撳紑鏃跺疄鏃跺埛鏂伴暱鏈熻蹇嗗尯
    const contextModalOverlay = document.getElementById('contextModalOverlay');
    if (contextModalOverlay && contextModalOverlay.classList.contains('show')) {
      renderLongTermMemory();
    }
  } catch (err) {
    console.warn('鑾峰彇闀挎湡璁板繂澶辫触:', err.message);
  }
}

function updateContextButton(data) {
  const ring = document.getElementById('contextRing');
  if (!ring) return;
  const pct = Math.max(0, Math.min(100, data.usage_percent || 0));
  ring.style.setProperty('--pct', pct + '%');
}

function toggleContextModal() {
  const overlay = document.getElementById('contextModalOverlay');
  if (overlay.classList.contains('show')) {
    overlay.classList.remove('show');
  } else {
    overlay.classList.add('show');
    // 鍏堢敤缂撳瓨鏁版嵁蹇€熸覆鏌擄紝鍐嶇珛鍗虫媺鍙栨渶鏂版暟鎹埛鏂?    if (lastContextData) renderContextModal(lastContextData);
    // 鎵撳紑寮圭獥鏃跺疄鏃惰幏鍙栨渶鏂颁笂涓嬫枃淇℃伅锛岄伩鍏嶆樉绀鸿繃鏃舵暟鎹?    checkContextUsage();
    // 鎵撳紑寮圭獥鏃舵媺鍙栭暱鏈熻蹇嗭紙鍗充娇涓虹┖涔熶細鏄剧ず"鏆傛棤闀挎湡璁板繂"锛?    checkLongTermMemory();
  }
}

function closeContextModal(event) {
  if (event && event.target !== event.currentTarget) return;
  document.getElementById('contextModalOverlay').classList.remove('show');
}

function renderContextModal(data) {
    document.getElementById('ctxWindow').textContent = (data.context_window || 0).toLocaleString();
    document.getElementById('ctxCount').textContent = (data.messages_count || 0).toLocaleString();
    // 鐭湡璁板繂鏉℃暟
    const shortTermCountEl = document.getElementById('ctxShortTermCount');
    if (shortTermCountEl) shortTermCountEl.textContent = (data.messages_count || 0) + ' 鏉?;
    const pct = Math.max(0, Math.min(100, data.usage_percent || 0));
    document.getElementById('ctxPercent').textContent = pct.toFixed(1) + '%';
    document.getElementById('ctxProgressFill').style.width = pct + '%';

    // 宸茬敤 Token锛氫紭鍏堜娇鐢?LM Studio 鐪熷疄鍊?    const ctxTokensEl = document.getElementById('ctxTokens');
    if (data.token_source === 'lmstudio' && (data.real_total_tokens || 0) > 0) {
        ctxTokensEl.textContent = (data.real_prompt_tokens || 0).toLocaleString();
        ctxTokensEl.title = '鏉ヨ嚜 LM Studio 鐪熷疄 usage锛坧rompt_tokens锛?;
    } else {
        ctxTokensEl.textContent = (data.estimated_tokens || data.total_tokens || 0).toLocaleString();
        ctxTokensEl.title = '浼扮畻鍊硷紙瀛楃鏁?4锛夛紝灏氭湭瀹屾垚 LLM 璋冪敤';
    }

    // 鍘嬬缉淇℃伅
    const compressionRate = data.compression_rate || 0;
    const compressedPct = Math.max(0, Math.min(100, data.compressed_usage_percent || 0));
    document.getElementById('ctxCompression').textContent = compressionRate.toFixed(1) + '%';
    document.getElementById('ctxCompressedPercent').textContent = compressedPct.toFixed(1) + '%';

    // 鐪熷疄 token 浣跨敤鎯呭喌锛堟潵鑷?LM Studio 鏈€杩戜竴娆¤皟鐢ㄧ殑 usage锛?    const realPrompt = document.getElementById('ctxRealPromptTokens');
    const realCompletion = document.getElementById('ctxRealCompletionTokens');
    const realTotal = document.getElementById('ctxRealTotalTokens');
    if (data.token_source === 'lmstudio' && (data.real_total_tokens || 0) > 0) {
        realPrompt.textContent = (data.real_prompt_tokens || 0).toLocaleString();
        realCompletion.textContent = (data.real_completion_tokens || 0).toLocaleString();
        realTotal.textContent = (data.real_total_tokens || 0).toLocaleString();
    } else {
        realPrompt.textContent = '--';
        realCompletion.textContent = '--';
        realTotal.textContent = '(灏氭湭瀹屾垚 LLM 璋冪敤)';
    }

    const container = document.getElementById('ctxMessages');
    container.innerHTML = '';
    if (!data.messages || data.messages.length === 0) {
        container.innerHTML = '<div style="color:#999;text-align:center;padding:20px 0;">鏆傛棤涓婁笅鏂囨秷鎭?/div>';
        return;
    }

    // system prompt 鏀惧湪绗竴鏉″睍绀?    const systemDiv = document.createElement('div');
    systemDiv.className = 'context-message';
    systemDiv.innerHTML = `
      <div class="context-message-header">
        <span class="context-message-role">system</span>
        <span class="context-message-tokens">绾?${(data.system_tokens || 0).toLocaleString()} tokens</span>
      </div>
      <div class="context-message-body">${escapeHtml(data.system_prompt_preview || '[绯荤粺鎻愮ず璇嶅凡鎶樺彔锛屽彲鍦?IDENTITY.md / NOTES.md 涓煡鐪媇')}</div>
    `;
    container.appendChild(systemDiv);

    data.messages.forEach((msg, idx) => {
        const div = document.createElement('div');
        div.className = 'context-message';
        const ts = msg.timestamp ? `[${msg.timestamp}] ` : '';
        const roleColor = msg.role === 'user' ? '#4a7ab8' : (msg.role === 'assistant' ? '#28a745' : '#888');
        div.innerHTML = `
          <div class="context-message-header">
            <span class="context-message-role" style="color:${roleColor}">${msg.role}</span>
            <span>#${idx + 1}</span>
            <span class="context-message-tokens">绾?${(msg.estimated_tokens || 0).toLocaleString()} tokens</span>
          </div>
          <div class="context-message-body" id="ctx-msg-body-${idx}">${escapeHtml(ts + (msg.content || ''))}</div>
          <button class="context-toggle-full" data-idx="${idx}">灞曞紑瀹屾暣鍐呭</button>
        `;
        container.appendChild(div);
    });

    // 缁戝畾灞曞紑/鎶樺彔鎸夐挳
    container.querySelectorAll('.context-toggle-full').forEach(btn => {
        btn.addEventListener('click', () => {
            const idx = btn.dataset.idx;
            const body = document.getElementById(`ctx-msg-body-${idx}`);
            body.classList.toggle('full');
            btn.textContent = body.classList.contains('full') ? '鏀惰捣鍐呭' : '灞曞紑瀹屾暣鍐呭';
        });
    });

    // 娓叉煋闀挎湡璁板繂鍖猴紙鑻ュ凡鏈夋暟鎹垯绔嬪嵆鏄剧ず锛屽惁鍒?checkLongTermMemory 寮傛鎷夊彇鍚庝細鑷姩娓叉煋锛?    renderLongTermMemory();
}

// 缈昏瘧璁板繂绫诲瀷涓轰腑鏂?function formatMemoryType(type) {
  return {
    episodic: '鎯呮櫙璁板繂',
    semantic: '璇箟璁板繂',
    summary:  '鎽樿璁板繂'
  }[type] || (type || '鏈煡');
}

// 鍒囨崲闀挎湡璁板繂鏉＄洰灞曞紑/鏀惰捣
function toggleMemoryItem(el) {
  const item = el.closest('.memory-item');
  if (item) item.classList.toggle('expanded');
}

// 娓叉煋闀挎湡璁板繂缁熻涓庡垪琛?function renderLongTermMemory() {
  // === 缁熻鍖?===
  const stats = lastMemoryStats || {};
  const totalEl = document.getElementById('ctxMemTotal');
  const enabledEl = document.getElementById('ctxMemEnabled');
  const modelEl = document.getElementById('ctxMemEmbedModel');
  const dimEl = document.getElementById('ctxMemEmbedDim');
  const breakdownEl = document.getElementById('ctxMemTypeBreakdown');
  const longTermCountEl = document.getElementById('ctxLongTermCount');

  const totalCount = stats.total_memories || 0;
  if (totalEl) totalEl.textContent = totalCount + ' 鏉?;
  if (enabledEl) {
    const isEnabled = stats.enabled !== false;
    enabledEl.textContent = isEnabled ? '宸插惎鐢? : '宸茬鐢?;
    enabledEl.className = 'memory-stats-value' + (isEnabled ? ' ok' : ' disabled');
  }
  if (modelEl) modelEl.textContent = stats.embedding_model || '--';
  if (dimEl) dimEl.textContent = stats.embedding_dim ? stats.embedding_dim + ' 缁? : '--';
  if (longTermCountEl) longTermCountEl.textContent = totalCount + ' 鏉?;

  // 鎸夌被鍨嬪垎缁?  if (breakdownEl) {
    const byType = stats.by_type || {};
    const types = Object.keys(byType);
    if (types.length === 0) {
      breakdownEl.innerHTML = `
        <span class="memory-type-breakdown-label">鎸夌被鍨嬪垎缁勶細</span>
        <span style="color:#aaa;font-size:11px;">鏆傛棤璁板繂</span>`;
    } else {
      breakdownEl.innerHTML = `
        <span class="memory-type-breakdown-label">鎸夌被鍨嬪垎缁勶細</span>
        ${types.map(t => `
          <span class="memory-type-badge ${t}" title="${escapeHtml(formatMemoryType(t))}">
            ${escapeHtml(formatMemoryType(t))} 路 ${byType[t]}
          </span>`).join('')}
      `;
    }
  }

  // 鍚庣閿欒鎻愮ず锛堝宓屽叆妯″瀷鍔犺浇澶辫触锛?  const errBox = document.getElementById('ctxMemErrorBox');
  if (errBox) {
    if (stats.error) {
      errBox.textContent = '鈿?鍚庣璁板繂绯荤粺鍛婅锛? + stats.error;
      errBox.style.display = 'block';
    } else {
      errBox.style.display = 'none';
    }
  }

  // === 鍒楄〃鍖?===
  const listEl = document.getElementById('ctxLongTermList');
  if (!listEl) return;

  // 娓叉煋鍓嶈褰曞綋鍓嶅凡灞曞紑鐨勮蹇?key 闆嗗悎锛堝熀浜?data-memory-key锛岃法閲嶆覆鏌撶ǔ瀹氾級
  const expandedKeys = new Set();
  listEl.querySelectorAll('.memory-item.expanded').forEach(item => {
    const k = item.getAttribute('data-memory-key');
    if (k) expandedKeys.add(k);
  });

  const memories = (lastLongTermMemory && lastLongTermMemory.memories) || [];

  if (memories.length === 0) {
    listEl.innerHTML = `<div class="memory-empty-state">鏆傛棤闀挎湡璁板繂${stats.enabled === false ? '锛堥暱鏈熻蹇嗙郴缁熷凡绂佺敤锛? : '锛堝紑濮嬪璇濆悗浼氳嚜鍔ㄦ彁鍙栧苟瀛樺偍璁板繂锛?}</div>`;
    return;
  }

  listEl.innerHTML = memories.map(m => {
    const content = m.content || '';
    const type = m.type || 'episodic';
    const timestamp = m.timestamp || '';
    const entities = Array.isArray(m.entities) ? m.entities : [];
    const importance = typeof m.importance === 'number' ? m.importance : 0.5;
    const source = m.source || '';
    // 鍞竴鏍囪瘑锛氭椂闂存埑 + 鍐呭鍓?50 瀛楃
    const memoryKey = (timestamp + '|' + content.slice(0, 50));

    const preview = escapeHtml(content.length > 80 ? content.slice(0, 80) + '...' : content);
    const importancePct = Math.round(importance * 100);
    const sourceLabel = source === 'manual' ? '鎵嬪姩' : (source === 'auto_extract' ? '鑷姩' : source);
    const expandedClass = expandedKeys.has(memoryKey) ? ' expanded' : '';

    return `
      <div class="memory-item${expandedClass}" data-memory-key="${escapeHtml(memoryKey)}">
        <div class="memory-item-header" onclick="toggleMemoryItem(this)">
          <span class="memory-type-badge ${type}">${escapeHtml(formatMemoryType(type))}</span>
          <span class="memory-item-time">${escapeHtml(timestamp || '--')}</span>
          <span class="memory-item-preview">${preview}</span>
          <span class="memory-item-importance" title="閲嶈搴?>鈽?${importancePct}%</span>
          ${source ? `<span class="memory-item-source">${escapeHtml(sourceLabel)}</span>` : ''}
          <span class="memory-item-toggle"></span>
        </div>
        <div class="memory-item-body">
          <div class="memory-content">${escapeHtml(content)}</div>
          <div class="memory-meta">
            <div class="memory-meta-item">
              <span class="memory-meta-label">绫诲瀷锛?/span>
              <span class="memory-meta-value">${escapeHtml(formatMemoryType(type))}</span>
            </div>
            <div class="memory-meta-item">
              <span class="memory-meta-label">鏃堕棿锛?/span>
              <span class="memory-meta-value">${escapeHtml(timestamp || '--')}</span>
            </div>
            <div class="memory-meta-item">
              <span class="memory-meta-label">閲嶈搴︼細</span>
              <span class="memory-meta-value">${importancePct}%</span>
            </div>
            <div class="memory-meta-item">
              <span class="memory-meta-label">鏉ユ簮锛?/span>
              <span class="memory-meta-value">${escapeHtml(sourceLabel || '--')}</span>
            </div>
          </div>
          ${entities.length > 0 ? `
            <div class="memory-entities">
              <span class="memory-meta-label" style="align-self:center;">鍏宠仈瀹炰綋锛?/span>
              ${entities.map(e => `<span class="memory-entity-tag">${escapeHtml(e)}</span>`).join('')}
            </div>` : ''}
        </div>
      </div>
    `;
  }).join('');
}

// ============================================
// 璇煶鍞ら啋锛圞WS锛塛ebSocket 闆嗘垚
// ============================================

const WAKE_WS_URL = `ws://${location.hostname}:8001/ws/wake`;
let wakeWs = null;
let wakeWsReconnectTimer = null;
let wakeWsHeartbeatTimer = null;
let wakeStarted = false;          // 鏄惁宸插惎鍔ㄥ敜閱掓娴?let wakeProcessingActive = false; // 褰撳墠鏄惁鍦ㄥ鐞嗗敜閱掓祦绋嬶紙閬垮厤涓庢墜鍔ㄥ彂閫佸啿绐侊級

const wakeDotEl = document.getElementById('wakeDot');
const wakeTextEl = document.getElementById('wakeText');

// 鐘舵€?-> UI 鏄犲皠
const WAKE_STATUS_MAP = {
  listening:   { dot: 'listening', text: '鐩戝惉涓? },
  waked:       { dot: 'waked',     text: '宸插敜閱? },
  recording_command: { dot: 'recording', text: '褰曢煶涓? },
  recognizing: { dot: 'recording', text: '璇嗗埆涓? },
  command_recognized: { dot: 'recording', text: '璇嗗埆瀹屾垚' },
  thinking:    { dot: 'thinking',  text: '鎬濊€冧腑' },
  speaking:    { dot: 'speaking',  text: '璇磋瘽涓? },
  idle:        { dot: '',          text: '宸插氨缁? },
  paused:      { dot: '',          text: '宸叉殏鍋? },
  stopped:     { dot: '',          text: '璇煶鍞ら啋' },
  command_empty: { dot: 'listening', text: '鐩戝惉涓? },
  error:       { dot: '',          text: '閿欒' },
};

function updateWakeUI(status, data) {
  const mapping = WAKE_STATUS_MAP[status] || { dot: '', text: status || '鏈煡' };
  // 娓呴櫎鎵€鏈夌姸鎬佺被
  if (wakeDotEl) {
    wakeDotEl.className = 'wake-dot';
    if (mapping.dot) {
      wakeDotEl.classList.add(mapping.dot);
    }
  }
  if (wakeTextEl) wakeTextEl.textContent = mapping.text;

  // 澶勭悊鐘舵€佹爣璁?  if (['recording_command', 'recognizing', 'command_recognized',
       'thinking', 'speaking', 'waked'].includes(status)) {
    wakeProcessingActive = true;
  } else if (['listening', 'idle', 'paused', 'command_empty', 'error', 'stopped'].includes(status)) {
    wakeProcessingActive = false;
  }
}

function connectWakeWs() {
  try {
    wakeWs = new WebSocket(WAKE_WS_URL);
  } catch (e) {
    console.warn('[Wake WS] 杩炴帴澶辫触:', e.message);
    scheduleReconnectWakeWs();
    return;
  }

  wakeWs.onopen = () => {
    console.log('[Wake WS] 宸茶繛鎺?);
    startWakeHeartbeat();
    // 杩炴帴寤虹珛鍚庢煡璇竴娆＄姸鎬?    fetch(`${BACKEND_URL}/wake_word/status`, { headers: apiHeaders() })
      .then(r => r.json())
      .then(d => {
        if (d.running) {
          wakeStarted = true;
          updateWakeUI(d.status || 'listening', d);
        } else {
          wakeStarted = false;
          updateWakeUI('stopped', {});
        }
      })
      .catch(() => {});
  };

  wakeWs.onmessage = (evt) => {
    let msg;
    try {
      msg = JSON.parse(evt.data);
    } catch (e) {
      return;
    }
    if (msg.type === 'status') {
      // 鍒濆鐘舵€佹帹閫?      const d = msg.data || {};
      if (d.running) {
        wakeStarted = true;
        updateWakeUI(d.status || 'listening', d);
      } else {
        wakeStarted = false;
        updateWakeUI('stopped', d);
      }
    } else if (msg.type === 'wake_event') {
      handleWakeEvent(msg.data || {});
    } else if (msg.type === 'pong') {
      // 蹇冭烦鍝嶅簲锛屽拷鐣?    }
  };

  wakeWs.onerror = (e) => {
    console.warn('[Wake WS] 閿欒');
  };

  wakeWs.onclose = () => {
    console.log('[Wake WS] 宸叉柇寮€');
    stopWakeHeartbeat();
    scheduleReconnectWakeWs();
  };
}

function scheduleReconnectWakeWs() {
  if (wakeWsReconnectTimer) return;
  wakeWsReconnectTimer = setTimeout(() => {
    wakeWsReconnectTimer = null;
    connectWakeWs();
  }, 3000);
}

function startWakeHeartbeat() {
  stopWakeHeartbeat();
  wakeWsHeartbeatTimer = setInterval(() => {
    if (wakeWs && wakeWs.readyState === WebSocket.OPEN) {
      try {
        wakeWs.send(JSON.stringify({ type: 'ping' }));
      } catch (e) {}
    }
  }, 15000);
}

function stopWakeHeartbeat() {
  if (wakeWsHeartbeatTimer) {
    clearInterval(wakeWsHeartbeatTimer);
    wakeWsHeartbeatTimer = null;
  }
}

function handleWakeEvent(data) {
  const status = data.status;
  console.log('[Wake Event]', status, data);

  // 鐘舵€?UI 鏇存柊
  updateWakeUI(status, data);

  // 鍦ㄨ亰澶╁尯鍩熸樉绀哄搴斿唴瀹?  const wakeTs = Date.now();
  if (status === 'command_recognized' && data.command_text) {
    // 鏄剧ず鐢ㄦ埛鍛戒护
    addMessage(data.command_text, 'user', wakeTs);
  } else if (status === 'reply' && data.reply_text) {
    // 鏄剧ず鏈哄櫒浜哄洖澶嶏紙鍚€濊€冭繃绋嬶級
    addBotMessage(data.reply_text, data.thinking || '', { timestamp: wakeTs });
  } else if (status === 'error' && data.message) {
    // 閿欒鎻愮ず
    addMessage('鈿狅笍 ' + data.message, 'system', wakeTs);
  }
}

// 鍚姩/鍋滄鍞ら啋妫€娴嬶紙鐐瑰嚮鍒囨崲锛?async function toggleWakeWord() {
  if (wakeProcessingActive) {
    // 澶勭悊涓笉鍏佽鍏抽棴
    return;
  }
  if (!wakeStarted) {
    // 鍚姩
    try {
      const res = await fetch(`${BACKEND_URL}/wake_word/start`, { method: 'POST', headers: apiHeaders() });
      const data = await res.json();
      if (data.started) {
        wakeStarted = true;
        updateWakeUI(data.status?.status || 'listening', data.status || {});
      } else {
        addMessage('鈿狅笍 璇煶鍞ら啋鍚姩澶辫触', 'system');
      }
    } catch (e) {
      addMessage('鈿狅笍 璇煶鍞ら啋鍚姩澶辫触: ' + e.message, 'system');
    }
  } else {
    // 鍋滄
    try {
      const res = await fetch(`${BACKEND_URL}/wake_word/stop`, { method: 'POST', headers: apiHeaders() });
      const data = await res.json();
      if (data.stopped) {
        wakeStarted = false;
        updateWakeUI('stopped', data.status || {});
      }
    } catch (e) {
      console.warn('[Wake] 鍋滄澶辫触:', e.message);
    }
  }
}

// 鏆撮湶缁?onclick
window.toggleWakeWord = toggleWakeWord;

// ============================================
// Token 鐢熸垚閫熷害锛堝疄鏃舵寚鏍?0.25s 杞锛?// ============================================

let lastTokenSpeedData = null;
let tokenModalOpen = false;
// 鎶樼嚎鍥惧巻鍙叉暟鎹?let tokenSpeedHistory = [];
const MAX_SPEED_HISTORY = 80; // 20s @ 0.25s
// 妯″瀷棰滆壊璋冭壊鏉?const MODEL_CHART_COLORS = [
  '#3b82f6', '#10b981', '#f59e0b', '#ef4444',
  '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16',
];
// 缂撳瓨涓婃妯″瀷鍒楄〃锛岄伩鍏嶆瘡娆￠兘閲嶅缓 DOM
let _lastModelKeys = null;

const tokenSpeedBtnEl = document.getElementById('tokenSpeedBtn');
const tokenSpeedIconEl = document.getElementById('tokenSpeedIcon');
const tokenSpeedTextEl = document.getElementById('tokenSpeedText');

async function checkTokenSpeed() {
  try {
    const res = await fetch(`${BACKEND_URL}/metrics/token_speed`, { headers: apiHeaders() });
    if (!res.ok) return;
    const data = await res.json();
    lastTokenSpeedData = data;
    updateTokenSpeedButton(data);
    // 姣忔閮芥洿鏂版姌绾垮浘鍘嗗彶
    pushSpeedHistory(data);
    if (tokenModalOpen) {
      renderTokenSpeedModal(data);
    }
  } catch (e) {
    // 闈欓粯澶辫触
  }
}

function updateTokenSpeedButton(data) {
  const g = data.global || {};
  // 浠?active_streams 涓哄噯鍒ゆ柇鏄惁姝ｅ湪鐢熸垚锛岄伩鍏嶇敓鎴愮粨鏉熷悗浠嶆樉绀哄巻鍙茬獥鍙ｉ€熷害
  const isStreaming = (g.active_streams || 0) > 0;

  if (!tokenSpeedTextEl || !tokenSpeedBtnEl) return;

  if (isStreaming) {
    const speed = g.current_speed_wall || 0;
    tokenSpeedTextEl.textContent = `${speed.toFixed(1)} tok/s`;
    tokenSpeedBtnEl.classList.add('active');
  } else {
    tokenSpeedTextEl.textContent = `0 tok/s`;
    tokenSpeedBtnEl.classList.remove('active');
  }

  // tooltip 浠嶄繚鐣欐渶杩戜竴娆＄獥鍙ｉ€熷害锛屾柟渚挎煡鐪?  tokenSpeedBtnEl.title = `绐楀彛閫熷害 ${(g.current_speed_total || 0).toFixed(1)} tok/s 路 骞冲潎 ${(g.avg_speed || 0).toFixed(1)} tok/s 路 娲昏穬娴?${g.active_streams || 0}`;
}

// ---- 鎶樼嚎鍥惧巻鍙叉暟鎹?----
function pushSpeedHistory(data) {
  const g = data.global || {};
  const models = data.models || {};
  const point = {
    ts: Date.now(),
    global: g.current_speed_wall || 0,
    models: {},
  };
  for (const name in models) {
    point.models[name] = models[name].current_speed || 0;
  }
  tokenSpeedHistory.push(point);
  if (tokenSpeedHistory.length > MAX_SPEED_HISTORY) {
    tokenSpeedHistory.shift();
  }
}

// ---- 鎶樼嚎鍥剧粯鍒?----
function drawTokenSpeedChart() {
  const canvas = document.getElementById('tokenSpeedChart');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth || 600;
  const h = 200;
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  ctx.clearRect(0, 0, w, h);

  if (tokenSpeedHistory.length < 2) {
    ctx.fillStyle = '#9ca3af';
    ctx.font = '12px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('绛夊緟鏁版嵁...', w / 2, h / 2);
    return;
  }

  // 璁＄畻 Y 杞存渶澶у€?  let maxSpeed = 0.1;
  for (const pt of tokenSpeedHistory) {
    if (pt.global > maxSpeed) maxSpeed = pt.global;
    for (const m in pt.models) {
      if (pt.models[m] > maxSpeed) maxSpeed = pt.models[m];
    }
  }
  maxSpeed = Math.ceil(maxSpeed * 1.2);

  // 甯冨眬鍙傛暟
  const padL = 35, padR = 10, padT = 10, padB = 28;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;

  // 缃戞牸绾?  ctx.strokeStyle = '#e5e7eb';
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const y = padT + (chartH * i / 4);
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(w - padR, y);
    ctx.stroke();
  }

  // Y 杞存爣绛?  ctx.fillStyle = '#9ca3af';
  ctx.font = '10px sans-serif';
  ctx.textAlign = 'right';
  for (let i = 0; i <= 4; i++) {
    const y = padT + (chartH * i / 4);
    const val = maxSpeed * (4 - i) / 4;
    ctx.fillText(val.toFixed(1), padL - 5, y + 3);
  }

  // X 杞存爣绛?  ctx.textAlign = 'center';
  ctx.fillText('-20s', padL, h - 8);
  ctx.fillText('-10s', padL + chartW / 2, h - 8);
  ctx.fillText('鐜板湪', w - padR, h - 8);

  // 鏀堕泦鎵€鏈夋ā鍨嬪悕
  const modelNames = new Set();
  for (const pt of tokenSpeedHistory) {
    for (const m in pt.models) modelNames.add(m);
  }

  // 缁樺埗鍚勬ā鍨嬬嚎
  let colorIdx = 0;
  for (const m of modelNames) {
    const color = MODEL_CHART_COLORS[colorIdx % MODEL_CHART_COLORS.length];
    drawSpeedLine(ctx, m, color, 1.5, padL, padT, chartW, chartH, maxSpeed);
    colorIdx++;
  }

  // 缁樺埗鍏ㄥ眬绾匡紙鏈€绮楋紝鏈€鍚庣敾锛?  drawSpeedLine(ctx, '__global__', '#111827', 2.5, padL, padT, chartW, chartH, maxSpeed);

  // 鍥句緥
  let legendX = padL;
  const legendY = h - 4;
  ctx.font = '10px sans-serif';
  ctx.textAlign = 'left';

  // 鍏ㄥ眬
  ctx.fillStyle = '#111827';
  ctx.fillRect(legendX, legendY - 9, 14, 2);
  ctx.fillText('鍏ㄥ眬', legendX + 18, legendY);
  legendX += 55;

  colorIdx = 0;
  for (const m of modelNames) {
    const color = MODEL_CHART_COLORS[colorIdx % MODEL_CHART_COLORS.length];
    ctx.fillStyle = color;
    ctx.fillRect(legendX, legendY - 9, 14, 2);
    const shortName = m.length > 18 ? m.substring(0, 18) + '...' : m;
    ctx.fillText(shortName, legendX + 18, legendY);
    legendX += ctx.measureText(shortName).width + 40;
    colorIdx++;
    if (legendX > w - 60) break; // 闃叉婧㈠嚭
  }
}

function drawSpeedLine(ctx, key, color, lineWidth, padL, padT, chartW, chartH, maxSpeed) {
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.beginPath();
  const n = tokenSpeedHistory.length;
  for (let i = 0; i < n; i++) {
    const pt = tokenSpeedHistory[i];
    let speed = 0;
    if (key === '__global__') {
      speed = pt.global || 0;
    } else {
      speed = (pt.models && pt.models[key]) || 0;
    }
    const x = padL + (chartW * i / (MAX_SPEED_HISTORY - 1));
    const y = padT + chartH - (chartH * speed / maxSpeed);
    if (i === 0) {
      ctx.moveTo(x, y);
    } else {
      ctx.lineTo(x, y);
    }
  }
  ctx.stroke();
}

function renderTokenSpeedModal(data) {
  const g = data.global || {};
  const models = data.models || {};

  // 鍏ㄥ眬鍗＄墖
  const speed = g.current_speed_wall || 0;
  const speedEl = document.getElementById('tokenGlobalSpeed');
  speedEl.innerHTML = `${speed.toFixed(2)} <span class="token-global-unit">tok/s</span>`;
  speedEl.className = 'token-global-value ' + (g.any_active ? 'active' : 'idle');

  // 鍏ㄥ眬骞冲潎閫熷害
  const avgSpeed = g.avg_speed || 0;
  document.getElementById('tokenGlobalAvgSpeed').innerHTML =
    `${avgSpeed.toFixed(2)} <span class="token-global-unit">tok/s</span>`;

  // 骞冲潎杈撳叆閫熷害
  const inputSpeed = g.avg_input_speed || 0;
  document.getElementById('tokenGlobalInputSpeed').innerHTML =
    `${inputSpeed.toFixed(2)} <span class="token-global-unit">tok/s</span>`;

  // 鐘舵€?  const statusEl = document.getElementById('tokenGlobalStatus');
  statusEl.textContent = g.any_active ? '杩愯涓? : '绌洪棽';
  statusEl.className = 'token-global-value ' + (g.any_active ? 'active' : 'idle');

  // 娲昏穬娴佹暟
  document.getElementById('tokenGlobalActiveStreams').textContent = g.active_streams || 0;

  // 鍏朵粬缁熻
  document.getElementById('tokenGlobalCalls').textContent = g.total_calls || 0;
  document.getElementById('tokenGlobalTokens').textContent = (g.total_completion_tokens || 0).toLocaleString();
  document.getElementById('tokenGlobalPromptTokens').textContent = (g.total_prompt_tokens || 0).toLocaleString();
  document.getElementById('tokenGlobalElapsed').innerHTML =
    `${(g.total_elapsed_sec || 0).toFixed(1)} <span class="token-global-unit">绉?/span>`;

  // 鍚勬ā鍨嬪垪琛紙浠呭綋妯″瀷闆嗗悎鍙樺寲鏃堕噸寤?DOM锛屽惁鍒欏彧鏇存柊鏁板€硷級
  const modelNames = Object.keys(models);
  const listEl = document.getElementById('tokenModelsList');
  if (modelNames.length === 0) {
    if (_lastModelKeys !== null) {
      listEl.innerHTML = '<div style="text-align:center; color:#888; padding:20px;">鏆傛棤鏁版嵁锛屽彂閫佹秷鎭悗寮€濮嬬粺璁?/div>';
      _lastModelKeys = null;
    }
  } else {
    modelNames.sort((a, b) => (models[b].last_call_ts || 0) - (models[a].last_call_ts || 0));
    const key = modelNames.join(',');
    if (key !== _lastModelKeys) {
      // 閲嶅缓 DOM
      let html = '';
      for (const name of modelNames) {
        html += `
          <div class="token-model-item" id="tmi_${escapeHtml(name)}">
            <div class="token-model-header">
              <span class="token-model-name">${escapeHtml(name)}</span>
              <span class="token-model-status"></span>
            </div>
            <div class="token-model-stats">
              <div class="token-model-stat"><span class="token-model-stat-label">瀹炴椂閫熷害</span><span class="token-model-stat-value v-cur"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">骞冲潎閫熷害</span><span class="token-model-stat-value v-avg"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">骞冲潎杈撳叆閫熷害</span><span class="token-model-stat-value v-inavg"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">璋冪敤娆℃暟</span><span class="token-model-stat-value v-calls"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">鐢熸垚 Token</span><span class="token-model-stat-value v-comp"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">杈撳叆 Token</span><span class="token-model-stat-value v-prompt"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">鎬昏€楁椂</span><span class="token-model-stat-value v-elapsed"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">鏈€杩戣皟鐢?/span><span class="token-model-stat-value v-last"></span></div>
            </div>
          </div>
        `;
      }
      listEl.innerHTML = html;
      _lastModelKeys = key;
    }
    // 鏇存柊鏁板€?    for (const name of modelNames) {
      const m = models[name];
      const item = document.getElementById('tmi_' + name);
      if (!item) continue;
      // 鐘舵€?      const stEl = item.querySelector('.token-model-status');
      if (m.is_streaming) {
        item.classList.add('active');
        stEl.className = 'token-model-status active';
        stEl.textContent = '娴佸紡涓?;
      } else if (m.is_idle) {
        item.classList.remove('active');
        stEl.className = 'token-model-status idle';
        stEl.textContent = '绌洪棽';
      } else {
        item.classList.add('active');
        stEl.className = 'token-model-status active';
        stEl.textContent = '杩愯涓?;
      }
      // 鏁板€?      const cur = m.current_speed || 0;
      const avg = m.avg_speed || 0;
      const inAvg = m.avg_input_speed || 0;
      item.querySelector('.v-cur').textContent = cur.toFixed(2) + ' tok/s';
      item.querySelector('.v-avg').textContent = avg.toFixed(2) + ' tok/s';
      item.querySelector('.v-inavg').textContent = inAvg.toFixed(2) + ' tok/s';
      item.querySelector('.v-calls').textContent = m.total_calls || 0;
      item.querySelector('.v-comp').textContent = (m.total_completion_tokens || 0).toLocaleString();
      item.querySelector('.v-prompt').textContent = (m.total_prompt_tokens || 0).toLocaleString();
      item.querySelector('.v-elapsed').textContent = (m.total_elapsed_sec || 0).toFixed(1) + 's';
      item.querySelector('.v-last').textContent = m.last_call_ts ? formatRelativeTime(m.last_call_ts) : '浠庢湭';
    }
  }

  // 缁樺埗鎶樼嚎鍥?  drawTokenSpeedChart();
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

function formatRelativeTime(ts) {
  const diff = (Date.now() / 1000) - ts;
  if (diff < 5) return '鍒氬垰';
  if (diff < 60) return `${Math.floor(diff)}绉掑墠`;
  if (diff < 3600) return `${Math.floor(diff / 60)}鍒嗛挓鍓峘;
  if (diff < 86400) return `${Math.floor(diff / 3600)}灏忔椂鍓峘;
  return `${Math.floor(diff / 86400)}澶╁墠`;
}

function openTokenSpeedModal() {
  document.getElementById('tokenModalOverlay').classList.add('show');
  tokenModalOpen = true;
  checkTokenSpeed();
}

function closeTokenSpeedModal(event) {
  if (event && event.target.id !== 'tokenModalOverlay') return;
  document.getElementById('tokenModalOverlay').classList.remove('show');
  tokenModalOpen = false;
}

async function resetTokenSpeedStats() {
  if (!confirm('纭畾瑕侀噸缃墍鏈?Token 閫熷害缁熻鍚楋紵')) return;
  try {
    await fetch(`${BACKEND_URL}/metrics/token_speed/reset`, { method: 'POST', headers: apiHeaders() });
    tokenSpeedHistory = [];
    _lastModelKeys = null;
    await checkTokenSpeed();
  } catch (e) {
    alert('閲嶇疆澶辫触: ' + e.message);
  }
}

// 鏆撮湶缁?onclick
window.openTokenSpeedModal = openTokenSpeedModal;
window.closeTokenSpeedModal = closeTokenSpeedModal;
window.resetTokenSpeedStats = resetTokenSpeedStats;
window.removeImage = removeImage;

// ============================================
// 杩滅▼妯″瀷璁剧疆寮圭獥
// ============================================

let settingsModalOpen = false;
let settingsEnabled = true;
let settingsThinking = true;
let settingsStatusPollTimer = null;

function openSettingsModal() {
  settingsModalOpen = true;
  document.getElementById('settingsModalOverlay').classList.add('show');
  document.getElementById('settingsSaveMsg').textContent = '';
  document.getElementById('settingsSaveMsg').className = 'settings-save-msg';
  loadSettings();
  startSettingsStatusPoll();
  // 鍔犺浇鍚庢娴嬮儴缃茬姸鎬?  setTimeout(checkDeployStatus, 500);
}

function closeSettingsModal(event) {
  // 鐐瑰嚮閬僵鍏抽棴
  if (event && event.target !== event.currentTarget) return;
  settingsModalOpen = false;
  document.getElementById('settingsModalOverlay').classList.remove('show');
  stopSettingsStatusPoll();
}

function startSettingsStatusPoll() {
  stopSettingsStatusPoll();
  updateSettingsStatus();
  settingsStatusPollTimer = setInterval(updateSettingsStatus, 3000);
}

function stopSettingsStatusPoll() {
  if (settingsStatusPollTimer) {
    clearInterval(settingsStatusPollTimer);
    settingsStatusPollTimer = null;
  }
}

async function loadSettings() {
  try {
    const res = await fetch(`${BACKEND_URL}/settings`);
    const data = await res.json();
    const rc = data.remote_model || {};
    settingsEnabled = rc.enabled !== false;
    settingsThinking = rc.enable_thinking !== false;
    document.getElementById('settingsHost').value = rc.host || 'XXX.XX.XX.XX';
    document.getElementById('settingsPort').value = rc.port || 9000;
    document.getElementById('settingsModel').value = rc.model || 'qwen3.6';
    document.getElementById('settingsApiKey').value = rc.api_key || 'password';
    document.getElementById('settingsTemp').value = rc.temperature ?? 0.7;
    document.getElementById('settingsMaxTokens').value = rc.max_tokens ?? 2048;
    document.getElementById('settingsCtxWindow').value = rc.context_window ?? 32768;
    document.getElementById('settingsTimeout').value = rc.timeout ?? 300;
    document.getElementById('settingsRetry').value = rc.retry_interval ?? 30;
    updateSettingsToggleUI();
    updateSettingsThinkingUI();
  } catch (e) {
    document.getElementById('settingsSaveMsg').textContent = '鍔犺浇璁剧疆澶辫触: ' + e.message;
    document.getElementById('settingsSaveMsg').className = 'settings-save-msg err';
  }
}

function updateSettingsToggleUI() {
  const toggle = document.getElementById('settingsEnabledToggle');
  const label = document.getElementById('settingsToggleLabel');
  if (settingsEnabled) {
    toggle.classList.add('on');
    label.textContent = '宸插惎鐢ㄨ繙绋嬫ā鍨嬶紙杩炰笉涓婃椂鑷姩鍥為€€鏈湴锛?;
  } else {
    toggle.classList.remove('on');
    label.textContent = '宸茬鐢ㄨ繙绋嬫ā鍨嬶紙浠呬娇鐢ㄦ湰鍦?LM Studio锛?;
  }
}

function toggleSettingsEnabled() {
  settingsEnabled = !settingsEnabled;
  updateSettingsToggleUI();
}

function updateSettingsThinkingUI() {
  const toggle = document.getElementById('settingsThinkingToggle');
  const label = document.getElementById('settingsThinkingLabel');
  if (settingsThinking) {
    toggle.classList.add('on');
    label.textContent = '鍚敤 thinking锛堣緭鍑烘€濊€冭繃绋嬶級';
  } else {
    toggle.classList.remove('on');
    label.textContent = '绂佺敤 thinking';
  }
}

function toggleSettingsThinking() {
  settingsThinking = !settingsThinking;
  updateSettingsThinkingUI();
}

async function updateSettingsStatus() {
  try {
    const res = await fetch(`${BACKEND_URL}/settings/backend_status`);
    const data = await res.json();
    const dot = document.getElementById('settingsStatusDot');
    const text = document.getElementById('settingsStatusText');
    const badge = document.getElementById('settingsStatusBadge');
    dot.className = 'settings-status-dot';
    if (!data.remote_enabled) {
      dot.classList.add('local');
      text.textContent = `杩滅▼宸茬鐢?路 鏈湴: ${data.local_model}`;
      badge.textContent = '鏈湴';
      badge.className = 'settings-status-badge local';
    } else if (data.remote_available && data.active_backend === 'remote') {
      dot.classList.add('remote');
      text.textContent = `杩滅▼杩炴帴姝ｅ父 路 ${data.remote_host}:${data.remote_port} 路 ${data.remote_model}`;
      badge.textContent = '杩滅▼';
      badge.className = 'settings-status-badge remote';
    } else {
      dot.classList.add('local');
      text.textContent = `杩滅▼涓嶅彲鐢紝浣跨敤鏈湴 路 ${data.local_model}锛堢洰鏍? ${data.remote_host}:${data.remote_port}锛塦;
      badge.textContent = '鍥為€€鏈湴';
      badge.className = 'settings-status-badge local';
    }
  } catch (e) {
    // 鍚庣鍙兘鏈搷搴旓紝闈欓粯澶勭悊
  }
}

async function saveSettings() {
  const payload = {
    remote_model: {
      enabled: settingsEnabled,
      host: document.getElementById('settingsHost').value.trim() || 'XXX.XX.XX.XX',
      port: parseInt(document.getElementById('settingsPort').value) || 9000,
      model: document.getElementById('settingsModel').value.trim() || 'qwen3.6',
      api_key: document.getElementById('settingsApiKey').value.trim() || 'password',
      temperature: parseFloat(document.getElementById('settingsTemp').value) || 0.7,
      max_tokens: parseInt(document.getElementById('settingsMaxTokens').value) || 2048,
      context_window: parseInt(document.getElementById('settingsCtxWindow').value) || 32768,
      timeout: parseFloat(document.getElementById('settingsTimeout').value) || 300,
      retry_interval: parseFloat(document.getElementById('settingsRetry').value) || 30,
      enable_thinking: settingsThinking,
    }
  };
  const btn = document.getElementById('settingsSaveBtn');
  const msg = document.getElementById('settingsSaveMsg');
  btn.disabled = true;
  msg.textContent = '淇濆瓨涓?..';
  msg.className = 'settings-save-msg';
  try {
    const res = await fetch(`${BACKEND_URL}/settings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);
    const status = data.backend_status || {};
    if (status.remote_available) {
      msg.textContent = '宸蹭繚瀛?路 杩滅▼妯″瀷鍙敤';
      msg.className = 'settings-save-msg ok';
    } else {
      msg.textContent = '宸蹭繚瀛?路 杩滅▼涓嶅彲鐢紝宸插洖閫€鏈湴';
      msg.className = 'settings-save-msg err';
    }
    // 鍒锋柊鐘舵€佹樉绀?    await updateSettingsStatus();
  } catch (e) {
    msg.textContent = '淇濆瓨澶辫触: ' + e.message;
    msg.className = 'settings-save-msg err';
  } finally {
    btn.disabled = false;
  }
}

async function testRemoteConnection() {
  const btn = document.getElementById('settingsTestBtn');
  const msg = document.getElementById('settingsSaveMsg');
  btn.disabled = true;
  const originalText = btn.textContent;
  btn.textContent = '娴嬭瘯涓?..';
  msg.textContent = '';
  msg.className = 'settings-save-msg';
  try {
    // 鍏堜繚瀛樺綋鍓嶈緭鍏ョ殑閰嶇疆锛屽啀瑙﹀彂鍋ュ悍妫€鏌?    await saveSettingsQuiet();
    // 鐩存帴璋冪敤 backend_status锛岃Е鍙戝悗绔殑鍋ュ悍妫€鏌ワ紙_get_active_client_and_model 浼氬皾璇曢噸杩烇級
    // 浣?backend_status 鍙涓嶈Е鍙戦噸璇曪紝鎵€浠ョ敤涓€涓笓鐢ㄦ祴璇曠鐐规洿鍚堥€?    // 杩欓噷閫氳繃璁╁悗绔噸鏂板垵濮嬪寲杩滅▼瀹㈡埛绔潵瑙﹀彂鍋ュ悍妫€鏌?    const host = document.getElementById('settingsHost').value.trim();
    const port = parseInt(document.getElementById('settingsPort').value) || 9000;
    const t0 = Date.now();
    // 灏濊瘯鐩存帴璁块棶杩滅▼ /v1/models锛堝墠绔法鍩熷彲鑳藉け璐ワ紝浣滀负澶囩敤鎻愮ず锛?    try {
      const res = await fetch(`http://${host}:${port}/v1/models`, { method: 'GET' });
      if (res.ok) {
        const data = await res.json();
        const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
        const count = (data.data || []).length;
        msg.textContent = `杩炴帴鎴愬姛 路 ${count} 涓ā鍨嬪彲鐢?路 ${elapsed}s`;
        msg.className = 'settings-save-msg ok';
        // 鍒锋柊鍚庣鐘舵€?        await updateSettingsStatus();
        btn.textContent = originalText;
        return;
      }
      msg.textContent = `鏈嶅姟鍣ㄥ搷搴?${res.status} ${res.statusText}`;
      msg.className = 'settings-save-msg err';
    } catch (fetchErr) {
      // 鍓嶇璺ㄥ煙 / 缃戠粶澶辫触锛屽洖閫€鍒板悗绔姸鎬佸垽鏂?      await updateSettingsStatus();
      msg.textContent = `鍓嶇鐩磋繛澶辫触锛堝彲鑳借法鍩燂級路 鍚庣鐘舵€佽涓婃柟`;
      msg.className = 'settings-save-msg err';
    }
  } catch (e) {
    msg.textContent = '娴嬭瘯澶辫触: ' + e.message;
    msg.className = 'settings-save-msg err';
  } finally {
    btn.disabled = false;
    btn.textContent = originalText;
  }
}

async function saveSettingsQuiet() {
  const payload = {
    remote_model: {
      enabled: settingsEnabled,
      host: document.getElementById('settingsHost').value.trim() || 'XXX.XX.XX.XX',
      port: parseInt(document.getElementById('settingsPort').value) || 9000,
      model: document.getElementById('settingsModel').value.trim() || 'qwen3.6',
      api_key: document.getElementById('settingsApiKey').value.trim() || 'password',
      temperature: parseFloat(document.getElementById('settingsTemp').value) || 0.7,
      max_tokens: parseInt(document.getElementById('settingsMaxTokens').value) || 2048,
      context_window: parseInt(document.getElementById('settingsCtxWindow').value) || 32768,
      timeout: parseFloat(document.getElementById('settingsTimeout').value) || 300,
      retry_interval: parseFloat(document.getElementById('settingsRetry').value) || 30,
      enable_thinking: settingsThinking,
    }
  };
  try {
    await fetch(`${BACKEND_URL}/settings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
  } catch (e) {
    // 闈欓粯
  }
}

// 鏆撮湶缁?onclick
window.openSettingsModal = openSettingsModal;
window.closeSettingsModal = closeSettingsModal;
window.toggleSettingsEnabled = toggleSettingsEnabled;
window.toggleSettingsThinking = toggleSettingsThinking;
window.saveSettings = saveSettings;
window.testRemoteConnection = testRemoteConnection;

// ============================================
// 鏈嶅姟鍣ㄥ悗绔儴缃诧紙涓€閿儴缃?+ SSE 杩涘害锛?// ============================================

let deployEventSource = null;
let deployChecking = false;

async function checkDeployStatus() {
  // 妫€娴嬫湇鍔″櫒鍚庣閮ㄧ讲鐘舵€?  const iconBackend = document.getElementById('deployIconBackend');
  const textBackend = document.getElementById('deployTextBackend');
  const iconCode = document.getElementById('deployIconCode');
  const textCode = document.getElementById('deployTextCode');
  const iconVllm = document.getElementById('deployIconVllm');
  const textVllm = document.getElementById('deployTextVllm');
  const iconModels = document.getElementById('deployIconModels');
  const textModels = document.getElementById('deployTextModels');
  const deployBtn = document.getElementById('deployBtn');

  // 閲嶇疆涓?loading
  [iconBackend, iconCode, iconVllm, iconModels].forEach(el => {
    el.className = 'deploy-status-icon loading';
    el.textContent = '...';
  });

  const host = document.getElementById('settingsHost').value.trim() || 'XXX.XX.XX.XX';

  try {
    const res = await fetch(`${BACKEND_URL}/deploy/status?host=${encodeURIComponent(host)}`);
    const data = await res.json();

    if (data.error) {
      textBackend.textContent = 'SSH 涓嶅彲杈?;
      iconBackend.className = 'deploy-status-icon no';
      iconBackend.textContent = '鉁?;
      textCode.textContent = '鏃犳硶妫€娴?;
      textVllm.textContent = '鏃犳硶妫€娴?;
      textModels.textContent = '鏃犳硶妫€娴?;
      [iconCode, iconVllm, iconModels].forEach(el => {
        el.className = 'deploy-status-icon no';
        el.textContent = '鉁?;
      });
      deployBtn.disabled = true;
      deployBtn.textContent = 'SSH 涓嶅彲杈撅紝鏃犳硶閮ㄧ讲';
      return;
    }

    // 鍚庣杩愯鐘舵€?    if (data.deployed) {
      iconBackend.className = 'deploy-status-icon ok';
      iconBackend.textContent = '鉁?;
      textBackend.textContent = '鍚庣杩愯涓?;
    } else {
      iconBackend.className = 'deploy-status-icon no';
      iconBackend.textContent = '鉁?;
      textBackend.textContent = '鍚庣鏈繍琛?;
    }

    // 浠ｇ爜
    if (data.code_exists) {
      iconCode.className = 'deploy-status-icon ok';
      iconCode.textContent = '鉁?;
      textCode.textContent = '浠ｇ爜宸蹭笂浼?;
    } else {
      iconCode.className = 'deploy-status-icon no';
      iconCode.textContent = '鉁?;
      textCode.textContent = '浠ｇ爜鏈笂浼?;
    }

    // LM Studio
    if (data.lmstudio_installed) {
      iconVllm.className = 'deploy-status-icon ok';
      iconVllm.textContent = '鉁?;
      textVllm.textContent = 'LM Studio 宸插畨瑁?;
    } else {
      iconVllm.className = 'deploy-status-icon no';
      iconVllm.textContent = '鉁?;
      textVllm.textContent = 'LM Studio 鏈畨瑁?;
    }

    // 妯″瀷鏂囦欢
    const qwenOk = data.models && data.models['qwen3.6'];
    const uitarsOk = data.models && data.models['ui-tars'];
    if (qwenOk && uitarsOk) {
      iconModels.className = 'deploy-status-icon ok';
      iconModels.textContent = '鉁?;
      textModels.textContent = '妯″瀷瀹屾暣锛坬wen3.6 + UI-TARS锛?;
    } else if (qwenOk) {
      iconModels.className = 'deploy-status-icon ok';
      iconModels.textContent = '!';
      textModels.textContent = 'qwen3.6 宸蹭笂浼狅紝UI-TARS 缂哄け';
    } else {
      iconModels.className = 'deploy-status-icon no';
      iconModels.textContent = '鉁?;
      textModels.textContent = '妯″瀷鏈笂浼?;
    }

    // 閮ㄧ讲鎸夐挳
    if (data.deployed) {
      deployBtn.disabled = false;
      deployBtn.textContent = '閲嶆柊閮ㄧ讲锛堟洿鏂板悗绔拰妯″瀷锛?;
    } else if (data.ready_to_deploy) {
      deployBtn.disabled = false;
      deployBtn.textContent = '涓€閿儴缃插悗绔紙鍚ā鍨嬫枃浠讹紝骞惰涓婁紶锛?;
    } else {
      deployBtn.disabled = true;
      deployBtn.textContent = 'SSH 涓嶅彲杈撅紝鏃犳硶閮ㄧ讲';
    }
  } catch (e) {
    textBackend.textContent = '妫€娴嬪け璐? ' + e.message;
    iconBackend.className = 'deploy-status-icon no';
    iconBackend.textContent = '鉁?;
    deployBtn.disabled = true;
  }
}

async function startDeploy() {
  const host = document.getElementById('settingsHost').value.trim() || 'XXX.XX.XX.XX';
  const apiKey = document.getElementById('settingsApiKey').value.trim() || 'password';
  const deployBtn = document.getElementById('deployBtn');
  const progressContainer = document.getElementById('deployProgressContainer');
  const progressFill = document.getElementById('deployProgressFill');
  const progressText = document.getElementById('deployProgressText');
  const progressPercent = document.getElementById('deployProgressPercent');
  const logEl = document.getElementById('deployLog');

  deployBtn.disabled = true;
  deployBtn.textContent = '閮ㄧ讲涓?..';
  progressContainer.classList.add('show');
  progressFill.className = 'deploy-progress-fill';
  progressFill.style.width = '0%';
  progressText.textContent = '姝ｅ湪鍚姩閮ㄧ讲...';
  progressPercent.textContent = '0%';
  logEl.innerHTML = '';

  function appendLog(message, cls) {
    const line = document.createElement('div');
    line.className = 'deploy-log-line' + (cls ? ' ' + cls : '');
    line.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
    logEl.appendChild(line);
    logEl.scrollTop = logEl.scrollHeight;
  }

  try {
    // 鍚姩閮ㄧ讲
    const res = await fetch(`${BACKEND_URL}/deploy/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ host: host, api_key: apiKey, max_workers: 16, chunk_size: 100 })
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);

    const deployId = data.deploy_id;
    appendLog(`閮ㄧ讲宸插惎鍔?(ID: ${deployId})`, 'stage');

    // SSE 鑾峰彇杩涘害
    if (deployEventSource) deployEventSource.close();
    deployEventSource = new EventSource(`${BACKEND_URL}/deploy/progress/${deployId}`);

    deployEventSource.onmessage = (event) => {
      const d = JSON.parse(event.data);
      const pct = d.progress || 0;

      progressFill.style.width = pct + '%';
      progressPercent.textContent = Math.round(pct) + '%';

      if (d.message) {
        progressText.textContent = d.message;
        const cls = d.status === 'error' ? 'error'
                   : d.stage === 'done' ? 'success'
                   : d.stage === 'log' ? ''
                   : 'stage';
        appendLog(d.message, cls);
      }

      if (d.stage === 'done' || d.status === 'success') {
        progressFill.classList.add('done');
        progressFill.style.width = '100%';
        progressPercent.textContent = '100%';
        progressText.textContent = '閮ㄧ讲瀹屾垚锛?;
        deployBtn.disabled = false;
        deployBtn.textContent = '閲嶆柊閮ㄧ讲';
        deployEventSource.close();
        deployEventSource = null;
        // 鍒锋柊鐘舵€?        setTimeout(checkDeployStatus, 2000);
      } else if (d.status === 'error') {
        progressFill.classList.add('error');
        deployBtn.disabled = false;
        deployBtn.textContent = '閲嶈瘯閮ㄧ讲';
        deployEventSource.close();
        deployEventSource = null;
      }
    };

    deployEventSource.onerror = () => {
      appendLog('杩炴帴涓柇', 'error');
      deployBtn.disabled = false;
      deployBtn.textContent = '閲嶈瘯閮ㄧ讲';
      deployEventSource.close();
      deployEventSource = null;
    };

  } catch (e) {
    appendLog('鍚姩閮ㄧ讲澶辫触: ' + e.message, 'error');
    progressFill.classList.add('error');
    deployBtn.disabled = false;
    deployBtn.textContent = '閲嶈瘯閮ㄧ讲';
  }
}

// 鏆撮湶閮ㄧ讲鍑芥暟
window.startDeploy = startDeploy;
window.checkDeployStatus = checkDeployStatus;

// ---- 鏈湴 skill 鏂囦欢鑷姩鍚屾鍒版湇鍔″櫒 ----
// chatWindow 鍚敤浜?nodeIntegration锛屽彲鐩存帴浣跨敤 Node.js 鐨?fs/path 妯″潡璇诲彇鏈湴 skill 鏂囦欢
// 姣忔鍚姩鑱婂ぉ绐楀彛鏃惰嚜鍔ㄥ悓姝?legacy/skill/*.md 鈫?鏈嶅姟鍣?data/prompts/skill/
// 鍚屾椂涓婁紶 IDENTITY.md / NOTES.md 鍐呭鍒版湇鍔″櫒骞跺埛鏂扮郴缁熸彁绀鸿瘝缂撳瓨
let _nodeFs = null;
let _nodePath = null;
try {
  _nodeFs = require('fs');
  _nodePath = require('path');
} catch (e) {
  console.warn('[SkillSync] Node.js fs/path 妯″潡涓嶅彲鐢紝璺宠繃 skill 鑷姩鍚屾锛堝彲鑳藉湪娴忚鍣ㄧ幆澧冧腑锛?);
}

// 璁＄畻鏈湴 skill 鐩綍鐨勭粷瀵硅矾寰勶紙鐩稿浜?chat.js 鎵€鍦ㄧ洰褰曠殑 skill/ 鏂囦欢澶癸級
function _getLocalSkillDir() {
  if (!_nodePath) return null;
  // chat.js 浣嶄簬 legacy/ 鏍圭洰褰曪紝skill 鏂囦欢澶瑰湪 legacy/skill/
  // 浣跨敤 __dirname锛圗lectron 鐜涓嬪彲鐢級鎴栧綋鍓嶆枃妗ｈ矾寰勪綔涓哄熀鍑?  let baseDir = '.';
  try {
    if (typeof __dirname !== 'undefined') {
      baseDir = __dirname;
    } else if (window.location && window.location.pathname) {
      baseDir = decodeURIComponent(window.location.pathname).replace(/\/[^/]*$/, '');
    }
  } catch (e) { /* 浣跨敤榛樿 '.' */ }
  return _nodePath.resolve(baseDir, 'skill');
}

// 璁＄畻鏈湴 IDENTITY.md / NOTES.md 鐨勭粷瀵硅矾寰?function _getLocalPromptsDir() {
  if (!_nodePath) return null;
  let baseDir = '.';
  try {
    if (typeof __dirname !== 'undefined') {
      baseDir = __dirname;
    } else if (window.location && window.location.pathname) {
      baseDir = decodeURIComponent(window.location.pathname).replace(/\/[^/]*$/, '');
    }
  } catch (e) { /* 浣跨敤榛樿 '.' */ }
  return _nodePath.resolve(baseDir);
}

/**
 * 璇诲彇鏈湴 skill 鐩綍涓嬫墍鏈?.md 鏂囦欢锛屽苟涓婁紶鍒版湇鍔″櫒
 * @param {Object} opts - { alsoSyncPrompts: 鏄惁鍚屾椂鍚屾 IDENTITY.md/NOTES.md }
 * @returns {Promise<{uploaded:number, skipped:number, deleted:number, total:number}>}
 */
async function syncLocalSkillsToServer(opts = {}) {
  if (!_nodeFs || !_nodePath) {
    console.warn('[SkillSync] fs/path 涓嶅彲鐢紝璺宠繃鍚屾');
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, skipped_sync: true };
  }
  const skillDir = _getLocalSkillDir();
  if (!skillDir || !_nodeFs.existsSync(skillDir)) {
    console.warn('[SkillSync] 鏈湴 skill 鐩綍涓嶅瓨鍦?', skillDir);
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, error: 'skill dir not found' };
  }

  // 鏀堕泦鏈湴鎵€鏈?.md 鏂囦欢
  const skills = [];
  try {
    const files = _nodeFs.readdirSync(skillDir);
    for (const f of files) {
      if (!f.toLowerCase().endsWith('.md')) continue;
      const fullPath = _nodePath.join(skillDir, f);
      try {
        const stat = _nodeFs.statSync(fullPath);
        if (!stat.isFile()) continue;
        const content = _nodeFs.readFileSync(fullPath, 'utf-8');
        skills.push({
          name: f.replace(/\.md$/i, ''),
          content: content,
          mtime: stat.mtimeMs / 1000,
        });
      } catch (e) {
        console.warn(`[SkillSync] 璇诲彇澶辫触: ${f}, ${e.message}`);
      }
    }
  } catch (e) {
    console.error('[SkillSync] 璇诲彇 skill 鐩綍澶辫触:', e.message);
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, error: e.message };
  }

  if (skills.length === 0) {
    console.warn('[SkillSync] 鏈湴 skill 鐩綍涓虹┖锛岃烦杩囧悓姝?);
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, empty: true };
  }

  console.log(`[SkillSync] 寮€濮嬪悓姝?${skills.length} 涓?skill 鏂囦欢鍒版湇鍔″櫒...`);

  // 涓婁紶 skill 鏂囦欢鍒版湇鍔″櫒
  try {
    const res = await fetch(`${BACKEND_URL}/prompts/skills/sync`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...apiHeaders(),
      },
      body: JSON.stringify({
        skills: skills,
        replace_all: true,  // 鍒犻櫎鏈嶅姟鍣ㄤ笂鏈湴娌℃湁鐨?skill 鏂囦欢锛屼繚鎸佸畬鍏ㄥ悓姝?      }),
    });
    if (!res.ok) {
      const errText = await res.text().catch(() => '');
      console.error(`[SkillSync] 鏈嶅姟鍣ㄨ繑鍥為敊璇? HTTP ${res.status}`, errText);
      return { uploaded: 0, skipped: 0, deleted: 0, total: 0, error: `HTTP ${res.status}` };
    }
    const data = await res.json();
    console.log(
      `[SkillSync] 鍚屾瀹屾垚: 涓婁紶=${data.uploaded}, 璺宠繃=${data.skipped}, ` +
      `鍒犻櫎=${data.deleted}, 鏈嶅姟鍣ㄦ€绘暟=${data.total}, 鑰楁椂鈮?{data.message}`
    );

    // 鍚屾椂鍚屾 IDENTITY.md / NOTES.md锛堝鏋滃瓨鍦ㄤ笖 opts.alsoSyncPrompts !== false锛?    if (opts.alsoSyncPrompts !== false) {
      await _syncLocalPromptsToServer();
    }

    return data;
  } catch (e) {
    console.error('[SkillSync] 鍚屾澶辫触:', e.message);
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, error: e.message };
  }
}

/**
 * 鍚屾鏈湴 IDENTITY.md / NOTES.md 鍐呭鍒版湇鍔″櫒锛屽苟瑙﹀彂鏈嶅姟鍣ㄩ噸鏂板姞杞界郴缁熸彁绀鸿瘝
 * 鏈嶅姟鍣ㄧ娌℃湁涓撻棬鎺ユ敹 IDENTITY/NOTES 鏂囦欢鍐呭鐨勭鐐癸紙杩欎袱涓枃浠剁敱 deploy.py 涓婁紶锛夛紝
 * 鎵€浠ヨ繖閲屽彧鍦ㄥ鎴风妫€娴嬪埌鍐呭鍙樺寲鏃惰皟鐢?/prompts/reload 璁╂湇鍔″櫒鍒锋柊缂撳瓨銆? */
async function _syncLocalPromptsToServer() {
  try {
    const res = await fetch(`${BACKEND_URL}/prompts/reload`, {
      method: 'POST',
      headers: { ...apiHeaders() },
    });
    if (res.ok) {
      const data = await res.json();
      console.log(`[SkillSync] 鏈嶅姟鍣ㄧ郴缁熸彁绀鸿瘝宸插埛鏂? 闀垮害=${data.prompt_length}瀛梎);
    } else {
      console.warn(`[SkillSync] 鏈嶅姟鍣ㄦ彁绀鸿瘝鍒锋柊澶辫触: HTTP ${res.status}`);
    }
  } catch (e) {
    console.warn('[SkillSync] 鏈嶅姟鍣ㄦ彁绀鸿瘝鍒锋柊寮傚父:', e.message);
  }
}

// 鏆撮湶缁欏閮ㄨ皟鐢紙鐢ㄤ簬璋冭瘯鎴栨墜鍔ㄨЕ鍙戯級
window.syncLocalSkillsToServer = syncLocalSkillsToServer;

// ---- 鍒濆鍖?----
loadHistory();
// 鍚姩鏃惰嚜鍔ㄥ悓姝ユ湰鍦?skill 鏂囦欢鍒版湇鍔″櫒锛堝紓姝ユ墽琛岋紝涓嶉樆濉炲叾浠栧垵濮嬪寲锛?syncLocalSkillsToServer().catch(e => {
  console.warn('[SkillSync] 鍚姩鍚屾澶辫触:', e.message);
});
checkMcpStatus();
checkContextUsage();
checkLongTermMemory();
checkTokenSpeed();
updateServerStatusIndicator();
setInterval(checkMcpStatus, 5000);
setInterval(checkContextUsage, 3000);
// 闀挎湡璁板繂鍙樺寲棰戠巼杈冧綆锛屾瘡 15 绉掑埛鏂颁竴娆″嵆鍙?setInterval(checkLongTermMemory, 15000);
// Token 閫熷害 0.25 绉掑埛鏂颁竴娆★紙瀹炴椂鏇存柊锛?setInterval(checkTokenSpeed, 250);
// 鏈嶅姟鍣ㄧ姸鎬佹寚绀哄櫒锛氭瘡 10 绉掑埛鏂颁竴娆?setInterval(updateServerStatusIndicator, 10000);
// 璇煶鍞ら啋 WebSocket 杩炴帴
connectWakeWs();

// ---- 鏈嶅姟鍣ㄧ姸鎬佹寚绀哄櫒锛堥《閮ㄧ姸鎬佹爮锛?---
// 璋冪敤 /settings/backend_status 妫€鏌ユ湇鍔″櫒杩炴帴鐘舵€侊紝
// 鏈嶅姟鍣ㄤ笉鍙揪鏃舵樉绀洪檷绾ф彁绀恒€傝鎸囩ず鍣ㄤ粎浣?UI 鏄剧ず锛屼笉褰卞搷鐜版湁浠讳綍鍔熻兘銆?async function updateServerStatusIndicator() {
  const dot = document.getElementById('serverDot');
  const text = document.getElementById('serverText');
  if (!dot || !text) return;
  try {
    const res = await fetch(`${BACKEND_URL}/settings/backend_status`, { cache: 'no-store', headers: apiHeaders() });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!data.remote_enabled) {
      // 杩滅▼宸茬鐢細榛勮壊锛堟湰鍦版ā寮忥級
      dot.className = 'status-dot init';
      text.textContent = `鏈湴妯″紡 路 ${data.local_model || '鏈湴妯″瀷'}`;
    } else if (data.remote_available && data.active_backend === 'remote') {
      // 杩滅▼杩炴帴姝ｅ父锛氱豢鑹?      dot.className = 'status-dot ok';
      text.textContent = `鏈嶅姟鍣ㄥ湪绾?路 ${data.remote_host || ''}:${data.remote_port || ''}`;
    } else {
      // 杩滅▼涓嶅彲鐢細绾㈣壊锛堝凡闄嶇骇鍒版湰鍦帮級
      dot.className = 'status-dot error';
      text.textContent = `鏈嶅姟鍣ㄤ笉鍙揪 路 闄嶇骇鏈湴`;
    }
  } catch (e) {
    // 鍚庣鏈搷搴旓細绾㈣壊 + 闄嶇骇鎻愮ず
    dot.className = 'status-dot error';
    text.textContent = '鍚庣鏈搷搴?路 闄嶇骇杩愯';
  }
}
window.updateServerStatusIndicator = updateServerStatusIndicator;

// ============================================
// 浠诲姟缂栨帓锛堝畾鏃朵换鍔?寰呭姙浠诲姟锛?// ============================================

let taskEventSource = null;      // SSE 杩炴帴
let taskModalOpen = false;       // Modal 鏄惁鎵撳紑
let lastTaskCount = { active: 0, total: 0 };  // 涓婃浠诲姟璁℃暟

// ---- 浠诲姟鎸夐挳璁℃暟鏇存柊 ----
async function updateTaskCount() {
  try {
    const res = await fetch(`${BACKEND_URL}/tasks/count`, {
      cache: 'no-store',
      headers: apiHeaders(),
    });
    if (!res.ok) return;
    const data = await res.json();
    const countEl = document.getElementById('taskCount');
    const btnEl = document.getElementById('taskBtn');
    if (!countEl || !btnEl) return;

    const active = data.active || 0;
    countEl.textContent = active;

    // 鏈夋椿璺冧换鍔℃椂楂樹寒鎸夐挳
    if (active > 0) {
      btnEl.classList.add('has-tasks');
    } else {
      btnEl.classList.remove('has-tasks');
    }

    lastTaskCount = { active, total: data.total || 0 };
  } catch (e) {
    console.warn('[Tasks] 鑾峰彇浠诲姟璁℃暟澶辫触:', e);
  }
}

// ---- 鎵撳紑/鍏抽棴浠诲姟 Modal ----
function toggleTaskModal(event) {
  if (event) event.stopPropagation();
  const overlay = document.getElementById('taskModalOverlay');
  if (overlay.classList.contains('show')) {
    overlay.classList.remove('show');
    taskModalOpen = false;
  } else {
    overlay.classList.add('show');
    taskModalOpen = true;
    loadTaskList();
  }
}

function closeTaskModal(event) {
  if (event && event.target !== event.currentTarget) return;
  document.getElementById('taskModalOverlay').classList.remove('show');
  taskModalOpen = false;
}

// ---- 鍔犺浇浠诲姟鍒楄〃 ----
async function loadTaskList() {
  const listEl = document.getElementById('taskList');
  const summaryEl = document.getElementById('taskSummary');
  if (!listEl) return;

  listEl.innerHTML = '<div class="task-empty">鍔犺浇涓?..</div>';

  try {
    const res = await fetch(`${BACKEND_URL}/tasks?limit=50`, {
      cache: 'no-store',
      headers: apiHeaders(),
    });
    if (!res.ok) {
      listEl.innerHTML = `<div class="task-empty">鍔犺浇澶辫触锛圚TTP ${res.status}锛?/div>`;
      return;
    }
    const data = await res.json();
    renderTaskSummary(data.tasks || []);
    renderTaskList(data.tasks || []);
  } catch (e) {
    listEl.innerHTML = `<div class="task-empty">鍔犺浇澶辫触: ${e.message}</div>`;
  }
}

// ---- 娓叉煋浠诲姟鎽樿 ----
function renderTaskSummary(tasks) {
  const summaryEl = document.getElementById('taskSummary');
  if (!summaryEl) return;

  const counts = { pending: 0, running: 0, succeeded: 0, failed: 0, cancelled: 0 };
  tasks.forEach(t => { if (counts[t.status] !== undefined) counts[t.status]++; });

  const labels = {
    pending: '寰呮墽琛?,
    running: '鎵ц涓?,
    succeeded: '宸插畬鎴?,
    failed: '澶辫触',
    cancelled: '宸插彇娑?,
  };

  summaryEl.innerHTML = Object.entries(counts).map(([key, val]) => `
    <div class="task-summary-item">
      <div class="task-summary-label">${labels[key]}</div>
      <div class="task-summary-value">${val}</div>
    </div>
  `).join('');
}

// ---- 娓叉煋浠诲姟鍒楄〃 ----
function renderTaskList(tasks) {
  const listEl = document.getElementById('taskList');
  if (!listEl) return;

  if (!tasks.length) {
    listEl.innerHTML = '<div class="task-empty">鏆傛棤浠诲姟</div>';
    return;
  }

  // 鎸夎鍒掓椂闂存帓搴忥紙鏈€杩戠殑鍦ㄥ墠锛?  tasks.sort((a, b) => (b.scheduled_at || 0) - (a.scheduled_at || 0));

  const statusLabels = {
    pending: '寰呮墽琛?,
    running: '鎵ц涓?,
    succeeded: '宸插畬鎴?,
    failed: '澶辫触',
    cancelled: '宸插彇娑?,
  };

  listEl.innerHTML = tasks.map(t => {
    const scheduledTime = t.scheduled_at
      ? formatLocalDateTime(new Date(t.scheduled_at))
      : '--';
    const title = t.title || (t.content || '').slice(0, 30);
    const resultHtml = t.result
      ? `<div class="task-card-result">${escapeHtml(t.result.slice(0, 500))}${t.result.length > 500 ? '...' : ''}</div>`
      : '';
    const errorHtml = t.error
      ? `<div class="task-card-result" style="color:var(--error);">${escapeHtml(t.error)}</div>`
      : '';
    const cancelBtn = t.status === 'pending'
      ? `<button class="task-cancel-btn" onclick="cancelTask('${t.task_id}')">鍙栨秷</button>`
      : '';

    return `
      <div class="task-card">
        <div class="task-card-header">
          <div class="task-card-title">${escapeHtml(title)}</div>
          <span class="task-status-badge ${t.status}">${statusLabels[t.status] || t.status}</span>
        </div>
        <div class="task-card-time">璁″垝鏃堕棿: ${scheduledTime}</div>
        <div class="task-card-content">${escapeHtml(t.content || '')}</div>
        ${resultHtml}
        ${errorHtml}
        <div class="task-card-actions">${cancelBtn}</div>
      </div>
    `;
  }).join('');
}

// ---- 鍙栨秷浠诲姟 ----
async function cancelTask(taskId) {
  if (!confirm('纭畾瑕佸彇娑堣繖涓换鍔″悧锛?)) return;
  try {
    const res = await fetch(`${BACKEND_URL}/tasks/${taskId}/cancel`, {
      method: 'POST',
      headers: apiHeaders(),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      alert('鍙栨秷澶辫触: ' + (err.detail || `HTTP ${res.status}`));
      return;
    }
    // 鍒锋柊鍒楄〃
    loadTaskList();
    updateTaskCount();
  } catch (e) {
    alert('鍙栨秷澶辫触: ' + e.message);
  }
}

// ---- HTML 杞箟 ----
function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ---- SSE 鐩戝惉浠诲姟浜嬩欢 ----
function connectTaskEvents() {
  if (taskEventSource) {
    try { taskEventSource.close(); } catch (e) {}
  }
  try {
    const url = `${BACKEND_URL}/tasks/events`;
    // EventSource 涓嶆敮鎸佽嚜瀹氫箟 header锛岄€氳繃 query 鍙傛暟浼犻€?device_id
    taskEventSource = new EventSource(url);

    taskEventSource.onmessage = function(event) {
      try {
        const data = JSON.parse(event.data);
        handleTaskEvent(data);
      } catch (e) {
        console.warn('[Tasks] SSE 瑙ｆ瀽澶辫触:', e);
      }
    };

    taskEventSource.onerror = function() {
      console.warn('[Tasks] SSE 杩炴帴鏂紑锛?绉掑悗閲嶈繛...');
      try { taskEventSource.close(); } catch (e) {}
      taskEventSource = null;
      setTimeout(connectTaskEvents, 5000);
    };
  } catch (e) {
    console.warn('[Tasks] SSE 杩炴帴澶辫触:', e);
    setTimeout(connectTaskEvents, 10000);
  }
}

// ---- 澶勭悊浠诲姟浜嬩欢 ----
function handleTaskEvent(data) {
  if (data.type === 'task_update') {
    // 浠诲姟鐘舵€佸彉鍖?    updateTaskCount();
    if (taskModalOpen) {
      loadTaskList();
    }
  } else if (data.type === 'task_result') {
    // 浠诲姟鎵ц瀹屾垚锛岀粨鏋滄帹閫?    updateTaskCount();
    if (taskModalOpen) {
      loadTaskList();
    }
    // 鍦ㄨ亰澶╃晫闈㈡樉绀轰换鍔＄粨鏋?    if (data.result) {
      showTaskResultInChat(data);
    }
  }
}

// ---- 鍦ㄨ亰澶╃晫闈㈡樉绀轰换鍔℃墽琛岀粨鏋?----
function showTaskResultInChat(data) {
  const chatArea = document.getElementById('chatArea');
  if (!chatArea) return;

  const title = data.title || '瀹氭椂浠诲姟';
  const time = data.scheduled_at
    ? formatLocalDateTime(new Date(data.scheduled_at))
    : '';
  const success = data.success !== false;
  const icon = success ? '鉁? : '鉂?;

  // 1. 鐏拌壊灏忓瓧绯荤粺鎻愮ず锛堢被浼?璁板繂宸叉竻绌?锛夛紝鏍囪 task-reminder 浠ヤ究娓呯┖璁板繂鏃朵竴骞舵竻闄?  const systemDiv = document.createElement('div');
  systemDiv.className = 'msg msg-system task-reminder';
  systemDiv.textContent = `${icon} 瀹氭椂浠诲姟銆?{title}銆嶅凡鎵ц${time ? ' 路 ' + time : ''}`;

  const typing = document.getElementById('typing');
  if (typing) {
    chatArea.insertBefore(systemDiv, typing);
  } else {
    chatArea.appendChild(systemDiv);
  }

  // 2. 灏嗘ā鍨嬫墽琛岃緭鍑轰互鏅€氳亰澶╂秷鎭舰寮忓睍绀?  //    浼樺厛浣跨敤 timeline锛堝寘鍚€濊€?宸ュ叿璋冪敤+鍥炲锛屼笌涓诲璇濇牸寮忎竴鑷达級
  const taskTs = normalizeTs(data.finished_at) || normalizeTs(data.scheduled_at) || Date.now();
  const taskMeta = { timestamp: taskTs };
  if (data.timeline && data.timeline.length > 0) {
    addBotMessageFromTimeline(data.timeline, success ? null : (data.error || '浠诲姟鎵ц澶辫触'), null, taskMeta);
  } else if (data.result) {
    // 闄嶇骇锛氭棤 timeline 鏃跺彧灞曠ず绾枃鏈粨鏋?    const resultText = String(data.result).slice(0, 4000);
    addBotMessage(resultText, '', taskMeta);
  }

  chatArea.scrollTop = chatArea.scrollHeight;
}

// ---- 鍒濆鍖?----
function initTaskSystem() {
  // 鍒濆鍔犺浇璁℃暟
  updateTaskCount();
  // 杩炴帴 SSE
  connectTaskEvents();
  // 姣?30 绉掑埛鏂颁竴娆¤鏁帮紙鍏滃簳锛?  setInterval(updateTaskCount, 30000);
}

// ---- 涓嬭浇鑱婂ぉ璁板綍涓?Markdown ----
async function downloadChatHistory() {
  try {
    const res = await fetch(`${BACKEND_URL}/chat/history`, { headers: apiHeaders() });
    if (!res.ok) throw new Error(`鑾峰彇鍘嗗彶璁板綍澶辫触: HTTP ${res.status}`);
    const data = await res.json();
    const history = data.messages || data.history || [];
    if (history.length === 0) {
      _showDownloadTip('鏆傛棤鑱婂ぉ璁板綍鍙笅杞?);
      return;
    }

    const sortedHistory = history.slice().sort((a, b) => {
      const ta = _msgTime(a);
      const tb = _msgTime(b);
      if (ta !== tb) return ta - tb;
      const ia = typeof a.id === 'number' ? a.id : 0;
      const ib = typeof b.id === 'number' ? b.id : 0;
      return ia - ib;
    });

    const md = buildChatMarkdown(sortedHistory);
    const blob = new Blob([md], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    const now = formatLocalDateTime(new Date()).replace(/[: ]/g, '-');
    a.href = url;
    a.download = `chat-history-${now}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    _showDownloadTip('鑱婂ぉ璁板綍宸蹭笅杞?);
  } catch (err) {
    console.error('涓嬭浇鑱婂ぉ璁板綍澶辫触:', err);
    _showDownloadTip('涓嬭浇澶辫触: ' + err.message);
  }
}

function _showDownloadTip(text) {
  const div = document.createElement('div');
  div.className = 'msg msg-system';
  div.textContent = text;
  div.style.opacity = '0';
  div.style.transition = 'opacity 0.3s';
  div.dataset.downloadTip = '1';
  chatArea.insertBefore(div, chatArea.firstChild);
  chatArea.scrollTop = 0;
  requestAnimationFrame(() => { div.style.opacity = '1'; });
  setTimeout(() => {
    div.style.opacity = '0';
    setTimeout(() => { if (div.parentNode) div.parentNode.removeChild(div); }, 300);
  }, 5000);
}

function buildChatMarkdown(history) {
  const lines = [];
  lines.push('# 鑱婂ぉ璁板綍');
  lines.push('');
  lines.push(`瀵煎嚭鏃堕棿锛?{formatLocalDateTime(new Date())}`);
  lines.push('');

  for (const msg of history) {
    const ts = normalizeTs(msg.timestamp) || normalizeTs(msg.created_at);
    const timeStr = ts ? formatLocalDateTime(new Date(ts)) : '--';

    if (msg.role === 'user') {
      lines.push(`## 鐢ㄦ埛 [${timeStr}]`);
      lines.push('');
      if (msg.content) lines.push(msg.content);
      if (msg.images && msg.images.length > 0) {
        lines.push('');
        lines.push(`*鍖呭惈 ${msg.images.length} 寮犲浘鐗?`);
      }
      lines.push('');
    } else if (msg.role === 'assistant') {
      lines.push(`## 鍔╂墜 [${timeStr}]`);
      lines.push('');

      if (msg.timeline && msg.timeline.length > 0) {
        renderTimelineToMarkdown(lines, msg.timeline, 0);
      } else if (msg.thinking !== undefined || msg.tool_calls !== undefined || msg.tools !== undefined || msg.reply !== undefined) {
        renderRecordToMarkdown(lines, {
          thinking: msg.thinking,
          tools: msg.tool_calls || msg.tools,
          reply: msg.reply || msg.content,
          content: msg.content,
          error: msg.error,
        }, 0);
      } else {
        lines.push(msg.content || '');
        lines.push('');
      }
    }
  }

  return lines.join('\n');
}

function renderTimelineToMarkdown(lines, timeline, depth) {
  const indent = '  '.repeat(depth);
  for (const item of timeline) {
    if (!item || !item.type) continue;

    if (item.type === 'thinking') {
      lines.push(`${indent}### 鎬濊€僠);
      lines.push('');
      const content = String(item.content || '');
      lines.push(content ? indent + content.split('\n').join('\n' + indent) : indent + '*锛堢┖锛?');
      lines.push('');
    } else if (item.type === 'tool') {
      lines.push(`${indent}### 宸ュ叿璋冪敤锛?{item.name || '宸ュ叿'}`);
      lines.push('');

      lines.push(`${indent}**鍙傛暟锛?*`);
      lines.push('');
      lines.push(`${indent}\`\`\`json`);
      const argsStr = JSON.stringify(item.args || {}, null, 2);
      lines.push(indent + argsStr.split('\n').join('\n' + indent));
      lines.push(`${indent}\`\`\``);
      lines.push('');

      if (item.result !== undefined && item.result !== null) {
        lines.push(`${indent}**缁撴灉锛?*`);
        lines.push('');
        lines.push(`${indent}\`\`\`json`);
        const resultStr = typeof item.result === 'object'
          ? JSON.stringify(item.result, null, 2)
          : String(item.result);
        lines.push(indent + resultStr.split('\n').join('\n' + indent));
        lines.push(`${indent}\`\`\``);
        lines.push('');
      }

      if (item.error) {
        lines.push(`${indent}**閿欒锛?* ${item.error}`);
        lines.push('');
      }

      const subTimeline = item.sub_timeline || (item.result && item.result.sub_timeline);
      if (subTimeline && subTimeline.length > 0) {
        lines.push(`${indent}**瀛愯繃绋嬶細**`);
        lines.push('');
        renderTimelineToMarkdown(lines, subTimeline, depth + 1);
      }
    } else if (item.type === 'reply') {
      lines.push(`${indent}### 鍥炲`);
      lines.push('');
      const content = String(item.content || '');
      lines.push(content ? indent + content.split('\n').join('\n' + indent) : indent + '*锛堢┖锛?');
      lines.push('');
    }
  }
}

function renderRecordToMarkdown(lines, record, depth) {
  const timeline = [];
  if (record.thinking) {
    const parts = record.thinking.split('\n\n---\n\n');
    for (const p of parts) {
      if (p.trim()) timeline.push({ type: 'thinking', content: p });
    }
  }
  for (const tool of (record.tools || [])) {
    timeline.push({ type: 'tool', name: tool.name, args: tool.args, result: tool.result });
  }
  if (record.reply) {
    timeline.push({ type: 'reply', content: record.reply });
  }
  if (timeline.length > 0) {
    renderTimelineToMarkdown(lines, timeline, depth);
  } else if (record.content) {
    lines.push(record.content);
    lines.push('');
  }
}

// 鏆撮湶缁?onclick
window.toggleTaskModal = toggleTaskModal;
window.closeTaskModal = closeTaskModal;
window.cancelTask = cancelTask;
window.downloadChatHistory = downloadChatHistory;

// 椤甸潰鍔犺浇瀹屾垚鍚庡垵濮嬪寲
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initTaskSystem);
} else {
  initTaskSystem();
}
