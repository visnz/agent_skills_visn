# C4D Python 要点（本机验证）

记录来自 C4D 2026 与本机 MCP 的少量案例，分别标注了观察、对照和待验证方案。参数名与常量以现场 SDK、`dir()` 和 `list_tools` 为准。

> 略过历史硬边案例时，可直接查 [MoGraph 原生域的构造与保存重开](#mograph-原生域的构造与保存重开)。历史测试关注指定场景与写法。

## 建模

多边形对象按点表和面表建，建完必须 `Message(c4d.MSG_UPDATE)`，否则视口与渲染读到旧缓存：

```python
obj = c4d.PolygonObject(len(pts), len(faces))
for i, p in enumerate(pts):
    obj.SetPoint(i, c4d.Vector(*p))
for i, f in enumerate(faces):
    obj.SetPolygon(i, c4d.CPolygon(*f))
obj.Message(c4d.MSG_UPDATE)
```

**绕序决定正反面**。绕反了法线朝内，渲染直接发黑——本机第一次全黑除了相机问题，也有这个原因。建完面用 `SendModelingCommand(c4d.MCOMMAND_OPTIMIZE, ...)` 统一法线，或逐个检查面的顶点顺序。优化命令的容器参数名按当前版本 API 查，不照抄旧资料。

**「点对象」没有独立类型**。`c4d.Opointobject` 不存在（报 `AttributeError: module 'c4d' has no attribute 'Opointobject'`），`c4d.PointObject` 不能实例化（`NotImplementedError: this type cannot be instantiated`）。只有点的对象就用零面多边形：

```python
po = c4d.PolygonObject(point_count, 0)     # 0 个面 = 纯点对象
for i, p in enumerate(pts):
    po.SetPoint(i, p)
po.Message(c4d.MSG_UPDATE)
```

## 对象层级

- 把变形器挂为网格子级时，使用 `deformer.InsertUnder(mesh)`，再确认 `deformer.GetUp() == mesh`。Skin 和 Bend 示例均遵循这个方向。历史挂起的触发条件未独立复验。见 [Maxon GeListNode SDK](https://developers.maxon.net/docs/py/2026_1_0/modules/c4d/C4DAtom/GeListNode/index.html#c4d.GeListNode.InsertUnder)。
- 父级决定坐标空间。关节、变形器、网格混在一层时，先确认每个对象的父级和 `GetMg()`，不要凭名字猜。

## 渲染可见性

视口和渲染是两套状态。用 `SetEditorMode()` 和 `SetRenderMode()` 分别设定。`c4d.MODE_ON` 强制启用，`c4d.MODE_OFF` 强制停用，`c4d.MODE_UNDEF` 按父级状态决定，默认启用。

```python
obj.SetEditorMode(c4d.MODE_ON)
obj.SetRenderMode(c4d.MODE_ON)
```

脚本创建的对象曾在视口可见但未出现在图像中，旧记录对数值状态的解读有冲突。排查时读 `GetEditorMode()`、`GetRenderMode()`，检查父级、当前 Take 的覆盖和输出帧。可在空文档用父子对象分别切换三个命名状态，比较视口和单帧渲染。使用适配器 `create_entity` 创建同类对象也可作对照。见 [Maxon BaseObject SDK](https://developers.maxon.net/docs/py/2026_1_0/modules/c4d/C4DAtom/GeListNode/BaseList2D/BaseObject/index.html#c4d.BaseObject.SetRenderMode)。

## 相机

C4D 相机沿自身本地 **+Z** 看。设矩阵时第三列必须是 forward：

```python
cam.SetMg(c4d.Matrix(off=pos, v1=right, v2=up, v3=forward))
```

写成 `v3 = -forward` 的后果是画面朝反方向，渲出来接近全黑。这个错误本机是靠用户截图指出来的，不是脚本报错——所以**渲完必须看画面**，不能只看「渲染成功」的返回值。

## 渲染数据与 Take

先读取当前 Take 的有效相机和渲染设置。需要改镜头时，在本次目标 Take 上设置相机，再用代表帧核对；当前对象选择仅用于编辑。

```python
take_data = doc.GetTakeData()
take = take_data.GetCurrentTake()
camera, camera_take = take.GetEffectiveCamera(take_data)
render_data, render_data_take = take.GetEffectiveRenderData(take_data)
# 已获授权且 cam 为目标相机时
take.SetCamera(take_data, cam)
```

如需改分辨率，再核对 `render_data_take`，避免误改被多个 Take 继承的设置。见 [Maxon BaseTake SDK](https://developers.maxon.net/docs/py/2026_1_0/modules/c4d.modules/takesystem/BaseTake/index.html#c4d.modules.takesystem.BaseTake.SetCamera)。

## 渐变天空

用渐变着色器接材质发光通道，不要用位图贴图（位图会随画幅拉伸）：

- `c4d.Gradient()` 建渐变，插节点后调 `DistributeKnots()` 重排位置。
- **`InsertKnot` 第二个参数是亮度，不是位置**。把位置填进去会得到「颜色对但顺序乱」的结果。
- `SLA_GRADIENT_TYPE` 默认 `2000` 是水平/线性，垂直天空要设 **`2001`（2D-V）**。没设就得到水平渐变。
- 材质用 `MATERIAL_LUMINANCE_SHADER` 接这个渐变。
- **渲染端会提亮**：本机实测渲染结果比设定值亮，等效 γ≈0.72。要还原设定色需反向补偿 γ≈1.39。这是本机渲染设置的观察值，换工程/色彩管理后重新标定。

### 改渐变节点必须回写（本机踩过）

`sh[c4d.SLA_GRADIENT_GRADIENT]` 取到的渐变改完**不一定写回材质**，且 `RemoveKnot` / `InsertKnot` 在本机静默无效（脚本不报错、节点一个没变）。已验证可靠的写法是**只改现有节点 + 回写 + 刷材质**：

```python
g = sh[c4d.SLA_GRADIENT_GRADIENT]
for i in range(g.GetKnotCount()):
    k = g.GetKnot(i)                       # dict: col / brightness / pos / bias
    g.SetKnot(i, c4d.Vector(r, g_, b), brightness, pos, k["bias"])
sh[c4d.SLA_GRADIENT_GRADIENT] = g          # 关键：回写
m.Message(c4d.MSG_UPDATE)                  # 关键：刷新
```

节点字典的键是 **`col` / `brightness` / `pos` / `bias`**（不是 `color` / `position`）。改完立刻重读一次 `GetKnot` 校验，别只看脚本没抛异常。

## 颜色管理与半透明材质（雨伞案例）

Standard 场景中观察到出图发灰、浅色偏白。文档报告渲染空间为 ACEScg，下面的赋值没有改变所报告的渲染空间。颜色空间、视图变换、光照和材质通道当时没有逐一做对照。

```python
doc[c4d.DOCUMENT_CURRENT_RENDER_COLORSPACE]   # 当次报告 ACEScg
doc[c4d.DOCUMENT_LINEARWORKFLOW]              # 当次为 1
doc[c4d.DOCUMENT_COLORPROFILE] = c4d.DOCUMENT_COLORPROFILE_SRGB
```

在当次灯光、曝光与输出配置下，降低基色亮度后获得了以下像素样本。换场景时固定相机、曝光和视图变换，按需逐项比较材质通道与亮度。

| 目标外观 | 当次基色 | 渲染样本 |
| --- | --- | --- |
| 中饱和蓝紫 | `0.010, 0.070, 0.360` | ≈ `(85, 100, 165)` |
| 淡雅浅紫 | `0.10, 0.09, 0.40` | ≈ `(180, 175, 215)` |

```python
from PIL import Image
im = Image.open(path).convert("RGB")
im.getpixel((x, y))
```

- 当次薄膜材质的 `MATERIAL_TRANSPARENCY_COLOR` 为偏紫的 `(0.5, 0.36, 0.78)`。需要近中性的透射时，尝试接近白色的 `c4d.Vector(0.95, 0.97, 1.00)` 后，背景偏紫减轻。
- 发光和反射较强时样本变浅。该次关闭发光（`MATERIAL_USE_LUMINANCE`）和反射（亮度参数 `2501`），再调透射颜色和基色。其他薄膜外观按目标保留需要的反射或发光。

## 材质参数 ID（本次脚本使用）

| 用途 | ID |
| --- | --- |
| 透明度 | `2401` |
| 折射率 | `1005` |
| 反射亮度 | `2501` |

半透明虹彩材质靠「透明度 + 折射率 + 低反射」组合。这些数值是本机脚本实际写入并出图的，换版本先核对。

## 骨骼与蒙皮

```python
root = c4d.BaseObject(c4d.Ojoint)          # 关节（Ojoint = 1019362）
skin = c4d.BaseObject(c4d.Oskin)           # 蒙皮变形器（Oskin = 1019363）
skin.InsertUnder(mesh)                     # 变形器是网格子级

ie = c4d.InExcludeData()
ie.InsertObject(root, 1)                   # 第二参数是勾选标志
ie.InsertObject(mid, 1)
skin[c4d.ID_CA_SKIN_OBJECT_INCLUDE] = ie        # 2004，关节列表
skin[c4d.ID_CA_SKIN_OBJECT_INCEXC] = c4d.ID_CA_SKIN_OBJECT_INCEXC_INCLUDE   # 2005 = 0
```

**`2005` 的语义容易搞反**：`ID_CA_SKIN_OBJECT_INCEXC_EXCLUDE = 1`、`INCEXC_INCLUDE = 0`，而**默认值是 1（排除）**。也就是新建的 Skin 默认把列表里的关节当成排除项。要绑定关节必须显式设成 0。

其余参数：`2001` COORD（0 网格 / 1 关节 / 2 变形器，默认 1）、`2007` TRANSFORM、`2008` SCALING（只读，赋值会抛 `parameter set failed`）、`2002` BLEND 强度。

逐关节权重用顶点贴图，**贴图名必须与关节名完全一致**：

```python
tag = c4d.VariableTag(c4d.Tvertexmap, point_count)
tag.SetName("J_Mid")          # 与关节名一致，否则不参与蒙皮
mesh.InsertTag(tag)
tag.SetAllHighlevelData(weights)
```

### Skin 最小场景未跑通（待复验）

单平面 + 两根关节的最小场景里，以下全部满足时**渲染与变形缓存仍为零**：

- 层级 `网格 > Skin`（`skin.InsertUnder(mesh)`）
- 关节列表 2004 回读正常：2 个对象，名称正确，勾选位 0/1/2/3 都试过
- 顶点贴图名与关节名一致，权重回读 `1.0 / 0.0` 正确
- 2005 设 0（include）与 1（exclude）都试过
- 2000 TYPE、2001 COORD 各值都试过
- 旋转关节与平移关节都试过
- 网格挂到关节下、关节列表为空（全关节模式）也试过

同一套求值方式下 **Bend 变形器位移 247 单位**，所以不是「缓存没更新」或「求值方式错」，问题在 Skin 的关节绑定本身。

排除项：`Obone`（新骨骼对象，id 5123）在本机**插件缺失**，`c4d.BaseObject(c4d.Obone)` 直接抛 `plugin is missing`，所以不是「该用新骨骼」的问题；`c4d.CallCommand(c4d.Oskin)` 返回 False，没有对应菜单命令。

下次的判定顺序：先让用户在 GUI 里手动搭一个能变形的 Skin（平面 + 2 关节 + 权重），用 `get_entity_description` 读出它的全部参数与我的设置逐项比对——比继续盲试参数快。

## 变形器对照

怀疑「变形器不生效」时，先放一个 Bend 进去做对照：

```python
bend = c4d.BaseObject(c4d.Obend)
bend.InsertUnder(mesh)
bend[c4d.BENDE_ANGLE] = 60.0     # 1003 Angle；1002 是 Strength
```

Bend 出形变而目标变形器不出，就说明求值链路正常，问题在被测变形器自己的绑定/参数。

## 关键帧

```python
track = c4d.CTrack(obj, c4d.DescID(c4d.DescLevel(c4d.ID_BASEOBJECT_REL_POSITION,
                                                 c4d.DA_VECTOR, 0)))
obj.InsertTrackSorted(track)
curve = track.GetCurve()
key = curve.AddKey(c4d.BaseTime(frame, fps))
key["key"].SetValue(curve, value)
```

数值验证方式：读回曲线在若干帧的取值，确认关键帧真的写进去了（本次 Rib_0 的 X 从 1.548 → 1.613 → 1.524）。只看「脚本没报错」不够。

## 布料

C4D 2026 **已无 Soft Body**，软体改走布料：`Ocloth` 对象 + `Tcloth` 标签 + `Osimulationscene`。

- 雨伞案例尝试布料模拟后，单层伞面被压塌。改变壳体结构、约束或模拟配置后需重新验证。
- 该场景中残留的 Cloth 标签（类型 `100004020`）仍参与求值。切换方案时检查对象、标签和缓存，并按场景需求处理。

## 渲染取帧

- `render_preview_image` 曾返回旧帧。先核对当前帧与预览内容；有疑问时换用能核实帧号和文件的渲染路径。
- 使用 `start_render` 时，可轮询 `get_render_status` 到结束，核对 `file_written` 后解码输出文件。
- 在案例适配器中，相对 `output_path` 返回 `finished` 和 `file_written: false`。当时使用现场解析后的绝对路径恢复出帧。
- 批量出帧：`start_queued_render`（渲染队列，独立线程，C4D 保持可用，后续编辑不影响已排队的任务）。出图落在 `output_directory` + `output_base`，文件名补零到 4 位。
- 队列任务按 `RDATA_PATH` / `RDATA_FRAMEFROM` / `RDATA_FRAMETO` 走，先用脚本把这三项写好再 `save_document`，然后提交队列。
- 合成 mp4 用 ffmpeg，帧率与参考视频一致。

**连续多次 `RenderDocument` 在当次场景产生色块或残影。** 将场景构建、校准和批量渲染分开，并按帧重新求值后完成出片。

- 建场景脚本只渲 **1 张**用于校准构图，然后 `save_document`
- 批量出帧交给独立脚本（`render_seq_*.py` 一类），每帧之间重新 `ExecutePasses`
- 交付前 `ffprobe` 校验分辨率/帧率/帧数，别只看文件存在

## 构图：先对镜头再调材质

本次最贵的一课：材质调了半天，其实一开始镜头就不对。

- 参考是低角度仰拍、伞占画面高度 40–70% 的近景；第一版相机在 1000 单位外，伞只占 10%，怎么调材质都不像。
- 判断方法：量「伞面在画面里的高度占比」，反推相机距离。720×1280 + FOV 46° 时，画幅竖直覆盖 ≈ `0.85 × 距离`，要伞（宽 113 单位）占 60% 就约需 250 单位距离。
- 现场经验：本机 11 把伞散布在 1000 单位范围里，相机移到距最近伞约 340 单位、朝上仰 20–25° 时，才同时得到「前景大伞 + 远景小伞」的层次。
- 构图影响主体占比时，先做单帧校准，再判断材质改动的效果。

## MoGraph 克隆器与效果器（麻将墙案例）

四个坑，每一个都会让渲染结果完全不对，而且都不报错。

**1. 渲染成功时仍需检查对象可见性**

麻将墙曾输出全黑画面，同时 `RenderDocument` 返回 `RENDERRESULT_OK`。复查时用上文的命名状态检查视口与渲染开关，确认对象在输出帧中出现。

**2. 克隆器的多个子对象 = 多个克隆槽位，不是一组**

把牌身和牌面两个立方体都 `InsertUnder(cloner)`，克隆器不会「每个克隆放两个对象」，而是把它们当成两个独立的克隆对象，**交替占用槽位**：26 列 count 出来只有 13 列实体，肉眼看到「每隔一格一个牌」。正确做法是先建一个空对象 `Onull` 当「牌」，把牌身牌面挂到空对象下，克隆器只挂这一个子对象。

验证方式：`len(cloner.GetCache() 子对象数) == count.x * count.y`。

**3. 群体变换只需位移时，检查缩放通道**

当次 Formula 的缩放通道已开启，部分配置下克隆缩成高光点。纯位移对照可先关闭缩放通道，再用读数检查位移；使用标量或向量缩放时还应核对 `1017` 的模式。示例为当前场景使用的参数：

```python
eff[1011] = c4d.Vector(1, 1, 1)
eff[1061] = False
```

同一场景还使用了 Random，复查时也检查其缩放通道。

**4. `px / py` 的逐克隆坐标对照**

5×5 网格实测 `1/(1+(px*px+py*py)/10000)`：中心克隆缩放 **2.0**、中环 **1.0**、外圈 **0.4**——px/py 确实是每个克隆的位置，可以直接做径向衰减。

早先曾把无变化读成「没有逐克隆坐标」。这个解释被上述样本推翻；原表达式为什么没有变化未独立定位。

`id`（0..N-1，按克隆顺序）同样可用，做时序波纹更方便：

```python
fml[1100] = "sin((id / 12.0) + t * 2.2)"   # t = 秒，随文档时间推进
```

想做成二维波纹，用 `id / cols` 和 `id % cols` 拆行列，或者直接用 `px / py`。

**效果器参数 ID 速查**：`1000` 强度、`1001` 最大、`1002` 最小、`1010` 位置向量 / `1060` 位置开关、`1011` 缩放 / `1061` 缩放开关、`1012` 旋转 / `1062` 旋转开关、`1100` 表达式。

**灰色模型预览**：用户只要看形体时，别搭灯。一个贴着相机的大面光（`LIGHT_TYPE_AREA`、面积 900–1100、亮度 1.5–2）配 `0.55` 灰的自发光关闭材质就够；面积开到 2600 会完全没有明暗层次，开到 700 又会出现大片死黑侧面。

## MoGraph 原生域的构造与保存重开

适用于用 Python 装配 `Fracture → Plain Effector → Spherical Field` 的场景。以下做法在 C4D 2026.4.0 实测。先将节点插入目标文档，再按菜单创建时的方式初始化它们，然后配置参数、域列表和效果器链接。

```python
from c4d.modules import mograph

# generator、plain、sphere 已在同一个 doc 中。
for node in (generator, plain, sphere):
    node.Message(c4d.MSG_MENUPREPARE, doc)

layer = mograph.FieldLayer(c4d.FLfield)
layer.SetLinkedObject(sphere)
fields = c4d.FieldList()
fields.InsertLayer(layer)
plain[c4d.FIELDS] = fields

plain[c4d.ID_MG_BASEEFFECTOR_POSITION_ACTIVE] = True
plain[c4d.ID_MG_BASEEFFECTOR_POSITION] = c4d.Vector(0, 10, 0)
links = generator[c4d.ID_MG_MOTIONGENERATOR_EFFECTORLIST] or c4d.InExcludeData()
links.InsertObject(plain, 1)
generator[c4d.ID_MG_MOTIONGENERATOR_EFFECTORLIST] = links
```

`c4d.Fspherical` 是球形场景对象的类型（`440000243`）。通用链接层使用 `c4d.FLfield`（本机 `440000251`），通过 `SetLinkedObject()` 引用球形域。构造失败时保留异常信息并停止该路线，尤其避免把 `FieldObject` 插进只接受 `FieldLayer` 的容器。白模只验证变换时，可将 Plain 的 `ID_MG_BASEEFFECTOR_COLOR_MODE` 设为 `ID_MG_BASEEFFECTOR_COLOR_MODE_OFF`，避免域颜色进入预览。

**持久化验收**。在最小场景先布置域内、过渡带和域外的对象。在正在构建的文档中测一次，再保存并从磁盘加载副本，选相同帧执行 `ExecutePasses`。比较 `mograph.GeGetMoData(generator).GetArray(c4d.MODATA_MATRIX)` 的位移或角度，并用副本暂时关闭效果器确认基线。若场景有移动域，再抽查起、中、末帧的域位置和克隆矩阵。仅看到效果器和域链接回读正常时，仍需确认实际变换。

本机曾出现 Plain 和 Formula 的即时变换正常，保存重开后数值全部归零。加 `MSG_MENUPREPARE` 后，实际镜头的 Plain + Spherical 链路重开仍得到最大抬升 `3.65 cm`，关闭效果器后抬升归零。修复后的 Formula 未独立做保存重开复测。见 [俯拍麻将收拢案例](mahjong-gather-case.md) 和 [Maxon MoGraph Python SDK](https://developers.maxon.net/docs/py/2026_1_0/modules/c4d.modules/mograph/index.html)。


## 麻将墙 v7 的开洞与修缝记录

**1. Formula 表达式的静默失败**

当次样本中，展开后的 `1/(1+q)/(1+q)` 可用，原记录长度 57 字符；乘法版本记为 61 字符且失败。存在长度、语法和嵌套的混杂变量，64 字符上限未单独验证。可用常量 `"1"` 对照，再逐项改变表达式。

**2. 缩放通道的 S 是「增量」，不是「目标值」**

`1017 Uniform Scale = 0`（向量模式）时，实际缩放 = `1 + S`。要缩到 0.02，得写 `S = -0.98`。这一条和之前「S 默认 (0,0,0) 会把克隆缩成点」的结论看似矛盾，实际是 `1017` 的开关状态不同：
- `1017 = True`（默认，标量模式）：用 `1018 Scale`，行为是覆盖
- `1017 = False`（向量模式）：用 `1011 S`，行为是叠加增量

验证方式为读取克隆矩阵 `GetMg().v1.GetLength()`。

**3. `Min/Max`（1001/1002）不是截断，但会吃掉负值**

当次默认范围为 `[0,1]`，负位移输入被压为 0。需要双向位移时，按预期输出设定范围并检查正负样本。当次使用 `1001 = 1000`、`1002 = -1000` 排查。

**4. Standard 场景中纯色背景的对照**

当次实体背板被照得近白，基色 0.03 和 0.0003 的红色样本分别读到 241 和 247 的近白值。尚未单独对照光照、视图变换和渲染空间的影响。
- 换 `Obackground` 后取得深红背景，基色红 0.30 的样本约为 `(143, 0, 12)`。
- 对该背板调整 `MATERIAL_LUMINANCE_*` 从 0.22 到 0.012 时，输出仍近白。

**5. 当次排查的三个缝隙因素**

1. **旋转**。当次旋转 14° 后牌角离开邻牌，归零有部分改善。
2. **深度差 + 透视**：牌后退时投影变小，相邻牌错开。把牌做成厚柱（`tile` 的 z 从 14 加到 60）后，侧面能互相遮挡
3. **中心落在缝上**。当次偶数网格的中线正好落在通缝上，可用奇数网格做对照。

**6. 当次位移衰减未达到硬边目标**

当次 `1/(1+q²)` 将过渡带拖到约 3–5 圈，后退的牌在该透视镜头中变小，显露背景。

5×5 最小场景记录了以下样本：

| 写法 | 中心 | 中环 | 结论 |
| --- | --- | --- | --- |
| `1/(1+(px*px+py*py)/10000)` | 2.0 | 1.0 | 可用，形成平缓衰减 |
| `1/(1+pow((px*px+py*py)/10000,8))` | 0 | 0 | 样本读数为零 |
| `1/(1+((px*px+py*py)/10000)^8)` | 0.22 | 0.20 | 未得到期望幂运算结果 |
| `1/(1+((px*px+py*py)/10000)**8)` | 2.0 | 2.0 | 该样本未随位置变化 |
| `1/(1+A/A)`（A 展开两次） | 2.0 | 2.0 | 该样本未随位置变化 |

读取 `cloner.GetCache()` 子对象的 `GetMg().v1.GetLength()`，在当次向量缩放模式中比较 X 轴缩放 `1 + f`。

**验证范围**。上述写法未得到硬边。语法能力、有效长度和其他配置仍需独立验证。重试时用已知正常的表达式做对照，每次只变更一个条件。

MoGraph 选择集（`Tmgselection`）曾作为候选。当次在检查的对象上未找到预计的 `GetDataAddressW` / `SetWeight` 入口，未能写入权重。

**7. 域崩溃来自把场景对象塞进层容器**

历史运行中，球形对象 ID 被误用于层构造，`could not allocate` 后又把 `FieldObject` 插进层列表，随即崩溃。正确的链接层类型和保存重开验证见 [MoGraph 原生域的构造与保存重开](#mograph-原生域的构造与保存重开)。

**8. Cloner Object 模式的零克隆样本**

尝试用 Object 模式与点对象剔除控制硬边。在当次插件和源对象组合中有以下零克隆记录：

| 尝试 | 克隆数 |
| --- | --- |
| `cl[2010]=0` + `cl[1205]=点对象`（PolygonObject 5 点 0 面） | **0** |
| 同上，源对象设为 `901=1 / 902=1`（历史步骤实际为关闭；强制开启未作对照） | 0 |
| 同上，源对象作为 cloner 子级 | 0 |
| 源换成「含 1 个面的平面」/「5 点样条」/「5 个 null 子级」 | 全 0 |
| 加 `1028 Clones from Distribution = True` | 0 |
| 对照：`2010 = 1 / 2 / 3 / 4` | 3 / 5 / 9 / 50，**正常** |

`2010` 的枚举确认是 `0=Object, 1=Linear, 2=Radial, 3=Grid, 4=Honeycomb`（`bc_[c4d.DESC_CYCLE]` 读出）；`1205` 是名为 "Object" 的 LINK 参数，**赋值不报错、回读类型正确，但不产生任何克隆**。`c4d` 模块里没有 `MGCLONER_OBJECT` 常量；`2107 Distribution Type` 只有 Basic/Advanced 两档，不是克隆源。

**验证范围**。已测的 Python 配置返回零克隆。若重试，先在同版本 GUI 建能产生克隆的基线，再比较参数、源对象层级、可见性和求值。

顺带一个读描述的正确姿势（本次踩了两轮才找对）：

```python
bc = obj.GetDescription(c4d.DESCFLAGS_DESC_0)
for container, did, did2 in bc:        # 迭代产出的是三元组 (BaseContainer, DescID, DescID)
    pid  = did[0].id
    name = container[c4d.DESC_NAME]
    cycle = container[c4d.DESC_CYCLE]  # 枚举型参数的可选值，dict 或列表
```

**9. 硬边开洞的候选方案（待预验）**

1. **独立对象池**。预建对象，洞内使用 `SetRenderMode(c4d.MODE_OFF)` 和 `SetEditorMode(c4d.MODE_OFF)`，其余对象恢复预先记录的状态。可单独旋转。从小样本检查硬边和保存重开，扩展到案例拟定的 875 个对象后再量视口、文件大小和渲染开销。
2. **整体网格**。洞内省略面；若还需逐牌变换，需要在生成网格时另做控制。
3. **Cloner + 效果器**。已试的连续衰减让边界产生过渡带。更换配置时，先单独验证能否控制边界。

需要逐元素变换时，先试带独立控制的载体；只需固定的面边界时，可比较整体网格。
