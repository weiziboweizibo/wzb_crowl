const chatArea = document.getElementById('chatArea');
const inputBox = document.getElementById('inputBox');
const sendBtn = document.getElementById('sendBtn');
const typingEl = document.getElementById('typing');

const BACKEND_URL = 'http://XXX.XX.XX.XX:8001';
const DEVICE_ID = 'default-device';

// ---- API 请求头（统一携带设备 ID）----
function apiHeaders(extra = {}) {
  return { 'X-Device-Id': DEVICE_ID, ...extra };
}

// ---- 左侧栏导航 ----
function sidebarNav(target) {
  // 视图面板映射：所有导航目标都在同一窗口内切换，不再弹出独立窗口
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
    // 隐藏所有视图面板
    document.querySelectorAll('.view-panel').forEach(panel => {
      panel.classList.remove('active');
    });
    // 隐藏所有动态工具面板
    document.querySelectorAll('.dynamic-tool-panel').forEach(panel => {
      panel.classList.remove('active');
    });
    // 隐藏动态工具面板容器
    const panelsContainer = document.getElementById('dynamicToolPanels');
    if (panelsContainer) panelsContainer.classList.remove('active');
    // 显示目标面板
    const targetPanel = document.getElementById(panelId);
    targetPanel.classList.add('active');

    // 刷新 iframe（除聊天外），确保每次切换都是最新状态
    const iframe = targetPanel.querySelector('iframe');
    if (iframe && iframe.dataset.src && iframe.src !== iframe.dataset.src) {
      iframe.src = iframe.dataset.src;
    }
  }

  // 更新左侧栏激活状态
  document.querySelectorAll('.sidebar-nav-item').forEach(item => {
    item.classList.remove('active');
  });
  document.querySelectorAll('.dynamic-tool-tab').forEach(tab => {
    tab.classList.remove('active');
  });
  if (event && event.currentTarget) {
    event.currentTarget.classList.add('active');
  }

  // 注意：不再发送 IPC 打开独立窗口，所有视图都在当前聊天窗口内切换
  console.log(`[sidebar] 切换到: ${target}`);
}

// ---- 动态扩展软件标签管理 ----
const openTools = new Map(); // toolId -> { tabEl, panelEl, toolName }

function openToolInChat(toolId, toolName) {
  console.log(`[tool] 内嵌打开扩展软件: ${toolName} (${toolId})`);

  // 如果已打开，直接激活
  if (openTools.has(toolId)) {
    activateToolTab(toolId);
    return;
  }

  const tabsContainer = document.getElementById('dynamicToolTabs');
  const panelsContainer = document.getElementById('dynamicToolPanels');
  if (!tabsContainer || !panelsContainer) {
    console.error('[tool] 动态工具容器未找到，延迟重试');
    setTimeout(() => openToolInChat(toolId, toolName), 100);
    return;
  }

  // 创建标签
  const tabEl = document.createElement('div');
  tabEl.className = 'dynamic-tool-tab';
  tabEl.id = `tool-tab-${toolId}`;
  tabEl.title = toolName;
  tabEl.innerHTML = `
    <div class="dynamic-tool-tab-info" onclick="activateToolTab('${toolId}')">
      <span class="dynamic-tool-tab-icon">🛠</span>
      <span class="dynamic-tool-tab-label">${escapeHtml(toolName)}</span>
    </div>
    <span class="dynamic-tool-tab-close" onclick="closeToolTab('${toolId}', event)" title="关闭">×</span>
  `;
  tabsContainer.appendChild(tabEl);

  // 创建面板
  const panelEl = document.createElement('div');
  panelEl.className = 'dynamic-tool-panel';
  panelEl.id = `tool-panel-${toolId}`;
  panelEl.innerHTML = `<iframe src="new_studio/${toolId}.html" data-src="new_studio/${toolId}.html" title="${escapeHtml(toolName)}"></iframe>`;
  panelsContainer.appendChild(panelEl);

  openTools.set(toolId, { tabEl, panelEl, toolName });

  // 激活新打开的工具
  activateToolTab(toolId);
}

function activateToolTab(toolId) {
  const tool = openTools.get(toolId);
  if (!tool) return;

  // 隐藏所有固定面板
  document.querySelectorAll('.view-panel').forEach(panel => {
    panel.classList.remove('active');
  });
  // 隐藏其他动态工具面板
  document.querySelectorAll('.dynamic-tool-panel').forEach(panel => {
    panel.classList.remove('active');
  });
  // 显示当前工具面板
  tool.panelEl.classList.add('active');
  // 确保面板容器处于激活状态
  const panelsContainer = document.getElementById('dynamicToolPanels');
  if (panelsContainer) panelsContainer.classList.add('active');

  // 更新标签激活状态
  document.querySelectorAll('.sidebar-nav-item').forEach(item => {
    item.classList.remove('active');
  });
  document.querySelectorAll('.dynamic-tool-tab').forEach(tab => {
    tab.classList.remove('active');
  });
  tool.tabEl.classList.add('active');

  // 确保 iframe 已加载
  const iframe = tool.panelEl.querySelector('iframe');
  if (iframe && iframe.dataset.src && iframe.src !== iframe.dataset.src) {
    iframe.src = iframe.dataset.src;
  }

  console.log(`[tool] 切换到扩展软件: ${tool.toolName} (${toolId})`);
}

function closeToolTab(toolId, event) {
  if (event) event.stopPropagation();
  const tool = openTools.get(toolId);
  if (!tool) return;

  // 如果关闭的是当前激活的，先切换回聊天面板
  if (tool.tabEl.classList.contains('active')) {
    document.querySelectorAll('.view-panel').forEach(panel => panel.classList.remove('active'));
    document.querySelectorAll('.dynamic-tool-panel').forEach(panel => panel.classList.remove('active'));
    const panelsContainer = document.getElementById('dynamicToolPanels');
    if (panelsContainer) panelsContainer.classList.remove('active');
    document.getElementById('chat-panel').classList.add('active');
    document.querySelectorAll('.sidebar-nav-item').forEach(item => item.classList.remove('active'));
    document.querySelector('.sidebar-nav-item[onclick="sidebarNav(\'chat\')"]').classList.add('active');
  }

  // 移除 DOM
  tool.tabEl.remove();
  tool.panelEl.remove();
  openTools.delete(toolId);

  console.log(`[tool] 关闭扩展软件: ${toolId}`);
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

// 监听 iframe 中扩展软件面板发来的打开工具消息
window.addEventListener('message', (event) => {
  const data = event.data;
  if (!data || data.type !== 'crowl-open-tool') return;
  if (data.toolId && data.toolName) {
    openToolInChat(data.toolId, data.toolName);
  }
});

// ---- 本地时间格式化（YYYY-MM-DD HH:MM:SS）----
function formatLocalDateTime(date) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

// ---- Markdown 渲染（基于 marked + KaTeX，支持完整 Markdown 语法和数学公式）----
// 全局公式占位符计数器（避免多次调用 renderMarkdown 时占位符冲突）
let _mathPlaceholderCounter = 0;

function renderMarkdown(text) {
  if (!text) return '';

  // 兜底：如果 marked 或 katex 未加载，降级到轻量正则实现
  if (typeof marked === 'undefined' || typeof katex === 'undefined') {
    console.warn('[renderMarkdown] marked 或 katex 未加载，降级到轻量渲染');
    return _renderMarkdownLite(text);
  }

  try {
    // 第 1 步：抽取数学公式，用占位符替换
    // 必须在 marked 解析之前处理，否则 $ 会被 marked 当作其他语法处理
    const mathStore = [];
    const sessionIdx = ++_mathPlaceholderCounter;

    function stashMath(match, expr, displayMode) {
      const idx = mathStore.length;
      mathStore.push({ expr: expr.trim(), displayMode: displayMode, raw: match });
      // 使用 Unicode 私用区字符作为占位符，避免与任何文本冲突
      return '\uE000MATH' + sessionIdx + '_' + idx + '_' + (displayMode ? 'D' : 'I') + '\uE001';
    }

    let processed = text;

    // 块级公式：$$...$$（允许跨行）
    processed = processed.replace(/\$\$([\s\S]+?)\$\$/g, (m, expr) => stashMath(m, expr, true));
    // 块级公式：\[...\]（LaTeX 风格，允许跨行）
    processed = processed.replace(/\\\[([\s\S]+?)\\\]/g, (m, expr) => stashMath(m, expr, true));
    // 行内公式：$...$（不跨行，且 $ 后不能紧跟空白，$ 前不能是反斜杠）
    // 排除 $ 后紧跟空白或行尾，以及价格场景（如 $5）
    processed = processed.replace(/(^|[^\\$])\$([^\n$][^\n$]*?[^\n$\\])\$(?!\d)/g, (m, pre, expr) => {
      // 避免误匹配货币（如 $5.99）和空的 $$
      if (expr.length < 1) return m;
      return pre + stashMath(m, expr, false);
    });
    // 行内公式：\(...\)（LaTeX 风格）
    processed = processed.replace(/\\\(([^\\\n]+?)\\\)/g, (m, expr) => stashMath(m, expr, false));

    // 第 2 步：配置 marked
    // 使用同步模式（异步关闭），避免流式渲染时的时序问题
    if (!marked._petAiConfigured && typeof marked.setOptions === 'function') {
      marked.setOptions({
        gfm: true,           // GitHub Flavored Markdown（表格、删除线、任务列表）
        breaks: true,        // 单换行转 <br>（适配聊天场景）
        headerIds: false,    // 不为标题生成 id（避免重复 id 警告）
        mangle: false,       // 不转义邮箱
        smartLists: true,    // 智能列表
        smartypants: false,  // 不转义引号（保持原文）
      });
      marked._petAiConfigured = true;
    }

    // 第 3 步：用 marked 解析 Markdown
    let html = marked.parse(processed);

    // 第 4 步：把数学公式占位符替换为 KaTeX 渲染结果
    mathStore.forEach((item, i) => {
      const placeholderD = '\uE000MATH' + sessionIdx + '_' + i + '_D\uE001';
      const placeholderI = '\uE000MATH' + sessionIdx + '_' + i + '_I\uE001';
      let rendered = '';
      try {
        rendered = katex.renderToString(item.expr, {
          displayMode: item.displayMode,
          throwOnError: false,      // 出错时显示原公式，不抛异常
          output: 'html',           // HTML 输出（比 mathml 兼容性好）
          strict: 'ignore',         // 宽容模式，不强制严格语法
          trust: false,             // 安全：不信任输入（防止 XSS）
          macros: {                 // 常用宏定义
            '\\R': '\\mathbb{R}',
            '\\N': '\\mathbb{N}',
            '\\Z': '\\mathbb{Z}',
            '\\Q': '\\mathbb{Q}',
            '\\C': '\\mathbb{C}',
          },
        });
      } catch (e) {
        console.warn('[renderMarkdown] KaTeX 渲染失败:', e.message, '公式:', item.expr);
        // 渲染失败时回退为代码形式显示原公式，便于排查
        const escaped = item.expr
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
    console.error('[renderMarkdown] 渲染失败，降级到轻量实现:', e);
    return _renderMarkdownLite(text);
  }
}

// ---- 轻量 Markdown 渲染（降级方案，当 marked/katex 不可用时使用）----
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

// ---- 页面加载时从后端恢复历史 ----
async function loadHistory() {
  try {
    const res = await fetch(`${BACKEND_URL}/chat/history`, { headers: apiHeaders() });
    if (!res.ok) return;
    const data = await res.json();
    // 后端返回 messages 字段，兼容旧版 history 字段
    const history = data.messages || data.history || [];
    if (history.length === 0) return;

    // 后端按时间倒序返回，前端需要按时间正序渲染
    const sortedHistory = history.slice().sort((a, b) => {
      const ta = a.timestamp || a.created_at || 0;
      const tb = b.timestamp || b.created_at || 0;
      return ta - tb;
    });

    for (const msg of sortedHistory) {
      if (msg.role === 'user') {
        // 若历史用户消息包含图片，使用带图片的渲染方式
        if (msg.images && msg.images.length > 0) {
          addMessageWithImages(msg.content, msg.images);
        } else {
          addMessage(msg.content, 'user');
        }
      } else if (msg.role === 'assistant') {
        // 优先使用 timeline 格式
        if (msg.timeline && msg.timeline.length > 0) {
          addBotMessageFromTimeline(msg.timeline, msg.error);
        } else if (msg.thinking !== undefined || msg.tool_calls !== undefined || msg.tools !== undefined || msg.reply !== undefined) {
          // 兼容 display_record 格式：后端存储为 content/thinking/tool_calls，
          // 渲染时需要转换为 addBotMessageFromRecord 认识的 reply/tools
          addBotMessageFromRecord({
            thinking: msg.thinking,
            tools: msg.tool_calls || msg.tools,
            reply: msg.reply || msg.content,
            content: msg.content,
            error: msg.error,
          });
        } else {
          // 兼容最旧格式：从 content 中解析 <think> 标签
          const thinkMatch = msg.content.match(/<think>([\s\S]*?)<\/think>/);
          const thinkContent = thinkMatch ? thinkMatch[1].trim() : '';
          const replyText = msg.content.replace(/<think>[\s\S]*?<\/think>\s*/, '').trim();
          addBotMessage(replyText, thinkContent);
        }
      }
    }
  } catch (err) {
    console.warn('加载历史失败:', err.message);
  }
}

// ---- 从 timeline 数组渲染历史消息 ----
// messageEl 可选：传入已创建好的 .msg-bot 元素（用于测试或外部控制），否则自动创建
function addBotMessageFromTimeline(timeline, error, messageEl) {
  const el = messageEl || createBotMessageElement();
  const processBody = el.querySelector('.process-body');
  const replySection = el.querySelector('.reply-section');
  let processCount = 0;

  for (const item of timeline) {
    if (item.type === 'reply') {
      replySection.appendChild(createTimelineBlock(item));
    } else if (item.type === 'tool') {
      // 工具块使用新的 appendToolBlock（带折叠/展开功能）
      const block = appendToolBlock(processBody, item.name, item.args);
      // 历史消息的工具已经完成，立即标记为完成状态
      if (item.result !== null && item.result !== undefined) {
        completeToolBlock(block, item.result, (item.result && item.result.error) ? item.result.error : null, item.sub_timeline);
      } else {
        completeToolBlock(block, null, '无结果', item.sub_timeline);
      }
      processCount++;
    } else if (item.type === 'thinking') {
      // 历史思考块也使用可折叠的 appendTimelineBlock，保持与流式一致
      const block = appendTimelineBlock(processBody, 'thinking');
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
    errDiv.textContent = '❌ ' + error;
    processBody.appendChild(errDiv);
    processCount++;
  }

  // 历史消息默认折叠过程区
  if (processCount > 0) {
    showProcessSection(el);
    updateProcessTitle(el, processCount);
    collapseProcess(el);
  } else {
    // 没有思考/工具调用，隐藏过程区
    el.querySelector('.process-section').style.display = 'none';
  }
}

// ---- 创建单个 timeline 块（用于历史渲染，仅用于 thinking 和 reply）----
function createTimelineBlock(item) {
  const block = document.createElement('div');
  block.className = 'tl-block tl-' + item.type;

  const header = document.createElement('div');
  header.className = 'tl-header';

  if (item.type === 'thinking') {
    header.innerHTML = '<span class="tl-icon">💭</span> 思考';
  } else if (item.type === 'reply') {
    header.innerHTML = '<span class="tl-icon">💬</span> 回复';
  }
  block.appendChild(header);

  const body = document.createElement('div');
  body.className = 'tl-body';
  body.innerHTML = renderMarkdown(item.content || '');
  block.appendChild(body);
  return block;
}

// ---- 兼容旧 display_record 格式（无 timeline 字段）----
function addBotMessageFromRecord(record) {
  const timeline = [];
  if (record.thinking) {
    // 多轮思考用 --- 分隔，每段作为一个 thinking 块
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
    addBotMessageFromTimeline(timeline, record.error);
  } else {
    addBotMessage(record.content || '', '');
  }
}

// ---- 发送消息 ----
let isStreaming = false;
let abortController = null; // 用于手动终止对话流

// ---- 图片输入处理 ----
let pendingImages = []; // {dataUrl, name, size}
const MAX_IMAGES = 5;
const MAX_IMAGE_SIZE = 4 * 1024 * 1024; // 4MB

const imageFileInput = document.getElementById('imageFileInput');
const imagePreviewBar = document.getElementById('imagePreviewBar');

// 文件选择
imageFileInput.addEventListener('change', (e) => {
  const files = Array.from(e.target.files || []);
  for (const f of files) {
    addImageFile(f);
  }
  imageFileInput.value = ''; // 允许重复选同一文件
});

// 粘贴图片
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

// 拖放图片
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
    alert(`最多只能上传 ${MAX_IMAGES} 张图片`);
    return;
  }
  if (file.size > MAX_IMAGE_SIZE) {
    alert(`图片 "${file.name}" 超过 ${MAX_IMAGE_SIZE / 1024 / 1024}MB 限制`);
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
  // 从 dataUrl 中提取纯 base64 和 mime type
  return pendingImages.map(img => {
    const match = img.dataUrl.match(/^data:(image\/\w+);base64,(.*)$/);
    if (match) {
      return { mime: match[1], base64: match[2] };
    }
    return { mime: 'image/png', base64: img.dataUrl };
  });
}

async function sendMessage() {
  // 对话进行中：发送键变为停止键，点击则手动终止对话
  if (isStreaming) {
    stopStreaming();
    return;
  }

  const text = inputBox.value.trim();
  const hasImages = pendingImages.length > 0;
  if (!text && !hasImages) return;

  // 用户发送新消息时停止正在进行的 TTS 播放
  if (window.voiceStopTTS) {
    window.voiceStopTTS();
  }

  // 显示用户消息（含图片缩略图）
  if (hasImages) {
    addMessageWithImages(text, pendingImages);
  } else {
    addMessage(text, 'user');
  }
  inputBox.value = '';
  inputBox.style.height = 'auto';
  // 用户发送新消息时强制滚动到底部
  forceScrollToBottom();

  // 提取图片 base64
  const images = hasImages ? extractBase64Images() : [];
  // 清空待发送图片
  pendingImages = [];
  renderImagePreviews();

  await sendActionMessage(text, images);
}

function addMessageWithImages(text, images) {
  const el = document.createElement('div');
  el.className = 'msg msg-user';

  let html = '';
  if (text) {
    html += '<div>' + escapeHtml(text) + '</div>';
  }
  if (images && images.length > 0) {
    html += '<div style="display:flex;gap:4px;margin-top:6px;flex-wrap:wrap;">';
    for (const img of images) {
      // 兼容待发送预览格式 { dataUrl } 与历史记录格式 { mime, base64 }
      const src = img.dataUrl || (img.base64 ? `data:${img.mime || 'image/png'};base64,${img.base64}` : '');
      if (src) {
        html += `<img src="${src}" style="width:80px;height:80px;object-fit:cover;border-radius:6px;">`;
      }
    }
    html += '</div>';
  }
  el.innerHTML = html;
  // 插入到 typing 指示器之前，保证用户消息始终位于助手回复之前
  chatArea.insertBefore(el, typingEl);
  scrollToBottom();
}

// ---- MCP 状态灯：工具调用时绿色呼吸闪烁 ----
function setMcpToolActive(active) {
  const dot = document.getElementById('mcpDot');
  if (!dot) return;
  if (active) {
    dot.classList.add('mcp-tool-active');
  } else {
    dot.classList.remove('mcp-tool-active');
  }
}

// ---- 全局事件委托：处理所有 .tl-header 的点击折叠/展开 ----
// 使用事件委托确保动态生成、流式更新、历史加载的块都能正确响应点击
// 覆盖 thinking 块（toggle collapsed）和 tool 块（toggle expanded）
document.addEventListener('click', (e) => {
  // 查找最近的 .tl-header 祖先（点击 header 内的子元素也能触发）
  const header = e.target.closest('.tl-header');
  if (!header) return;

  // 查找所属的 .tl-block
  const block = header.closest('.tl-block');
  if (!block) return;

  // 忽略 reply 块（回复块不可折叠）
  if (block.classList.contains('tl-reply')) return;

  // 忽略 header 内的按钮点击（如确认删除按钮）
  if (e.target.closest('button')) return;

  // thinking 块：toggle collapsed 类
  if (block.classList.contains('tl-thinking')) {
    block.classList.toggle('collapsed');
    e.stopPropagation();
    return;
  }

  // tool 块：toggle expanded 类
  if (block.classList.contains('tl-tool')) {
    block.classList.toggle('expanded');
    e.stopPropagation();
    return;
  }
});

// ---- 折叠辅助函数 ----
function showProcessSection(el) {
  el.querySelector('.process-section').style.display = '';
}

function collapseProcess(el) {
  const body = el.querySelector('.process-body');
  const arrow = el.querySelector('.process-arrow');
  body.style.display = 'none';
  arrow.textContent = '▶';
  el.querySelector('.process-section').classList.add('collapsed');
}

function expandProcess(el) {
  const body = el.querySelector('.process-body');
  const arrow = el.querySelector('.process-arrow');
  body.style.display = '';
  arrow.textContent = '▼';
  el.querySelector('.process-section').classList.remove('collapsed');
}

function updateProcessTitle(el, count) {
  el.querySelector('.process-title').textContent =
    '思考过程与工具调用 (' + count + ')';
}

// ---- 追加 timeline 块到容器 ----
// thinking/tool 默认折叠，reply 始终展开
function appendTimelineBlock(timelineEl, type) {
  const block = document.createElement('div');
  block.className = 'tl-block tl-' + type + (type === 'thinking' ? ' collapsed' : '');

  const header = document.createElement('div');
  header.className = 'tl-header';
  if (type === 'thinking') {
    header.innerHTML =
      '<span class="tl-toggle">▶</span>' +
      '<span class="tl-icon">💭</span> 思考';
  } else if (type === 'tool') {
    header.innerHTML = '<span class="tl-icon">🔧</span> 工具调用';
  } else if (type === 'reply') {
    header.innerHTML = '<span class="tl-icon">💬</span> 回复';
  }
  block.appendChild(header);

  const body = document.createElement('div');
  body.className = 'tl-body';
  block.appendChild(body);

  // 点击折叠/展开由全局事件委托处理（document.addEventListener），
  // 此处不再绑定 per-element click 监听器，避免与事件委托重复 toggle 导致失效

  timelineEl.appendChild(block);
  return block;
}

// ---- 工具调用块：创建带折叠/展开功能的工具块 ----
// 默认折叠，点击 header 可展开查看详细信息（参数、结果、进度条、元信息）
function appendToolBlock(timelineEl, toolName, args) {
  const block = document.createElement('div');
  block.className = 'tl-block tl-tool';

  // ---- Header（始终可见）：图标 + 工具名 + 简要参数 + 状态徽章 ----
  const header = document.createElement('div');
  header.className = 'tl-header';

  // 构造简要参数摘要（用于 header 显示）
  let summary = '';
  try {
    const argsObj = typeof args === 'string' ? JSON.parse(args) : (args || {});
    // 优先显示有意义的字段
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
      // 没有匹配字段，显示参数数量
      const argKeys = Object.keys(argsObj);
      if (argKeys.length === 0) summary = '无参数';
      else if (argKeys.length === 1) summary = argKeys[0];
      else summary = argKeys.length + ' 个参数';
    }
  } catch (e) {
    summary = '';
  }

  header.innerHTML =
    '<span class="tl-toggle">▶</span>' +
    '<span class="tl-icon">🔧</span>' +
    '<span class="tl-tool-name">' + escapeHtml(toolName || '工具') + '</span>' +
    '<span class="tl-tool-summary">' + escapeHtml(summary) + '</span>' +
    '<span class="tl-tool-status running"><span class="tl-spinner" style="width:8px;height:8px;border-width:1.5px;"></span>执行中</span>';
  block.appendChild(header);

  // ---- Body（默认隐藏，展开后显示）：进度条 + 参数详情 + 嵌套对话 + 结果 + 元信息 ----
  const body = document.createElement('div');
  body.className = 'tl-body';

  // 进度条（执行中显示）
  const progressDiv = document.createElement('div');
  progressDiv.className = 'tl-tool-progress show';
  progressDiv.innerHTML = '<div class="tl-tool-progress-bar"></div>';
  body.appendChild(progressDiv);

  // 参数详情
  const argsDiv = document.createElement('div');
  argsDiv.className = 'tl-tool-args';
  argsDiv.innerHTML = '<span class="tl-tool-args-label">参数:</span>' + escapeHtml(JSON.stringify(args || {}, null, 2));
  body.appendChild(argsDiv);

  // 嵌套对话区（用于展示工具内部模型的思考、子工具调用、回复）
  const nestedDiv = document.createElement('div');
  nestedDiv.className = 'tl-nested-process timeline';
  body.appendChild(nestedDiv);

  // 结果占位（工具返回后填充）
  const resultDiv = document.createElement('div');
  resultDiv.className = 'tl-tool-result';
  resultDiv.innerHTML = '<span class="tl-spinner"></span>等待结果...';
  body.appendChild(resultDiv);

  // 元信息（耗时、状态等，工具完成后填充）
  const metaDiv = document.createElement('div');
  metaDiv.className = 'tl-tool-meta';
  metaDiv.style.display = 'none';
  body.appendChild(metaDiv);

  block.appendChild(body);

  // 点击折叠/展开由全局事件委托处理（document.addEventListener），
  // 此处不再绑定 per-element click 监听器，避免与事件委托重复 toggle 导致失效

  // 记录开始时间，用于计算耗时
  block._toolStartTime = Date.now();

  timelineEl.appendChild(block);
  return block;
}

// ---- 渲染嵌套子 timeline（工具内部模型的思考、子工具调用、回复）----
// 返回创建的子块数组，便于后续追加更新
// 兼容两种子事件格式：
//   - 流式实时格式：thinking / tool_start / tool_result / reply
//   - 历史归档格式：thinking / tool（含 result/sub_timeline）/ reply
function renderSubTimeline(container, subTimeline) {
  if (!container || !subTimeline || subTimeline.length === 0) return [];
  const blocks = [];
  let pendingTool = null; // 等待 tool_result 的 tool_start 块
  for (const item of subTimeline) {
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

// ---- 将单条子事件追加到父工具块的嵌套对话区（支持流式）----
function appendSubEvent(parentToolBlock, subEvent, state) {
  if (!parentToolBlock || !subEvent || !subEvent.type) return;
  const container = parentToolBlock.querySelector('.tl-nested-process');
  if (!container) return;

  const type = subEvent.type;

  // === 子 Agent 生命周期事件 ===
  if (type === 'lifecycle') {
    const action = subEvent.action;
    if (action === 'start') {
      // 子 Agent 开始：创建一个子 Agent 工具块
      state.thinkingBlock = null;
      state.thinkingText = '';
      state.replyBlock = null;
      state.replyText = '';
      const agentName = `子 Agent (${subEvent.model || 'qwen3.6'})`;
      state.toolBlock = appendToolBlock(container, agentName, {
        task: subEvent.task || '',
        model: subEvent.model || 'qwen3.6',
      });
    } else if (action === 'end') {
      // 子 Agent 完成：完成当前工具块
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
      const targetBlock = state.toolBlock || container.querySelector('.tl-tool:last-child');
      if (targetBlock) {
        completeToolBlock(targetBlock, { error: subEvent.error || '未知错误' }, subEvent.error || '未知错误');
      }
      state.toolBlock = null;
    }
    return;
  }

  // === 流式思考片段（子 Agent 的 thinking_chunk） ===
  if (type === 'thinking_chunk') {
    if (!state.thinkingBlock) {
      state.thinkingBlock = appendTimelineBlock(container, 'thinking');
      state.thinkingText = '';
    }
    state.thinkingText += subEvent.content || '';
    state.thinkingBlock.querySelector('.tl-body').textContent = state.thinkingText;
    return;
  }

  // === 流式回复片段（子 Agent 的 reply_chunk） ===
  if (type === 'reply_chunk') {
    if (!state.replyBlock) {
      state.replyBlock = appendTimelineBlock(container, 'reply');
      state.replyText = '';
    }
    state.replyText += subEvent.content || '';
    state.replyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(state.replyText);
    return;
  }

  // === 完整思考（兼容旧格式） ===
  if (type === 'thinking') {
    if (!state.thinkingBlock) {
      state.thinkingBlock = appendTimelineBlock(container, 'thinking');
      state.thinkingText = '';
    }
    state.thinkingText += subEvent.content || '';
    state.thinkingBlock.querySelector('.tl-body').textContent = state.thinkingText;
    return;
  }

  // === 完整回复（兼容旧格式） ===
  if (type === 'reply') {
    if (!state.replyBlock) {
      state.replyBlock = appendTimelineBlock(container, 'reply');
      state.replyText = '';
    }
    state.replyText += subEvent.content || '';
    state.replyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(state.replyText);
    return;
  }

  // === 工具调用开始 ===
  if (type === 'tool_start') {
    // 新的子工具调用开始，重置思考/回复块（子工具间不合并）
    state.thinkingBlock = null;
    state.thinkingText = '';
    state.replyBlock = null;
    state.replyText = '';
    state.toolBlock = appendToolBlock(container, subEvent.name, subEvent.args);
    return;
  }

  // === 工具调用结果 ===
  if (type === 'tool_result') {
    const targetBlock = state.toolBlock || container.querySelector('.tl-tool:last-child');
    if (targetBlock) {
      const err = (subEvent.result && subEvent.result.error) ? subEvent.result.error : null;
      completeToolBlock(targetBlock, subEvent.result, err);
    }
    state.toolBlock = null;
    return;
  }

  // === 子事件（嵌套子事件，如子 Agent 内部的工具子事件） ===
  if (type === 'sub_event') {
    // 递归处理嵌套子事件
    const innerEvent = subEvent.event || {};
    if (innerEvent.type) {
      appendSubEvent(parentToolBlock, innerEvent, state);
    }
    return;
  }
}

// ---- 工具调用完成：更新状态、填充结果、停止进度条 ----
function completeToolBlock(block, result, errorMsg, subTimeline) {
  if (!block) return;

  // 隐藏进度条
  const progressDiv = block.querySelector('.tl-tool-progress');
  if (progressDiv) progressDiv.classList.remove('show');

  // 更新状态徽章
  const statusEl = block.querySelector('.tl-tool-status');
  if (statusEl) {
    if (errorMsg) {
      statusEl.className = 'tl-tool-status error';
      statusEl.textContent = '失败';
    } else {
      statusEl.className = 'tl-tool-status done';
      statusEl.textContent = '✓ 完成';
    }
  }

  // 填充结果
  const resultDiv = block.querySelector('.tl-tool-result');
  if (resultDiv) {
    if (errorMsg) {
      resultDiv.innerHTML = '<span class="tl-tool-result-label" style="color:#b91c1c;">错误:</span>' + escapeHtml(errorMsg);
    } else {
      const resultStr = result ? JSON.stringify(result, null, 2) : '(无返回)';
      const truncated = resultStr.length > 500 ? resultStr.slice(0, 500) + '\n... (结果已截断，共 ' + resultStr.length + ' 字符)' : resultStr;
      resultDiv.innerHTML = '<span class="tl-tool-result-label">结果:</span>' + escapeHtml(truncated);
    }
  }

  // 渲染嵌套子 timeline（优先使用传入的 subTimeline，兼容 result.sub_timeline）
  const nestedContainer = block.querySelector('.tl-nested-process');
  const effectiveSubTimeline = subTimeline || (result && result.sub_timeline);
  if (nestedContainer && effectiveSubTimeline && effectiveSubTimeline.length > 0) {
    renderSubTimeline(nestedContainer, effectiveSubTimeline);
  }

  // 填充元信息
  const metaDiv = block.querySelector('.tl-tool-meta');
  if (metaDiv) {
    const duration = block._toolStartTime ? (Date.now() - block._toolStartTime) : 0;
    const durationStr = duration < 1000 ? duration + 'ms' : (duration / 1000).toFixed(2) + 's';
    metaDiv.style.display = 'flex';
    metaDiv.innerHTML =
      '<span>⏱ 耗时: ' + durationStr + '</span>' +
      '<span>📦 类型: ' + (errorMsg ? 'error' : (result && typeof result === 'object' ? 'json' : typeof result)) + '</span>';
  }
}

// 手动终止正在进行的对话流
function stopStreaming() {
  if (!isStreaming) return;
  if (abortController) {
    abortController.abort();
    abortController = null;
  }
  // 停止 TTS
  if (window.voiceStopTTS) {
    window.voiceStopTTS();
  }
  // MCP 指示灯复位
  setMcpToolActive(false);
}

// 把发送按钮切换为"停止"外观
function setSendButtonMode(mode) {
  if (!sendBtn) return;
  if (mode === 'stop') {
    sendBtn.classList.add('stop-mode');
    sendBtn.innerHTML = '⏹';
    sendBtn.title = '停止生成';
    sendBtn.disabled = false;
  } else {
    sendBtn.classList.remove('stop-mode');
    sendBtn.innerHTML = '➤';
    sendBtn.title = '发送';
    sendBtn.disabled = false;
  }
}

// SSE 流式接收：思考流 + 回复流 + 工具调用（时间线排版）
async function sendActionMessage(text, images) {
  isStreaming = true;
  abortController = new AbortController();
  setSendButtonMode('stop');

  // 创建占位气泡
  const el = createBotMessageElement();
  el.classList.add('tool-active');
  const processBody = el.querySelector('.process-body');
  const replySection = el.querySelector('.reply-section');

  let currentThinkingBlock = null;   // 当前思考块
  let currentThinkingText = '';      // 当前思考块的累积文本
  let currentReplyBlock = null;      // 当前回复块
  let currentReplyText = '';         // 当前回复块的累积文本
  let currentToolBlock = null;       // 当前工具块（用于追加子事件）
  let currentToolName = '';          // 当前工具名
  // 嵌套子事件流状态（工具内部模型的思考、子工具调用、回复）
  let nestedState = {
    thinkingBlock: null,
    thinkingText: '',
    replyBlock: null,
    replyText: '',
    toolBlock: null,
  };
  let processCount = 0;              // 过程区块数量（思考+工具）

  try {
    const reqBody = {
      message: text || '请看这张图片',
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

        if (data.thinking_chunk) {
          // 思考流式片段：追加到当前思考块（在过程区，过程区保持折叠状态）
          if (!currentThinkingBlock) {
            showProcessSection(el);
            // 不强制 expandProcess，过程区默认折叠，用户可点击展开
            currentThinkingBlock = appendTimelineBlock(processBody, 'thinking');
            currentThinkingText = '';
            processCount++;
            updateProcessTitle(el, processCount);
          }
          currentThinkingText += data.thinking_chunk;
          currentThinkingBlock.querySelector('.tl-body').textContent = currentThinkingText;

        } else if (data.thinking) {
          // 完整思考文本（一轮结束）：更新当前思考块，关闭当前块
          if (currentThinkingBlock) {
            currentThinkingBlock.querySelector('.tl-body').textContent = data.thinking;
          } else {
            showProcessSection(el);
            // 不强制 expandProcess，过程区默认折叠
            currentThinkingBlock = appendTimelineBlock(processBody, 'thinking');
            currentThinkingBlock.querySelector('.tl-body').textContent = data.thinking;
            processCount++;
            updateProcessTitle(el, processCount);
          }
          currentThinkingBlock = null;
          currentThinkingText = '';

        } else if (data.tool_calling) {
          // 即将调用工具：关闭当前思考块，创建工具块（在过程区，默认折叠）
          currentThinkingBlock = null;
          currentThinkingText = '';
          // 启动 MCP 绿色呼吸闪烁
          setMcpToolActive(true);
          showProcessSection(el);
          // 过程区保持折叠状态（用户可手动展开查看）
          // 不强制 expandProcess，让用户自行决定是否查看
          currentToolBlock = appendToolBlock(processBody, data.tool_calling, data.args);
          currentToolName = data.tool_calling || '';
          // 重置嵌套子事件状态
          nestedState = {
            thinkingBlock: null,
            thinkingText: '',
            replyBlock: null,
            replyText: '',
            toolBlock: null,
          };
          processCount++;
          updateProcessTitle(el, processCount);

        } else if (data.sub_event) {
          // 工具内部子事件流：渲染到当前工具块的嵌套对话区
          appendSubEvent(currentToolBlock, data.sub_event, nestedState);

        } else if (data.tool_result !== undefined) {
          // 工具返回：更新当前工具块（必须使用 currentToolBlock，避免嵌套子工具块干扰）
          const targetToolBlock = currentToolBlock;
          if (targetToolBlock) {
            const result = data.tool_result;
            const errorMsg = (result && result.error) ? result.error : null;
            completeToolBlock(targetToolBlock, result, errorMsg);
            // 当前工具已完成，清空引用
            currentToolBlock = null;
            currentToolName = '';

            // 检测是否需要用户确认（如 delete_file）：在 body 中追加确认 UI
            if (result && result.needs_confirmation) {
              // 自动展开该工具块以显示确认 UI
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
              msgDiv.textContent = '⚠ ' + (result.message || '需要确认删除操作');
              confirmDiv.appendChild(msgDiv);

              if (result.type === 'directory' && result.file_count !== undefined) {
                const infoDiv = document.createElement('div');
                infoDiv.style.color = '#666';
                infoDiv.style.marginBottom = '8px';
                infoDiv.textContent = `目录含 ${result.file_count} 个文件，大小 ${result.total_size_bytes || 0} 字节`;
                confirmDiv.appendChild(infoDiv);
              } else if (result.total_size_bytes !== undefined) {
                const infoDiv = document.createElement('div');
                infoDiv.style.color = '#666';
                infoDiv.style.marginBottom = '8px';
                infoDiv.textContent = `文件大小: ${result.total_size_bytes} 字节`;
                confirmDiv.appendChild(infoDiv);
              }

              const btnRow = document.createElement('div');
              btnRow.style.display = 'flex';
              btnRow.style.gap = '8px';

              const confirmBtn = document.createElement('button');
              confirmBtn.textContent = '确认删除';
              confirmBtn.style.cssText = 'padding:5px 14px;border:1px solid #ef4444;background:#fff;color:#ef4444;border-radius:6px;cursor:pointer;font-size:12px;';
              confirmBtn.onclick = async () => {
                confirmBtn.disabled = true;
                confirmBtn.textContent = '删除中...';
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
                    confirmDiv.innerHTML = '<span style="color:#ef4444;">删除失败: ' + escapeHtml(r.error) + '</span>';
                  } else if (r.deleted) {
                    confirmDiv.innerHTML = '<span style="color:#10b981;">✓ 已删除: ' + escapeHtml(r.path) + '</span>';
                  } else {
                    confirmDiv.innerHTML = '<span>结果: ' + escapeHtml(JSON.stringify(r)) + '</span>';
                  }
                } catch (e) {
                  confirmDiv.innerHTML = '<span style="color:#ef4444;">请求失败: ' + escapeHtml(e.message) + '</span>';
                }
              };
              btnRow.appendChild(confirmBtn);

              const cancelBtn = document.createElement('button');
              cancelBtn.textContent = '取消';
              cancelBtn.style.cssText = 'padding:5px 14px;border:1px solid #d1d5db;background:#fff;color:#6b7280;border-radius:6px;cursor:pointer;font-size:12px;';
              cancelBtn.onclick = () => {
                confirmDiv.innerHTML = '<span style="color:#6b7280;">已取消删除</span>';
              };
              btnRow.appendChild(cancelBtn);

              confirmDiv.appendChild(btnRow);
              body.appendChild(confirmDiv);
            }
          }

        } else if (data.reply_chunk) {
          // 回复流式片段（加到回复区，始终显示）
          if (!currentReplyBlock) {
            currentReplyBlock = appendTimelineBlock(replySection, 'reply');
            currentReplyText = '';
          }
          currentReplyText += data.reply_chunk;
          currentReplyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(currentReplyText);
          // 推送到 TTS 队列（只播放回复，不播放思考/工具调用）
          if (window.voicePushReplyChunk) {
            window.voicePushReplyChunk(data.reply_chunk);
          }

        } else if (data.reply) {
          // 最终完整回复
          if (currentReplyBlock) {
            currentReplyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(data.reply);
          } else {
            currentReplyBlock = appendTimelineBlock(replySection, 'reply');
            currentReplyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(data.reply);
          }
          currentReplyBlock = null;
          currentReplyText = '';

        } else if (data.error) {
          const block = appendTimelineBlock(replySection, 'reply');
          block.querySelector('.tl-body').innerHTML =
            '<span style="color:#d33">❌ ' + escapeHtml(data.error) + '</span>';
          el.classList.remove('tool-active');
          setMcpToolActive(false);
          // 流结束：折叠过程区
          if (processCount > 0) collapseProcess(el);
          // 错误时停止 TTS
          if (window.voiceStopTTS) {
            window.voiceStopTTS();
          }
          isStreaming = false;
          abortController = null;
          setSendButtonMode('send');
          return;

        } else if (data.done) {
          // 收到结束信号：用清洗后的完整回复覆盖显示（剥离 <action> 标签）
          if (data.final_reply && currentReplyBlock) {
            currentReplyBlock.querySelector('.tl-body').innerHTML = renderMarkdown(data.final_reply);
          }
          // 流结束：完成 TTS 剩余文本处理
          if (window.voiceFinalizeTTS) {
            window.voiceFinalizeTTS();
          }
          break;
        }
        scrollToBottom();
      }
    }

    // 流结束
    el.classList.remove('tool-active');
    setMcpToolActive(false);
    // 一轮对话完成：折叠过程区（如果有思考/工具调用）
    if (processCount > 0) collapseProcess(el);

  } catch (err) {
    // 用户主动终止（AbortError）时显示停止提示，其他异常显示错误
    const isAborted = err.name === 'AbortError';
    el.classList.remove('tool-active');
    setMcpToolActive(false);
    if (isAborted) {
      const block = appendTimelineBlock(replySection, 'reply');
      block.querySelector('.tl-body').innerHTML =
        '<span style="color:#999">⏹ 已停止生成</span>';
    } else {
      console.error('操作请求失败:', err);
      const block = appendTimelineBlock(replySection, 'reply');
      block.querySelector('.tl-body').innerHTML =
        '<span style="color:#d33">[异常] ' + escapeHtml(err.message) + '</span>';
    }
    if (processCount > 0) collapseProcess(el);
  } finally {
    isStreaming = false;
    abortController = null;
    setSendButtonMode('send');
    scrollToBottom();
  }
}

// ---- 消息DOM操作 ----

function addMessage(text, type) {
  const div = document.createElement('div');
  div.className = 'msg msg-' + type;
  div.innerHTML = type === 'bot' ? renderMarkdown(text) : escapeHtml(text);
  chatArea.insertBefore(div, typingEl);
  scrollToBottom();
}

function createBotMessageElement() {
  const div = document.createElement('div');
  div.className = 'msg msg-bot';
  div.innerHTML = `
    <div class="process-section" style="display:none;">
      <div class="process-toggle">
        <span class="process-arrow">▼</span>
        <span class="process-title">思考过程与工具调用</span>
      </div>
      <div class="process-body timeline"></div>
    </div>
    <div class="reply-section"></div>
  `;
  // 防御：确保 typing 指示器在 chatArea 中，避免 insertBefore 抛异常
  if (!chatArea.contains(typingEl)) {
    chatArea.appendChild(typingEl);
  }
  chatArea.insertBefore(div, typingEl);
  scrollToBottom();

  // 点击切换折叠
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

function addBotMessage(replyText, thinkText) {
  const el = createBotMessageElement();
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
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ---- 智能滚动：用户主动向上滚动时不强制滚到底部 ----
// _userPinnedToBottom 为 true 表示用户"贴底"（应该自动滚动）；为 false 表示用户主动向上看了
let _userPinnedToBottom = true;

// 监听 chatArea 的滚动事件，判断用户是否在底部附近
chatArea.addEventListener('scroll', () => {
  const threshold = 60; // 距底部 60px 内视为"贴底"
  const distanceFromBottom = chatArea.scrollHeight - chatArea.scrollTop - chatArea.clientHeight;
  _userPinnedToBottom = distanceFromBottom <= threshold;
});

function scrollToBottom() {
  // 只有用户当前在底部附近时才自动滚动，避免打断用户向上查看历史
  if (!_userPinnedToBottom) return;
  requestAnimationFrame(() => { chatArea.scrollTop = chatArea.scrollHeight; });
}

// 强制滚动到底部（用于用户发送新消息等场景）
function forceScrollToBottom() {
  _userPinnedToBottom = true;
  requestAnimationFrame(() => { chatArea.scrollTop = chatArea.scrollHeight; });
}

// ---- 输入框事件 ----
inputBox.addEventListener('input', () => {
  inputBox.style.height = 'auto';
  inputBox.style.height = Math.min(inputBox.scrollHeight, 120) + 'px';
});

inputBox.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
});

// ---- 清空记忆下拉菜单 ----
function toggleClearMenu() {
  const menu = document.getElementById('clearMenu');
  menu.style.display = (menu.style.display === 'none') ? 'block' : 'none';
}

// 点击外部关闭下拉菜单
document.addEventListener('click', function(e) {
  const dropdown = document.getElementById('clearDropdown');
  if (dropdown && !dropdown.contains(e.target)) {
    document.getElementById('clearMenu').style.display = 'none';
  }
});

// ---- 清空短期记忆（对话历史 + token usage，保留长期记忆）----
async function clearShortTerm() {
  if (isStreaming) return;
  document.getElementById('clearMenu').style.display = 'none';

  if (!confirm('确定要清空短期记忆吗？\n（对话历史将被清空，长期记忆保留）')) return;

  try {
    const res = await fetch(`${BACKEND_URL}/chat/clear`, { method: 'POST', headers: apiHeaders() });
    if (res.ok) {
      // 清空对话消息的同时，也清除定时任务提醒（系统提示 + bot 回复）
      const msgs = chatArea.querySelectorAll('.msg-user, .msg-bot, .task-reminder');
      msgs.forEach(m => m.remove());
      addMessage('短期记忆已清空（长期记忆保留）', 'system');
      checkContextUsage();
    }
  } catch (err) {
    console.error('清空短期记忆失败:', err);
  }
}

// ---- 清空全部记忆（对话历史 + 长期记忆）----
async function clearAllMemory() {
  if (isStreaming) return;
  document.getElementById('clearMenu').style.display = 'none';

  if (!confirm('确定要清空全部记忆吗？\n\n这将永久删除：\n• 所有对话历史\n• 所有长期记忆（ChromaDB）\n\n此操作不可撤销！')) return;

  try {
    const res = await fetch(`${BACKEND_URL}/memory/clear-all`, { method: 'DELETE', headers: apiHeaders() });
    if (res.ok) {
      // 清空对话消息的同时，也清除定时任务提醒（系统提示 + bot 回复）
      const msgs = chatArea.querySelectorAll('.msg-user, .msg-bot, .task-reminder');
      msgs.forEach(m => m.remove());
      addMessage('全部记忆已清空', 'system');
      checkContextUsage();
    }
  } catch (err) {
    console.error('清空全部记忆失败:', err);
  }
}

// ---- MCP 服务健康状态轮询 ----
let lastMcpData = null;
let mcpStatusUpdateTime = null;

async function checkMcpStatus() {
  try {
    const res = await fetch(`${BACKEND_URL}/health/mcp`, { cache: 'no-store', headers: apiHeaders() });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    updateMcpStatus(data);
  } catch (err) {
    updateMcpStatus({ status: 'offline', mcp_ready: false, message: '后端未连接' });
  }
}

function updateMcpStatus(data) {
  const dot = document.getElementById('mcpDot');
  const text = document.getElementById('mcpText');
  const box = document.getElementById('mcpStatus');
  const progress = document.getElementById('mcpProgress');
  const progressBar = document.getElementById('mcpProgressBar');
  if (!dot || !text || !box) return;

  // 缓存最新数据，供详情弹窗使用
  lastMcpData = data;
  mcpStatusUpdateTime = new Date();

  // 保存工具调用中的呼吸闪烁状态（轮询不应打断）
  const wasToolActive = dot.classList.contains('mcp-tool-active');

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

  // 工具调用中保持绿色呼吸闪烁（覆盖正常状态显示）
  if (wasToolActive && data.mcp_ready) {
    dot.classList.add('mcp-tool-active');
  }

  if (data.mcp_ready) {
    // 正常状态不再显示工具数量，仅显示"MCP 就绪"，详情请点按弹窗
    text.textContent = 'MCP 就绪';
    if (progress) progress.classList.remove('show');
  } else if (stage === 'error') {
    text.textContent = 'MCP 失败';
    if (progress) progress.classList.remove('show');
  } else if (['idle', 'starting_server', 'initializing', 'fetching_tools'].includes(stage)) {
    const pct = data.progress || 0;
    const stageText = {
      idle: '等待中',
      starting_server: '启动子进程',
      initializing: '建立连接',
      fetching_tools: '拉取工具'
    }[stage] || '初始化中';
    text.textContent = `${stageText} ${pct}%`;
    if (progress) progress.classList.add('show');
    if (progressBar) progressBar.style.width = pct + '%';
  } else {
    text.textContent = 'MCP 未就绪';
    if (progress) progress.classList.remove('show');
  }

  box.title = '点击查看 MCP 桌面操作服务详情';

  // 弹窗打开时实时刷新内容
  const mcpModalOverlay = document.getElementById('mcpModalOverlay');
  if (mcpModalOverlay && mcpModalOverlay.classList.contains('show')) {
    renderMcpModal(data);
  }
}

// ---- MCP 详情弹窗 ----
function openMcpModal() {
  const overlay = document.getElementById('mcpModalOverlay');
  overlay.classList.add('show');
  // 打开时立即用缓存数据渲染，并触发一次刷新
  if (lastMcpData) renderMcpModal(lastMcpData);
  checkMcpStatus();
}

function closeMcpModal(event) {
  // 点击遮罩层或关闭按钮都会收到事件；点击内容区已阻止冒泡
  if (!event || event.target.id === 'mcpModalOverlay' || event.target.classList.contains('mcp-modal-close')) {
    document.getElementById('mcpModalOverlay').classList.remove('show');
  }
}

function toggleMcpToolItem(el) {
  const item = el.closest('.mcp-tool-item');
  if (item) item.classList.toggle('expanded');
}

// 格式化时间戳为可读相对时间
function formatRelativeTime(ts) {
  if (!ts || ts <= 0) return '从未';
  const diff = (Date.now() / 1000) - ts;
  if (diff < 0) return '刚刚';
  if (diff < 60) return Math.floor(diff) + ' 秒前';
  if (diff < 3600) return Math.floor(diff / 60) + ' 分钟前';
  if (diff < 86400) return Math.floor(diff / 3600) + ' 小时前';
  return Math.floor(diff / 86400) + ' 天前';
}

function renderMcpModal(data) {
  const init = data.init || {};
  const stage = data.stage || (data.mcp_ready ? 'ready' : 'unavailable');

  // 状态摘要
  const statusEl = document.getElementById('mcpDetailStatus');
  if (data.mcp_ready) {
    statusEl.textContent = '就绪';
    statusEl.className = 'mcp-summary-value ok';
  } else if (stage === 'error') {
    statusEl.textContent = '失败';
    statusEl.className = 'mcp-summary-value error';
  } else if (['idle', 'starting_server', 'initializing', 'fetching_tools'].includes(stage)) {
    statusEl.textContent = '初始化中';
    statusEl.className = 'mcp-summary-value init';
  } else {
    statusEl.textContent = '未就绪';
    statusEl.className = 'mcp-summary-value error';
  }

  const stageText = {
    ready: '已就绪',
    idle: '等待中',
    starting_server: '启动子进程',
    initializing: '建立连接',
    fetching_tools: '拉取工具',
    error: '初始化失败',
    unavailable: '不可用'
  }[stage] || stage;
  document.getElementById('mcpDetailStage').textContent = stageText;
  document.getElementById('mcpDetailToolCount').textContent = (data.tools_count ?? 0) + ' 个';
  document.getElementById('mcpDetailProgress').textContent = (data.progress ?? init.progress ?? 0) + '%';
  document.getElementById('mcpDetailElapsed').textContent =
    typeof init.elapsed === 'number' ? init.elapsed.toFixed(1) + 's' : '--';
  document.getElementById('mcpDetailUpdated').textContent =
    mcpStatusUpdateTime ? mcpStatusUpdateTime.toLocaleTimeString() : '--';

  // 调用频率汇总区
  const callStats = data.call_stats || {};
  const totalCalls = callStats.total_calls || 0;
  const uniqueTools = callStats.unique_tools || 0;
  const uptimeSec = callStats.uptime_seconds || 0;
  const uptimeStr = uptimeSec >= 3600
    ? (uptimeSec / 3600).toFixed(1) + ' 小时'
    : uptimeSec >= 60
      ? (uptimeSec / 60).toFixed(1) + ' 分钟'
      : uptimeSec.toFixed(0) + ' 秒';
  const callsPerMin = uptimeSec > 0 ? (totalCalls / (uptimeSec / 60)).toFixed(2) : '0';
  const totalErrors = (callStats.tools || []).reduce((sum, t) => sum + (t.errors || 0), 0);

  const totalCallsEl = document.getElementById('mcpDetailTotalCalls');
  const activeToolsEl = document.getElementById('mcpDetailActiveTools');
  const errorsEl = document.getElementById('mcpDetailErrors');
  const uptimeEl = document.getElementById('mcpDetailUptime');
  const rateEl = document.getElementById('mcpDetailRate');
  if (totalCallsEl) totalCallsEl.textContent = totalCalls + ' 次';
  if (activeToolsEl) activeToolsEl.textContent = uniqueTools + ' / ' + (data.tools_count ?? 0);
  if (errorsEl) {
    errorsEl.textContent = totalErrors + ' 次';
    errorsEl.className = 'mcp-summary-value' + (totalErrors > 0 ? ' error' : ' ok');
  }
  if (uptimeEl) uptimeEl.textContent = uptimeStr;
  if (rateEl) rateEl.textContent = callsPerMin + ' 次/分';

  // 工具健康状态汇总
  const toolHealth = data.tool_health || {};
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
    // 取最近一次检查时间
    let latestCheck = 0;
    Object.values(toolHealth).forEach(h => {
      if (h && h.checked_at && h.checked_at > latestCheck) latestCheck = h.checked_at;
    });
    healthCheckedAtEl.textContent = latestCheck ? formatRelativeTime(latestCheck) : '--';
  }

  // 错误信息
  const errorBox = document.getElementById('mcpDetailErrorBox');
  const err = data.error || init.error;
  if (err) {
    errorBox.textContent = '错误：' + err;
    errorBox.style.display = 'block';
  } else {
    errorBox.style.display = 'none';
  }

  // 工具列表（带详情 + 调用频率 + 健康状态）
  const toolsContainer = document.getElementById('mcpDetailTools');

  // 渲染前记录当前已展开的工具名集合（基于 data-tool-name 属性，跨重渲染稳定）
  const expandedNames = new Set();
  toolsContainer.querySelectorAll('.mcp-tool-item.expanded').forEach(item => {
    const n = item.getAttribute('data-tool-name');
    if (n) expandedNames.add(n);
  });

  const toolsDetail = data.tools_detail || [];
  if (!toolsDetail.length) {
    toolsContainer.innerHTML = `<div class="mcp-empty-state">暂无可用工具${data.mcp_ready ? '' : '（服务尚未就绪）'}</div>`;
  } else {
    toolsContainer.innerHTML = toolsDetail.map((tool) => {
      const rawName = tool.name || '未命名工具';
      const name = escapeHtml(rawName);
      const desc = escapeHtml(tool.description || '暂无描述');
      const params = JSON.stringify(tool.parameters || {}, null, 2);
      const st = tool.stats;
      const hasStats = st && st.count > 0;
      const count = hasStats ? st.count : 0;
      const avgMs = hasStats ? st.avg_duration_ms : 0;
      const lastMs = hasStats ? st.last_duration_ms : 0;
      const errs = hasStats ? st.errors : 0;
      const lastCalled = hasStats ? st.last_called : 0;
      const lastSummary = hasStats ? (st.last_result_summary || '') : '';

      // 健康状态
      const health = tool.health || { status: 'unknown', message: '状态未知' };
      const healthStatus = health.status || 'unknown';
      const healthTextMap = {
        ok: '正常',
        error: '异常',
        skipped: '跳过',
        unknown: '未检查'
      };
      const healthText = healthTextMap[healthStatus] || healthStatus;
      const healthTitle = `健康状态：${healthText}${health.message ? '\n' + health.message : ''}${health.duration_ms ? '\n耗时：' + health.duration_ms + 'ms' : ''}`;

      // 头部右上角的简短统计标签
      const badge = hasStats
        ? `<span class="mcp-tool-badge${errs > 0 ? ' has-error' : ''}" title="调用 ${count} 次 / 平均 ${avgMs}ms / 错误 ${errs} 次">${count}× · ${avgMs}ms${errs > 0 ? ' · ' + errs + 'err' : ''}</span>`
        : `<span class="mcp-tool-badge never" title="从未调用">未调用</span>`;

      // 展开后正文中的统计详情
      const statsBlock = hasStats ? `
        <div class="mcp-tool-stats">
          <div class="mcp-tool-stats-title">调用频率与统计</div>
          <div class="mcp-tool-stats-grid">
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">调用次数</div>
              <div class="mcp-stat-value">${count}</div>
            </div>
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">平均耗时</div>
              <div class="mcp-stat-value">${avgMs} ms</div>
            </div>
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">最近耗时</div>
              <div class="mcp-stat-value">${lastMs} ms</div>
            </div>
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">错误次数</div>
              <div class="mcp-stat-value${errs > 0 ? ' err' : ''}">${errs}</div>
            </div>
            <div class="mcp-stat-cell">
              <div class="mcp-stat-label">最近调用</div>
              <div class="mcp-stat-value">${escapeHtml(formatRelativeTime(lastCalled))}</div>
            </div>
          </div>
          ${lastSummary ? `
            <div class="mcp-stat-result">
              <div class="mcp-stat-label">最近结果摘要：</div>
              <pre>${escapeHtml(lastSummary)}</pre>
            </div>` : ''}
        </div>` : `
        <div class="mcp-tool-stats">
          <div class="mcp-tool-stats-title">调用频率与统计</div>
          <div class="mcp-stat-empty">该工具尚未被调用</div>
        </div>`;

      // 健康状态块
      const healthBlock = `
        <div class="mcp-tool-health">
          <div class="mcp-tool-health-title">健康状态</div>
          <div class="mcp-tool-health-row">
            <span class="mcp-tool-health-dot ${healthStatus}"></span>
            <span class="mcp-tool-health-status ${healthStatus}">${healthText}</span>
          </div>
          ${health.duration_ms ? `<div class="mcp-tool-health-meta">检查耗时：${health.duration_ms} ms</div>` : ''}
          ${health.checked_at ? `<div class="mcp-tool-health-meta">检查时间：${escapeHtml(formatRelativeTime(health.checked_at))}</div>` : ''}
          ${health.message ? `<div class="mcp-tool-health-message">${escapeHtml(health.message)}</div>` : ''}
        </div>`;

      // 标记是否应展开（基于工具名）
      const expandedClass = expandedNames.has(rawName) ? ' expanded' : '';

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
              <div class="mcp-tool-params-title">参数 schema：</div>
              <pre>${escapeHtml(params)}</pre>
            </div>
          </div>
        </div>
      `;
    }).join('');
  }

  // 初始化日志
  const logEl = document.getElementById('mcpDetailInitLog');
  const msg = data.message || init.message || '暂无日志';
  logEl.textContent = msg;
}

// 点击 MCP 状态栏打开详情弹窗 + 下载聊天记录按钮绑定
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

// ---- 上下文占用率 ----
let lastContextData = null;
let lastLongTermMemory = null;     // 长期记忆列表 {memories: [...]}
let lastMemoryStats = null;        // 长期记忆统计 {total_memories, by_type, enabled, ...}

async function checkContextUsage() {
  try {
    const res = await fetch(`${BACKEND_URL}/chat/context`, { cache: 'no-store', headers: apiHeaders() });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    lastContextData = data;
    updateContextButton(data);
    // 弹窗打开时实时刷新内容
    const contextModalOverlay = document.getElementById('contextModalOverlay');
    if (contextModalOverlay && contextModalOverlay.classList.contains('show')) {
      renderContextModal(data);
    }
  } catch (err) {
    console.warn('获取上下文占用率失败:', err.message);
    const contextText = document.getElementById('contextText');
    if (contextText) contextText.textContent = '--%';
  }
}

// 异步获取长期记忆列表和统计（不阻塞主上下文刷新）
async function checkLongTermMemory() {
  try {
    const [listRes, statsRes] = await Promise.all([
      fetch(`${BACKEND_URL}/memory/list?limit=50`, { cache: 'no-store', headers: apiHeaders() }),
      fetch(`${BACKEND_URL}/memory/stats`, { cache: 'no-store', headers: apiHeaders() })
    ]);
    if (listRes.ok) lastLongTermMemory = await listRes.json();
    if (statsRes.ok) lastMemoryStats = await statsRes.json();
    // 弹窗打开时实时刷新长期记忆区
    const contextModalOverlay = document.getElementById('contextModalOverlay');
    if (contextModalOverlay && contextModalOverlay.classList.contains('show')) {
      renderLongTermMemory();
    }
  } catch (err) {
    console.warn('获取长期记忆失败:', err.message);
  }
}

function updateContextButton(data) {
  const ring = document.getElementById('contextRing');
  const text = document.getElementById('contextText');
  if (!ring || !text) return;
  const pct = Math.max(0, Math.min(100, data.usage_percent || 0));
  ring.style.setProperty('--pct', pct + '%');
  text.textContent = pct.toFixed(1) + '%';
}

function toggleContextModal() {
  const overlay = document.getElementById('contextModalOverlay');
  if (overlay.classList.contains('show')) {
    overlay.classList.remove('show');
  } else {
    overlay.classList.add('show');
    // 先用缓存数据快速渲染，再立即拉取最新数据刷新
    if (lastContextData) renderContextModal(lastContextData);
    // 打开弹窗时实时获取最新上下文信息，避免显示过时数据
    checkContextUsage();
    // 打开弹窗时拉取长期记忆（即使为空也会显示"暂无长期记忆"）
    checkLongTermMemory();
  }
}

function closeContextModal(event) {
  if (event && event.target !== event.currentTarget) return;
  document.getElementById('contextModalOverlay').classList.remove('show');
}

function renderContextModal(data) {
    document.getElementById('ctxWindow').textContent = (data.context_window || 0).toLocaleString();
    document.getElementById('ctxCount').textContent = (data.messages_count || 0).toLocaleString();
    // 短期记忆条数
    const shortTermCountEl = document.getElementById('ctxShortTermCount');
    if (shortTermCountEl) shortTermCountEl.textContent = (data.messages_count || 0) + ' 条';
    const pct = Math.max(0, Math.min(100, data.usage_percent || 0));
    document.getElementById('ctxPercent').textContent = pct.toFixed(1) + '%';
    document.getElementById('ctxProgressFill').style.width = pct + '%';

    // 已用 Token：优先使用 LM Studio 真实值
    const ctxTokensEl = document.getElementById('ctxTokens');
    if (data.token_source === 'lmstudio' && (data.real_total_tokens || 0) > 0) {
        ctxTokensEl.textContent = (data.real_prompt_tokens || 0).toLocaleString();
        ctxTokensEl.title = '来自 LM Studio 真实 usage（prompt_tokens）';
    } else {
        ctxTokensEl.textContent = (data.estimated_tokens || data.total_tokens || 0).toLocaleString();
        ctxTokensEl.title = '估算值（字符数/4），尚未完成 LLM 调用';
    }

    // 压缩信息
    const compressionRate = data.compression_rate || 0;
    const compressedPct = Math.max(0, Math.min(100, data.compressed_usage_percent || 0));
    document.getElementById('ctxCompression').textContent = compressionRate.toFixed(1) + '%';
    document.getElementById('ctxCompressedPercent').textContent = compressedPct.toFixed(1) + '%';

    // 真实 token 使用情况（来自 LM Studio 最近一次调用的 usage）
    const realPrompt = document.getElementById('ctxRealPromptTokens');
    const realCompletion = document.getElementById('ctxRealCompletionTokens');
    const realTotal = document.getElementById('ctxRealTotalTokens');
    if (data.token_source === 'lmstudio' && (data.real_total_tokens || 0) > 0) {
        realPrompt.textContent = (data.real_prompt_tokens || 0).toLocaleString();
        realCompletion.textContent = (data.real_completion_tokens || 0).toLocaleString();
        realTotal.textContent = (data.real_total_tokens || 0).toLocaleString();
    } else {
        realPrompt.textContent = '--';
        realCompletion.textContent = '--';
        realTotal.textContent = '(尚未完成 LLM 调用)';
    }

    const container = document.getElementById('ctxMessages');
    container.innerHTML = '';
    if (!data.messages || data.messages.length === 0) {
        container.innerHTML = '<div style="color:#999;text-align:center;padding:20px 0;">暂无上下文消息</div>';
        return;
    }

    // system prompt 放在第一条展示
    const systemDiv = document.createElement('div');
    systemDiv.className = 'context-message';
    systemDiv.innerHTML = `
      <div class="context-message-header">
        <span class="context-message-role">system</span>
        <span class="context-message-tokens">约 ${(data.system_tokens || 0).toLocaleString()} tokens</span>
      </div>
      <div class="context-message-body">${escapeHtml(data.system_prompt_preview || '[系统提示词已折叠，可在 IDENTITY.md / NOTES.md 中查看]')}</div>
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
            <span class="context-message-tokens">约 ${(msg.estimated_tokens || 0).toLocaleString()} tokens</span>
          </div>
          <div class="context-message-body" id="ctx-msg-body-${idx}">${escapeHtml(ts + (msg.content || ''))}</div>
          <button class="context-toggle-full" data-idx="${idx}">展开完整内容</button>
        `;
        container.appendChild(div);
    });

    // 绑定展开/折叠按钮
    container.querySelectorAll('.context-toggle-full').forEach(btn => {
        btn.addEventListener('click', () => {
            const idx = btn.dataset.idx;
            const body = document.getElementById(`ctx-msg-body-${idx}`);
            body.classList.toggle('full');
            btn.textContent = body.classList.contains('full') ? '收起内容' : '展开完整内容';
        });
    });

    // 渲染长期记忆区（若已有数据则立即显示，否则 checkLongTermMemory 异步拉取后会自动渲染）
    renderLongTermMemory();
}

// 翻译记忆类型为中文
function formatMemoryType(type) {
  return {
    episodic: '情景记忆',
    semantic: '语义记忆',
    summary:  '摘要记忆'
  }[type] || (type || '未知');
}

// 切换长期记忆条目展开/收起
function toggleMemoryItem(el) {
  const item = el.closest('.memory-item');
  if (item) item.classList.toggle('expanded');
}

// 渲染长期记忆统计与列表
function renderLongTermMemory() {
  // === 统计区 ===
  const stats = lastMemoryStats || {};
  const totalEl = document.getElementById('ctxMemTotal');
  const enabledEl = document.getElementById('ctxMemEnabled');
  const modelEl = document.getElementById('ctxMemEmbedModel');
  const dimEl = document.getElementById('ctxMemEmbedDim');
  const breakdownEl = document.getElementById('ctxMemTypeBreakdown');
  const longTermCountEl = document.getElementById('ctxLongTermCount');

  const totalCount = stats.total_memories || 0;
  if (totalEl) totalEl.textContent = totalCount + ' 条';
  if (enabledEl) {
    const isEnabled = stats.enabled !== false;
    enabledEl.textContent = isEnabled ? '已启用' : '已禁用';
    enabledEl.className = 'memory-stats-value' + (isEnabled ? ' ok' : ' disabled');
  }
  if (modelEl) modelEl.textContent = stats.embedding_model || '--';
  if (dimEl) dimEl.textContent = stats.embedding_dim ? stats.embedding_dim + ' 维' : '--';
  if (longTermCountEl) longTermCountEl.textContent = totalCount + ' 条';

  // 按类型分组
  if (breakdownEl) {
    const byType = stats.by_type || {};
    const types = Object.keys(byType);
    if (types.length === 0) {
      breakdownEl.innerHTML = `
        <span class="memory-type-breakdown-label">按类型分组：</span>
        <span style="color:#aaa;font-size:11px;">暂无记忆</span>`;
    } else {
      breakdownEl.innerHTML = `
        <span class="memory-type-breakdown-label">按类型分组：</span>
        ${types.map(t => `
          <span class="memory-type-badge ${t}" title="${escapeHtml(formatMemoryType(t))}">
            ${escapeHtml(formatMemoryType(t))} · ${byType[t]}
          </span>`).join('')}
      `;
    }
  }

  // 后端错误提示（如嵌入模型加载失败）
  const errBox = document.getElementById('ctxMemErrorBox');
  if (errBox) {
    if (stats.error) {
      errBox.textContent = '⚠ 后端记忆系统告警：' + stats.error;
      errBox.style.display = 'block';
    } else {
      errBox.style.display = 'none';
    }
  }

  // === 列表区 ===
  const listEl = document.getElementById('ctxLongTermList');
  if (!listEl) return;

  // 渲染前记录当前已展开的记忆 key 集合（基于 data-memory-key，跨重渲染稳定）
  const expandedKeys = new Set();
  listEl.querySelectorAll('.memory-item.expanded').forEach(item => {
    const k = item.getAttribute('data-memory-key');
    if (k) expandedKeys.add(k);
  });

  const memories = (lastLongTermMemory && lastLongTermMemory.memories) || [];

  if (memories.length === 0) {
    listEl.innerHTML = `<div class="memory-empty-state">暂无长期记忆${stats.enabled === false ? '（长期记忆系统已禁用）' : '（开始对话后会自动提取并存储记忆）'}</div>`;
    return;
  }

  listEl.innerHTML = memories.map(m => {
    const content = m.content || '';
    const type = m.type || 'episodic';
    const timestamp = m.timestamp || '';
    const entities = Array.isArray(m.entities) ? m.entities : [];
    const importance = typeof m.importance === 'number' ? m.importance : 0.5;
    const source = m.source || '';
    // 唯一标识：时间戳 + 内容前 50 字符
    const memoryKey = (timestamp + '|' + content.slice(0, 50));

    const preview = escapeHtml(content.length > 80 ? content.slice(0, 80) + '...' : content);
    const importancePct = Math.round(importance * 100);
    const sourceLabel = source === 'manual' ? '手动' : (source === 'auto_extract' ? '自动' : source);
    const expandedClass = expandedKeys.has(memoryKey) ? ' expanded' : '';

    return `
      <div class="memory-item${expandedClass}" data-memory-key="${escapeHtml(memoryKey)}">
        <div class="memory-item-header" onclick="toggleMemoryItem(this)">
          <span class="memory-type-badge ${type}">${escapeHtml(formatMemoryType(type))}</span>
          <span class="memory-item-time">${escapeHtml(timestamp || '--')}</span>
          <span class="memory-item-preview">${preview}</span>
          <span class="memory-item-importance" title="重要度">★ ${importancePct}%</span>
          ${source ? `<span class="memory-item-source">${escapeHtml(sourceLabel)}</span>` : ''}
          <span class="memory-item-toggle"></span>
        </div>
        <div class="memory-item-body">
          <div class="memory-content">${escapeHtml(content)}</div>
          <div class="memory-meta">
            <div class="memory-meta-item">
              <span class="memory-meta-label">类型：</span>
              <span class="memory-meta-value">${escapeHtml(formatMemoryType(type))}</span>
            </div>
            <div class="memory-meta-item">
              <span class="memory-meta-label">时间：</span>
              <span class="memory-meta-value">${escapeHtml(timestamp || '--')}</span>
            </div>
            <div class="memory-meta-item">
              <span class="memory-meta-label">重要度：</span>
              <span class="memory-meta-value">${importancePct}%</span>
            </div>
            <div class="memory-meta-item">
              <span class="memory-meta-label">来源：</span>
              <span class="memory-meta-value">${escapeHtml(sourceLabel || '--')}</span>
            </div>
          </div>
          ${entities.length > 0 ? `
            <div class="memory-entities">
              <span class="memory-meta-label" style="align-self:center;">关联实体：</span>
              ${entities.map(e => `<span class="memory-entity-tag">${escapeHtml(e)}</span>`).join('')}
            </div>` : ''}
        </div>
      </div>
    `;
  }).join('');
}

// ============================================
// 语音唤醒（KWS）WebSocket 集成
// ============================================

const WAKE_WS_URL = `ws://${location.hostname}:8001/ws/wake`;
let wakeWs = null;
let wakeWsReconnectTimer = null;
let wakeWsHeartbeatTimer = null;
let wakeStarted = false;          // 是否已启动唤醒检测
let wakeProcessingActive = false; // 当前是否在处理唤醒流程（避免与手动发送冲突）

const wakeDotEl = document.getElementById('wakeDot');
const wakeTextEl = document.getElementById('wakeText');

// 状态 -> UI 映射
const WAKE_STATUS_MAP = {
  listening:   { dot: 'listening', text: '监听中' },
  waked:       { dot: 'waked',     text: '已唤醒' },
  recording_command: { dot: 'recording', text: '录音中' },
  recognizing: { dot: 'recording', text: '识别中' },
  command_recognized: { dot: 'recording', text: '识别完成' },
  thinking:    { dot: 'thinking',  text: '思考中' },
  speaking:    { dot: 'speaking',  text: '说话中' },
  idle:        { dot: '',          text: '已就绪' },
  paused:      { dot: '',          text: '已暂停' },
  stopped:     { dot: '',          text: '语音唤醒' },
  command_empty: { dot: 'listening', text: '监听中' },
  error:       { dot: '',          text: '错误' },
};

function updateWakeUI(status, data) {
  const mapping = WAKE_STATUS_MAP[status] || { dot: '', text: status || '未知' };
  // 清除所有状态类
  if (wakeDotEl) {
    wakeDotEl.className = 'wake-dot';
    if (mapping.dot) {
      wakeDotEl.classList.add(mapping.dot);
    }
  }
  if (wakeTextEl) wakeTextEl.textContent = mapping.text;

  // 处理状态标记
  if (['recording_command', 'recognizing', 'command_recognized',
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
    console.warn('[Wake WS] 连接失败:', e.message);
    scheduleReconnectWakeWs();
    return;
  }

  wakeWs.onopen = () => {
    console.log('[Wake WS] 已连接');
    startWakeHeartbeat();
    // 连接建立后查询一次状态
    fetch(`${BACKEND_URL}/wake_word/status`, { headers: apiHeaders() })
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
      // 初始状态推送
      const d = msg.data || {};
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
      // 心跳响应，忽略
    }
  };

  wakeWs.onerror = (e) => {
    console.warn('[Wake WS] 错误');
  };

  wakeWs.onclose = () => {
    console.log('[Wake WS] 已断开');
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

  // 状态 UI 更新
  updateWakeUI(status, data);

  // 在聊天区域显示对应内容
  if (status === 'command_recognized' && data.command_text) {
    // 显示用户命令
    addMessage(data.command_text, 'user');
  } else if (status === 'reply' && data.reply_text) {
    // 显示机器人回复（含思考过程）
    addBotMessage(data.reply_text, data.thinking || '');
  } else if (status === 'error' && data.message) {
    // 错误提示
    addMessage('⚠️ ' + data.message, 'system');
  }
}

// 启动/停止唤醒检测（点击切换）
async function toggleWakeWord() {
  if (wakeProcessingActive) {
    // 处理中不允许关闭
    return;
  }
  if (!wakeStarted) {
    // 启动
    try {
      const res = await fetch(`${BACKEND_URL}/wake_word/start`, { method: 'POST', headers: apiHeaders() });
      const data = await res.json();
      if (data.started) {
        wakeStarted = true;
        updateWakeUI(data.status?.status || 'listening', data.status || {});
      } else {
        addMessage('⚠️ 语音唤醒启动失败', 'system');
      }
    } catch (e) {
      addMessage('⚠️ 语音唤醒启动失败: ' + e.message, 'system');
    }
  } else {
    // 停止
    try {
      const res = await fetch(`${BACKEND_URL}/wake_word/stop`, { method: 'POST', headers: apiHeaders() });
      const data = await res.json();
      if (data.stopped) {
        wakeStarted = false;
        updateWakeUI('stopped', data.status || {});
      }
    } catch (e) {
      console.warn('[Wake] 停止失败:', e.message);
    }
  }
}

// 暴露给 onclick
window.toggleWakeWord = toggleWakeWord;

// ============================================
// Token 生成速度（实时指标 0.25s 轮询）
// ============================================

let lastTokenSpeedData = null;
let tokenModalOpen = false;
// 折线图历史数据
let tokenSpeedHistory = [];
const MAX_SPEED_HISTORY = 80; // 20s @ 0.25s
// 模型颜色调色板
const MODEL_CHART_COLORS = [
  '#3b82f6', '#10b981', '#f59e0b', '#ef4444',
  '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16',
];
// 缓存上次模型列表，避免每次都重建 DOM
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
    // 每次都更新折线图历史
    pushSpeedHistory(data);
    if (tokenModalOpen) {
      renderTokenSpeedModal(data);
    }
  } catch (e) {
    // 静默失败
  }
}

function updateTokenSpeedButton(data) {
  const g = data.global || {};
  // 以 active_streams 为准判断是否正在生成，避免生成结束后仍显示历史窗口速度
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

  // tooltip 仍保留最近一次窗口速度，方便查看
  tokenSpeedBtnEl.title = `窗口速度 ${(g.current_speed_total || 0).toFixed(1)} tok/s · 平均 ${(g.avg_speed || 0).toFixed(1)} tok/s · 活跃流 ${g.active_streams || 0}`;
}

// ---- 折线图历史数据 ----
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

// ---- 折线图绘制 ----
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
    ctx.fillText('等待数据...', w / 2, h / 2);
    return;
  }

  // 计算 Y 轴最大值
  let maxSpeed = 0.1;
  for (const pt of tokenSpeedHistory) {
    if (pt.global > maxSpeed) maxSpeed = pt.global;
    for (const m in pt.models) {
      if (pt.models[m] > maxSpeed) maxSpeed = pt.models[m];
    }
  }
  maxSpeed = Math.ceil(maxSpeed * 1.2);

  // 布局参数
  const padL = 35, padR = 10, padT = 10, padB = 28;
  const chartW = w - padL - padR;
  const chartH = h - padT - padB;

  // 网格线
  ctx.strokeStyle = '#e5e7eb';
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const y = padT + (chartH * i / 4);
    ctx.beginPath();
    ctx.moveTo(padL, y);
    ctx.lineTo(w - padR, y);
    ctx.stroke();
  }

  // Y 轴标签
  ctx.fillStyle = '#9ca3af';
  ctx.font = '10px sans-serif';
  ctx.textAlign = 'right';
  for (let i = 0; i <= 4; i++) {
    const y = padT + (chartH * i / 4);
    const val = maxSpeed * (4 - i) / 4;
    ctx.fillText(val.toFixed(1), padL - 5, y + 3);
  }

  // X 轴标签
  ctx.textAlign = 'center';
  ctx.fillText('-20s', padL, h - 8);
  ctx.fillText('-10s', padL + chartW / 2, h - 8);
  ctx.fillText('现在', w - padR, h - 8);

  // 收集所有模型名
  const modelNames = new Set();
  for (const pt of tokenSpeedHistory) {
    for (const m in pt.models) modelNames.add(m);
  }

  // 绘制各模型线
  let colorIdx = 0;
  for (const m of modelNames) {
    const color = MODEL_CHART_COLORS[colorIdx % MODEL_CHART_COLORS.length];
    drawSpeedLine(ctx, m, color, 1.5, padL, padT, chartW, chartH, maxSpeed);
    colorIdx++;
  }

  // 绘制全局线（最粗，最后画）
  drawSpeedLine(ctx, '__global__', '#111827', 2.5, padL, padT, chartW, chartH, maxSpeed);

  // 图例
  let legendX = padL;
  const legendY = h - 4;
  ctx.font = '10px sans-serif';
  ctx.textAlign = 'left';

  // 全局
  ctx.fillStyle = '#111827';
  ctx.fillRect(legendX, legendY - 9, 14, 2);
  ctx.fillText('全局', legendX + 18, legendY);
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
    if (legendX > w - 60) break; // 防止溢出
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

  // 全局卡片
  const speed = g.current_speed_wall || 0;
  const speedEl = document.getElementById('tokenGlobalSpeed');
  speedEl.innerHTML = `${speed.toFixed(2)} <span class="token-global-unit">tok/s</span>`;
  speedEl.className = 'token-global-value ' + (g.any_active ? 'active' : 'idle');

  // 全局平均速度
  const avgSpeed = g.avg_speed || 0;
  document.getElementById('tokenGlobalAvgSpeed').innerHTML =
    `${avgSpeed.toFixed(2)} <span class="token-global-unit">tok/s</span>`;

  // 平均输入速度
  const inputSpeed = g.avg_input_speed || 0;
  document.getElementById('tokenGlobalInputSpeed').innerHTML =
    `${inputSpeed.toFixed(2)} <span class="token-global-unit">tok/s</span>`;

  // 状态
  const statusEl = document.getElementById('tokenGlobalStatus');
  statusEl.textContent = g.any_active ? '运行中' : '空闲';
  statusEl.className = 'token-global-value ' + (g.any_active ? 'active' : 'idle');

  // 活跃流数
  document.getElementById('tokenGlobalActiveStreams').textContent = g.active_streams || 0;

  // 其他统计
  document.getElementById('tokenGlobalCalls').textContent = g.total_calls || 0;
  document.getElementById('tokenGlobalTokens').textContent = (g.total_completion_tokens || 0).toLocaleString();
  document.getElementById('tokenGlobalPromptTokens').textContent = (g.total_prompt_tokens || 0).toLocaleString();
  document.getElementById('tokenGlobalElapsed').innerHTML =
    `${(g.total_elapsed_sec || 0).toFixed(1)} <span class="token-global-unit">秒</span>`;

  // 各模型列表（仅当模型集合变化时重建 DOM，否则只更新数值）
  const modelNames = Object.keys(models);
  const listEl = document.getElementById('tokenModelsList');
  if (modelNames.length === 0) {
    if (_lastModelKeys !== null) {
      listEl.innerHTML = '<div style="text-align:center; color:#888; padding:20px;">暂无数据，发送消息后开始统计</div>';
      _lastModelKeys = null;
    }
  } else {
    modelNames.sort((a, b) => (models[b].last_call_ts || 0) - (models[a].last_call_ts || 0));
    const key = modelNames.join(',');
    if (key !== _lastModelKeys) {
      // 重建 DOM
      let html = '';
      for (const name of modelNames) {
        html += `
          <div class="token-model-item" id="tmi_${escapeHtml(name)}">
            <div class="token-model-header">
              <span class="token-model-name">${escapeHtml(name)}</span>
              <span class="token-model-status"></span>
            </div>
            <div class="token-model-stats">
              <div class="token-model-stat"><span class="token-model-stat-label">实时速度</span><span class="token-model-stat-value v-cur"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">平均速度</span><span class="token-model-stat-value v-avg"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">平均输入速度</span><span class="token-model-stat-value v-inavg"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">调用次数</span><span class="token-model-stat-value v-calls"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">生成 Token</span><span class="token-model-stat-value v-comp"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">输入 Token</span><span class="token-model-stat-value v-prompt"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">总耗时</span><span class="token-model-stat-value v-elapsed"></span></div>
              <div class="token-model-stat"><span class="token-model-stat-label">最近调用</span><span class="token-model-stat-value v-last"></span></div>
            </div>
          </div>
        `;
      }
      listEl.innerHTML = html;
      _lastModelKeys = key;
    }
    // 更新数值
    for (const name of modelNames) {
      const m = models[name];
      const item = document.getElementById('tmi_' + name);
      if (!item) continue;
      // 状态
      const stEl = item.querySelector('.token-model-status');
      if (m.is_streaming) {
        item.classList.add('active');
        stEl.className = 'token-model-status active';
        stEl.textContent = '流式中';
      } else if (m.is_idle) {
        item.classList.remove('active');
        stEl.className = 'token-model-status idle';
        stEl.textContent = '空闲';
      } else {
        item.classList.add('active');
        stEl.className = 'token-model-status active';
        stEl.textContent = '运行中';
      }
      // 数值
      const cur = m.current_speed || 0;
      const avg = m.avg_speed || 0;
      const inAvg = m.avg_input_speed || 0;
      item.querySelector('.v-cur').textContent = cur.toFixed(2) + ' tok/s';
      item.querySelector('.v-avg').textContent = avg.toFixed(2) + ' tok/s';
      item.querySelector('.v-inavg').textContent = inAvg.toFixed(2) + ' tok/s';
      item.querySelector('.v-calls').textContent = m.total_calls || 0;
      item.querySelector('.v-comp').textContent = (m.total_completion_tokens || 0).toLocaleString();
      item.querySelector('.v-prompt').textContent = (m.total_prompt_tokens || 0).toLocaleString();
      item.querySelector('.v-elapsed').textContent = (m.total_elapsed_sec || 0).toFixed(1) + 's';
      item.querySelector('.v-last').textContent = m.last_call_ts ? formatRelativeTime(m.last_call_ts) : '从未';
    }
  }

  // 绘制折线图
  drawTokenSpeedChart();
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
  if (diff < 5) return '刚刚';
  if (diff < 60) return `${Math.floor(diff)}秒前`;
  if (diff < 3600) return `${Math.floor(diff / 60)}分钟前`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}小时前`;
  return `${Math.floor(diff / 86400)}天前`;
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
  if (!confirm('确定要重置所有 Token 速度统计吗？')) return;
  try {
    await fetch(`${BACKEND_URL}/metrics/token_speed/reset`, { method: 'POST', headers: apiHeaders() });
    tokenSpeedHistory = [];
    _lastModelKeys = null;
    await checkTokenSpeed();
  } catch (e) {
    alert('重置失败: ' + e.message);
  }
}

// 暴露给 onclick
window.openTokenSpeedModal = openTokenSpeedModal;
window.closeTokenSpeedModal = closeTokenSpeedModal;
window.resetTokenSpeedStats = resetTokenSpeedStats;
window.removeImage = removeImage;

// ============================================
// 远程模型设置弹窗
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
  // 加载后检测部署状态
  setTimeout(checkDeployStatus, 500);
}

function closeSettingsModal(event) {
  // 点击遮罩关闭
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
    document.getElementById('settingsSaveMsg').textContent = '加载设置失败: ' + e.message;
    document.getElementById('settingsSaveMsg').className = 'settings-save-msg err';
  }
}

function updateSettingsToggleUI() {
  const toggle = document.getElementById('settingsEnabledToggle');
  const label = document.getElementById('settingsToggleLabel');
  if (settingsEnabled) {
    toggle.classList.add('on');
    label.textContent = '已启用远程模型（连不上时自动回退本地）';
  } else {
    toggle.classList.remove('on');
    label.textContent = '已禁用远程模型（仅使用本地 LM Studio）';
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
    label.textContent = '启用 thinking（输出思考过程）';
  } else {
    toggle.classList.remove('on');
    label.textContent = '禁用 thinking';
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
      text.textContent = `远程已禁用 · 本地: ${data.local_model}`;
      badge.textContent = '本地';
      badge.className = 'settings-status-badge local';
    } else if (data.remote_available && data.active_backend === 'remote') {
      dot.classList.add('remote');
      text.textContent = `远程连接正常 · ${data.remote_host}:${data.remote_port} · ${data.remote_model}`;
      badge.textContent = '远程';
      badge.className = 'settings-status-badge remote';
    } else {
      dot.classList.add('local');
      text.textContent = `远程不可用，使用本地 · ${data.local_model}（目标: ${data.remote_host}:${data.remote_port}）`;
      badge.textContent = '回退本地';
      badge.className = 'settings-status-badge local';
    }
  } catch (e) {
    // 后端可能未响应，静默处理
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
  msg.textContent = '保存中...';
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
      msg.textContent = '已保存 · 远程模型可用';
      msg.className = 'settings-save-msg ok';
    } else {
      msg.textContent = '已保存 · 远程不可用，已回退本地';
      msg.className = 'settings-save-msg err';
    }
    // 刷新状态显示
    await updateSettingsStatus();
  } catch (e) {
    msg.textContent = '保存失败: ' + e.message;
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
  btn.textContent = '测试中...';
  msg.textContent = '';
  msg.className = 'settings-save-msg';
  try {
    // 先保存当前输入的配置，再触发健康检查
    await saveSettingsQuiet();
    // 直接调用 backend_status，触发后端的健康检查（_get_active_client_and_model 会尝试重连）
    // 但 backend_status 只读不触发重试，所以用一个专用测试端点更合适
    // 这里通过让后端重新初始化远程客户端来触发健康检查
    const host = document.getElementById('settingsHost').value.trim();
    const port = parseInt(document.getElementById('settingsPort').value) || 9000;
    const t0 = Date.now();
    // 尝试直接访问远程 /v1/models（前端跨域可能失败，作为备用提示）
    try {
      const res = await fetch(`http://${host}:${port}/v1/models`, { method: 'GET' });
      if (res.ok) {
        const data = await res.json();
        const elapsed = ((Date.now() - t0) / 1000).toFixed(2);
        const count = (data.data || []).length;
        msg.textContent = `连接成功 · ${count} 个模型可用 · ${elapsed}s`;
        msg.className = 'settings-save-msg ok';
        // 刷新后端状态
        await updateSettingsStatus();
        btn.textContent = originalText;
        return;
      }
      msg.textContent = `服务器响应 ${res.status} ${res.statusText}`;
      msg.className = 'settings-save-msg err';
    } catch (fetchErr) {
      // 前端跨域 / 网络失败，回退到后端状态判断
      await updateSettingsStatus();
      msg.textContent = `前端直连失败（可能跨域）· 后端状态见上方`;
      msg.className = 'settings-save-msg err';
    }
  } catch (e) {
    msg.textContent = '测试失败: ' + e.message;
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
    // 静默
  }
}

// 暴露给 onclick
window.openSettingsModal = openSettingsModal;
window.closeSettingsModal = closeSettingsModal;
window.toggleSettingsEnabled = toggleSettingsEnabled;
window.toggleSettingsThinking = toggleSettingsThinking;
window.saveSettings = saveSettings;
window.testRemoteConnection = testRemoteConnection;

// ============================================
// 服务器后端部署（一键部署 + SSE 进度）
// ============================================

let deployEventSource = null;
let deployChecking = false;

async function checkDeployStatus() {
  // 检测服务器后端部署状态
  const iconBackend = document.getElementById('deployIconBackend');
  const textBackend = document.getElementById('deployTextBackend');
  const iconCode = document.getElementById('deployIconCode');
  const textCode = document.getElementById('deployTextCode');
  const iconVllm = document.getElementById('deployIconVllm');
  const textVllm = document.getElementById('deployTextVllm');
  const iconModels = document.getElementById('deployIconModels');
  const textModels = document.getElementById('deployTextModels');
  const deployBtn = document.getElementById('deployBtn');

  // 重置为 loading
  [iconBackend, iconCode, iconVllm, iconModels].forEach(el => {
    el.className = 'deploy-status-icon loading';
    el.textContent = '...';
  });

  const host = document.getElementById('settingsHost').value.trim() || 'XXX.XX.XX.XX';

  try {
    const res = await fetch(`${BACKEND_URL}/deploy/status?host=${encodeURIComponent(host)}`);
    const data = await res.json();

    if (data.error) {
      textBackend.textContent = 'SSH 不可达';
      iconBackend.className = 'deploy-status-icon no';
      iconBackend.textContent = '✕';
      textCode.textContent = '无法检测';
      textVllm.textContent = '无法检测';
      textModels.textContent = '无法检测';
      [iconCode, iconVllm, iconModels].forEach(el => {
        el.className = 'deploy-status-icon no';
        el.textContent = '✕';
      });
      deployBtn.disabled = true;
      deployBtn.textContent = 'SSH 不可达，无法部署';
      return;
    }

    // 后端运行状态
    if (data.deployed) {
      iconBackend.className = 'deploy-status-icon ok';
      iconBackend.textContent = '✓';
      textBackend.textContent = '后端运行中';
    } else {
      iconBackend.className = 'deploy-status-icon no';
      iconBackend.textContent = '✕';
      textBackend.textContent = '后端未运行';
    }

    // 代码
    if (data.code_exists) {
      iconCode.className = 'deploy-status-icon ok';
      iconCode.textContent = '✓';
      textCode.textContent = '代码已上传';
    } else {
      iconCode.className = 'deploy-status-icon no';
      iconCode.textContent = '✕';
      textCode.textContent = '代码未上传';
    }

    // LM Studio
    if (data.lmstudio_installed) {
      iconVllm.className = 'deploy-status-icon ok';
      iconVllm.textContent = '✓';
      textVllm.textContent = 'LM Studio 已安装';
    } else {
      iconVllm.className = 'deploy-status-icon no';
      iconVllm.textContent = '✕';
      textVllm.textContent = 'LM Studio 未安装';
    }

    // 模型文件
    const qwenOk = data.models && data.models['qwen3.6'];
    const uitarsOk = data.models && data.models['ui-tars'];
    if (qwenOk && uitarsOk) {
      iconModels.className = 'deploy-status-icon ok';
      iconModels.textContent = '✓';
      textModels.textContent = '模型完整（qwen3.6 + UI-TARS）';
    } else if (qwenOk) {
      iconModels.className = 'deploy-status-icon ok';
      iconModels.textContent = '!';
      textModels.textContent = 'qwen3.6 已上传，UI-TARS 缺失';
    } else {
      iconModels.className = 'deploy-status-icon no';
      iconModels.textContent = '✕';
      textModels.textContent = '模型未上传';
    }

    // 部署按钮
    if (data.deployed) {
      deployBtn.disabled = false;
      deployBtn.textContent = '重新部署（更新后端和模型）';
    } else if (data.ready_to_deploy) {
      deployBtn.disabled = false;
      deployBtn.textContent = '一键部署后端（含模型文件，并行上传）';
    } else {
      deployBtn.disabled = true;
      deployBtn.textContent = 'SSH 不可达，无法部署';
    }
  } catch (e) {
    textBackend.textContent = '检测失败: ' + e.message;
    iconBackend.className = 'deploy-status-icon no';
    iconBackend.textContent = '✕';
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
  deployBtn.textContent = '部署中...';
  progressContainer.classList.add('show');
  progressFill.className = 'deploy-progress-fill';
  progressFill.style.width = '0%';
  progressText.textContent = '正在启动部署...';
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
    // 启动部署
    const res = await fetch(`${BACKEND_URL}/deploy/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ host: host, api_key: apiKey, max_workers: 16, chunk_size: 100 })
    });
    const data = await res.json();
    if (data.error) throw new Error(data.error);

    const deployId = data.deploy_id;
    appendLog(`部署已启动 (ID: ${deployId})`, 'stage');

    // SSE 获取进度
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
        progressText.textContent = '部署完成！';
        deployBtn.disabled = false;
        deployBtn.textContent = '重新部署';
        deployEventSource.close();
        deployEventSource = null;
        // 刷新状态
        setTimeout(checkDeployStatus, 2000);
      } else if (d.status === 'error') {
        progressFill.classList.add('error');
        deployBtn.disabled = false;
        deployBtn.textContent = '重试部署';
        deployEventSource.close();
        deployEventSource = null;
      }
    };

    deployEventSource.onerror = () => {
      appendLog('连接中断', 'error');
      deployBtn.disabled = false;
      deployBtn.textContent = '重试部署';
      deployEventSource.close();
      deployEventSource = null;
    };

  } catch (e) {
    appendLog('启动部署失败: ' + e.message, 'error');
    progressFill.classList.add('error');
    deployBtn.disabled = false;
    deployBtn.textContent = '重试部署';
  }
}

// 暴露部署函数
window.startDeploy = startDeploy;
window.checkDeployStatus = checkDeployStatus;

// ---- 本地 skill 文件自动同步到服务器 ----
// chatWindow 启用了 nodeIntegration，可直接使用 Node.js 的 fs/path 模块读取本地 skill 文件
// 每次启动聊天窗口时自动同步 legacy/skill/*.md → 服务器 data/prompts/skill/
// 同时上传 IDENTITY.md / NOTES.md 内容到服务器并刷新系统提示词缓存
let _nodeFs = null;
let _nodePath = null;
try {
  _nodeFs = require('fs');
  _nodePath = require('path');
} catch (e) {
  console.warn('[SkillSync] Node.js fs/path 模块不可用，跳过 skill 自动同步（可能在浏览器环境中）');
}

// 计算本地 skill 目录的绝对路径（相对于 chat.js 所在目录的 skill/ 文件夹）
function _getLocalSkillDir() {
  if (!_nodePath) return null;
  // chat.js 位于 legacy/ 根目录，skill 文件夹在 legacy/skill/
  // 使用 __dirname（Electron 环境下可用）或当前文档路径作为基准
  let baseDir = '.';
  try {
    if (typeof __dirname !== 'undefined') {
      baseDir = __dirname;
    } else if (window.location && window.location.pathname) {
      baseDir = decodeURIComponent(window.location.pathname).replace(/\/[^/]*$/, '');
    }
  } catch (e) { /* 使用默认 '.' */ }
  return _nodePath.resolve(baseDir, 'skill');
}

// 计算本地 IDENTITY.md / NOTES.md 的绝对路径
function _getLocalPromptsDir() {
  if (!_nodePath) return null;
  let baseDir = '.';
  try {
    if (typeof __dirname !== 'undefined') {
      baseDir = __dirname;
    } else if (window.location && window.location.pathname) {
      baseDir = decodeURIComponent(window.location.pathname).replace(/\/[^/]*$/, '');
    }
  } catch (e) { /* 使用默认 '.' */ }
  return _nodePath.resolve(baseDir);
}

/**
 * 读取本地 skill 目录下所有 .md 文件，并上传到服务器
 * @param {Object} opts - { alsoSyncPrompts: 是否同时同步 IDENTITY.md/NOTES.md }
 * @returns {Promise<{uploaded:number, skipped:number, deleted:number, total:number}>}
 */
async function syncLocalSkillsToServer(opts = {}) {
  if (!_nodeFs || !_nodePath) {
    console.warn('[SkillSync] fs/path 不可用，跳过同步');
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, skipped_sync: true };
  }
  const skillDir = _getLocalSkillDir();
  if (!skillDir || !_nodeFs.existsSync(skillDir)) {
    console.warn('[SkillSync] 本地 skill 目录不存在:', skillDir);
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, error: 'skill dir not found' };
  }

  // 收集本地所有 .md 文件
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
        console.warn(`[SkillSync] 读取失败: ${f}, ${e.message}`);
      }
    }
  } catch (e) {
    console.error('[SkillSync] 读取 skill 目录失败:', e.message);
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, error: e.message };
  }

  if (skills.length === 0) {
    console.warn('[SkillSync] 本地 skill 目录为空，跳过同步');
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, empty: true };
  }

  console.log(`[SkillSync] 开始同步 ${skills.length} 个 skill 文件到服务器...`);

  // 上传 skill 文件到服务器
  try {
    const res = await fetch(`${BACKEND_URL}/prompts/skills/sync`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...apiHeaders(),
      },
      body: JSON.stringify({
        skills: skills,
        replace_all: true,  // 删除服务器上本地没有的 skill 文件，保持完全同步
      }),
    });
    if (!res.ok) {
      const errText = await res.text().catch(() => '');
      console.error(`[SkillSync] 服务器返回错误: HTTP ${res.status}`, errText);
      return { uploaded: 0, skipped: 0, deleted: 0, total: 0, error: `HTTP ${res.status}` };
    }
    const data = await res.json();
    console.log(
      `[SkillSync] 同步完成: 上传=${data.uploaded}, 跳过=${data.skipped}, ` +
      `删除=${data.deleted}, 服务器总数=${data.total}, 耗时≈${data.message}`
    );

    // 同时同步 IDENTITY.md / NOTES.md（如果存在且 opts.alsoSyncPrompts !== false）
    if (opts.alsoSyncPrompts !== false) {
      await _syncLocalPromptsToServer();
    }

    return data;
  } catch (e) {
    console.error('[SkillSync] 同步失败:', e.message);
    return { uploaded: 0, skipped: 0, deleted: 0, total: 0, error: e.message };
  }
}

/**
 * 同步本地 IDENTITY.md / NOTES.md 内容到服务器，并触发服务器重新加载系统提示词
 * 服务器端没有专门接收 IDENTITY/NOTES 文件内容的端点（这两个文件由 deploy.py 上传），
 * 所以这里只在客户端检测到内容变化时调用 /prompts/reload 让服务器刷新缓存。
 */
async function _syncLocalPromptsToServer() {
  try {
    const res = await fetch(`${BACKEND_URL}/prompts/reload`, {
      method: 'POST',
      headers: { ...apiHeaders() },
    });
    if (res.ok) {
      const data = await res.json();
      console.log(`[SkillSync] 服务器系统提示词已刷新: 长度=${data.prompt_length}字`);
    } else {
      console.warn(`[SkillSync] 服务器提示词刷新失败: HTTP ${res.status}`);
    }
  } catch (e) {
    console.warn('[SkillSync] 服务器提示词刷新异常:', e.message);
  }
}

// 暴露给外部调用（用于调试或手动触发）
window.syncLocalSkillsToServer = syncLocalSkillsToServer;

// ---- 初始化 ----
loadHistory();
// 启动时自动同步本地 skill 文件到服务器（异步执行，不阻塞其他初始化）
syncLocalSkillsToServer().catch(e => {
  console.warn('[SkillSync] 启动同步失败:', e.message);
});
checkMcpStatus();
checkContextUsage();
checkLongTermMemory();
checkTokenSpeed();
updateServerStatusIndicator();
setInterval(checkMcpStatus, 5000);
setInterval(checkContextUsage, 3000);
// 长期记忆变化频率较低，每 15 秒刷新一次即可
setInterval(checkLongTermMemory, 15000);
// Token 速度 0.25 秒刷新一次（实时更新）
setInterval(checkTokenSpeed, 250);
// 服务器状态指示器：每 10 秒刷新一次
setInterval(updateServerStatusIndicator, 10000);
// 语音唤醒 WebSocket 连接
connectWakeWs();

// ---- 服务器状态指示器（顶部状态栏）----
// 调用 /settings/backend_status 检查服务器连接状态，
// 服务器不可达时显示降级提示。该指示器仅作 UI 显示，不影响现有任何功能。
async function updateServerStatusIndicator() {
  const dot = document.getElementById('serverDot');
  const text = document.getElementById('serverText');
  if (!dot || !text) return;
  try {
    const res = await fetch(`${BACKEND_URL}/settings/backend_status`, { cache: 'no-store', headers: apiHeaders() });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    if (!data.remote_enabled) {
      // 远程已禁用：黄色（本地模式）
      dot.className = 'status-dot init';
      text.textContent = `本地模式 · ${data.local_model || '本地模型'}`;
    } else if (data.remote_available && data.active_backend === 'remote') {
      // 远程连接正常：绿色
      dot.className = 'status-dot ok';
      text.textContent = `服务器在线 · ${data.remote_host || ''}:${data.remote_port || ''}`;
    } else {
      // 远程不可用：红色（已降级到本地）
      dot.className = 'status-dot error';
      text.textContent = `服务器不可达 · 降级本地`;
    }
  } catch (e) {
    // 后端未响应：红色 + 降级提示
    dot.className = 'status-dot error';
    text.textContent = '后端未响应 · 降级运行';
  }
}
window.updateServerStatusIndicator = updateServerStatusIndicator;

// ============================================
// 任务编排（定时任务/待办任务）
// ============================================

let taskEventSource = null;      // SSE 连接
let taskModalOpen = false;       // Modal 是否打开
let lastTaskCount = { active: 0, total: 0 };  // 上次任务计数

// ---- 任务按钮计数更新 ----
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

    // 有活跃任务时高亮按钮
    if (active > 0) {
      btnEl.classList.add('has-tasks');
    } else {
      btnEl.classList.remove('has-tasks');
    }

    lastTaskCount = { active, total: data.total || 0 };
  } catch (e) {
    console.warn('[Tasks] 获取任务计数失败:', e);
  }
}

// ---- 打开/关闭任务 Modal ----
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

// ---- 加载任务列表 ----
async function loadTaskList() {
  const listEl = document.getElementById('taskList');
  const summaryEl = document.getElementById('taskSummary');
  if (!listEl) return;

  listEl.innerHTML = '<div class="task-empty">加载中...</div>';

  try {
    const res = await fetch(`${BACKEND_URL}/tasks?limit=50`, {
      cache: 'no-store',
      headers: apiHeaders(),
    });
    if (!res.ok) {
      listEl.innerHTML = `<div class="task-empty">加载失败（HTTP ${res.status}）</div>`;
      return;
    }
    const data = await res.json();
    renderTaskSummary(data.tasks || []);
    renderTaskList(data.tasks || []);
  } catch (e) {
    listEl.innerHTML = `<div class="task-empty">加载失败: ${e.message}</div>`;
  }
}

// ---- 渲染任务摘要 ----
function renderTaskSummary(tasks) {
  const summaryEl = document.getElementById('taskSummary');
  if (!summaryEl) return;

  const counts = { pending: 0, running: 0, succeeded: 0, failed: 0, cancelled: 0 };
  tasks.forEach(t => { if (counts[t.status] !== undefined) counts[t.status]++; });

  const labels = {
    pending: '待执行',
    running: '执行中',
    succeeded: '已完成',
    failed: '失败',
    cancelled: '已取消',
  };

  summaryEl.innerHTML = Object.entries(counts).map(([key, val]) => `
    <div class="task-summary-item">
      <div class="task-summary-label">${labels[key]}</div>
      <div class="task-summary-value">${val}</div>
    </div>
  `).join('');
}

// ---- 渲染任务列表 ----
function renderTaskList(tasks) {
  const listEl = document.getElementById('taskList');
  if (!listEl) return;

  if (!tasks.length) {
    listEl.innerHTML = '<div class="task-empty">暂无任务</div>';
    return;
  }

  // 按计划时间排序（最近的在前）
  tasks.sort((a, b) => (b.scheduled_at || 0) - (a.scheduled_at || 0));

  const statusLabels = {
    pending: '待执行',
    running: '执行中',
    succeeded: '已完成',
    failed: '失败',
    cancelled: '已取消',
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
      ? `<button class="task-cancel-btn" onclick="cancelTask('${t.task_id}')">取消</button>`
      : '';

    return `
      <div class="task-card">
        <div class="task-card-header">
          <div class="task-card-title">${escapeHtml(title)}</div>
          <span class="task-status-badge ${t.status}">${statusLabels[t.status] || t.status}</span>
        </div>
        <div class="task-card-time">计划时间: ${scheduledTime}</div>
        <div class="task-card-content">${escapeHtml(t.content || '')}</div>
        ${resultHtml}
        ${errorHtml}
        <div class="task-card-actions">${cancelBtn}</div>
      </div>
    `;
  }).join('');
}

// ---- 取消任务 ----
async function cancelTask(taskId) {
  if (!confirm('确定要取消这个任务吗？')) return;
  try {
    const res = await fetch(`${BACKEND_URL}/tasks/${taskId}/cancel`, {
      method: 'POST',
      headers: apiHeaders(),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      alert('取消失败: ' + (err.detail || `HTTP ${res.status}`));
      return;
    }
    // 刷新列表
    loadTaskList();
    updateTaskCount();
  } catch (e) {
    alert('取消失败: ' + e.message);
  }
}

// ---- HTML 转义 ----
function escapeHtml(text) {
  if (!text) return '';
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// ---- SSE 监听任务事件 ----
function connectTaskEvents() {
  if (taskEventSource) {
    try { taskEventSource.close(); } catch (e) {}
  }
  try {
    const url = `${BACKEND_URL}/tasks/events`;
    // EventSource 不支持自定义 header，通过 query 参数传递 device_id
    taskEventSource = new EventSource(url);

    taskEventSource.onmessage = function(event) {
      try {
        const data = JSON.parse(event.data);
        handleTaskEvent(data);
      } catch (e) {
        console.warn('[Tasks] SSE 解析失败:', e);
      }
    };

    taskEventSource.onerror = function() {
      console.warn('[Tasks] SSE 连接断开，5秒后重连...');
      try { taskEventSource.close(); } catch (e) {}
      taskEventSource = null;
      setTimeout(connectTaskEvents, 5000);
    };
  } catch (e) {
    console.warn('[Tasks] SSE 连接失败:', e);
    setTimeout(connectTaskEvents, 10000);
  }
}

// ---- 处理任务事件 ----
function handleTaskEvent(data) {
  if (data.type === 'task_update') {
    // 任务状态变化
    updateTaskCount();
    if (taskModalOpen) {
      loadTaskList();
    }
  } else if (data.type === 'task_result') {
    // 任务执行完成，结果推送
    updateTaskCount();
    if (taskModalOpen) {
      loadTaskList();
    }
    // 在聊天界面显示任务结果
    if (data.result) {
      showTaskResultInChat(data);
    }
  }
}

// ---- 在聊天界面显示任务执行结果 ----
function showTaskResultInChat(data) {
  const chatArea = document.getElementById('chatArea');
  if (!chatArea) return;

  const title = data.title || '定时任务';
  const time = data.scheduled_at
    ? formatLocalDateTime(new Date(data.scheduled_at))
    : '';
  const success = data.success !== false;
  const icon = success ? '✅' : '❌';

  // 1. 灰色小字系统提示（类似"记忆已清空"），标记 task-reminder 以便清空记忆时一并清除
  const systemDiv = document.createElement('div');
  systemDiv.className = 'msg msg-system task-reminder';
  systemDiv.textContent = `${icon} 定时任务「${title}」已执行${time ? ' · ' + time : ''}`;

  const typing = document.getElementById('typing');
  if (typing) {
    chatArea.insertBefore(systemDiv, typing);
  } else {
    chatArea.appendChild(systemDiv);
  }

  // 2. 将模型执行输出以普通聊天消息形式展示
  //    优先使用 timeline（包含思考+工具调用+回复，与主对话格式一致）
  if (data.timeline && data.timeline.length > 0) {
    addBotMessageFromTimeline(data.timeline, success ? null : (data.error || '任务执行失败'));
  } else if (data.result) {
    // 降级：无 timeline 时只展示纯文本结果
    const resultText = String(data.result).slice(0, 4000);
    addBotMessage(resultText, '');
  }

  chatArea.scrollTop = chatArea.scrollHeight;
}

// ---- 初始化 ----
function initTaskSystem() {
  // 初始加载计数
  updateTaskCount();
  // 连接 SSE
  connectTaskEvents();
  // 每 30 秒刷新一次计数（兜底）
  setInterval(updateTaskCount, 30000);
}

// ---- 下载聊天记录为 Markdown ----
async function downloadChatHistory() {
  try {
    const res = await fetch(`${BACKEND_URL}/chat/history`, { headers: apiHeaders() });
    if (!res.ok) throw new Error(`获取历史记录失败: HTTP ${res.status}`);
    const data = await res.json();
    const history = data.messages || data.history || [];
    if (history.length === 0) {
      _showDownloadTip('暂无聊天记录可下载');
      return;
    }

    const sortedHistory = history.slice().sort((a, b) => {
      const ta = a.timestamp || a.created_at || 0;
      const tb = b.timestamp || b.created_at || 0;
      return ta - tb;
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
    _showDownloadTip('聊天记录已下载');
  } catch (err) {
    console.error('下载聊天记录失败:', err);
    _showDownloadTip('下载失败: ' + err.message);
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
  lines.push('# 聊天记录');
  lines.push('');
  lines.push(`导出时间：${formatLocalDateTime(new Date())}`);
  lines.push('');

  for (const msg of history) {
    const time = msg.timestamp || msg.created_at || '';
    const timeStr = typeof time === 'number'
      ? formatLocalDateTime(new Date(time * 1000))
      : String(time);

    if (msg.role === 'user') {
      lines.push(`## 用户 [${timeStr}]`);
      lines.push('');
      if (msg.content) lines.push(msg.content);
      if (msg.images && msg.images.length > 0) {
        lines.push('');
        lines.push(`*包含 ${msg.images.length} 张图片*`);
      }
      lines.push('');
    } else if (msg.role === 'assistant') {
      lines.push(`## 助手 [${timeStr}]`);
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
      lines.push(`${indent}### 思考`);
      lines.push('');
      const content = String(item.content || '');
      lines.push(content ? indent + content.split('\n').join('\n' + indent) : indent + '*（空）*');
      lines.push('');
    } else if (item.type === 'tool') {
      lines.push(`${indent}### 工具调用：${item.name || '工具'}`);
      lines.push('');

      lines.push(`${indent}**参数：**`);
      lines.push('');
      lines.push(`${indent}\`\`\`json`);
      const argsStr = JSON.stringify(item.args || {}, null, 2);
      lines.push(indent + argsStr.split('\n').join('\n' + indent));
      lines.push(`${indent}\`\`\``);
      lines.push('');

      if (item.result !== undefined && item.result !== null) {
        lines.push(`${indent}**结果：**`);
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
        lines.push(`${indent}**错误：** ${item.error}`);
        lines.push('');
      }

      const subTimeline = item.sub_timeline || (item.result && item.result.sub_timeline);
      if (subTimeline && subTimeline.length > 0) {
        lines.push(`${indent}**子过程：**`);
        lines.push('');
        renderTimelineToMarkdown(lines, subTimeline, depth + 1);
      }
    } else if (item.type === 'reply') {
      lines.push(`${indent}### 回复`);
      lines.push('');
      const content = String(item.content || '');
      lines.push(content ? indent + content.split('\n').join('\n' + indent) : indent + '*（空）*');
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

// 暴露给 onclick
window.toggleTaskModal = toggleTaskModal;
window.closeTaskModal = closeTaskModal;
window.cancelTask = cancelTask;
window.downloadChatHistory = downloadChatHistory;

// 页面加载完成后初始化
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initTaskSystem);
} else {
  initTaskSystem();
}
