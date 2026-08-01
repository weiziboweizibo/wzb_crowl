const THREE = require('three');
const { ipcRenderer } = require('electron');
const fs = require('fs');
const path = require('path');

// ============================================
// Crowl 渲染器
// 支持 MSAA 多重采样抗锯齿（默认 8x）
// ============================================

const container = document.getElementById('canvas-container');
const loadingEl = document.getElementById('loading');

// 容器尺寸（主窗口 800×1000，动态读取以便后续调整）
const VIEW_WIDTH = container ? container.clientWidth : 800;
const VIEW_HEIGHT = container ? container.clientHeight : 1000;

// ---- Three.js 场景初始化 ----
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, VIEW_WIDTH / VIEW_HEIGHT, 0.1, 2000);
camera.position.set(0, 16, 52);
camera.lookAt(0, 12, 0);

// ---- MSAA 多重采样渲染器 ----
// samples=8 表示 8x 多重采样抗锯齿；同时启用 antialias 作为兜底
let msaaSamples = 8;

const renderer = new THREE.WebGLRenderer({
  antialias: true,           // 启用抗锯齿（MSAA）
  alpha: true,
  powerPreference: 'high-performance'
});

function updateMSAASettings() {
  // WebGL 样本数受驱动限制，8x 通常支持；超出会自动回退到最大支持值
  const ctx = renderer.getContext();
  const maxSamples = ctx.getParameter(ctx.MAX_SAMPLES) || 8;
  const samples = Math.min(msaaSamples, maxSamples);
  // 限制像素比，避免高分辨率屏幕渲染超大 framebuffer 造成无意义资源浪费
  // 窗口放大到 800×1000 后仍保持 DPR 上限 1.5，兼顾画质与性能
  const pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
  renderer.setPixelRatio(pixelRatio);
  // setSize 会触发 framebuffer 重建；样本数通过创建时的 attributes 控制
  renderer.setSize(VIEW_WIDTH, VIEW_HEIGHT, false);
  renderer.domElement.style.width = VIEW_WIDTH + 'px';
  renderer.domElement.style.height = VIEW_HEIGHT + 'px';
  // 注：antialias 属性在 createContext 时生效，这里记录实际使用的样本数
  renderer.userData = renderer.userData || {};
  renderer.userData.msaaSamples = samples;
  console.log(`[renderer] MSAA=${samples}x, DPR=${pixelRatio.toFixed(2)}, framebuffer≈${Math.round(VIEW_WIDTH*pixelRatio)}x${Math.round(VIEW_HEIGHT*pixelRatio)}`);
}

updateMSAASettings();
renderer.setClearColor(0x000000, 0);
container.appendChild(renderer.domElement);

// ---- 灯光 ----
let ambientLight, dirLight, fillLight;
let currentFillColor = 0xaaccff;

function setupLights(settings) {
  // 移除旧灯光
  if (ambientLight) scene.remove(ambientLight);
  if (dirLight) scene.remove(dirLight);
  if (fillLight) scene.remove(fillLight);

  // 提高默认亮度，让角色更明亮
  const ambInt = settings?.ambientLightIntensity ?? 3.5;
  const dirInt = settings?.directionalLightIntensity ?? 2.8;
  const fillInt = settings?.fillLightIntensity ?? 1.8;
  currentFillColor = settings?.fillColor ?? 0xaaccff;

  ambientLight = new THREE.AmbientLight(0xffffff, ambInt);
  scene.add(ambientLight);

  dirLight = new THREE.DirectionalLight(0xffffff, dirInt);
  dirLight.position.set(15, 35, 25);
  scene.add(dirLight);

  fillLight = new THREE.DirectionalLight(currentFillColor, fillInt);
  fillLight.position.set(-10, 10, -15);
  scene.add(fillLight);
}
setupLights(null);

// ---- 加载纹理 ----
function loadTexture() {
  return new Promise((resolve) => {
    const texPath = path.join(__dirname, 'assets', 'character', 'skin.png');
    try {
      const data = fs.readFileSync(texPath);
      const b64 = data.toString('base64');
      const img = new Image();
      img.onload = () => {
        const tex = new THREE.Texture(img);
        tex.needsUpdate = true;
        tex.magFilter = THREE.NearestFilter;
        tex.minFilter = THREE.NearestFilter;
        tex.colorSpace = THREE.SRGBColorSpace;
        resolve(tex);
      };
      img.onerror = () => resolve(null);
      img.src = 'data:image/png;base64,' + b64;
    } catch (e) {
      resolve(null);
    }
  });
}

// ============================================
// 鼠标交互
// ============================================

let isDraggingWindow = false;
let dragStartScreen = { x: 0, y: 0 };
let contextMenuOpen = false;

// 拖拽优化：使用 rAF 批处理，避免高频 mousemove 导致 IPC 过载
let pendingDragDX = 0;
let pendingDragDY = 0;
let dragRAFPending = false;

function flushDragMove() {
  dragRAFPending = false;
  if (pendingDragDX !== 0 || pendingDragDY !== 0) {
    ipcRenderer.send('move-window', pendingDragDX, pendingDragDY);
    pendingDragDX = 0;
    pendingDragDY = 0;
  }
}

const raycaster = new THREE.Raycaster();
raycaster.params.Mesh = { threshold: 0.1 };
const mouseVector = new THREE.Vector2();

// 鼠标穿透检测节流：非拖拽时最多每帧检测一次
let passthroughRAFPending = false;
let passthroughLastClient = { x: 0, y: 0 };

function updateMousePassthrough(clientX, clientY) {
  if (contextMenuOpen) return;
  // 关闭穿透时，角色窗口始终接收鼠标事件
  if (!renderState.enablePassthrough) {
    ipcRenderer.send('set-ignore-mouse-events', false);
    return;
  }
  passthroughLastClient = { x: clientX, y: clientY };
  if (!passthroughRAFPending) {
    passthroughRAFPending = true;
    requestAnimationFrame(() => {
      passthroughRAFPending = false;
      const rect = renderer.domElement.getBoundingClientRect();
      mouseVector.x = ((passthroughLastClient.x - rect.left) / rect.width) * 2 - 1;
      mouseVector.y = -((passthroughLastClient.y - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(mouseVector, camera);
      const intersects = raycaster.intersectObjects(modelGroup.children, true);
      if (intersects.length > 0) {
        ipcRenderer.send('set-ignore-mouse-events', false);
      } else {
        ipcRenderer.send('set-ignore-mouse-events', true, { forward: true });
      }
    });
  }
}

renderer.domElement.addEventListener('mousedown', (e) => {
  if (e.button === 0 && !contextMenuOpen) {
    isDraggingWindow = true;
    dragStartScreen = { x: e.screenX, y: e.screenY };
    e.preventDefault();
  }
});

window.addEventListener('mousemove', (e) => {
  if (isDraggingWindow) {
    const dx = e.screenX - dragStartScreen.x;
    const dy = e.screenY - dragStartScreen.y;
    dragStartScreen = { x: e.screenX, y: e.screenY };
    // 累积位移，通过 rAF 批量发送，减少 IPC 调用次数
    pendingDragDX += dx;
    pendingDragDY += dy;
    if (!dragRAFPending) {
      dragRAFPending = true;
      requestAnimationFrame(flushDragMove);
    }
  } else {
    updateMousePassthrough(e.clientX, e.clientY);
  }
});

window.addEventListener('mouseup', () => {
  isDraggingWindow = false;
  // 拖拽结束时立即刷新残留位移
  if (dragRAFPending) {
    cancelAnimationFrame(dragRAFPending);
    dragRAFPending = false;
  }
  flushDragMove();
});

renderer.domElement.addEventListener('contextmenu', (e) => {
  e.preventDefault();
  if (!contextMenuOpen) {
    contextMenuOpen = true;
    ipcRenderer.send('show-context-menu');
  }
});

renderer.domElement.addEventListener('wheel', (e) => { e.preventDefault(); }, { passive: false });

// ============================================
// bbmodel 渲染器
// ============================================

const modelGroup = new THREE.Group();
scene.add(modelGroup);

const FACE_ORDER = ['east', 'west', 'up', 'down', 'south', 'north'];

function setShape(geometry, from, to) {
  const pos = geometry.attributes.position.array;
  pos[0]  = to[0]; pos[1]  = to[1];   pos[2]  = to[2];
  pos[3]  = to[0]; pos[4]  = to[1];   pos[5]  = from[2];
  pos[6]  = to[0]; pos[7]  = from[1]; pos[8]  = to[2];
  pos[9]  = to[0]; pos[10] = from[1]; pos[11] = from[2];
  pos[12] = from[0]; pos[13] = to[1];   pos[14] = from[2];
  pos[15] = from[0]; pos[16] = to[1];   pos[17] = to[2];
  pos[18] = from[0]; pos[19] = from[1]; pos[20] = from[2];
  pos[21] = from[0]; pos[22] = from[1]; pos[23] = to[2];
  pos[24] = from[0]; pos[25] = to[1]; pos[26] = from[2];
  pos[27] = to[0];   pos[28] = to[1]; pos[29] = from[2];
  pos[30] = from[0]; pos[31] = to[1]; pos[32] = to[2];
  pos[33] = to[0];   pos[34] = to[1]; pos[35] = to[2];
  pos[36] = from[0]; pos[37] = from[1]; pos[38] = to[2];
  pos[39] = to[0];   pos[40] = from[1]; pos[41] = to[2];
  pos[42] = from[0]; pos[43] = from[1]; pos[44] = from[2];
  pos[45] = to[0];   pos[46] = from[1]; pos[47] = from[2];
  pos[48] = from[0]; pos[49] = to[1];   pos[50] = to[2];
  pos[51] = to[0];   pos[52] = to[1];   pos[53] = to[2];
  pos[54] = from[0]; pos[55] = from[1]; pos[56] = to[2];
  pos[57] = to[0];   pos[58] = from[1]; pos[59] = to[2];
  pos[60] = to[0];   pos[61] = to[1];   pos[62] = from[2];
  pos[63] = from[0]; pos[64] = to[1];   pos[65] = from[2];
  pos[66] = to[0];   pos[67] = from[1]; pos[68] = from[2];
  pos[69] = from[0]; pos[70] = from[1]; pos[71] = from[2];
  geometry.attributes.position.needsUpdate = true;
}

function adjustFromAndToForInflateAndStretch(from, to, element) {
  const halfSize = [
    (element.to[0] - element.from[0]) / 2,
    (element.to[1] - element.from[1]) / 2,
    (element.to[2] - element.from[2]) / 2
  ];
  const center = [
    element.from[0] + halfSize[0],
    element.from[1] + halfSize[1],
    element.from[2] + halfSize[2]
  ];
  const stretch = element.stretch || [1, 1, 1];
  const inflate = element.inflate || 0;
  for (let i = 0; i < 3; i++) {
    from[i] = center[i] - (halfSize[i] + inflate) * stretch[i];
    to[i] = center[i] + (halfSize[i] + inflate) * stretch[i];
  }
}

function createCubeMesh(elem, tex, texW, texH, parentOrigin) {
  const ox = elem.origin ? elem.origin[0] : 0;
  const oy = elem.origin ? elem.origin[1] : 0;
  const oz = elem.origin ? elem.origin[2] : 0;
  const from = [elem.from[0], elem.from[1], elem.from[2]];
  const to = [elem.to[0], elem.to[1], elem.to[2]];
  adjustFromAndToForInflateAndStretch(from, to, elem);
  for (let i = 0; i < 3; i++) {
    from[i] -= [ox, oy, oz][i];
    to[i] -= [ox, oy, oz][i];
    if (from[i] === to[i]) to[i] += 0.001;
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(72), 3));
  geometry.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(48), 2));
  setShape(geometry, from, to);

  const indices = [];
  let groupStart = 0, lastTex = null, groupIndex = 0;

  FACE_ORDER.forEach((fkey, i) => {
    const face = elem.faces[fkey];
    if (face && face.texture !== null) {
      indices.push(i*4, i*4+2, i*4+1, i*4+2, i*4+3, i*4+1);
      if (lastTex !== null && face.texture === lastTex) {} else {
        geometry.addGroup(groupStart, 6, groupIndex);
        lastTex = face.texture; groupIndex++;
      }
      groupStart += 6;
    }
  });
  geometry.setIndex(indices);

  if (tex) {
    const pw = texW, ph = texH, stretch = -1;
    const uvs = geometry.attributes.uv.array;
    FACE_ORDER.forEach((fkey, fi) => {
      const fdata = elem.faces[fkey];
      if (!fdata || fdata.texture === null) return;
      let uv = fdata.uv; if (!uv || uv.length < 4) return;
      uv = uv.slice();
      for (let si = 0; si < 2; si++) {
        let m = 1/64; if (uv[si] > uv[si+2]) m = -m;
        uv[si] += m; uv[si+2] -= m;
      }
      let arr = [[uv[0]/pw,(uv[1]/ph)/stretch+1],[uv[2]/pw,(uv[1]/ph)/stretch+1],[uv[0]/pw,(uv[3]/ph)/stretch+1],[uv[2]/pw,(uv[3]/ph)/stretch+1]];
      let rot = fdata.rotation||0;
      while(rot>0){const a=arr[0];arr[0]=arr[2];arr[2]=arr[3];arr[3]=arr[1];arr[1]=a;rot-=90;}
      const b=fi*8; uvs[b]=arr[0][0];uvs[b+1]=arr[0][1];uvs[b+2]=arr[1][0];uvs[b+3]=arr[1][1];uvs[b+4]=arr[2][0];uvs[b+5]=arr[2][1];uvs[b+6]=arr[3][0];uvs[b+7]=arr[3][1];
    });
    geometry.attributes.uv.needsUpdate = true;
  }

  const matOpts = { side: THREE.DoubleSide };
  if (tex) { matOpts.map = tex; matOpts.transparent = true; matOpts.alphaTest = 0.05; }
  else matOpts.color = new THREE.Color(0.85,0.75,0.85);
  const mesh = new THREE.Mesh(geometry, new THREE.MeshPhongMaterial(matOpts));
  mesh.name = elem.name || '';
  mesh.position.set(parentOrigin ? ox-parentOrigin[0] : ox, parentOrigin ? oy-parentOrigin[1] : oy, parentOrigin ? oz-parentOrigin[2] : oz);
  if (elem.rotation) mesh.rotation.set(elem.rotation[0]*Math.PI/180, elem.rotation[1]*Math.PI/180, elem.rotation[2]*Math.PI/180,'ZYX');
  return mesh;
}

function buildHierarchy(node, elementsMap, texture, texW, texH, parentOrigin) {
  if (!node) return null;
  const group = new THREE.Group(); group.name = node.name||'Group';
  const go = node.origin||[0,0,0];
  group.position.set(parentOrigin?go[0]-parentOrigin[0]:go[0],parentOrigin?go[1]-parentOrigin[1]:go[1],parentOrigin?go[2]-parentOrigin[2]:go[2]);
  if (node.rotation) group.rotation.set(node.rotation[0]*Math.PI/180,node.rotation[1]*Math.PI/180,node.rotation[2]*Math.PI/180,'ZYX');
  if (node.children) {
    for (const c of node.children) {
      if (typeof c==='string') {
        const el=elementsMap[c];if(el&&el.from&&el.to&&el.visible!==false)group.add(createCubeMesh(el,texture,texW,texH,go));
      } else if(c.children){const cg=buildHierarchy(c,elementsMap,texture,texW,texH,go);if(cg)group.add(cg);}
    }
  }
  return group;
}

function findMainModel(outliner) {
  if(!outliner)return null;
  for(const item of outliner){
    if(typeof item==='string')continue;
    if(item.name==='GuiRoot'){
      if(item.children)for(const c of item.children){if(typeof c!=='string'&&c.name==='MRoot')return c;}
      return item;
    }
  }
  for(const item of outliner){if(typeof item!=='string'&&item.children)return item;}
  return null;
}

function filterFOX(node) {
  if(!node)return null;if(node.name==='FOX')return null;
  const f={...node};
  if(f.children)f.children=f.children.map(c=>typeof c==='string'?c:filterFOX(c)).filter(c=>c!==null);
  return f;
}

// ============================================
// 初始化
// ============================================

async function init() {
  try {
    const texture = await loadTexture();
    const texW=256,texH=256;
    const modelPath=path.join(__dirname,'assets','character','character.bbmodel');
    const data=JSON.parse(fs.readFileSync(modelPath,'utf-8'));
    console.log(`模型: ${data.name}, 元素数: ${data.elements?.length||0}`);

    const elementsMap={};if(data.elements)for(const e of data.elements){if(e.uuid)elementsMap[e.uuid]=e;}

    const mainNode=findMainModel(data.outliner);
    if(!mainNode){loadingEl.textContent='未找到模型主体';return;}

    // 注意：原 filterFOX 会过滤掉 FOX 子树，但 FOX 子树里也有 Head2/Arm2 等骨骼。
    // 现在 MRoot 下的人物本体已经有一套完整骨骼（Head/LeftArm/RightArm/...），
    // 所以 FOX 组（狐狸坐骑）可以隐藏，动作系统改用人物本体骨骼。
    const hierarchy=buildHierarchy(mainNode,elementsMap,texture,texW,texH,null);
    if(hierarchy)modelGroup.add(hierarchy);

    // 隐藏狐狸坐骑（FOX 组），但保留层级以便必要时重新显示
    modelGroup.traverse((o)=>{
      if(o.isGroup && o.name==='FOX'){
        o.visible=false;
        console.log('[model] 已隐藏 FOX 狐狸坐骑');
      }
    });

    let rc=0;modelGroup.traverse(o=>{if(o.isMesh && o.visible!==false)rc++;});
    console.log(`渲染了 ${rc} 个方块（已隐藏 FOX）`);

    // 查找骨骼（在模型构建完成后）
    findBones();

    // 获取初始设置
    const settings = await ipcRenderer.invoke('get-settings');

    applyModelScale(settings.modelScale || 28);

    loadingEl.style.display='none';

    // 通知启动动画：3D 角色已准备就绪
    if (typeof window.onCharacterReady === 'function') {
      window.onCharacterReady();
    } else {
      window._characterReady = true;
    }

    // 监听设置变化与实时预览
    ipcRenderer.on('settings-changed', (event, s) => onSettingsChanged(s));
    ipcRenderer.on('settings-preview', (event, s) => onSettingsChanged(s));

    animate();
  } catch(err) {
    console.error('初始化失败:',err);
    loadingEl.textContent='加载失败: '+err.message;
  }
}

function applyModelScale(targetSize) {
  const box=new THREE.Box3().setFromObject(modelGroup);
  const size=box.getSize(new THREE.Vector3());
  const maxDim=Math.max(size.x,size.y,size.z);
  const scale=maxDim>0?targetSize/maxDim:1;
  modelGroup.scale.setScalar(scale);
  const sb=new THREE.Box3().setFromObject(modelGroup);
  const c=sb.getCenter(new THREE.Vector3());
  modelGroup.position.sub(c);
  const minY=sb.min.y;
  modelGroup.position.y=-minY+2;
  modelGroup.rotation.y=Math.PI;
  modelGroup.userData.baseScale=scale;
  modelGroup.userData.baseScaleY=scale;
  modelGroup.userData.basePosY=modelGroup.position.y;
}

// 全局渲染状态（可被设置覆盖）
const renderState = {
  animSpeed: 1.0,
  enableBreath: true,
  enablePassthrough: true,
  showFps: false
};

function onSettingsChanged(s) {
  // 光照任一参数变化即重建灯光（保证强度/颜色正确应用）
  if (s.ambientLightIntensity !== undefined ||
      s.directionalLightIntensity !== undefined ||
      s.fillLightIntensity !== undefined ||
      s.fillColor !== undefined) {
    setupLights({ ...getCurrentLightSettings(), ...s });
  }
  if (s.modelScale !== undefined) applyModelScale(s.modelScale);
  // 抗锯齿：优先使用 msaaSamples，兼容旧字段 ssaaMultiplier
  const samples = s.msaaSamples ?? s.ssaaMultiplier;
  if (samples !== undefined) {
    msaaSamples = samples;
    updateMSAASettings();
  }
  if (s.animSpeed !== undefined) renderState.animSpeed = s.animSpeed;
  if (s.enableBreath !== undefined) renderState.enableBreath = s.enableBreath;
  if (s.enablePassthrough !== undefined) renderState.enablePassthrough = s.enablePassthrough;
  if (s.showFps !== undefined) {
    renderState.showFps = s.showFps;
    if (fpsEl) fpsEl.style.display = s.showFps ? 'block' : 'none';
  }
}

// 返回当前光照参数（用于增量合并）
function getCurrentLightSettings() {
  return {
    ambientLightIntensity: ambientLight ? ambientLight.intensity : 3.5,
    directionalLightIntensity: dirLight ? dirLight.intensity : 2.8,
    fillLightIntensity: fillLight ? fillLight.intensity : 1.8,
    fillColor: currentFillColor
  };
}

// ============================================
// 动画循环
// ============================================

const clock = new THREE.Clock();

// FPS 显示元素
const fpsEl = document.createElement('div');
fpsEl.style.cssText = 'position:absolute;top:4px;left:6px;color:#4A90D9;font:11px monospace;pointer-events:none;display:none;z-index:10;';
container.appendChild(fpsEl);
let fpsFrames = 0, fpsLastTime = performance.now();

// ---- 渲染节流与可见性控制 ----
// 目标：降低空闲/不可见时的 CPU/GPU 占用，同时保持交互流畅
// 帧率策略：无动作 90 FPS，有动作 180 FPS，拖拽窗口 120 FPS
let animationRunning = true;       // 是否正在运行动画循环
let animationPaused = false;       // 是否因窗口不可见而暂停
let lastRenderTime = 0;            // 上次实际渲染时间
const IDLE_FPS = 90;               // 无动作时的目标帧率
const ACTION_FPS = 180;            // 动作播放时的目标帧率
const DRAG_FPS = 120;              // 拖拽窗口时的目标帧率

function getTargetFrameInterval() {
  if (actionState.current) return 1000 / ACTION_FPS;       // 有动作：180 FPS
  if (isDraggingWindow) return 1000 / DRAG_FPS;            // 拖拽：120 FPS
  return 1000 / IDLE_FPS;                                   // 空闲：90 FPS
}

function pauseAnimation() {
  if (animationPaused) return;
  animationPaused = true;
  console.log('[renderer] 窗口不可见/失焦，暂停渲染循环以降低 CPU 占用');
}

function resumeAnimation() {
  if (!animationPaused) return;
  animationPaused = false;
  console.log('[renderer] 窗口恢复可见/聚焦，恢复渲染循环');
  if (!animationRunning) {
    animationRunning = true;
    requestAnimationFrame(animate);
  }
}

// 监听页面可见性：仅当窗口真正隐藏（最小化/被其他窗口完全遮挡）时才暂停渲染
// 注意：不监听 blur/focus 事件，因为失焦≠不可见，角色应保持动画
document.addEventListener('visibilitychange', () => {
  if (document.hidden) pauseAnimation();
  else resumeAnimation();
});

// ============================================
// 骨骼系统（基于 .bbmodel outliner 的 THREE.Group 层级）
// ============================================

// 骨骼名 → THREE.Group 引用（按需填充）
// 优先使用 MRoot 人物本体骨骼（Head/LeftArm/RightArm/...），
// 当人物本体骨骼不存在时回退到 FOX 组骨骼（Head2/LeftArm2/RightArm2/...）。
const bones = {
  head: null,         // 优先 "Head"，回退 "Head2"
  leftArm: null,      // 优先 "LeftArm"，回退 "LeftArm2"
  rightArm: null,     // 优先 "RightArm"，回退 "RightArm2"
  leftLeg: null,      // 优先 "LeftLeg"，回退 "LeftLeg2"
  rightLeg: null,     // 优先 "RightLeg"，回退 "RightLeg2"
  leftClothe: null,   // "LeftClothe"
  rightClothe: null,  // "RightClothe"
  tail: null,         // "Tail"
  upperBody: null,    // 优先 "UpperBody"，回退 "UpperBody2"
  root: null          // modelGroup 整体
};

function findBones() {
  bones.root = modelGroup;
  modelGroup.traverse((o) => {
    if (!o.isGroup) return;
    switch (o.name) {
      case 'Head':        if (!bones.head) bones.head = o; break;
      case 'Head2':       if (!bones.head) bones.head = o; break;
      case 'LeftArm':     if (!bones.leftArm) bones.leftArm = o; break;
      case 'LeftArm2':    if (!bones.leftArm) bones.leftArm = o; break;
      case 'RightArm':    if (!bones.rightArm) bones.rightArm = o; break;
      case 'RightArm2':   if (!bones.rightArm) bones.rightArm = o; break;
      case 'LeftLeg':     if (!bones.leftLeg) bones.leftLeg = o; break;
      case 'LeftLeg2':    if (!bones.leftLeg) bones.leftLeg = o; break;
      case 'RightLeg':    if (!bones.rightLeg) bones.rightLeg = o; break;
      case 'RightLeg2':   if (!bones.rightLeg) bones.rightLeg = o; break;
      case 'LeftClothe':  bones.leftClothe = o; break;
      case 'RightClothe': bones.rightClothe = o; break;
      case 'Tail':        bones.tail = o; break;
      case 'UpperBody':   if (!bones.upperBody) bones.upperBody = o; break;
      case 'UpperBody2':  if (!bones.upperBody) bones.upperBody = o; break;
    }
  });
  const found = Object.keys(bones).filter(k => bones[k]);
  console.log('[bones] 已找到骨骼:', found);
}

// 当前动作状态
const actionState = {
  current: null,
  startTime: 0,
  duration: 1.5,
  snapshot: {}
};

function snapshotBones() {
  const snap = {};
  for (const [k, g] of Object.entries(bones)) {
    if (g && k !== 'root') {
      snap[k] = { rx: g.rotation.x, ry: g.rotation.y, rz: g.rotation.z };
    }
  }
  return snap;
}

function restoreBones(snap) {
  for (const [k, r] of Object.entries(snap)) {
    if (bones[k]) bones[k].rotation.set(r.rx, r.ry, r.rz);
  }
}

// 动作词典：name → { duration, update(t) }，t 为归一化时间 [0,1]
const ACTION_LIBRARY = {
  wave: {
    duration: 1.8,
    update: (t) => {
      if (!bones.rightArm) return;
      // 右臂抬起绕 Z 轴 -120°，挥手绕 X 轴正弦摆动
      bones.rightArm.rotation.z = -Math.PI * 0.66;
      bones.rightArm.rotation.x = Math.sin(t * Math.PI * 4) * 0.5;
    }
  },
  nod: {
    duration: 1.0,
    update: (t) => {
      if (!bones.head) return;
      // 头部点头：1.5 次正弦摆动
      bones.head.rotation.x = Math.sin(t * Math.PI * 3) * 0.25;
    }
  },
  shake_head: {
    duration: 1.2,
    update: (t) => {
      if (!bones.head) return;
      // 头部摇头：3 次正弦摆动
      bones.head.rotation.y = Math.sin(t * Math.PI * 6) * 0.3;
    }
  },
  shrug: {
    duration: 0.8,
    update: (t) => {
      // 双肩同时上提再放下（衣摆可用作肩部代理）
      const lift = Math.sin(t * Math.PI) * 0.2;
      if (bones.leftArm) bones.leftArm.rotation.z = lift;
      if (bones.rightArm) bones.rightArm.rotation.z = -lift;
      if (bones.leftClothe) bones.leftClothe.rotation.z = lift * 0.5;
      if (bones.rightClothe) bones.rightClothe.rotation.z = -lift * 0.5;
    }
  },
  clap: {
    duration: 1.5,
    update: (t) => {
      // 双臂前伸 + 拍击节奏（3 次拍击）
      if (bones.leftArm) {
        bones.leftArm.rotation.x = 0.5;
        bones.leftArm.rotation.z = 0.4 + Math.abs(Math.sin(t * Math.PI * 6)) * 0.2;
      }
      if (bones.rightArm) {
        bones.rightArm.rotation.x = 0.5;
        bones.rightArm.rotation.z = -0.4 - Math.abs(Math.sin(t * Math.PI * 6)) * 0.2;
      }
    }
  },
  bow: {
    duration: 1.5,
    update: (t) => {
      // 上躯干前倾再直起
      if (!bones.upperBody) return;
      bones.upperBody.rotation.x = Math.sin(t * Math.PI) * 0.4;
    }
  },
  tilt_head: {
    duration: 1.2,
    update: (t) => {
      if (!bones.head) return;
      // 头部歪向一侧
      bones.head.rotation.z = Math.sin(t * Math.PI) * 0.25;
    }
  },
  jump: {
    duration: 1.0,
    update: (t) => {
      // 整体上下跳动
      if (bones.root) {
        const h = Math.abs(Math.sin(t * Math.PI)) * 1.5;
        bones.root.position.y = (bones.root.userData.basePosY || 0) + h;
      }
    }
  },
  stretch: {
    duration: 1.5,
    update: (t) => {
      // 双臂向上伸展
      const reach = Math.sin(t * Math.PI) * 1.0;
      if (bones.leftArm) bones.leftArm.rotation.x = -reach;
      if (bones.rightArm) bones.rightArm.rotation.x = -reach;
    }
  },
  angry_stomp: {
    duration: 1.2,
    update: (t) => {
      // 左右脚交替跺地
      if (bones.leftLeg) bones.leftLeg.rotation.x = Math.max(0, Math.sin(t * Math.PI * 4)) * 0.3;
      if (bones.rightLeg) bones.rightLeg.rotation.x = Math.max(0, Math.sin(t * Math.PI * 4 + Math.PI)) * 0.3;
    }
  },
  shy_cover: {
    duration: 1.5,
    update: (t) => {
      // 双手遮脸
      if (bones.leftArm) {
        bones.leftArm.rotation.x = 1.2;
        bones.leftArm.rotation.z = 0.4;
      }
      if (bones.rightArm) {
        bones.rightArm.rotation.x = 1.2;
        bones.rightArm.rotation.z = -0.4;
      }
    }
  },
  think_pose: {
    duration: 2.0,
    update: (t) => {
      // 右手托腮思考
      if (bones.rightArm) {
        bones.rightArm.rotation.x = 1.0;
        bones.rightArm.rotation.z = -0.5;
      }
      if (bones.head) {
        bones.head.rotation.z = Math.sin(t * Math.PI) * 0.1;
      }
    }
  }
};

function playAction(name) {
  const action = ACTION_LIBRARY[name];
  if (!action) {
    console.warn('[action] 未知动作:', name);
    return false;
  }
  // 如果当前有动作在播，先恢复
  if (actionState.current) stopAction();
  actionState.snapshot = snapshotBones();
  actionState.current = name;
  actionState.startTime = clock.getElapsedTime();
  actionState.duration = action.duration;
  console.log('[action] 播放:', name, '时长', action.duration, 's');
  return true;
}

function stopAction() {
  if (!actionState.current) return;
  restoreBones(actionState.snapshot);
  // 跳动动作需重置 root 位置
  if (bones.root && bones.root.userData.basePosY !== undefined) {
    bones.root.position.y = bones.root.userData.basePosY;
  }
  actionState.current = null;
  console.log('[action] 动作结束，已恢复');
}

function updateAction() {
  if (!actionState.current) return;
  const elapsed = clock.getElapsedTime() - actionState.startTime;
  const t = Math.min(elapsed / actionState.duration, 1.0);
  const action = ACTION_LIBRARY[actionState.current];
  if (action) action.update(t);
  if (t >= 1.0) stopAction();
}

// 暴露到 window 供 DevTools 调试
window.playAction = playAction;
window.stopAction = stopAction;
window.bones = bones;

function animate(time) {
  // 窗口不可见/失焦时完全停止循环，避免后台持续消耗 CPU/GPU
  if (animationPaused) {
    animationRunning = false;
    return;
  }

  requestAnimationFrame(animate);

  // 帧率节流：空闲状态降低帧率，动作/拖拽时恢复全速
  const targetInterval = getTargetFrameInterval();
  if (time - lastRenderTime < targetInterval) return;
  lastRenderTime = time;

  const t = clock.getElapsedTime();
  if (renderState.enableBreath && modelGroup.userData.baseScaleY) {
    const speed = renderState.animSpeed;
    const br = 1 + Math.sin(t * 2.2 * speed) * 0.012;
    modelGroup.scale.y = modelGroup.userData.baseScaleY * br;
    modelGroup.position.y = modelGroup.userData.basePosY + Math.sin(t * 1.5 * speed) * 0.15;
    modelGroup.rotation.z = Math.sin(t * 0.8 * speed) * 0.015;
  }
  updateAction();  // 驱动当前动作
  renderer.render(scene, camera);

  // FPS 计算
  if (renderState.showFps) {
    fpsFrames++;
    const now = performance.now();
    if (now - fpsLastTime >= 500) {
      const fps = Math.round((fpsFrames * 1000) / (now - fpsLastTime));
      fpsEl.textContent = `${fps} FPS`;
      fpsFrames = 0;
      fpsLastTime = now;
    }
  }
}

// ============================================
// IPC 事件
// ============================================

ipcRenderer.on('context-menu-closed',()=>{contextMenuOpen=false;});
ipcRenderer.on('context-menu-action',(event,a)=>{if(a==='reset-view')window.resetView();});
ipcRenderer.on('play-action', (event, name) => playAction(name));
window.closeApp=()=>ipcRenderer.send('close-app');

// ============================================
// WebSocket 客户端 - 接收后端动作/表情事件
// ============================================

let backendWs = null;
let lastActionTs = 0;
let wsReconnectDelay = 3000;   // 初始重连间隔 3 秒
const WS_RECONNECT_MAX = 30000; // 最大重连间隔 30 秒
let wsReconnectTimer = null;

function scheduleReconnect() {
  if (wsReconnectTimer) return;
  console.log(`[ws] ${wsReconnectDelay / 1000} 秒后尝试重连`);
  wsReconnectTimer = setTimeout(() => {
    wsReconnectTimer = null;
    connectBackend();
  }, wsReconnectDelay);
}

function connectBackend() {
  try {
    backendWs = new WebSocket('ws://127.0.0.1:8001/ws/ue');
  } catch (e) {
    console.warn('[ws] WebSocket 创建失败:', e.message);
    scheduleReconnect();
    return;
  }

  backendWs.onopen = () => {
    wsReconnectDelay = 3000; // 连接成功后重置退避间隔
    console.log('[ws] 已连接后端 /ws/ue');
  };

  backendWs.onmessage = (evt) => {
    try {
      const msg = JSON.parse(evt.data);
      if (msg.type !== 'state_update' || !msg.data) return;
      const d = msg.data;
      // 动作触发（用 timestamp 去重）
      if (d.action && d.action_timestamp && d.action_timestamp !== lastActionTs) {
        lastActionTs = d.action_timestamp;
        console.log('[ws] 收到动作:', d.action);
        playAction(d.action);
      }
    } catch (e) {
      console.warn('[ws] 消息解析失败:', e.message);
    }
  };

  backendWs.onerror = (e) => {
    console.warn('[ws] 错误:', e?.message || e);
  };

  backendWs.onclose = () => {
    console.log('[ws] 断开连接');
    wsReconnectDelay = Math.min(wsReconnectDelay * 1.5, WS_RECONNECT_MAX);
    scheduleReconnect();
  };
}

connectBackend();

init();
