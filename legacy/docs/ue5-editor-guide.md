# UE5.8 编辑器操作指南

> 本文档描述需要在 **Unreal Engine 5.8 Editor** 中手动完成的操作步骤。
> 所有代码文件已由脚本自动生成，以下为 GUI 操作部分。

---

## 前置条件

1. 已安装 **UE5.8.0**（Epic Games Launcher）
2. 已克隆插件: `ue_project/Plugins/UE5-Window-Transparency`（alexismorin）
3. 已运行 `convert_model.py` 生成了 `ue_project/Content/Models/Fox/WineFoxMaid.fbx`

---

## 第一步：打开项目

1. 双击 `ue_project/PetFox.uproject`
2. 首次打开时 UE 会提示编译 C++ 模块 → 点击 **Yes**
3. 等待编译完成（包括我们的 `TransparentWindowBPLibrary` 和 `FoxWebSocketComponent`）
4. 如果有编译错误：
   - 检查 `PetFox.Build.cs` 中依赖模块名是否与实际插件匹配
   - 阅读插件 Public 目录确认 API 函数名
   - 调整 `TransparentWindowBPLibrary.cpp` 中的函数调用

---

## 第二步：导入角色模型

1. Content Browser 导航到 `Content/Models/Fox/`
2. 右键 → **Import to /Game/Models/Fox/**
3. 选择文件: `WineFoxMaid.fbx`（由 `convert_model.py` 生成）
4. Import Settings:
   - Import Meshes: ✓
   - Import Materials: ✓
   - Import Textures: ✓
   - Vertex Colors: ✓（如果模型带顶点色）
5. 点击 **Import**

### 材质设置（像素风格）

1. 在 Content Browser 中找到导入的材质（通常名为 `M_Winefox_blue` 或类似）
2. 双击打开材质编辑器
3. 设置:
   - **Shading Model**: 改为 **Unlit**（无光照，保持纯像素感）
   - 或使用 **Lit** 但关闭 Specular，Roughness = 0.9+
4. Base Color 连接到纹理采样器（`_extracted_winefox_blue.png`）
5. **关键**: Project Settings → Rendering → Texture → Default Texture Group Name
   - 确保 Filter = **Nearest**（最近邻过滤，保持像素锐利边缘）

---

## 第三步：创建角色 Blueprint (`BP_FoxCharacter`)

1. Content Browser → **Add** → **Blueprint Class**
2. 选择 Parent Class: **Actor**
3. 命名: `BP_FoxCharacter`
4. 双击打开 Blueprint Editor

### Components 面板

1. Add Component → **Static Mesh**（或 Skeletal Mesh 如果 FBX 带骨骼）
   - 命名: `SM_FoxBody`
   - Static Mesh: 选择导入的 WineFoxMaid mesh
   - Material: 选择上一步的像素材质
   - Location: `(0, 0, 0)`（原点居中）

2. Add Component → **Fox WebSocket Component**（我们写的 C++ 组件！）
   - Server URL: `ws://XXX.XX.XX.XX:8001/ws/ue`
   - Reconnect Interval: `3.0`
   - Heartbeat Interval: `10.0`

### Event Graph — BeginPlay

```
Event BeginPlay
  ├── UTransparentWindowBPLibrary::EnableTransparency(self)
  ├── UTransparentWindowBPLibrary::SetClickThroughMode(self, true)
  ├── UTransparentWindowBPLibrary::SetAlwaysOnTop(self, true)
  ├── UTransparentWindowBPLibrary::SetWindowSize(self, 400, 500)
  └── UTransparentWindowBPLibrary::RemoveWindowBorder(self)
```

### Event Graph — WebSocket 事件绑定

```
Event BeginPlay
  └── Fox WebSocket Component (获取组件引用)
       │
       ├── On Expression Changed (自定义事件)
       │    └── Switch (Expression String)
       │         ├── "idle"      → Play Animation: Anim_Idle
       │         ├── "happy"     → Play Animation: Anim_Happy
       │         ├── "sad"       → Play Animation: Anim_Sad
       │         ├── "shy"       → Play Animation: Anim_Shy
       │         ├── "angry"     → Play Animation: Anim_Angry
       │         ├── "thinking"  → Play Animation: Anim_Thinking
       │         ├── "sleeping"  → Play Animation: Anim_Sleeping
       │         └── "excited"   → Play Animation: Anim_Excited
       │
       └── On Speaking Changed (自定义事件)
            └── Set Variable: bIsSpeaking (用于动画混合)
```

### Event Graph — 基础呼吸动画（无 AnimBP 时备用）

如果暂时没有 Animation Blueprint，可以在 BP 中用 Timeline 做基础动画：

```
Event BeginPlay
  └── Timeline: BreathingTimeline (Length=2.2s, Loop)
       ├── Float Track (0.98 ~ 1.02, sin wave)
       │    └── Set World Scale 3D: (1, Track_Value, 1)
       └── Float Track (-0.15 ~ 0.15, sin wave, offset)
            └── Add Actor World Offset: (0, Track_Value, 0)
```

> **注意**: 这只是 fallback。正式版本应使用 Task 7 的 Animation Blueprint。

---

## 第四步：创建场景 Level (`FoxDesktopMap`)

1. File → **New Level** → **Empty Level**
2. 保存: `Content/Maps/FoxDesktopMap`
3. Project Settings → **Maps & Modes** → Editor Startup Map = `FoxDesktopMap`

### 场景内容

从 Outliner 拖入 `BP_FoxCharacter` 到场景中心。

### 相机设置

1. Main Camera（Level 中的默认 Camera Actor）:
   - Position: `X=0, Y=16, Z=-52`（对应原 Three.js camera.position）
   - Rotation: 对准 `(0, 12, 0)`
   - FOV: **45°**

### 灯光设置

| 光源 | 类型 | 参数 |
|------|------|------|
| 主光源 | Directional Light | Intensity=`1.4`, Rotation≈(-60,-45,0), 温度=6500K |
| 环境光 | Ambient Light | Intensity=`2.2`（通过 World Settings 或 Sky Light）|
| 补光 | Directional Light #2 | Intensity=`0.8`, color=#aaccff, Rotation≈(120,30,0)**背景**:

- **必须纯黑 + Alpha=0**
- Post Process Volume 中:
  - 关闭 Bloom / Eye Adaptation / Tone Mapper 效果（或使用最小影响配置）
  - **关键**: 不启用任何会影响 alpha 输出的后处理效果

---

## 第五步：Animation Blueprint（Task 7 — 表情动画系统）

### 创建 AnimBP

1. Content Browser → **Add** → **Animation Blueprint**
2. Target Skeleton: 如果是 Static Mesh 则选择 None（基于 Actor 的 AnimBP）
3. 命名: `ABP_Fox`
4. 双击打开

### 创建动画资源

在 Content Browser → **Add** → **Animation** 为每个表情创建：

#### Anim_Idle（默认呼吸）

- Length: **2.2 秒**, Loop
- Transform Track on Root Bone:
  - Scale Z: `0.98` → `1.02` (sin, 2.2s cycle)
  - Location Z: `-0.15` → `0.15` (sin, 1.5s cycle)
  - Rotation Z: `-0.015` → `0.015` (sin, 0.8s cycle)

#### Anim_Happy（开心摇摆）

- Length: **1.5 秒**, Loop
- Root Transform:
  - Rotation Y: `-5°` → `5°` (sin, 0.75s) — 左右摇摆
  - Location Z: `0` → `0.3` (sin, 1.5s) — 轻弹

#### Anim_Sad（委丧）

- Length: **3 秒**, Loop
- Root Transform:
  - Location Z: `0` → `-0.2` (缓慢下沉)
  - Rotation X: `0` → `3°` (头微低)

#### Anim_Shy（害羞）

- Length: **2 秒**, Loop
- Root Transform:
  - Location Y: `0` → `-0.3` (后退半步)
  - Rotation Z: `0` → `10°` (头偏转)

#### Anim_Thinking（思考）

- Length: **2 秒**, Loop
- Root Transform:
  - Rotation Z: `-3°` → `3°` (轻微晃头)

#### Anim_Sleeping（睡觉）

- Length: **4 秒**, Loop
- Root Transform:
  - Scale Y: `1.0` → `0.95` (闭眼效果，模拟)
  - Location Z: `0` → `0.08` (极慢起伏)

#### Anim_Excited（兴奋）

- Length: **0.8 秒**, Loop
- Root Transform:
  - Location Z: `0` → `0.5` (快速弹跳)
  - Rotation Y: `-10°` → `10°` (大幅摇摆)

### AnimGraph 状态机

在 AnimBP 的 **Anim Graph** 中：

1. 添加 **State Machine** 命名: `FSM_Expression`
2. 进入 State Machine 编辑器：

```
Entry → Idle_State
        │
        ├─ expression=="happy" ──→ Happy_State
        ├─ expression=="sad"   ──→ Sad_State
        ├─ expression=="shy"   ──→ Shy_State
        ├─ expression=="angry" ──→ Angry_State
        ├─ expression=="thinking"─→ Thinking_State
        ├─ expression=="sleeping"─→ Sleeping_State
        └─ expression=="excited" ──→ Excited_State

每个状态均可通过 Any State → Idle_State 返回（过渡时间 0.2s）
```

3. 每个 State 内部播放对应的 Animation Asset
4. 过渡规则: Blend Time = **0.2s**（平滑切换）
5. 使用 **Variable** 驱动: 创建 String Variable `ExpressionName`
6. 在 `BP_FoxCharacter` 的 Tick/Event 中根据 WS 收到的表达式更新此变量

---

## 第六步：打包测试

### 打包

1. File → **Package Project** → **Windows (64-bit)**
2. 输出目录: `ue_project/Dist/`
3. 等待打包完成（首次可能需要 5-10 分钟）

### 测试清单

- [ ] 运行 `Dist/PetFox.exe`
- [ ] 窗口透明显示角色，能看到桌面背景
- [ ] 角色正确显示（无拉伸、UV 正确）
- [ ] 鼠标在角色上可点击，空白区域穿透到桌面
- [ ] 窗口始终置顶
- [ ] 启动 Python 后端后，UE 自动连接 WebSocket
- [ ] 发送聊天消息 → UE 角色切换为 thinking 动画
- [ ] 回复完成后 → UE 切换为对应表情动画
- [ ] 断开 WebSocket 后自动重连

### 排查问题

| 问题 | 可能原因 | 解决方案 |
|------|----------|----------|
| 窗口不透明 | PIE 模式运行 | 必须以 Standalone Game 运行 |
| Alpha 黑色而非透明 | DX12 tearing 开启 | Config 中 r.D3D*.UseAllowTearing=0 |
| 鼠标不穿透 | ClickThrough 未启用 | BP BeginPlay 中调用 SetClickThroughMode |
| 角色不显示 | FBX 未正确导入 | 检查 SM_FoxBody 的 Mesh 引用 |
| 编译 C++ 报错 | 插件 API 不匹配 | 对照插件源码调整 TransparentWindowBPLibrary |
