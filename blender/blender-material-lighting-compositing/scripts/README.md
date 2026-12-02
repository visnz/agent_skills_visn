# 材质细节脚本原型

本目录提供两个可独立导入的 Blender Python 模块，供评估后续插件集成。没有注册 Operator、Panel、快捷键或后台任务。导入不会修改场景。

- `material_detail_prototype.py`：明确颜色输入前的逐层贴图接入。
- `material_channel_staging.py`：粗糙度、已有贴图的金属度、Specular 与法线编码图的中性待调接线。

新增待调层统一 **MIX、Factor=0，A 原信号/B 候选细节**。比例和模式由用户在节点中决定；不重置用户已手调的现有层。

颜色模块的范围是**在明确的颜色输入前插入可拆改的贴图层**：

```text
原有效颜色 → 第一层 Mix → 第二层 Mix → 原目标输入
                 ↑             ↑
          UV→Mapping→图一  UV→Mapping→图二
```

每层用 Frame 标注，Mix 比例和 Mapping 都留在节点里。原有组、Alpha、粗糙度、法线及其他通道保持接线。脚本不负责展开已有组、自动选细节图、重新展开 UV、渲染或视觉调色。

## 在 Blender 中使用

在 Blender 的文本编辑器或 Python 控制台导入模块。把路径、材质、图片和 UV 名换成当前工程中的值；以下名称均为示例。

```python
import importlib.util
import json
import bpy

script_path = r"<material_detail_prototype.py 的绝对路径>"
spec = importlib.util.spec_from_file_location("material_detail", script_path)
detail = importlib.util.module_from_spec(spec)
spec.loader.exec_module(detail)

material = bpy.data.materials["Example_Surface"]
config = {
    "operation_id": "example-detail-v1",
    # 省略 target_node 仅适用于材质中恰好一个 Principled BSDF。
    # 多着色器、组输入或复杂图请明确填写原节点的 name。
    "target_socket": "Base Color",
    "allow_shared": False,
    "layers": [
        {
            "label": "第一层 · 大尺度变化",
            "image_name": "Detail_A",
            "uv_map": "UVMap",
            "scale": [2, 2, 1],
            "blend_type": "MIX",
            "factor": 0.0,
        },
        {
            "label": "第二层 · 细节变化",
            "image_name": "Detail_B",
            "uv_map": "UVMap",
            "scale": [4, 4, 1],
            "blend_type": "MIX",
            "factor": 0.0,
        },
    ],
}

print(json.dumps(detail.inspect_material(material), ensure_ascii=False, indent=2))
print(json.dumps(detail.plan_layers(material, config), ensure_ascii=False, indent=2))
```

检查计划中的目标输入、原始来源和受影响对象后，再执行：

```python
print(detail.apply_layers(material, config))
print(detail.verify_layers(material, config["operation_id"]))
```

有意移除本次整套新增节点并恢复原输入时：

```python
print(detail.remove_layers(material, config["operation_id"]))
```

## 配置与边界

| 字段 | 含义 |
| --- | --- |
| `operation_id` | 同材质内的一次操作标识；相同配置再次执行不重复创建 |
| `target_node` / `target_socket` | 明确插入点；当前仅支持单一 RGBA 输入，不自动搜索整个组内部 |
| `allow_shared` | 默认拒绝共享材质；检查所有使用者后，设为 `True` 才同时影响它们。不会自动复制材质 |
| `origin: [x, y]` | 可选的新节点区位置；只排列新增节点，保留原节点位置 |
| `image_name` / `image_path` | 每层二选一：引用现有图片或加载文件。文件可用 Blender 的 `//` 相对路径 |
| `uv_map` | 必填；检查材质的所有网格使用者是否有同名 UV。检查不代表 UV 的视觉尺度合适 |
| `scale` / `location` / `rotation` | 每层 Mapping 参数，三分量，旋转使用弧度 |
| `blend_type` / `factor` | 颜色模块默认 MIX / 0，外观由使用者判断；明确要求启用效果时才配置其他值 |

- 支持普通文件和生成图片；UDIM、序列和影片暂不支持。不更改共享图片的色彩空间，颜色图的解释需要在应用前核对。
- 新节点用自定义属性识别，改名和改 Label 后仍能识别。原目标或来源节点改名后，移除会保守报冲突。
- 调整比例、Mapping、图片和位置后可以继续保留或有意移除。改变接线、增添外部连接、将原有节点移入新增 Frame 等情况会阻止自动移除，避免覆盖后续编辑。
- 原目标没有连接时，需要把默认颜色作为第一层的起点；相关默认值存在驱动或节点树 Action 时会拒绝这条静态复制路线。
- 自动位置只作初始摆放。复杂嵌套 Frame 建议指定 `origin`，再按当前材质局部排线；不会自动重排全图。
- 失败回退用于单次同步调用。超时或 Blender 崩溃后应重新检查现场，不能当作已经回退后直接重试。
- 不保存 `.blend`。移除成功后保留加载的图片数据块，方便继续使用。此 API 的移除机制与 Blender 的全局 Undo 栈分开。

## 验证

隔离测试使用人工构造的材质、UV 和图片，不加载真实工程。运行：

```text
<blender.exe> --background --factory-startup --python-exit-code 1 --python <scripts/tests/test_material_detail_prototype.py>
```

颜色模块在 Blender 5.2.5 LTS 与 5.3.0 各通过 18 项行为测试，覆盖颜色层顺序、默认中性接线、原组和其他通道保留、只读计划、重复执行、共享范围、缺图/UV、移除冲突与异常回退，包括新文件加载后失败时的图片回收。

此外已在一个现有材质中接入两层既有图片，并核对原 Alpha、其他输入、图片色彩空间和 UV 坐标保留。该次现场验证仅覆盖这条接线结构；复杂工程适配和镜头中的视觉效果仍需逐项确认。

## 多通道中性待调模块

按上面同样的 `importlib` 方式导入 `material_channel_staging.py`，例如命名为 `staging`。先对实际材质读取有效输入，再明确配置端点：

```python
config = {
    "operation_id": "example-channels-v1",
    "allow_shared": False,
    "skip_without_image": True,
    "channels": [
        {
            "channel": "Roughness",
            "target_node": "Principled BSDF",
            "target_socket": "Roughness",
            "data_type": "RGBA",
            "label": "粗糙度 · 待调",
            "origin": [0, -1200],
            "layers": [
                {"image_name": "Detail_Data_A", "uv_map": "UVMap",
                 "label": "候选一", "scale": [1.2, -1.2, 1],
                 "rotation": [0, 0, 0.4]},
                {"image_name": "Detail_Data_B", "uv_map": "UVMap",
                 "label": "候选二", "scale": [-2.8, 2.8, 1],
                 "rotation": [0, 0, -0.7]},
            ],
        }
    ],
}
print(staging.plan_channel_staging(material, config))
# 核对计划后显式执行：
print(staging.apply_channel_staging(material, config))
print(staging.verify_channel_staging(material, config["operation_id"], require_neutral=True))
```

有意移除整套新增结构时调用 `remove_channel_staging(material, operation_id)`。后续用户改变模式、比例和 Mapping 后，普通 `verify_channel_staging` 仍可核对接线；`require_neutral=True` 专用于最初无效果状态的检查。

此路线要求原来源为 RGBA，例如 Image Texture 的 Color 输出；粗糙度和 Specular 保留到最终着色器输入时的原 RGB 转数值关系。原来源是标量、向量、打包图的 Separate 输出，或藏在组内不可判断时，需选择相应插入点/方法，不自动转换所有结构。未接图的通道默认跳过并报告。

Normal 必须明确指定原 `Normal Map` 节点的 `Color` 输入，在解码前建立 RGB Mix，保留原 Normal Map 强度、空间和输出。候选法线只接受零旋转和正的等比 XY 缩放。普通颜色混合不是 RNM；后续启用效果时需判断法线语义。

所有候选图需已经是 `Non-Color`，不自动更改共享图片。当前仅引用现有图片，不从文件加载新图。没有合适候选时可借用原通道图做占位，但需要在 Label 标出“占位/待替换”。新增层固定从 MIX / 0 开始，不接受配置中的激活比例或模式。

初始布局只放新增节点，复杂图使用 `origin` 或做局部排线。默认中性接线仍有节点和资源成本，实际性能需在工程中判断。

多通道模块在 Blender 5.2.5 LTS 与 5.3.0 各通过 15 项行为测试；测试入口为 `tests/test_material_channel_staging.py`。还在一个现有材质中验证了三通道、六个 MIX/0 的原信号端点，保留原色彩手调、Normal Map、无贴图的金属度常数和所有 UV。

选图前读取[材质与对象、尺度检查](../references/material-fit-and-scale.md)。资产包交接使用[详细分析提示词](../references/texture-pack-analysis-prompt.md)，该提示词及 JSON 示例尚不代表已分析过任何真实资产包。
