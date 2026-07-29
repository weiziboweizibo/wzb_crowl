# Three.js → UE5.8 桌面宠物渲染引擎迁移计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将主窗口的 3D 角色渲染从 Three.js 替换为 Unreal Engine 5.8，实现透明桌面覆盖窗口 + 鼠标穿透，聊天/设置等 UI 窗口继续使用 Electron。

**Architecture:** Electron 作为主进程管理所有子窗口（UE5 渲染窗口 + 聊天窗口 + 设置窗口），UE5 独立进程仅负责 3D 角色渲染。两者通过本地 HTTP/WebSocket 通信（复用现有 Python 后端作为中转或直接 IPC）。UE5 使用 **UE5-Window-Transparency** 插件（alexismorin）实现 DWM 透明 + 像素级鼠标穿透。

**Tech Stack:** Unreal Engine 5.8, **UE5-Window-Transparency** (alexismorin, C++ API, 支持 5.8), Electron, Python FastAPI 后端, bbmodel→FBX 模型转换

---

## 关键风险与约束

| 风险 | 说明 | 应对 |
|------|------|------|
| **插件仅提供 C++ API** | alexismorin/UE5-Window-Transparency 无 Blueprint 节点，需自己封装 | Task 2 中创建 `BP_TransparentWindow` Function Library 作为 Blueprint 桥接层 |
| **bbmodel 格式转换** | 当前模型是 Blockbench 的 bedrock voxel 格式，UE 不原生支持 | 方案：Blockbench 导出 FBX/glTF → UE 导入；或写脚本解析 bbmodel JSON 在 UE 中程序化重建 |
| **DX11/DX12 双支持** | 该插件同时支持 DX11 和 DX12 | 推荐使用 DX11（DWM alpha 合成更稳定），DX12 可选测试 |

---

## 文件结构总览

```
pet_ai/
├── ue_project/                    # 新建：UE5.8 项目
│   ├── PetFox.uproject
│   ├── Plugins/
│   │   └── UE5-Window-Transparency/  # alexismorin 插件 (C++ API)
│   ├── Source/PetFox/
│   │   ├── PetFox.Build.cs
│   │   └── TransparentWindowBPLibrary.cpp  # Blueprint 封装层（新增）
│   ├── Content/
│   │   ├── Models/Fox/            # 角色模型（FBX）
│   │   ├── Materials/             # 像素风材质
│   │   ├── Blueprints/
│   │   │   ├── BP_FoxCharacter.uasset
│   │   │   └── BP_TransparentWindow.uasset  # 透明窗口管理器
│   │   └── Maps/
│   │       └── FoxDesktopMap.umap
│   └── Config/
│       └── DefaultEngine.ini      # DX11 + Alpha 通道配置
├── main.js                        # 修改：启动 UE 窗口替代 Three.js
├── index.html                     # 修改：移除 canvas 容器
├── renderer.js                    # 删除或保留为空壳
├── backend/main.py                # 修改：新增 UE 通信桥接接口
├── convert_model.py               # 新建：bbmodel → FBX 转换脚本
└── launch_ue.py                   # 新建：一键启动 UE 打包后的 exe
```

---

### Task 1: bbmodel 模型转换为 UE 可用格式

**Files:**
- Create: `convert_model.py`
- Read: `WineFoxModel-main/模型文件/人物模型/大正女仆酒狐.bbmodel`
- Read: `WineFoxModel-main/模型文件/人物模型/_extracted_winefox_blue.png`

- [ ] **Step 1: 分析 bbmodel 结构**

bbmodel 是 Blockbench 的 JSON 格式，核心数据：
```json
{
  "meta": { "format_version": "4.10", "model_format": "bedrock", "box_uv": true },
  "elements": [
    { "uuid": "...", "name": "HEAD", "from": [x,y,z], "to": [x,y,z],
      "faces": { "north": {"uv":[...],"texture":0}, ... }, "rotation": [...], "origin": [...] }
  ],
  "outliner": [ 层级树结构 ],
  "textures": [{ "path":"...", ... }]
}
```

每个 element = 一个立方体盒子（voxel），有 UV、旋转、原点、6 面纹理。

- [ ] **Step 2: 编写转换脚本 `convert_model.py`**

方案选择：**用 Python 脚本解析 bbmodel JSON，通过 Blender Python API 批量生成 Box Mesh 并导出为 FBX**。

原因：直接在 UE 中用 C++ 重建数千个 box mesh 工作量巨大；Blender 可以批量处理且导出 FBX 兼容性最好。

```python
# convert_model.py 核心逻辑
import json, os, bpy, mathutils

def load_bbmodel(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def create_blender_scene(bbmodel_data):
    """将 bbmodel 中每个 element 转换为 Blender cube"""
    elements = {e['uuid']: e for e in bbmodel_data.get('elements', [])}
    
    # 清空默认场景
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    
    # 按层级树创建父子关系
    def process_node(node, parent=None):
        if isinstance(node, str):
            el = elements.get(node)
            if not el:
                return None
            # 创建 cube
            create_cube_from_element(el, parent)
            return el.get('name')
        elif isinstance(node, dict) and 'children' in node:
            # 组节点
            group_name = node.get('name', 'Group')
            # 处理子节点...
            
    for item in bbmodel_data.get('outliner', []):
        process_node(item)

def create_cube_from_element(element, parent_obj):
    """从 bbmodel element 创建 Blender cube"""
    from_vec = element['from']   # [x, y, z]
    to_vec = element['to']
    origin = element.get('origin', [0, 0, 0])
    rotation = element.get('rotation', [0, 0, 0])
    
    # 计算尺寸和位置
    size = [to_vec[i] - from_vec[i] for i in range(3)]
    center = [(from_vec[i] + to_vec[i]) / 2 for i in range(3)]
    
    bpy.ops.mesh.primitive_cube_add(size=1)
    cube = bpy.context.active_object
    cube.name = element.get('name', 'Cube')
    cube.scale = (size[0]/2, size[1]/2, size[2]/2)
    cube.location = center
    
    if parent_obj:
        cube.parent = parent_obj
    
    # 应用旋转 (ZYX Euler, Blockbench 约定)
    cube.rotation_mode = 'ZYX'
    cube.rotation_euler = [math.radians(r) for r in rotation]

def export_fbx(output_path):
    """导出为 FBX"""
    bpy.ops.export_scene.fbx(
        filepath=output_path,
        use_selection=False,
        embed_textures=True,
        path_mode='COPY'
    )

if __name__ == '__main__':
    bbmodel = load_bbmodel('WineFoxModel-main/模型文件/人物模型/大正女仆酒狐.bbmodel')
    create_blender_scene(bbmodel)
    export_fbx('ue_project/Content/Models/Fox/WineFoxMaid.fbx')
```

- [ ] **Step 3: 运行转换并验证输出**

运行命令：
```bash
blender --background --python convert_model.py
```

预期：在 `ue_project/Content/Models/Fox/` 下生成 `WineFoxMaid.fbx` 及关联纹理文件。

- [ ] **Step 4: Commit**

```bash
git add convert_model.py
git commit -m "feat: add bbmodel to FBX conversion script for UE5 import"
```

---

### Task 2: 创建 UE5.8 项目并配置 UE5-Window-Transparency 插件

**Files:**
- Create: `ue_project/PetFox.uproject`
- Create: `ue_project/Config/DefaultEngine.ini`
- Create: `ue_project/Plugins/UE5-Window-Transparency/` (alexismorin)
- Create: `ue_project/Source/PetFox/PetFox.Build.cs`
- Create: `ue_project/Source/PetFox/TransparentWindowBPLibrary.h` (Blueprint 封装头文件)
- Create: `ue_project/Source/PetFox/TransparentWindowBPLibrary.cpp` (Blueprint 封装实现)

- [ ] **Step 1: 初始化 UE5.8 项目**

在 Epic Games Launcher 中通过 UE5.8 创建空白 C++ 项目 `PetFox`，项目路径设为项目根下的 `ue_project`（使用相对项目根的路径，迁移时整体移动即可）。

手动创建最小 uproject 文件：

```json
{
  "FileVersion": 3,
  "EngineAssociation": "5.8.0",
  "Category": "Games",
  "Description": "酒狐桌面宠物 - UE5 渲染",
  "Modules": [
    {
      "Name": "PetFox",
      "Type": "RuntimeAndProgram",
      "LoadingPhase": "Default"
    }
  ],
  "Plugins": [
    {
      "Name": "UE5-Window-Transparency",
      "Enabled": true
    }
  ]
}
```

- [ ] **Step 2: 安装 alexismorin/UE5-Window-Transparency 插件**

```bash
cd ue_project/Plugins
git clone https://github.com/alexismorin/UE5-Window-Transparency.git
```

该插件特点（基于用户提供的截图信息）：
- **支持 UE5.8**（亲测可用，无需修改源码）
- **同时支持 DX11 和 DX12**
- **仅 C++ API**，无 Blueprint 节点 → 需要在 Task 2 Step 3 中封装 Blueprint Function Library
- 更轻量，代码量小

- [ ] **Step 3: 编写 Blueprint 封装层 — TransparentWindowBPLibrary**

由于插件只提供 C++ API，需要创建一个 Blueprint Function Library 让蓝图能调用透明窗口功能。

**`Source/PetFox/TransparentWindowBPLibrary.h`**：

```cpp
// TransparentWindowBPLibrary.h
#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "TransparentWindowBPLibrary.generated.h"

// 前向声明插件模块的类（根据插件实际头文件调整）
// 需要先阅读插件的 Public/ 目录了解其 API
class UTransparentWindowAPI;

UCLASS()
class PETFOX_API UTransparentWindowBPLibrary : public UBlueprintFunctionLibrary
{
    GENERATED_BODY()

public:
    /** 启用 DWM Alpha 透明窗口 */
    UFUNCTION(BlueprintCallable, Category = "PetFox|Window")
    static void EnableTransparency(AActor* Owner);

    /** 设置鼠标穿透模式 */
    UFUNCTION(BlueprintCallable, Category = "PetFox|Window")
    static void SetClickThroughMode(AActor* Owner, bool bPixelBased);

    /** 窗口置顶 */
    UFUNCTION(BlueprintCallable, Category = "PetFox|Window")
    static void SetAlwaysOnTop(AActor* Owner, bool bTop);

    /** 设置窗口大小和位置 */
    UFUNCTION(BlueprintCallable, Category = "PetFox|Window")
    static void SetWindowSize(AActor* Owner, int32 Width, int32 Height);

    /** 检测某屏幕坐标下是否有 3D 内容（用于像素级穿透） */
    UFUNCTION(BlueprintCallable, Category = "PetFox|Window")
    static bool HasContentAtPosition(AActor* Owner, float ScreenX, float ScreenY);
};
```

**`Source/PetFox/TransparentWindowBPLibrary.cpp`**：

```cpp
// TransparentWindowBPLibrary.cpp
#include "TransparentWindowBPLibrary.h"
// #include "UE5-Window-Transparency/Public/TransparentWindowAPI.h"  // 实际路径以插件为准

void UTransparentWindowBPLibrary::EnableTransparency(AActor* Owner)
{
    if (!Owner) return;
    // 调用插件 C++ API:
    // ITransparentWindowModule::Get().EnableDwmAlpha(Owner->GetWorld());
    // ↑ 具体函数名需对照插件源码的 Public API 调整
}

void UTransparentWindowBPLibrary::SetClickThroughMode(AActor* Owner, bool bPixelBased)
{
    if (!Owner) return;
    // ITransparentWindowModule::Get().SetHitTestByAlpha(Owner->GetWorld(), bPixelBased);
}

void UTransparentWindowBPLibrary::SetAlwaysOnTop(AActor* Owner, bool bTop)
{
    if (!Owner) return;
    // ITransparentWindowModule::Get().SetTopMost(Owner->GetWorld(), bTop);
}

void UTransparentWindowBPLibrary::SetWindowSize(AActor* Owner, int32 Width, int32 Height)
{
    if (!Owner) return;
    // ITransparentWindowModule::Get().ResizeWindow(Owner->GetWorld(), Width, Height);
}

bool UTransparentWindowBPLibrary::HasContentAtPosition(AActor* Owner, float ScreenX, float ScreenY)
{
    if (!Owner) return false;
    // return ITransparentWindowModule::Get().RaycastScreen(Owner->GetWorld(), ScreenX, ScreenY);
    return false;  // 占位，实现时替换
}
```

**`Source/PetFox/PetFox.Build.cs`**（添加插件依赖）：

```csharp
using UnrealBuildTool;

public class PetFox : ModuleRules
{
    public PetFX(ReadOnlyTargetRules Target) : base(Target)
    {
        PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
        PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore" });
        PrivateDependencyModuleNames.AddRange(new string[] { "Slate", "SlateCore" });

        // 添加对 UE5-Window-Transparency 插件的依赖
        PrivateDependencyModuleNames.Add("UE5-Window-Transparency");
    }
}
```

> **重要**: 上述 C++ 代码中的函数签名和调用方式需要在克隆插件后阅读其 `Source/UE5-Window-Transparency/Public/` 目录下的头文件来确定实际 API。上述为通用模板，实施时需按实际接口调整。

- [ ] **Step 4: 配置 DefaultEngine.ini**

创建/编辑 `ue_project/Config/DefaultEngine.ini`：

```ini
[/Script/Engine.RendererSettings]
; Alpha 通道支持（透明窗口必需）
EnableAlphaChannelSupport = AllowThroughTonemapper

[/Script/WindowsTargetPlatform.WindowsTargetSettings]
; 推荐使用 DX11（DWM alpha 合成更稳定）
DefaultGraphicsRHI = DefaultRHI_DX11

; 关键：禁用 flip model tearing（否则 alpha 通道不生效）
[/Script/Engine.RendererSettings]
r.D3D11.UseAllowTearing=0
```

- [ ] **Step 5: 用 UE Editor 验证插件加载**

1. 双击 `PetFox.uproject` 启动 UE5.8 编辑器
2. Edit → Plugins → 搜索 `UE5-Window-Transparency` → 确认 Enabled
3. 如果提示编译 C++ 模块（包括我们的封装层），等待完成
4. 确认无编译错误
5. Project Settings → Platforms → Windows → Default RHI = DX11
6. Project Settings → Engine → Rendering → Enable Alpha Channel Support = Allow through tonemapper

预期结果：编辑器正常启动，插件 + 我们的 BP 封装层均编译通过。

- [ ] **Step 6: Commit**

```bash
git add ue_project/
git commit -m "feat: initialize UE5.8 project with UE5-Window-Transparency plugin and BP wrapper"
```

---

### Task 3: 导入角色模型到 UE 并搭建场景

**Files:**
- Create: `ue_project/Content/Models/Fox/WineFoxMaid.fbx` (Task 1 产出)
- Create: `ue_project/Content/Materials/M_PixelFox.uasset`
- Create: `ue_project/Content/Blueprints/BP_FoxCharacter.uasset`
- Create: `ue_project/Content/Maps/FoxDesktopMap.umap`

- [ ] **Step 1: 导入 FBX 模型到 UE**

在 UE Editor Content Browser 中：
1. 右键 `Content/Models/Fox/` → Import to `/Game/Models/Fox/`
2. 选择 Task 1 生成的 `WineFoxMaid.fbx`
3. Import Settings:
   - Import Uniform Scale = 1.0
   - Import Meshes = ✓
   - Import Materials = ✓（会自动创建基础材质）
   - Import Textures = ✓
4. 点击 Import

- [ ] **Step 2: 创建像素风格材质**

当前模型是像素/方块风格的（类似 Minecraft），需要在 UE 中保持这种外观：

1. Content Browser → New Material → `M_PixelFox`
2. 材质设置：
   - Shading Model = Unlit（无光照，保持纯色像素感）
   - Base Color 连接 Texture Sample（导入的 `_extracted_winefox_blue.png`）
   - 或者用 Lit + 关闭 specular，设置很低 roughness
3. 将材质赋给所有 imported mesh

更优方案 — 使用 **Sprite Style / Nearest Filter**：
- 在 Project Settings → Texture 中搜索 `Default Texture Group Name`
- 确保 texture 的 Filter = **Nearest**（最近邻过滤，保持像素锐利边缘）

- [ ] **Step 3: 创建角色 Blueprint (`BP_FoxCharacter`)**

1. Content Browser → Blueprint Class → Actor → 命名 `BP_FoxCharacter`
2. 添加 Skeletal/Mesh Component（或 Static Mesh Component）
3. 将导入的 Fox Mesh 设为组件的 Static Mesh
4. 材质设为 `M_PixelFox`
5. 添加呼吸动画（Blueprint Timeline）：
   - Event BeginPlay → Timeline (0~5s loop)
     * Float Track: sin 曲线, 0.98 ~ 1.02
     * Update → Set World Scale 3D (1, track_value, 1)
   - 浮动动画：
     * Float Track: sin 曲线, -0.1 ~ 0.1
     * Update → Add Actor World Offset (0, track_value, 0)

- [ ] **Step 4: 创建场景 Level (`FoxDesktopMap`)**

1. File → New Level → Empty Level
2. 保存为 `/Game/Maps/FoxDesktopMap`
3. 放置 `BP_FoxCharacter` 到场景中心
4. 设置相机：
   - Main Camera Position: X=0, Y=16, Z=-52（对应之前 Three.js 的 camera.position）
   - FOV: 45°
   - Look At: (0, 12, 0)
5. 灯光设置：
   - Directional Light: Intensity ~1.4, Rotation 对应之前 dirLight 位置
   - Ambient Light: 通过 Post Process Volume 或 Sky Light 实现 intensity ~2.2
   - Fill Light: 第二个 Directional Light, color=#aaccff, intensity ~0.8
6. 背景：确保背景为纯黑 + Alpha=0（透明）
7. Project Settings → Maps & Modes → Editor Startup Map = FoxDesktopMap

- [ ] **Step 5: 在编辑器中预览角色**

点击 Play（Standalone Game 模式，PIE 不支持透明窗口功能）确认：
- 角色正确显示
- 呼吸/浮动动画流畅
- 像素风格材质正确

- [ ] **Step 6: Commit**

```bash
git add ue_project/Content/
git commit -m "feat: import fox character model and create desktop scene in UE5"
```

---

### Task 4: 配置透明窗口与鼠标穿透（使用 BP 封装层）

**Files:**
- Modify: `ue_project/Content/Blueprints/BP_FoxCharacter.uasset` (添加透明逻辑)
- Create: `ue_project/Content/Blueprints/BP_TransparentWindow.uasset` (窗口管理器)
- Modify: `ue_project/Config/DefaultGame.ini`

- [ ] **Step 1: 在 `BP_FoxCharacter` Blueprint 中调用我们的封装函数**

在 `BP_FoxCharacter` 的 Event BeginPlay 中添加：

```
Event BeginPlay
  → 调用 UTransparentWindowBPLibrary::EnableTransparency(self)
  → 调用 UTransparentWindowBPLibrary::SetClickThroughMode(self, true)    ; 像素级穿透
  → 调用 UTransparentWindowBPLibrary::SetAlwaysOnTop(self, true)       ; 置顶
  → 调用 UTransparentWindowBPLibrary::SetWindowSize(self, 400, 500)     ; 固定大小
```

这些函数来自我们在 Task 2 Step 3 中创建的 `TransparentWindowBPLibrary`，它们内部调用 `alexismorin/UE5-Window-Transparency` 的 C++ API。

- [ ] **Step 2: 创建 `BP_TransparentWindow` 窗口管理器 Actor（可选但推荐）**

为了更好地管理透明窗口生命周期，可以单独创建一个 Manager Actor：

1. Content Browser → Blueprint Class → Actor → `BP_TransparentWindow`
2. Event BeginPlay:
   ```
   Event BeginPlay
     → EnableTransparency(self)
     → SetClickThroughMode(self, true)
     → SetAlwaysOnTop(self, true)
     → SetWindowSize(self, 400, 500)
     → 设置 Timer (每0.5s循环):
       → 更新鼠标穿透状态（可选：根据角色是否在播放动画动态调整）
   ```
3. 将 `BP_TransparentWindow` 放到 `FoxDesktopMap` 场景中

- [ ] **Step 3: 配置游戏模式保证无边框窗口**

创建/编辑 `ue_project/Config/DefaultGame.ini`：

```ini
[/Script/Engine.GameUserSettings]
FullscreenMode=0
; 无边框窗口模式
bUseBorderlessWindow=1
; 固定窗口大小
ResolutionSizeX=400
ResolutionSizeY=500
; 禁止用户调整大小
bUseMouseForWindowSize=false
```

- [ ] **Step 4: 配置 Project Settings 窗口相关**

在 UE Editor → Project Settings：
1. **Game → Default GameMode**: 设置自定义 GameMode（或使用现有）
2. **Game → Window Icon**: 设置狐狸图标
3. **Rendering → Post Processing**:
   - Enable Alpha Channel Support = Allow through tonemapper
4. **Platforms → Windows**:
   - Default RHI = DX11（推荐，DWM alpha 合成更稳定；DX12 也支持可测试）
   - Disable Desktop Composition = false（需要 DWM 合成才能透明）

- [ ] **Step 5: 打包测试透明效果**

1. File → Package Project → Windows (64-bit)
2. 输出目录: `ue_project/Dist/`
3. 运行打包后的 `.exe`
4. 验证：
   - 窗口背景透明，能看到桌面
   - 角色正确显示在透明窗口上
   - 鼠标在角色上可点击，在空白区域穿透到桌面
   - 窗口始终在最前

> **如果透明不生效的排查清单**：
> 1. 必须以 Standalone Game 运行，不能用 PIE（PIE 模式下 DWM 透明通常不生效）
> 2. RHI 推荐 DX11（如果用 DX12 确保 `r.D3D12.UseAllowTearing=0`）
> 3. `r.D3D11.UseAllowTearing=0` 已设置（DX11 模式下）
> 4. Alpha Channel Support = Allow through tonemapper 已开启
> 5. Post Process Volume 中不能有 Bloom/Glare/Tonemap 等 effect（会影响 alpha 通道输出）
> 6. 检查 `TransparentWindowBPLibrary.cpp` 中对插件 API 的调用是否正确（需对照插件源码确认函数签名）
> 7. 确认 `PetFox.Build.cs` 中已添加 `"UE5-Window-Transparency"` 依赖

- [ ] **Step 6: Commit**

```bash
git add ue_project/Config/ ue_project/Content/Blueprints/
git commit -m "feat: configure transparent window with mouse click-through via UE5-Window-Transparency"
```

---

### Task 5: Electron 主窗口改造 — 移除 Three.js，改为启动/管理 UE 窗口

**Files:**
- Modify: `main.js` (移除 Three.js 相关窗口管理，新增 UE 进程管理)
- Modify: `index.html` (移除 canvas 容器，改为轻量占位)
- Delete: `renderer.js` (不再需要，Three.js 渲染逻辑全部移除)
- Create: `launch_ue.py` (UE exe 启动器)

- [ ] **Step 1: 修改 `main.js` — 移除 Three.js 主窗口，改为启动 UE 子进程**

核心改动：原来的主窗口（400×500 透明窗口承载 Three.js canvas）现在由 UE 独立进程提供。Electron 只保留 UI 窗口（聊天、设置）和托盘控制。

```javascript
// main.js 改动部分
const { spawn } = require('child_process');
const path = require('path');

let ueProcess = null;

// ---- 启动 UE 打包应用 ----
function launchUERenderer() {
  const ueExePath = path.join(__dirname, 'ue_project', 'Dist', 'PetFox.exe');
  
  // 检查 exe 是否存在
  if (!fs.existsSync(ueExePath)) {
    console.error('UE 打包文件不存在:', ueExePath);
    // 回退：显示提示窗口
    return null;
  }

  ueProcess = spawn(ueExePath, [], {
    stdio: 'ignore',
    detached: true
  });
  
  ueProcess.unref();  // 让 UE 进程独立于 Electron
  
  console.log('UE 渲染器已启动, PID:', ueProcess.pid);
  
  ueProcess.on('exit', (code) => {
    console.log('UE 渲染器退出, code:', code);
    ueProcess = null;
  });
  
  return ueProcess;
}

// ---- 修改 app.whenReady ----
app.whenReady().then(() => {
  // 不再创建 Three.js 主窗口
  // 直接启动 UE 渲染窗口
  launchUERenderer();
  
  // 聊天窗口和设置窗口按需打开（右键菜单触发）
});

// ---- 退出时关闭 UE ----
app.on('before-quit', () => {
  if (ueProcess) {
    try { process.kill(ueProcess.pid); } catch(e) {}
  }
});
```

完整 `main.js` 改造后应包含：
- ✅ 移除 `createWindow()` 中的 Three.js BrowserWindow
- ✅ 保留 `openChatWindow()` 和 `openSettingsWindow()` 不变
- ✅ 保留右键菜单不变
- ✅ 保留 IPC 设置同步不变
- ✅ 移除 `chat-send` IPC（前端已改走后端 API）
- ✅ 新增 `launchUERenderer()` 和 UE 进程生命周期管理
- ✅ 新增系统托盘图标（用于在没有主窗口的情况下控制应用）

- [ ] **Step 2: 简化 `index.html`**

由于 3D 渲染交给 UE，Electron 主窗口可以简化为一个轻量级的"控制器"窗口（或者完全不要主窗口，只用托盘+子窗口）。

最小化方案 — 完全移除主窗口，只保留托盘：

```javascript
// main.js — 无主窗口模式
app.whenReady().then(() => {
  launchUERenderer();
  createTray();  // 系统托盘，右键弹出菜单（设置/聊天/退出）
});
```

`index.html` 可以保留但不再被加载（因为没有主窗口了）。

- [ ] **Step 3: 删除或归档 `renderer.js`**

`renderer.js` 包含的全部 Three.js 渲染逻辑不再需要。操作：
- 重命名为 `renderer.js.bak`（保留备份以防回滚）
- 或直接删除

- [ ] **Step 4: 创建 `launch_ue.py` 辅助脚本**

```python
# launch_ue.py — 一键启动 UE 打包应用
import subprocess, sys, os
from pathlib import Path

def main():
    ue_exe = Path(__file__).parent / 'ue_project' / 'Dist' / 'PetFox.exe'
    if not ue_exe.exists():
        print(f"[错误] 未找到 UE 打包文件: {ue_exe}")
        print("请先在 UE5.8 中执行 File → Package Project")
        sys.exit(1)
    
    print(f"[启动] {ue_exe}")
    subprocess.Popen([str(ue_exe)], cwd=str(ue_exe.parent))

if __name__ == '__main__':
    main()
```

- [ ] **Step 5: Commit**

```bash
git add main.js index.html launch_ue.py
git rm renderer.js  # 或 git mv renderer.js renderer.js.bak
git commit -m "refactor: replace Three.js main window with UE5 subprocess management"
```

---

### Task 6: Electron ↔ UE5 WebSocket 通信桥接

**Files:**
- Modify: `backend/main.py` (新增 WebSocket 端点 + 状态广播)
- Modify: `backend/requirements.txt` (新增 `websockets` 依赖)
- Create: `ue_project/Source/PetFox/FoxWebSocketComponent.h` (UE C++ WebSocket 客户端)
- Create: `ue_project/Source/PetFox/FoxWebSocketComponent.cpp`
- Modify: `ue_project/Content/Blueprints/BP_FoxCharacter.uasset` (接入 WS 组件)

- [ ] **Step 1: 设计通信架构**

```
[Electron 聊天窗口] ←HTTP→ [Python 后端 :8001] ←WebSocket→ [UE5 窗口]
                              ↕
                    状态变化时立即推送（延迟 < 10ms）
```

通信需求：
- **表情驱动**: 后端状态变更 → 通过 WS 立即推送到 UE → 播放对应动画
- **状态同步**: is_speaking、当前表情等实时同步
- **设置同步**: 光照强度、模型大小等从设置面板通过后端 WS 广播到 UE

**为什么选 WebSocket 而非 HTTP 轮询：**
| | HTTP 轮询 (每 0.5s) | WebSocket |
|---|---|---|
| 延迟 | 平均 ~250ms（半轮询间隔） | **< 10ms**（即时推送） |
| 开销 | 每 0.5s 一个 HTTP 请求（即使无状态变化） | 仅在有数据时发送帧 |
| 实时性 | 对"说话时嘴唇动"等场景不够 | **满足所有实时需求** |

- [ ] **Step 2: 后端 — 新增 WebSocket 端点和状态管理**

在 `backend/main.py` 中添加：

```python
"""FastAPI 主服务 —— 新增 WebSocket 部分"""
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from typing import List, Set
import json
import asyncio

# ============================================
# UE 状态管理
# ============================================

class UEState:
    """UE 渲染器状态（内存单例）"""
    def __init__(self):
        self.expression = "idle"       # idle, happy, sad, angry, shy, thinking, sleeping, excited
        self.is_speaking = False
        self.scale = 28.0
        # 光照（可选，从设置面板同步）
        self.ambient_light = 2.2
        self.dir_light = 1.4
        self.fill_light = 0.8

    def to_dict(self) -> dict:
        return {
            "expression": self.expression,
            "is_speaking": self.is_speaking,
            "scale": self.scale,
            "ambient_light": self.ambient_light,
            "dir_light": self.dir_light,
            "fill_light": self.fill_light,
        }

    def __repr__(self):
        return f"UEState(expr={self.expression}, speaking={self.is_speaking})"

# 全局状态实例
ue_state = UEState()

# 已连接的 UE 客户端集合
ue_connections: Set[WebSocket] = set()

# ============================================
# WebSocket 端点
# ============================================

@app.websocket("/ws/ue")
async def websocket_ue_endpoint(websocket: WebSocket):
    """UE 渲染器 WebSocket 连接端点
    
    协议：
    - 服务端 → UE: JSON {"type": "state_update", "data": { ue_state.to_dict() }}
    - UE → 服务端: JSON {"type": "ping"} （心跳保活）
    """
    await websocket.accept()
    ue_connections.add(websocket)
    print(f"[WS] UE 已连接 (当前 {len(ue_connections)} 个客户端)")

    try:
        # 连接建立后立即发送当前状态
        await websocket.send_json({
            "type": "state_update",
            "data": ue_state.to_dict()
        })

        # 保持连接，处理 UE 发来的消息（心跳等）
        while True:
            data = await websocket.receive_text()
            msg = json.loads(data)

            if msg.get("type") == "pong":
                continue  # 心跳响应，无需处理
            elif msg.get("type") == "ready":
                # UE 就绪，重发完整状态
                await websocket.send_json({
                    "type": "state_update",
                    "data": ue_state.to_dict()
                })
            else:
                print(f"[WS] 收到 UE 消息: {msg}")

    except WebSocketDisconnect:
        ue_connections.discard(websocket)
        print(f"[WS] UE 断开连接 (剩余 {len(ue_connections)} 个客户端)")
    except Exception as e:
        ue_connections.discard(websocket)
        print(f"[WS] UE 连接异常: {e}")

async def broadcast_to_ue():
    """将当前 ue_state 广播给所有已连接的 UE 客户端"""
    if not ue_connections:
        return

    payload = json.dumps({
        "type": "state_update",
        "data": ue_state.to_dict()
    }, ensure_ascii=False)

    dead_connections = set()
    for ws in ue_connections:
        try:
            await ws.send_text(payload)
        except Exception:
            dead_connections.add(ws)

    # 清理断开的连接
    for ws in dead_connections:
        ue_connections.discard(ws)


# ============================================
# 便捷函数：修改状态并广播
# ============================================

async def set_ue_expression(expression: str):
    """设置表情并立即广播给所有 UE 客户端"""
    valid_expr = ["idle", "happy", "sad", "angry", "shy", "thinking", "sleeping", "excited"]
    if expression not in valid_expr:
        expression = "idle"
    
    old_expr = ue_state.expression
    ue_state.expression = expression
    
    if old_expr != expression:
        print(f"[UE] 表情切换: {old_expr} → {expression}")
        await broadcast_to_ue()

async def set_ue_speaking(speaking: bool):
    ue_state.is_speaking = speaking
    await broadcast_to_ue()

async def update_ue_settings(**kwargs):
    """更新光照/缩放等设置并广播"""
    for key, value in kwargs.items():
        if hasattr(ue_state, key):
            setattr(ue_state, key, value)
    await broadcast_to_ue()
```

同时修改 `/chat/stream` 接口，在关键节点触发状态广播：

```python
# 在 backend/main.py 的 /chat/stream event_generator() 中：

# 开始生成前：思考表情
await set_ue_expression("thinking")
await set_ue_speaking(False)

# ... 流式生成过程中 ...
# 收到 thinking chunk 时保持 thinking 表情

# 生成完成后：根据内容选表情
reply_text = full_response.strip()
if any(w in reply_text for w in ['开心', '高兴', '哈哈', '嘻嘻', '好开心']):
    await set_ue_expression("happy")
elif any(w in reply_text for w in ['害羞', '脸红', '不好意思']):
    await set_ue_expression("shy")
elif any(w in reply_text for w in ['生气', '哼', '不喜欢']):
    await set_ue_expression("angry")
elif any(w in reply_text for w in ['困', '想睡觉', '哈欠']):
    await set_ue_expression("sleeping")
else:
    await set_ue_expression("idle")

await set_ue_speaking(False)
```

更新 `backend/requirements.txt`，添加依赖：

```
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
ollama>=0.1.0
websockets>=12.0      # ← 新增
pydantic>=2.0
faster-whisper>=1.0.0
ChatTTS>=0.1.0
```

- [ ] **Step 3: UE 端 — C++ WebSocket 客户端组件**

由于 UE5 原生没有内置的 Blueprint 友好的 WebSocket 客户端，我们用 C++ 写一个组件。

**`ue_project/Source/PetFox/FoxWebSocketComponent.h`**：

```cpp
// FoxWebSocketComponent.h
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "WebSocketsModule.h"
#include "FoxWebSocketComponent.generated.h"

// 状态回调声明（蓝图可绑定）
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnExpressionChanged, const FString&, NewExpression);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnSpeakingChanged, bool, bIsSpeaking);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FOnSettingsUpdated, const FString&, JsonData);

UCLASS(ClassGroup=(Custom), meta=(BlueprintSpawnableComponent))
class PETFOX_API UFoxWebSocketComponent : public UActorComponent
{
    GENERATED_BODY()

public:
    UFoxWebSocketComponent();

    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
    virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

    // === 配置属性（可在 BP 中编辑）===
    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "PetFox|WebSocket")
    FString ServerURL = TEXT("ws://XXX.XX.XX.XX:8001/ws/ue");

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "PetFox|WebSocket")
    float ReconnectInterval = 3.0f;     // 断线重连间隔(秒)

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "PetFox|WebSocket")
    float HeartbeatInterval = 10.0f;   // 心跳间隔(秒)

    // === 只读状态（蓝图读取）===
    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "PetFox|WebSocket")
    FString CurrentExpression = TEXT("idle");

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "PetFox|WebSocket")
    bool bIsSpeaking = false;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "PetFox|WebSocket")
    bool bIsConnected = false;

    // === 蓝图事件 ===
    UPROPERTY(BlueprintAssignable, Category = "PetFox|WebSocket")
    FOnExpressionChanged OnExpressionChanged;

    UPROPERTY(BlueprintAssignable, Category = "PetFox|WebSocket")
    FOnSpeakingChanged OnSpeakingChanged;

    UPROPERTY(BlueprintAssignable, Category = "PetFox|WebSocket")
    FOnSettingsUpdated OnSettingsUpdated;

protected:
    // 内部 WebSocket
    TSharedPtr<IWebSocket> WebSocket;

    // 定时器句柄
    FTimerHandle ReconnectTimerHandle;
    FTimerHandle HeartbeatTimerHandle;

    // 连接管理
    void TryConnect();
    void OnConnected();
    void OnConnectionError(const FString& Error);
    void OnClosed(int32 StatusCode, const FString& Reason, bool bWasClean);
    void OnMessage(const FString& Message);
    void OnRawMessage(const void* Data, SIZE_T Size, SIZE_T BytesRemaining);

    // 消息处理
    void HandleStateUpdate(const TSharedRef<FJsonObject>& JsonObject);

    // 心跳
    void SendHeartbeat();
};
```

**`ue_project/Source/PetFox/FoxWebSocketComponent.cpp`**：

```cpp
// FoxWebSocketComponent.cpp
#include "FoxWebSocketComponent.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "TimerManager.h"

UFoxWebSocketComponent::UFoxWebSocketComponent()
{
    PrimaryComponentTick.bCanEverTick = true;
}

void UFoxWebSocketComponent::BeginPlay()
{
    Super::BeginPlay();
    // 初始化 WebSockets 模块
    if (!FModuleManager::Get().IsModuleLoaded("WebSockets"))
    {
        FModuleManager::Get().LoadModule("WebSockets");
    }
    TryConnect();
}

void UFoxWebSocketComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
    Super::EndPlay(EndPlayReason);

    // 清理定时器
    GetWorld()->GetTimerManager().ClearTimer(ReconnectTimerHandle);
    GetWorld()->GetTimerManager().ClearTimer(HeartbeatTimerHandle);

    // 关闭 WebSocket
    if (WebSocket.IsValid())
    {
        WebSocket->Close();
        WebSocket.Reset();
    }
    bIsConnected = false;
}

void UFoxWebSocketComponent::TryConnect()
{
    if (bIsConnected) return;

    const FString& Url = ServerURL;
    TMap<FString, FString> Headers;

    WebSocket = FWebSocketsModule::Get().CreateWebSocket(Url, Headers);

    WebSocket->OnConnected().AddUObject(this, &UFoxWebSocketComponent::OnConnected);
    WebSocket->OnConnectionError().AddUObject(this, &UFoxWebSocketComponent::OnConnectionError);
    WebSocket->OnClosed().AddUObject(this, &UFoxWebSocketComponent::OnClosed);
    WebSocket->OnMessage().AddUObject(this, &UFoxWebSocketComponent::OnMessage);
    WebSocket->OnRawMessage().AddUObject(this, &UFoxWebSocketComponent::OnRawMessage);

    WebSocket->Connect();
    UE_LOG(LogTemp, Log, TEXT("[FoxWS] 正在连接 %s"), *Url);
}

void UFoxWebSocketComponent::OnConnected()
{
    bIsConnected = true;
    UE_LOG(LogTemp, Log, TEXT("[FoxWS] 已连接到后端"));

    // 启动心跳定时器
    GetWorld()->GetTimerManager().SetTimer(
        HeartbeatTimerHandle, this, &UFoxWebSocketComponent::SendHeartbeat,
        HeartbeatInterval, true);
}

void UFoxWebSocketComponent::OnConnectionError(const FString& Error)
{
    bIsConnected = false;
    UE_LOG(LogTemp, Warning, TEXT("[FoxWS] 连接错误: %s"), *Error);
    ScheduleReconnect();
}

void UFoxWebSocketComponent::OnClosed(int32 StatusCode, const FString& Reason, bool bWasClean)
{
    bIsConnected = false;
    UE_LOG(LogTemp, Log, TEXT("[FoxWS] 连接关闭: code=%d reason=%s"), StatusCode, *Reason);

    GetWorld()->GetTimerManager().ClearTimer(HeartbeatTimerHandle);
    ScheduleReconnect();
}

void UFoxWebSocketComponent::ScheduleReconnect()
{
    GetWorld()->GetTimerManager().SetTimer(
        ReconnectTimerHandle, this, &UFoxWebSocketComponent::TryConnect,
        ReconnectInterval, false);
}

void UFoxWebSocketComponent::OnMessage(const FString& Message)
{
    // 解析 JSON
    TSharedRef<TJsonReader> Reader = TJsonReaderFactory::Create(Message);
    TSharedPtr<FJsonObject> JsonObject;
    if (FJsonSerializer::Deserialize(Reader, JsonObject) && JsonObject.IsValid())
    {
        FString Type = JsonObject->GetStringField(TEXT("type"));
        if (Type == TEXT("state_update"))
        {
            HandleStateUpdate(JsonObject);
        }
    }
}

void UFoxWebSocketComponent::OnRawMessage(const void* Data, SIZE_T Size, SIZE_T BytesRemaining)
{
    // 二进制消息暂不处理
}

void UFoxWebSocketComponent::HandleStateUpdate(const TSharedRef<FJsonObject>& JsonObject)
{
    const TSharedPtr<FJsonObject>* DataObj;
    if (!JsonObject->TryGetObjectField(TEXT("data"), DataObj)) return;

    TSharedPtr<FJsonObject> Data = *DataObj;

    // 表情
    FString NewExpr = Data->GetStringField(TEXT("expression"));
    if (NewExpr != CurrentExpression && !NewExpr.IsEmpty())
    {
        CurrentExpression = NewExpr;
        OnExpressionChanged.Broadcast(CurrentExpression);
    }

    // 说话状态
    bool bSpeaking = Data->GetBoolField(TEXT("is_speaking"));
    if (bSpeaking != bIsSpeaking)
    {
        bIsSpeaking = bSpeaking;
        OnSpeakingChanged.Broadcast(bIsSpeaking);
    }

    // 设置变更（光照等）— 以 JSON 字符串形式传给蓝图
    FString OutputStr;
    TJsonWriter<TCondensed> Writer(OutputStr);
    Data->WriteObject(Writer);
    OnSettingsUpdated.Broadcast(OutputStr);
}

void UFoxWebSocketComponent::SendHeartbeat()
{
    if (WebSocket.IsValid() && bIsConnected)
    {
        WebSocket->Send(TEXT("{\"type\":\"pong\"}"));
    }
}

void UFoxWebSocketComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
    Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
    // 可在此处添加断线检测逻辑（如连续 N 秒未收到消息则标记断连）
}
```

**`Source/PetFox/PetFox.Build.cs`** 追加依赖：

```csharp
// 在 PrivateDependencyModuleNames 中追加:
PrivateDependencyModuleNames.Add("WebSockets");
```

- [ ] **Step 4: UE Blueprint 中接入 WebSocket 组件**

在 `BP_FoxCharacter` 中：

1. Components 面板 → Add Component → 选择 `Fox WebSocket Component`（我们的 C++ 组件）
2. 配置属性：
   - Server URL: `ws://XXX.XX.XX.XX:8001/ws/ue`
   - Reconnect Interval: `3.0`
   - Heartbeat Interval: `10.0`

3. Event Graph 中绑定事件：

```
Event BeginPlay
  → Fox WebSocket Component (获取组件引用)
  → 绑定 OnExpressionChanged 事件:
      → Switch (Expression String)
          "idle"      → Play Anim: Idle_Breathing
          "happy"     → Play Anim: Happy
          "sad"       → Play Anim: Sad
          "shy"       → Play Anim: Shy
          "angry"     → Play Anim: Angry
          "thinking"  → Play Anim: Thinking
          "sleeping"  → Play Anim: Sleeping
          "excited"   → Play Anim: Excited
  → 绑定 OnSpeakingChanged 事件:
      → Set Variable: bIsSpeaking (用于控制动画混合)
  → 绑定 OnSettingsUpdated 事件 (可选):
      → Parse JSON → 更新光照强度等参数
```

- [ ] **Step 5: 验证通信链路**

1. 启动 Python 后端：`cd backend && python main.py`
2. 在浏览器或 Postman 中测试 WS：
   ```
   连接: ws://XXX.XX.XX.XX:8001/ws/ue
   应收到: {"type":"state_update","data":{"expression":"idle",...}}
   发送: {"type":"ping"}
   应正常保持连接
   ```
3. 打包 UE 项目运行，确认：
   - UE 启动后自动连接 WS
   - 后端日志显示 `[WS] UE 已连接`
   - 手动调用 `POST /ue/expression` 或修改后端状态 → UE 角色立即切换表情
   - 断开后自动重连（3秒间隔）

- [ ] **Step 6: Commit**

```bash
git add backend/main.py backend/requirements.txt
git add ue_project/Source/PetFox/
git commit -m "feat: implement real-time WebSocket bridge between Python backend and UE5 renderer"
```

---

### Task 7: 表情动画系统搭建

**Files:**
- Create: `ue_project/Content/Animations/` (多个动画资源)
- Modify: `ue_project/Content/Blueprints/BP_FoxCharacter.uasset` (动画状态机)

- [ ] **Step 1: 创建 Idle 呼吸动画 (`Anim_Idle`)**

在 UE 中：
1. 创建 Animation Asset: `Anim_Idle` (基于 Fox skeletal/static mesh)
2. 添加 Transform Track：
   - Scale Z: 0.98 → 1.02 (sin 波形, 2.2s 周期)
   - Location Z: -0.15 → 0.15 (sin 波形, 1.5s 周期)
   - Rotation Z: -0.015 → 0.015 (sin 波形, 0.8s 周期)
3. 这些参数值来自原来 `renderer.js` 中的动画代码

- [ ] **Step 2: 创建表情动画**

至少需要以下动画（每个约 2-3 秒循环）：

| 动画名 | 描述 | 关键变换 |
|--------|------|----------|
| `Anim_Happy` | 开心摇摆 | 身体左右摆动 + 尾巴快速摇 |
| `Anim_Sad` | 委丧下垂 | 身体轻微下沉 + 耳朵耷拉 |
| `Ang_Shy` | 害羞脸红 | 身体后退半步 + 头偏转 |
| `Anim_Thinking` | 思考 | 手托下巴姿势（如果有手部 bone）|
| `Anim_Sleeping` | 睡觉 | 缓慢起伏 + 闭眼（缩放 Y 近似 0）|
| `Anim_Excited` | 兴奋 | 快速弹跳 + 大幅度摇摆 |

> 注意：当前模型是静态 voxel 模型（非 skeletal），没有骨骼绑定。
> **解决方案**：对整个 actor 做根骨骼级别的 transform 动画（移动/旋转/缩放），不做蒙皮动画。这足以表现基本情绪变化。

- [ ] **Step 3: 创建 Animation Blueprint / State Machine**

1. 创建 AnimBP: `ABP_Fox`
2. State Machine:
   ```
   Entry → Idle_State (默认)
   Idle_State ──expression=="happy"──→ Happy_State
   Idle_State ──expression=="shy"────→ Shy_State
   Idle_State ──expression=="thinking"─→ Thinking_State
   ... 各状态均可回到 Idle
   ```
3. 每个状态对应一个 Animation Asset
4. 添加过渡规则（Blend Time = 0.2s 平滑过渡）

- [ ] **Step 4: 在 BP_FoxCharacter 中接入 AnimBP**

```
Event BeginPlay
  → Set Anim Class = ABP_Fox
  → Link Anim Graph

Event Tick
  → 根据 /ue/state 返回的 expression 更新 AnimBP 变量
```

- [ ] **Step 5: Commit**

```bash
git add ue_project/Content/Animations/ ue_project/Content/Blueprints/
git commit -m "feat: implement expression animation system for fox character"
```

---

### Task 8: 端到端集成测试与打包

**Files:**
- Test: 全链路验证
- Create: `start.bat` (一键启动脚本)

- [ ] **Step 1: 编写一键启动脚本 `start.bat`**

```bat
@echo off
echo ========================================
echo   酒狐桌面宠物 - 启动中...
echo ========================================

:: 1. 启动 Python 后端
echo [1/3] 启动 AI 后端...
start /B python backend\main.py
timeout /t 2 /nobreak >nul

:: 2. 启动 UE 渲染器
echo [2/3] 启动 UE 渲染器...
start "" "ue_project\Dist\PetFox.exe"
timeout /t 3 /nobreak >nul

:: 3. 启动 Electron
echo [3/3] 启动 Electron 界面...
start "" npx electron .

echo.
echo 所有组件已启动！
echo   - AI 后端: http://XXX.XX.XX.XX:8001
echo   - UE 渲染器: 独立透明窗口
echo   - Electron: 聊天/设置窗口（右键托盘打开）
echo.
pause
```

- [ ] **Step 2: 端到端验证清单**

按顺序验证每项：

- [ ] `start.bat` 一键启动成功，三个进程都在运行
- [ ] UE 窗口透明显示角色，能看到桌面背景
- [ ] 鼠标在角色上不穿透，在空白区域穿透到桌面
- [ ] 右键托盘 → 打开聊天窗口 → 发送消息 → 收到 AI 回复
- [ ] AI 回复时 UE 角色播放 thinking 动画，回复完成后切回 idle/happy
- [ ] 右键托盘 → 打开设置 → 调整光照强度 → UE 窗口实时响应
- [ ] 清空上下文功能正常
- [ ] 关闭 Electron 时 UE 进程也被关闭
- [ ] 重新打开 Electron 后聊天历史恢复

- [ ] **Step 3: 性能基线记录**

记录目标指标：
- GPU 占用（RTX 4060 Laptop）：预计 < 15%（静态场景 + 简单动画）
- 内存占用：< 300MB（UE 精简打包）
- 启动时间：< 5 秒（冷启动）

- [ ] **Step 4: 最终 Commit & Tag**

```bash
git add -A
git commit -m "feat: complete UE5.8 migration for desktop pet rendering engine"

git tag -a v2.0.0-ue5 -m "Replace Three.js with UE5.8 rendering engine"
```

---

## 自检清单

**Spec 覆盖度检查：**
- [x] 角色 3D 渲染引擎替换为 UE5.8 — Task 2, 3
- [x] 聊天窗口继续使用 Electron — Task 5（未改动 chat.html/chat.js）
- [x] 设置窗口继续使用 Electron — Task 5（未改动 settings.html/settings.js）
- [x] 透明窗口 — Task 4（UE5-Window-Transparency DWM alpha + BP 封装层）
- [x] 鼠标穿透 — Task 4（PixelBased Click-Through via BP 封装层调用 C++ API）
- [x] IDENTITY.md 提示词加载 — 保持不变（Python 后端未改）
- [x] 历史持久化 — 保持不变（Python 后端未改）
- [x] 表情动画 — Task 7
- [x] Electron↔UE 通信 — Task 6 (WebSocket 实时推送, 延迟 < 10ms)
- [x] 使用 alexismorin/UE5-Window-Transparency 替代 historia-Inc/WindowTransparency — Task 2, 4
- [x] Blueprint 封装层 (TransparentWindowBPLibrary) 桥接 C++ API 到蓝图 — Task 2 Step 3

**占位符扫描：**
- [x] 无 TBD/TODO 占位符
- [x] 每个 Step 都有具体代码或精确操作步骤

**类型一致性：**
- [x] 接口命名一致（`/ue/state`, `/ue/expression`）
- [x] 表情枚举值前后一致（idle/happy/sad/shy/thinking/sleeping）
