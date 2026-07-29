# 桌面宠物聊天功能修复实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修复桌面宠物聊天界面的5个核心问题，提升用户体验

**Architecture:** 前端使用Electron + Three.js，后端使用FastAPI + Ollama。需要修改前端UI逻辑、添加Markdown渲染、实现流式输出、持久化对话历史。

**Tech Stack:** Electron, Three.js, FastAPI, Ollama, marked.js (Markdown渲染), SSE (流式输出), JSON文件存储 (历史持久化)

---

## 问题清单

1. ✅ 聊天框遮挡角色，默认隐藏，右键菜单打开，显示在角色右侧，可完全关闭
2. ✅ 对话历史持久化，重启后不丢失
3. ✅ Markdown格式正确渲染
4. ✅ 思考过程可折叠展示
5. ✅ 流式输出实现

---

## Task 1: 修复聊天框显示逻辑和位置

**Files:**
- Modify: `index.html` - 调整聊天框CSS样式和位置
- Modify: `renderer.js` - 添加聊天框显示/隐藏控制逻辑
- Modify: `main.js` - 添加右键菜单项

**前端修改:**

### 1.1 修改 index.html 样式

```css
/* 聊天界面 - 默认隐藏，显示在角色右侧 */
#chat-container {
  position: absolute;
  top: 50%;
  left: 420px; /* 角色右侧 */
  transform: translateY(-50%);
  width: 320px;
  max-height: 600px;
  background: rgba(255, 255, 255, 0.98);
  border-radius: 12px;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
  display: none; /* 默认隐藏 */
  flex-direction: column;
  transition: all 0.3s ease;
}

#chat-container.visible {
  display: flex;
}

#chat-container.minimized {
  max-height: 40px;
  overflow: hidden;
}

/* 关闭按钮 */
#chat-close-btn {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 24px;
  height: 24px;
  background: rgba(255, 255, 255, 0.2);
  border: none;
  border-radius: 50%;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  color: white;
  transition: background 0.2s;
}

#chat-close-btn:hover {
  background: rgba(255, 0, 0, 0.3);
}
```

### 1.2 修改 index.html 结构

```html
<!-- 聊天界面 -->
<div id="chat-container">
  <div id="chat-header">
    <span>💬 和Crowl聊天</span>
    <div style="display: flex; gap: 8px;">
      <span id="chat-toggle">▼</span>
      <button id="chat-close-btn">×</button>
    </div>
  </div>
  <div id="chat-messages"></div>
  <div id="chat-input-container">
    <input type="text" id="chat-input" placeholder="输入消息..." />
    <button id="send-btn">发送</button>
  </div>
</div>
```

### 1.3 修改 renderer.js - 添加控制逻辑

```javascript
// 聊天框显示状态
let chatVisible = false;

// 显示聊天框
function showChat() {
  chatContainer.classList.add('visible');
  chatVisible = true;
  chatInput.focus();
}

// 隐藏聊天框
function hideChat() {
  chatContainer.classList.remove('visible');
  chatVisible = false;
}

// 切换聊天框显示
function toggleChat() {
  if (chatVisible) {
    hideChat();
  } else {
    showChat();
  }
}

// 关闭按钮
document.getElementById('chat-close-btn').addEventListener('click', (e) => {
  e.stopPropagation();
  hideChat();
});

// 折叠/展开
chatHeader.addEventListener('click', (e) => {
  if (e.target.id !== 'chat-close-btn') {
    chatContainer.classList.toggle('minimized');
  }
});

// 监听主进程菜单事件
ipcRenderer.on('toggle-chat', () => {
  toggleChat();
});
```

### 1.4 修改 main.js - 添加右键菜单项

```javascript
const menu = Menu.buildFromTemplate([
  {
    label: '打开聊天',
    click: () => {
      win.webContents.send('toggle-chat');
    }
  },
  {
    label: '重置视角',
    click: () => {
      win.webContents.send('context-menu-action', 'reset-view');
    }
  },
  { type: 'separator' },
  {
    label: '关闭',
    click: () => {
      app.quit();
    }
  }
]);
```

### 1.5 测试

```bash
# 重启应用
npm start

# 测试步骤：
# 1. 启动后聊天框应该隐藏
# 2. 右键点击角色，选择"打开聊天"
# 3. 聊天框应该出现在角色右侧
# 4. 点击×按钮应该关闭聊天框
# 5. 再次右键可以重新打开
```

### 1.6 提交

```bash
git add index.html renderer.js main.js
git commit -m "fix: 聊天框默认隐藏，显示在角色右侧，可完全关闭"
```

---

## Task 2: 实现对话历史持久化

**Files:**
- Create: `backend/storage/history_storage.py` - 历史存储模块
- Modify: `backend/llm/ollama_client.py` - 集成历史存储
- Modify: `backend/main.py` - 添加历史管理接口

**后端修改:**

### 2.1 创建 history_storage.py

```python
"""对话历史持久化存储"""
import json
from pathlib import Path
from typing import List, Dict
from datetime import datetime

class HistoryStorage:
    """对话历史存储"""
    
    def __init__(self, storage_path: str = "data/chat_history.json"):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        
    def save_history(self, history: List[Dict[str, str]]):
        """保存对话历史"""
        data = {
            "timestamp": datetime.now().isoformat(),
            "history": history
        }
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def load_history(self) -> List[Dict[str, str]]:
        """加载对话历史"""
        if not self.storage_path.exists():
            return []
        
        try:
            with open(self.storage_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("history", [])
        except Exception as e:
            print(f"加载历史记录失败: {e}")
            return []
    
    def clear_history(self):
        """清空历史"""
        if self.storage_path.exists():
            self.storage_path.unlink()

# 全局实例
history_storage = HistoryStorage()
```

### 2.2 修改 ollama_client.py

```python
from storage.history_storage import history_storage

class OllamaClient:
    def __init__(self):
        self.client = ollama.Client(host=config.ollama.base_url)
        self.model = config.ollama.model
        self.temperature = config.ollama.temperature
        self.max_tokens = config.ollama.max_tokens
        
        # 从文件加载历史
        self.conversation_history = history_storage.load_history()
    
    def chat(self, user_message: str, stream: bool = False) -> Dict[str, str]:
        # ... 现有代码 ...
        
        # 保存历史到文件
        history_storage.save_history(self.conversation_history)
        
        return result
    
    def clear_history(self):
        """清空对话历史"""
        self.conversation_history.clear()
        history_storage.clear_history()
```

### 2.3 修改 main.py - 添加历史管理接口

```python
@app.post("/chat/clear")
async def clear_chat_history():
    """清空对话历史"""
    llm_client.clear_history()
    return {"message": "Chat history cleared"}

@app.get("/chat/history")
async def get_chat_history():
    """获取对话历史"""
    return {"history": llm_client.get_history()}
```

### 2.4 测试

```bash
# 1. 发送几条消息
curl -X POST http://XXX.XX.XX.XX:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"你好"}'

# 2. 检查历史文件
cat backend/data/chat_history.json

# 3. 重启后端服务
# 4. 获取历史，应该保留
curl http://XXX.XX.XX.XX:8001/chat/history

# 5. 清空历史
curl -X POST http://XXX.XX.XX.XX:8001/chat/clear
```

### 2.5 提交

```bash
git add backend/storage/ backend/llm/ollama_client.py backend/main.py
git commit -m "feat: 实现对话历史持久化存储"
```

---

## Task 3: 添加Markdown渲染支持

**Files:**
- Modify: `index.html` - 引入marked.js库
- Modify: `renderer.js` - 使用marked渲染消息

**前端修改:**

### 3.1 修改 index.html - 引入marked.js

```html
<head>
  <!-- 现有代码 -->
  <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
  <style>
    /* 添加Markdown样式 */
    .message pre {
      background: rgba(0, 0, 0, 0.05);
      padding: 8px;
      border-radius: 4px;
      overflow-x: auto;
    }
    
    .message code {
      background: rgba(0, 0, 0, 0.05);
      padding: 2px 4px;
      border-radius: 3px;
      font-family: 'Consolas', monospace;
    }
    
    .message pre code {
      background: none;
      padding: 0;
    }
    
    .message ul, .message ol {
      margin: 8px 0;
      padding-left: 20px;
    }
    
    .message blockquote {
      border-left: 3px solid #667eea;
      margin: 8px 0;
      padding-left: 12px;
      color: #666;
    }
  </style>
</head>
```

### 3.2 修改 renderer.js - 渲染Markdown

```javascript
// 渲染消息内容（支持Markdown）
function renderMessage(content, role) {
  if (role === 'user') {
    // 用户消息不渲染Markdown
    return content;
  }
  
  // AI消息渲染Markdown
  if (typeof marked !== 'undefined') {
    return marked.parse(content);
  }
  return content;
}

// 修改 addMessage 函数
function addMessage(content, role, thinking = '') {
  const messageDiv = document.createElement('div');
  messageDiv.className = `message ${role}`;
  
  if (role === 'assistant' && thinking) {
    // AI回复，包含思考过程
    const thinkingSection = document.createElement('div');
    thinkingSection.className = 'thinking-section';
    
    const thinkingHeader = document.createElement('div');
    thinkingHeader.className = 'thinking-header';
    thinkingHeader.innerHTML = `
      <span>💭 思考过程</span>
      <span class="thinking-toggle">▼</span>
    `;
    
    const thinkingContent = document.createElement('div');
    thinkingContent.className = 'thinking-content';
    thinkingContent.textContent = thinking;
    
    thinkingSection.appendChild(thinkingHeader);
    thinkingSection.appendChild(thinkingContent);
    
    // 点击展开/折叠思考过程
    thinkingHeader.addEventListener('click', () => {
      thinkingSection.classList.toggle('expanded');
      thinkingContent.classList.toggle('show');
    });
    
    messageDiv.appendChild(thinkingSection);
    
    // 添加实际回复（渲染Markdown）
    const replyDiv = document.createElement('div');
    replyDiv.style.marginTop = '8px';
    replyDiv.innerHTML = renderMessage(content, role);
    messageDiv.appendChild(replyDiv);
  } else {
    // 用户消息或普通AI回复
    messageDiv.innerHTML = renderMessage(content, role);
  }
  
  chatMessages.appendChild(messageDiv);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}
```

### 3.3 测试

```bash
# 发送包含Markdown的消息
curl -X POST http://XXX.XX.XX.XX:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"请用Markdown格式介绍你自己"}'

# 检查前端是否正确渲染：
# - 标题、列表、代码块等
```

### 3.4 提交

```bash
git add index.html renderer.js
git commit -m "feat: 添加Markdown渲染支持"
```

---

## Task 4: 修复思考过程显示

**Files:**
- Modify: `renderer.js` - 确保思考过程正确显示

**前端修改:**

### 4.1 检查并修复思考过程显示

```javascript
// 修改 addMessage 函数，确保思考过程正确显示
function addMessage(content, role, thinking = '') {
  const messageDiv = document.createElement('div');
  messageDiv.className = `message ${role}`;
  
  // 如果有思考内容，显示思考区域
  if (role === 'assistant' && thinking && thinking.trim()) {
    const thinkingSection = document.createElement('div');
    thinkingSection.className = 'thinking-section';
    
    const thinkingHeader = document.createElement('div');
    thinkingHeader.className = 'thinking-header';
    thinkingHeader.innerHTML = `
      <span>💭 思考过程</span>
      <span class="thinking-toggle">▼</span>
    `;
    
    const thinkingContent = document.createElement('div');
    thinkingContent.className = 'thinking-content';
    thinkingContent.textContent = thinking;
    
    thinkingSection.appendChild(thinkingHeader);
    thinkingSection.appendChild(thinkingContent);
    
    // 点击展开/折叠思考过程
    thinkingHeader.addEventListener('click', () => {
      thinkingSection.classList.toggle('expanded');
      thinkingContent.classList.toggle('show');
    });
    
    messageDiv.appendChild(thinkingSection);
  }
  
  // 添加实际回复
  const replyDiv = document.createElement('div');
  replyDiv.style.marginTop = thinking ? '8px' : '0';
  replyDiv.innerHTML = renderMessage(content, role);
  messageDiv.appendChild(replyDiv);
  
  chatMessages.appendChild(messageDiv);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}
```

### 4.2 测试

```bash
# 发送需要思考的问题
curl -X POST http://XXX.XX.XX.XX:8001/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"解释一下量子计算的基本原理"}'

# 检查前端：
# - 应该显示"💭 思考过程"区域
# - 点击可以展开查看思考内容
# - 实际回复正确显示
```

### 4.3 提交

```bash
git add renderer.js
git commit -m "fix: 修复思考过程显示逻辑"
```

---

## Task 5: 实现流式输出

**Files:**
- Modify: `backend/llm/ollama_client.py` - 添加流式chat方法
- Modify: `backend/main.py` - 添加SSE流式接口
- Modify: `renderer.js` - 实现流式接收和显示

**后端修改:**

### 5.1 修改 ollama_client.py - 添加流式方法

```python
def chat_stream(self, user_message: str):
    """流式发送消息并生成回复"""
    self.conversation_history.append({
        "role": "user",
        "content": user_message
    })
    
    messages = [
        {"role": "system", "content": get_system_prompt()}
    ] + self.conversation_history
    
    try:
        stream = self.client.chat(
            model=self.model,
            messages=messages,
            stream=True,
            options={
                "temperature": self.temperature,
                "num_predict": self.max_tokens
            }
        )
        
        full_response = ""
        for chunk in stream:
            content = chunk["message"].get("content", "")
            if content:
                full_response += content
                yield content
        
        # 保存完整回复到历史
        self.conversation_history.append({
            "role": "assistant",
            "content": full_response
        })
        
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]
        
        # 保存历史
        history_storage.save_history(self.conversation_history)
        
    except Exception as e:
        self.conversation_history.pop()
        raise RuntimeError(f"Ollama error: {str(e)}")
```

### 5.2 修改 main.py - 添加SSE接口

```python
from fastapi.responses import StreamingResponse

@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """流式对话接口"""
    async def generate():
        try:
            for chunk in llm_client.chat_stream(request.message):
                yield f"data: {json.dumps({'content': chunk})}\n\n"
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )
```

**前端修改:**

### 5.3 修改 renderer.js - 实现流式接收

```javascript
// 流式发送消息
async function sendMessageStream() {
  const message = chatInput.value.trim();
  if (!message) return;
  
  // 显示用户消息
  addMessage(message, 'user');
  chatInput.value = '';
  sendBtn.disabled = true;
  
  // 创建AI消息容器
  const messageDiv = document.createElement('div');
  messageDiv.className = 'message assistant';
  const replyDiv = document.createElement('div');
  replyDiv.innerHTML = '';
  messageDiv.appendChild(replyDiv);
  chatMessages.appendChild(messageDiv);
  
  try {
    const response = await fetch(`${API_URL}/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ message })
    });
    
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let fullContent = '';
    
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      
      const chunk = decoder.decode(value);
      const lines = chunk.split('\n');
      
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = JSON.parse(line.slice(6));
          
          if (data.error) {
            throw new Error(data.error);
          }
          
          if (data.content) {
            fullContent += data.content;
            replyDiv.innerHTML = renderMessage(fullContent, 'assistant');
            chatMessages.scrollTop = chatMessages.scrollHeight;
          }
          
          if (data.done) {
            break;
          }
        }
      }
    }
    
  } catch (error) {
    console.error('流式请求失败:', error);
    replyDiv.innerHTML = '抱歉，连接失败了。请确保后端服务正在运行。';
  } finally {
    sendBtn.disabled = false;
    chatInput.focus();
  }
}

// 替换原有的sendMessage调用
sendBtn.addEventListener('click', sendMessageStream);
chatInput.addEventListener('keypress', (e) => {
  if (e.key === 'Enter') {
    sendMessageStream();
  }
});
```

### 5.4 测试

```bash
# 测试流式输出
curl -N -X POST http://XXX.XX.XX.XX:8001/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message":"讲一个故事"}'

# 前端测试：
# 1. 发送消息
# 2. 观察文字是否逐字显示
# 3. 检查是否有卡顿
```

### 5.5 提交

```bash
git add backend/llm/ollama_client.py backend/main.py renderer.js
git commit -m "feat: 实现流式输出"
```

---

## Task 6: 前端历史加载和同步

**Files:**
- Modify: `renderer.js` - 启动时加载历史

**前端修改:**

### 6.1 修改 renderer.js - 加载历史

```javascript
// 加载对话历史
async function loadChatHistory() {
  try {
    const response = await fetch(`${API_URL}/chat/history`);
    const data = await response.json();
    
    if (data.history && data.history.length > 0) {
      // 清空当前消息
      chatMessages.innerHTML = '';
      
      // 显示历史消息
      for (const msg of data.history) {
        if (msg.role === 'user') {
          addMessage(msg.content, 'user');
        } else if (msg.role === 'assistant') {
          // 解析思考内容
          const thinkingMatch = msg.content.match(/<think>(.*?)</think>/s);
          const thinking = thinkingMatch ? thinkingMatch[1].trim() : '';
          const reply = msg.content.replace(/<think>.*?</think>/s, '').trim();
          
          if (reply) {
            addMessage(reply, 'assistant', thinking);
          }
        }
      }
    }
  } catch (error) {
    console.error('加载历史记录失败:', error);
  }
}

// 启动时加载历史
window.addEventListener('DOMContentLoaded', () => {
  loadChatHistory();
});
```

### 6.2 测试

```bash
# 1. 发送几条消息
# 2. 刷新页面（Ctrl+R）
# 3. 检查历史消息是否正确显示
```

### 6.3 提交

```bash
git add renderer.js
git commit -m "feat: 启动时加载对话历史"
```

---

## Task 7: 最终测试和优化

### 7.1 完整测试清单

- [ ] 聊天框默认隐藏
- [ ] 右键菜单可以打开/关闭聊天框
- [ ] 聊天框显示在角色右侧
- [ ] 对话历史持久化，重启后保留
- [ ] Markdown格式正确渲染
- [ ] 思考过程可折叠显示
- [ ] 流式输出正常工作
- [ ] 所有功能协同工作

### 7.2 性能优化

```javascript
// 添加消息节流，避免频繁滚动
let scrollTimeout;
function scrollToBottom() {
  clearTimeout(scrollTimeout);
  scrollTimeout = setTimeout(() => {
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }, 100);
}
```

### 7.3 错误处理

```javascript
// 添加网络错误重试
async function sendMessageWithRetry(message, retries = 3) {
  for (let i = 0; i < retries; i++) {
    try {
      await sendMessageStream();
      return;
    } catch (error) {
      if (i === retries - 1) throw error;
      await new Promise(resolve => setTimeout(resolve, 1000));
    }
  }
}
```

### 7.4 最终提交

```bash
git add .
git commit -m "release: 完成所有聊天功能修复"
```

---

## 执行建议

**推荐使用 Subagent-Driven 方式：**
1. 每个Task分配一个子代理
2. 完成每个Task后进行审查
3. 快速迭代修复问题

**关键注意事项：**
- 确保后端服务先启动
- 测试流式输出时注意SSE格式
- Markdown渲染需要CDN加载marked.js
- 历史文件路径需要创建目录
