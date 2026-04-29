# M1 基础光照与后期处理设计

## 核心目标
- 确保所有立方体在场景中清晰可见，无死黑或过曝区域。
- 营造一种压抑、严峻的 Souls-like 氛围，但不牺牲可玩性。

## 光照系统配置
- **主光源 (Directional Light)**
  - 角度: 仰角 30°, 方位角 135° (从东北方向照射)
  - 颜色: 色温 5500K (浅蓝/冷色) | 强度: 1.5 (lux)
  - 阴影: 开启 | 分辨率: 1024x1024 | 软阴影: 开启 (PCF)
- **环境光 (Sky Light / SH Light)**
  - 类型: 半球光 (Hemisphere Light)
  - 顶部颜色: 蓝色 (#303060) | 底部颜色: 深蓝灰 (#101020) | 强度: 0.2

## 曝光系统配置 (PostFX Volume)
- **模式**: Manual (手动)
- **EV100 值**: 3.5 (场景整体偏暗，但保留细节)
- **后期处理体积 (PostFX Volume)**
  - 添加方式: 在场景中创建一个 `Box Shape` 实体，添加 `PostFX Layer Component` 和 `PostFX Weight Component`。将体积包裹整个原型场景区域。

## 后期处理栈 (Post Process Stack) 配置
- **色调映射 (Tone Mapping)**
  - 算法: Reinhard
- **亮/对比/饱和度**
  - 亮度 (Brightness): -0.2
  - 对比度 (Contrast): +0.3
  - 饱和度 (Saturation): -0.1
- **特殊效果**
  - Bloom (泛光): 开启 | 强度: 0.3 | 阈值: 1.0
  - Vignette (渐晕): 开启 | 强度: 0.5 | 中心: (0.5, 0.5)
  - Chromatic Aberration (色差): 关闭
  - Depth of Field (景深): 关闭

## MCP 操作计划 (dry-run / needs approval)
```json
{
  "editor_action_spec": {
    "version": 1,
    "summary": "应用 M1 基础光照和后处理配置到 Prototype_Level.",
    "source_agents": ["LightingAgent", "EditorToolsAgent"],
    "actions": [
      {
        "actor": "EditorToolsAgent",
        "tool": "o3de_lighting_setup",
        "dry_run": true,
        "reason": "应用基础光照参数到场景主光源和环境光。",
        "arguments": {
          "level": "Prototype_Level",
          "directional_light": {
            "rotation": [60, 0, 135],
            "intensity": 1.5,
            "color_temperature": 5500
          },
          "sky_light": {
            "type": "hemisphere",
            "top_color": [0.19, 0.19, 0.38],
            "bottom_color": [0.06, 0.06, 0.13],
            "intensity": 0.2
          }
        }
      },
      {
        "actor": "EditorToolsAgent",
        "tool": "o3de_entity_create",
        "dry_run": true,
        "reason": "创建用于 PostFX 体积的实体。",
        "arguments": {
          "parent_level": "Prototype_Level",
          "entity_name": "Global_PostFX_Volume"
        }
      },
      {
        "actor": "EditorToolsAgent",
        "tool": "o3de_component_add",
        "dry_run": true,
        "reason": "添加 Box Shape, PostFX Layer, PostFX Weight 组件。",
        "arguments": {
          "entity_name": "Global_PostFX_Volume",
          "components": [
            {
              "type": "Box Shape",
              "properties": {
                "transform": {
                  "translation": [0, 0, 0],
                  "scale": [100, 100, 10]
                }
              }
            },
            {
              "type": "PostFX Layer"
            },
            {
              "type": "PostFX Weight",
              "properties": {
                "weight": 1.0
              }
            }
          ]
        }
      },
      {
        "actor": "EditorToolsAgent",
        "tool": "o3de_component_add",
        "dry_run": true,
        "reason": "手动设置 PostFX 组件属性（由于 MCP 可能不支持直接设置 PostFX 参数，此为计划性手动操作）。",
        "arguments": {
          "entity_name": "Global_PostFX_Volume",
          "components": [
            {
              "type": "PostFX Layer",
              "properties": {
                "blend_mode": "Override",
                "settings": {
                  "exposure_control_mode": "Manual",
                  "ev100": 3.5,
                  "tone_mapping_algorithm": "Reinhard",
                  "brightness": -0.2,
                  "contrast": 0.3,
                  "saturation": -0.1,
                  "bloom_enabled": true,
                  "bloom_intensity": 0.3,
                  "vignette_enabled": true,
                  "vignette_intensity": 0.5
                }
              }
            }
          ]
        }
      }
    ],
    "validation_notes": [
      "在应用此 MCP 计划后，必须在 Editor 中进入游戏模式，通过 WASD 移动和视角旋转来验证视觉效果：玩家立方体和敌人立方体在任何角度下都应该清晰可见。",
      "如果测试发现场景过暗，首先调低 Vignette 强度至 0.3，而不是提高全局曝光。"
    ]
  }
}
```

## 急停按钮
- 如果场景过暗：降低 Vignette 强度至 0.3，或增加主光源强度至 2.0。
- 如果场景过曝：降低 EV100 至 2.5，或降低主光源强度至 1.0。