/* ============================================================
 * 语音对话模块（voice.js）
 * ------------------------------------------------------------
 * 功能：
 *   1. STT 语音输入：录音 → VAD 静音检测 → 识别 → 填入输入框
 *      - 自动发送开关：开启则识别完成后自动发送
 *      - 关闭则仅填入输入框，等待用户手动按发送
 *   2. TTS 流式播放：回复按句子分割，流式合成播放
 *      - 不播放工具调用和思考部分
 *      - 不等全部回复完成，边生成边播放
 *
 * 依赖：
 *   - chat.js 中的 inputBox / sendMessage / BACKEND_URL
 *   - 服务器 /stt/transcribe 和 /tts/synthesize 端点
 *
 * 日志：所有关键操作均通过 console.log/warn/error 输出，前缀 [voice]
 * ============================================================ */

(function () {
  'use strict';

  // ============================================
  // 配置参数
  // ============================================
  const VAD_THRESHOLD = 0.015;          // 音量阈值，低于此值视为静音
  const VAD_SILENCE_MS = 1500;          // 静音持续此时间后判定说话结束
  const VAD_FRAME_INTERVAL_MS = 100;   // VAD 检测间隔
  const VAD_MAX_RECORD_MS = 60000;     // 最大录音时长（防止无限录音）
  const TTS_MIN_SENTENCE_LEN = 4;      // 最小句子长度，太短不单独合成
  const TTS_MAX_SENTENCE_LEN = 200;   // 最大句子长度，超过强制分割
  const TTS_AUTO_SEND_DELAY_MS = 300;  // 自动发送延迟（识别完成后等待时间）

  // ============================================
  // 状态变量
  // ============================================
  let isRecording = false;
  let mediaRecorder = null;
  let audioStream = null;
  let audioContext = null;
  let analyser = null;
  let vadData = null;
  let vadTimer = null;
  let silenceFrames = 0;
  let hasSpeech = false;
  let recordStartTime = 0;

  let voiceAutoSend = false;   // 自动发送开关
  let ttsEnabled = true;       // TTS 总开关

  // TTS 队列
  let ttsSynthQueue = [];       // 待合成句子
  let ttsAudioQueue = [];       // 待播放音频 {audioBase64, text}
  let isSynthesizing = false;
  let isPlaying = false;
  let replyBuffer = '';         // 当前回复累积缓冲
  let currentAudioEl = null;

  // ============================================
  // 日志辅助
  // ============================================
  function log() {
    const args = Array.from(arguments);
    args.unshift('[voice]');
    console.log.apply(console, args);
  }
  function logWarn() {
    const args = Array.from(arguments);
    args.unshift('[voice]');
    console.warn.apply(console, args);
  }
  function logError() {
    const args = Array.from(arguments);
    args.unshift('[voice]');
    console.error.apply(console, args);
  }

  // ============================================
  // STT 语音输入
  // ============================================

  /**
   * 切换录音状态：开始/停止
   */
  async function toggleRecording() {
    if (isRecording) {
      log('用户手动停止录音');
      stopRecording('manual');
    } else {
      await startRecording();
    }
  }

  /**
   * 开始录音
   */
  async function startRecording() {
    if (isRecording) {
      logWarn('已在录音中，忽略重复启动');
      return;
    }

    try {
      log('启动录音... 请求麦克风权限');
      audioStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,    // 回声消除（播放 TTS 时不录音可避免回声）
          noiseSuppression: true,     // 噪声抑制
          autoGainControl: true       // 自动增益
        }
      });
      log('麦克风权限获取成功, tracks=', audioStream.getTracks().length);

      // 设置 AudioContext 用于 VAD
      audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const source = audioContext.createMediaStreamSource(audioStream);
      analyser = audioContext.createAnalyser();
      analyser.fftSize = 512;
      analyser.smoothingTimeConstant = 0.5;
      source.connect(analyser);
      vadData = new Uint8Array(analyser.frequencyBinCount);

      // 设置 MediaRecorder
      const mimeType = getSupportedMimeType();
      mediaRecorder = new MediaRecorder(audioStream, mimeType ? { mimeType } : {});
      const chunks = [];
      mediaRecorder.ondataavailable = (e) => {
        if (e.data && e.data.size > 0) chunks.push(e.data);
      };
      mediaRecorder.onstop = async () => {
        const blob = new Blob(chunks, { type: mimeType || 'audio/webm' });
        log('录音数据收集完成, size=', blob.size, 'bytes, type=', blob.type);
        await transcribeAndFill(blob);
      };
      mediaRecorder.onerror = (e) => {
        logError('MediaRecorder 错误:', e.error || e);
      };

      // 开始录音
      mediaRecorder.start(100); // 每 100ms 产生一次数据
      isRecording = true;
      hasSpeech = false;
      silenceFrames = 0;
      recordStartTime = Date.now();

      updateRecordingUI(true);
      setStatusText('正在录音... 说话即可');
      log('录音已启动, VAD 阈值=', VAD_THRESHOLD,
          '静音超时=', VAD_SILENCE_MS, 'ms, 最大时长=', VAD_MAX_RECORD_MS, 'ms');

      // 启动 VAD
      startVAD();

    } catch (err) {
      logError('启动录音失败:', err.name, err.message);
      let msg = '录音失败';
      if (err.name === 'NotAllowedError' || err.name === 'PermissionDeniedError') {
        msg = '麦克风权限被拒绝，请在系统设置中允许';
      } else if (err.name === 'NotFoundError' || err.name === 'DevicesNotFoundError') {
        msg = '未找到麦克风设备';
      } else if (err.name === 'NotReadableError') {
        msg = '麦克风被其他程序占用';
      } else {
        msg = '录音失败: ' + err.message;
      }
      setStatusText(msg);
      hideStatusText(3000);

      // 清理资源
      cleanupRecording();
      updateRecordingUI(false);
    }
  }

  /**
   * 停止录音
   * @param {string} reason - manual/auto/timeout
   */
  function stopRecording(reason) {
    if (!isRecording) {
      logWarn('未在录音中，忽略停止请求');
      return;
    }
    log('停止录音, 原因=', reason);

    isRecording = false;

    // 停止 VAD
    if (vadTimer) {
      clearInterval(vadTimer);
      vadTimer = null;
    }

    // 停止 MediaRecorder
    if (mediaRecorder && mediaRecorder.state === 'recording') {
      try {
        mediaRecorder.stop();
      } catch (e) {
        logError('停止 MediaRecorder 失败:', e);
      }
    }

    // 状态提示
    if (reason === 'auto') {
      setStatusText('检测到静音，识别中...');
    } else if (reason === 'timeout') {
      setStatusText('达到最大时长，识别中...');
    } else {
      setStatusText('识别中...');
    }

    // 清理音频资源（保留 mediaRecorder.onstop 回调能拿到 chunks）
    // 注意：不在这里关闭 audioStream，因为 MediaRecorder 还需要它完成 onstop
    // audioStream 在 onstop 回调后清理
    setTimeout(() => {
      cleanupRecording();
      updateRecordingUI(false);
    }, 200);
  }

  /**
   * 清理录音资源
   */
  function cleanupRecording() {
    if (audioStream) {
      audioStream.getTracks().forEach(t => {
        try { t.stop(); } catch (e) {}
      });
      audioStream = null;
    }
    if (audioContext) {
      try { audioContext.close(); } catch (e) {}
      audioContext = null;
    }
    analyser = null;
    vadData = null;
  }

  /**
   * VAD 静音检测
   */
  function startVAD() {
    vadTimer = setInterval(() => {
      if (!analyser || !isRecording) return;

      // 获取音量
      analyser.getByteTimeDomainData(vadData);
      let sum = 0;
      for (let i = 0; i < vadData.length; i++) {
        const v = (vadData[i] - 128) / 128;
        sum += v * v;
      }
      const volume = Math.sqrt(sum / vadData.length);

      // 检测语音
      if (volume > VAD_THRESHOLD) {
        if (!hasSpeech) {
          log('检测到语音开始, volume=', volume.toFixed(4));
        }
        hasSpeech = true;
        silenceFrames = 0;
      } else if (hasSpeech) {
        silenceFrames++;
      }

      // 静音超时判定
      const silenceMs = silenceFrames * VAD_FRAME_INTERVAL_MS;
      if (hasSpeech && silenceMs >= VAD_SILENCE_MS) {
        log('VAD 检测到静音', silenceMs, 'ms, 自动停止录音');
        stopRecording('auto');
      }

      // 最大时长超时
      const elapsed = Date.now() - recordStartTime;
      if (elapsed >= VAD_MAX_RECORD_MS) {
        log('达到最大录音时长', elapsed, 'ms, 停止');
        stopRecording('timeout');
      }
    }, VAD_FRAME_INTERVAL_MS);
  }

  /**
   * 识别录音并填入输入框
   */
  async function transcribeAndFill(blob) {
    if (blob.size === 0) {
      logWarn('录音数据为空，跳过识别');
      setStatusText('录音数据为空');
      hideStatusText(2000);
      return;
    }

    try {
      const mimeType = blob.type || 'audio/webm';
      const format = mimeType.includes('webm') ? 'webm' :
                     mimeType.includes('ogg') ? 'ogg' :
                     mimeType.includes('mp4') ? 'mp4' : 'wav';

      log('开始识别, format=', format, 'size=', blob.size);

      // 使用 multipart/form-data 上传音频文件，兼容性更好
      const formData = new FormData();
      const ext = format === 'webm' ? '.webm' : format === 'ogg' ? '.ogg' : format === 'mp4' ? '.m4a' : '.wav';
      const filename = `recording${ext}`;
      formData.append('file', blob, filename);
      log('准备上传音频文件, filename=', filename);

      setStatusText('识别中...');
      const t0 = Date.now();
      const res = await fetch(`${window.BACKEND_URL || 'http://XXX.XX.XX.XX:8001'}/stt/transcribe`, {
        method: 'POST',
        body: formData
        // 不设置 Content-Type，浏览器自动设置 multipart boundary
      });

      if (!res.ok) {
        const errText = await res.text().catch(() => '');
        throw new Error(`HTTP ${res.status}: ${errText.slice(0, 200)}`);
      }

      const data = await res.json();
      const text = (data.text || '').trim();
      const elapsed = Date.now() - t0;
      log('识别完成, 耗时=', elapsed, 'ms, text=', text);

      const inputBox = document.getElementById('inputBox');
      if (!inputBox) {
        logError('未找到输入框元素 #inputBox');
        return;
      }

      if (text) {
        // 填入输入框（如果已有内容则追加）
        if (inputBox.value.trim()) {
          inputBox.value += ' ' + text;
        } else {
          inputBox.value = text;
        }
        // 触发 input 事件以调整高度
        inputBox.dispatchEvent(new Event('input', { bubbles: true }));
        inputBox.focus();

        setStatusText('识别完成: ' + text.slice(0, 30) + (text.length > 30 ? '...' : ''));
        hideStatusText(2000);

        // 自动发送
        if (voiceAutoSend) {
          log('自动发送已开启, 延迟', TTS_AUTO_SEND_DELAY_MS, 'ms 后发送');
          setTimeout(() => {
            if (typeof window.sendMessage === 'function') {
              log('执行自动发送');
              window.sendMessage();
            } else {
              logError('未找到 sendMessage 函数');
            }
          }, TTS_AUTO_SEND_DELAY_MS);
        } else {
          log('自动发送未开启, 等待用户手动发送');
        }
      } else {
        setStatusText('未识别到语音内容');
        hideStatusText(2000);
      }
    } catch (err) {
      logError('识别失败:', err.name, err.message);
      setStatusText('识别失败: ' + (err.message || '').slice(0, 60));
      hideStatusText(3000);
    }
  }

  /**
   * 获取浏览器支持的录音 MIME 类型
   */
  function getSupportedMimeType() {
    const types = [
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/ogg;codecs=opus',
      'audio/mp4',
    ];
    for (const t of types) {
      if (typeof MediaRecorder !== 'undefined' && MediaRecorder.isTypeSupported(t)) {
        log('使用录音格式:', t);
        return t;
      }
    }
    logWarn('未找到支持的录音 MIME 类型，使用默认');
    return '';
  }

  /**
   * Blob 转 base64
   */
  function blobToBase64(blob) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onloadend = () => {
        const result = reader.result || '';
        const commaIdx = result.indexOf(',');
        const base64 = commaIdx >= 0 ? result.slice(commaIdx + 1) : result;
        resolve(base64);
      };
      reader.onerror = (e) => reject(new Error('FileReader 错误: ' + (e.target && e.target.error || '')));
      reader.readAsDataURL(blob);
    });
  }

  // ============================================
  // TTS 流式播放
  // ============================================

  /**
   * 推送回复片段到 TTS 缓冲
   * 由 chat.js 在收到 reply_chunk 时调用
   * @param {string} chunk - 回复片段
   */
  function pushReplyChunk(chunk) {
    if (!ttsEnabled || !chunk) return;
    replyBuffer += chunk;

    // 分割句子
    while (true) {
      const result = extractNextSentence(replyBuffer);
      if (result.sentence) {
        enqueueTTS(result.sentence);
        replyBuffer = result.rest;
      } else {
        replyBuffer = result.rest;
        break;
      }
    }
  }

  /**
   * 从文本中提取下一个完整句子
   * 句子边界：。！？.!?；;\n 或长度超过 TTS_MAX_SENTENCE_LEN
   * @returns {{sentence: string|null, rest: string}}
   */
  function extractNextSentence(text) {
    if (!text) return { sentence: null, rest: '' };

    // 查找句子结束符号
    const regex = /[。！？.!?；;\n]/;
    const match = text.match(regex);

    if (match && match.index !== undefined) {
      const end = match.index + 1;
      const sentence = text.slice(0, end).trim();
      const rest = text.slice(end);

      if (sentence.length >= TTS_MIN_SENTENCE_LEN) {
        return { sentence, rest };
      }

      // 句子太短，尝试与下一个句子合并
      const next = extractNextSentence(rest);
      if (next.sentence) {
        return { sentence: sentence + next.sentence, rest: next.rest };
      }
      // 没有更多了，保留等待
      return { sentence: null, rest: text };
    }

    // 没有找到句子边界
    if (text.length >= TTS_MAX_SENTENCE_LEN) {
      // 强制分割
      logWarn('句子过长, 强制分割:', text.slice(0, 50));
      return { sentence: text.slice(0, TTS_MAX_SENTENCE_LEN), rest: text.slice(TTS_MAX_SENTENCE_LEN) };
    }

    // 等待更多文本
    return { sentence: null, rest: text };
  }

  /**
   * 加入 TTS 合成队列
   */
  function enqueueTTS(sentence) {
    log('加入 TTS 队列:', sentence.slice(0, 50) + (sentence.length > 50 ? '...' : ''));
    ttsSynthQueue.push(sentence);
    processSynthQueue();
  }

  /**
   * 处理合成队列
   */
  async function processSynthQueue() {
    if (isSynthesizing) return;
    if (ttsSynthQueue.length === 0) return;

    isSynthesizing = true;
    const sentence = ttsSynthQueue.shift();

    try {
      log('开始合成:', sentence.slice(0, 50));
      const t0 = Date.now();
      const res = await fetch(`${window.BACKEND_URL || 'http://XXX.XX.XX.XX:8001'}/tts/synthesize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: sentence })
      });

      if (!res.ok) {
        const errText = await res.text().catch(() => '');
        throw new Error(`HTTP ${res.status}: ${errText.slice(0, 200)}`);
      }

      const data = await res.json();
      const audioBase64 = data.audio_base64;
      const sampleRate = data.sample_rate || 24000;

      log('合成完成, 耗时=', (Date.now() - t0), 'ms, bytes=', audioBase64.length);

      // 加入播放队列
      ttsAudioQueue.push({ audioBase64, sampleRate, text: sentence });

      // 触发播放
      playAudioQueue();
    } catch (err) {
      logError('TTS 合成失败:', err.name, err.message);
    } finally {
      isSynthesizing = false;
      // 继续处理队列
      if (ttsSynthQueue.length > 0) {
        processSynthQueue();
      }
    }
  }

  /**
   * 播放音频队列
   */
  function playAudioQueue() {
    if (isPlaying) return;
    if (ttsAudioQueue.length === 0) return;

    isPlaying = true;
    playNextAudio();
  }

  /**
   * 播放下一个音频
   */
  function playNextAudio() {
    if (ttsAudioQueue.length === 0) {
      isPlaying = false;
      log('播放队列已空, 停止播放');
      return;
    }

    const item = ttsAudioQueue.shift();
    log('开始播放:', item.text.slice(0, 50));

    const audio = new Audio('data:audio/wav;base64,' + item.audioBase64);
    currentAudioEl = audio;

    audio.onended = () => {
      log('播放完成:', item.text.slice(0, 50));
      playNextAudio();
    };

    audio.onerror = (err) => {
      logError('播放失败:', err, 'text=', item.text.slice(0, 50));
      playNextAudio();
    };

    audio.play().catch(err => {
      logError('播放失败:', err.name, err.message);
      playNextAudio();
    });
  }

  /**
   * 流结束：处理 buffer 中剩余的文本
   * 由 chat.js 在收到 data.done 或流结束时调用
   */
  function finalizeTTS() {
    if (!ttsEnabled) return;
    if (replyBuffer.trim()) {
      const sentence = replyBuffer.trim();
      replyBuffer = '';
      log('流结束, 处理剩余文本:', sentence.slice(0, 50));
      enqueueTTS(sentence);
    } else {
      log('流结束, 无剩余文本');
    }
  }

  /**
   * 停止所有 TTS（合成 + 播放）
   */
  function stopTTS() {
    if (ttsSynthQueue.length > 0 || ttsAudioQueue.length > 0 || isPlaying || isSynthesizing) {
      log('停止 TTS: 清空队列 synth=', ttsSynthQueue.length, 'audio=', ttsAudioQueue.length);
    }
    ttsSynthQueue = [];
    ttsAudioQueue = [];
    replyBuffer = '';
    isSynthesizing = false;
    if (currentAudioEl) {
      try {
        currentAudioEl.pause();
        currentAudioEl.src = '';
      } catch (e) {}
      currentAudioEl = null;
    }
    isPlaying = false;
  }

  // ============================================
  // UI 更新
  // ============================================

  function updateRecordingUI(recording) {
    const btn = document.getElementById('voiceInputBtn');
    const icon = document.getElementById('voiceIcon');
    if (!btn || !icon) return;

    if (recording) {
      btn.classList.add('recording');
      icon.textContent = '⏹';
      btn.title = '点击停止录音';
    } else {
      btn.classList.remove('recording');
      icon.textContent = '🎤';
      btn.title = '语音输入（点击开始录音）';
    }
  }

  function setStatusText(text) {
    const el = document.getElementById('voiceStatusText');
    const bar = document.getElementById('voiceStatus');
    if (el) el.textContent = text;
    if (bar) bar.style.display = text ? 'flex' : 'none';
  }

  function hideStatusText(delay) {
    setTimeout(() => {
      const bar = document.getElementById('voiceStatus');
      if (bar) bar.style.display = 'none';
    }, delay || 2000);
  }

  // ============================================
  // 自动发送开关
  // ============================================

  function toggleAutoSend() {
    voiceAutoSend = !voiceAutoSend;
    log('自动发送切换:', voiceAutoSend ? '开启' : '关闭');

    const toggle = document.getElementById('voiceAutoSendToggle');
    if (toggle) {
      toggle.classList.toggle('on', voiceAutoSend);
    }

    // 保存到 localStorage
    try {
      localStorage.setItem('voiceAutoSend', voiceAutoSend ? '1' : '0');
    } catch (e) {
      logWarn('无法保存自动发送设置到 localStorage:', e);
    }
  }

  function loadAutoSendSetting() {
    try {
      const v = localStorage.getItem('voiceAutoSend');
      if (v === '1') {
        voiceAutoSend = true;
        const toggle = document.getElementById('voiceAutoSendToggle');
        if (toggle) toggle.classList.add('on');
      }
    } catch (e) {}
    log('加载自动发送设置:', voiceAutoSend ? '开启' : '关闭');
  }

  // ============================================
  // 初始化
  // ============================================

  function init() {
    loadAutoSendSetting();
    log('语音模块初始化完成, 自动发送=', voiceAutoSend,
        ', TTS=', ttsEnabled, ', 静音超时=', VAD_SILENCE_MS, 'ms');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  // ============================================
  // 暴露到全局
  // ============================================
  window.toggleVoiceRecording = toggleRecording;
  window.toggleVoiceAutoSend = toggleAutoSend;
  window.voicePushReplyChunk = pushReplyChunk;
  window.voiceFinalizeTTS = finalizeTTS;
  window.voiceStopTTS = stopTTS;

})();
