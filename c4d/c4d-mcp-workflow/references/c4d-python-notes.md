# C4D Python 要点（本机验证）

以下内容是 2026-12-04 至 2026-12-05 在 C4D 2026 + 本机 MCP 上实际跑过并观察到结果的写法。**参数名与常量以现场 `dir()` / `list_tools` 为准**；标「未验证」的部分没有跑通，不要当成可用能力。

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

- **变形器必须是网格的子级**：`mesh.InsertUnder(deformer)`。写成 `deformer.InsertUnder(mesh)` 不生效——本机这样写时直接把 C4D 主线程挂死，只能强杀。
- 父级决定坐标空间。关节、变形器、网格混在一层时，先确认每个对象的父级和 `GetMg()`，不要凭名字猜。

## 渲染可见性

`c4d.BaseObject(c4d.Oxxx)` 直接创建的对象没有走菜单初始化，渲染可见性参数 **`902`** 可能是 `2`（关闭），于是「视口能看到、渲染是空的」。

- 修法一：显式 `obj[902] = 1`。
- 修法二：改用适配器的 `create_entity`，走菜单路径创建，初始化完整。

## 相机

C4D 相机沿自身本地 **+Z** 看。设矩阵时第三列必须是 forward：

```python
cam.SetMg(c4d.Matrix(off=pos, v1=right, v2=up, v3=forward))
```

写成 `v3 = -forward` 的后果是画面朝反方向，渲出来接近全黑。这个错误本机是靠用户截图指出来的，不是脚本报错——所以**渲完必须看画面**，不能只看「渲染成功」的返回值。

## 渲染数据与 Take

渲染走的是 Take 相机，不是活动对象：

```python
td = doc.GetActiveRenderData()
td[c4d.RDATA_XRES] = 1280
td[c4d.RDATA_YRES] = 720
doc.GetMainTake().SetCamera(cam)   # 只 SetActiveObject 不生效
```

渲染后**文档时间停在被渲染的那一帧**。后续脚本若以「对象当前位置」为基准写关键帧，就会把基准污染成末帧位姿。做法：基准位姿先固化到 JSON，动画脚本读 JSON 并做成幂等（重复跑结果一致）。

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

## 颜色管理：ACES 会让一切发灰（本机 2026-12-04 实测）

这是本次复刻「怎么调都发白」的真正根因，优先级高于任何材质参数。

```python
doc[c4d.DOCUMENT_CURRENT_RENDER_COLORSPACE]   # → "Current Render Space: ACEScg"
doc[c4d.DOCUMENT_LINEARWORKFLOW]              # → 1
```

工程默认渲染空间是 **ACEScg**。后果：

- 材质里填的 sRGB 感观值（如 `0.45,0.38,0.84` 的紫）在 ACES 下被当线性值，再经 tonemap 输出，**高光滚降时强烈去饱和**，深色变淡、亮色变白。
- 于是「把颜色调得更鲜艳」完全没用——越亮越白。
- `doc[c4d.DOCUMENT_COLORPROFILE] = c4d.DOCUMENT_COLORPROFILE_SRGB` **赋值成功但不生效**，渲染空间仍报 ACEScg（由 OCIO 设置控制）。

**可用的应对**：不要试图改色彩空间，直接按 ACES 的反向特性给值——**基色压到很暗**（约 sRGB 的 1/10 量级），让最终落点停在中间调：

| 目标外观 | 建议写入的基色 | 渲染结果 |
| --- | --- | --- |
| 中饱和蓝紫 | `0.010, 0.070, 0.360` | ≈ `(85, 100, 165)` |
| 淡雅浅紫 | `0.10, 0.09, 0.40` | ≈ `(180, 175, 215)` |

判断依据永远是**渲染后取像素值**，不是看材质面板：

```python
from PIL import Image
im = Image.open(path).convert("RGB")
im.getpixel((x, y))
```

## 半透明材质的三个坑（本机实测，逐条都让画面偏色）

1. **透明度颜色 `MATERIAL_TRANSPARENCY_COLOR`** 默认不是白，而是带紫的（本机 Film_A 是 `0.5,0.36,0.78`）。它给**透过去的背景**上色，于是整个画面泛紫、红通道被抬高。要中性就把三通道设到接近 1：`c4d.Vector(0.95,0.97,1.00)`。这条比基色影响更大，先查它。
2. **发光通道（luminance）会压过基色**。同时开 color + luminance 时，luminance 是自发光，叠在被天空照亮的漫反射上，直接把材质打爆成白。做半透明薄膜时**关掉 luminance**（`MATERIAL_USE_LUMINANCE = 0`），只留 color + transparency。
3. **反射亮度 `2501`** 会给整片表面加一层白色高光。做哑光薄膜设 0 或关反射通道。

顺序：先关 luminance / reflection，再把 transparency color 归白，最后才调基色。反过来调会一直「改不动」。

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

### 本机未跑通（2026-12-04，待复验）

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

- 布料模拟会把薄壳（伞面这类单层曲面）压塌，不是参数没调好，是薄壳不适合直接模拟。
- Cloth 标签（类型 `100004020`）残留会**覆盖变形缓存**，让别的变形器看起来「不生效」。不需要模拟时把对象和标签一起删掉，别只禁用。

## 渲染取帧

- `render_preview_image` **有缓存**，会返回上一帧，不能用来确认当前画面。
- 要确认当前画面：`start_render` 启动，轮询 `get_render_status` 到结束，再读文件。
- **`start_render` 的 `output_path` 必须是绝对路径**。传相对路径（如 `camA.png`）时返回 `state: finished` 但 `file_written: false`，文件根本不存在——看起来像「渲染很快」，实际什么都没出。
- 批量出帧：`start_queued_render`（渲染队列，独立线程，C4D 保持可用，后续编辑不影响已排队的任务）。出图落在 `output_directory` + `output_base`，文件名补零到 4 位。
- 队列任务按 `RDATA_PATH` / `RDATA_FRAMEFROM` / `RDATA_FRAMETO` 走，先用脚本把这三项写好再 `save_document`，然后提交队列。
- 合成 mp4 用 ffmpeg，帧率与参考视频一致。

**同一个脚本里连续多次 `RenderDocument` 会出坏图**（第二次起画面出现色块/残影，不报错）。所以「建场景 + 校准 + 批量出帧」不能放在一次调用里：

- 建场景脚本只渲 **1 张**用于校准构图，然后 `save_document`
- 批量出帧交给独立脚本（`render_seq_*.py` 一类），每帧之间重新 `ExecutePasses`
- 交付前 `ffprobe` 校验分辨率/帧率/帧数，别只看文件存在

## 构图：先对镜头再调材质

本次最贵的一课：材质调了半天，其实一开始镜头就不对。

- 参考是低角度仰拍、伞占画面高度 40–70% 的近景；第一版相机在 1000 单位外，伞只占 10%，怎么调材质都不像。
- 判断方法：量「伞面在画面里的高度占比」，反推相机距离。720×1280 + FOV 46° 时，画幅竖直覆盖 ≈ `0.85 × 距离`，要伞（宽 113 单位）占 60% 就约需 250 单位距离。
- 现场经验：本机 11 把伞散布在 1000 单位范围里，相机移到距最近伞约 340 单位、朝上仰 20–25° 时，才同时得到「前景大伞 + 远景小伞」的层次。
- 顺序固定为：**先定镜头渲一帧 → 看构图 → 再调材质**。反过来一定白做。

## MoGraph 克隆器 + 效果器（麻将墙案例，2026-12-05）

四个坑，每一个都会让渲染结果完全不对，而且都不报错。

**1. `902` 不是「开」，是渲染器可见性**

`ID_BASEOBJECT_VISIBILITY_RENDER` = 902，枚举 `0=On / 1=Off / 2=Default`（901 是视口可见性，同样枚举）。习惯性写 `op[902] = 1` 以为是「打开」，实际是把对象对渲染器关掉了——整面墙渲染出来全黑，`RenderDocument` 却返回 `RENDERRESULT_OK`。要么写 0，要么干脆不写（默认 2）。

**2. 克隆器的多个子对象 = 多个克隆槽位，不是一组**

把牌身和牌面两个立方体都 `InsertUnder(cloner)`，克隆器不会「每个克隆放两个对象」，而是把它们当成两个独立的克隆对象，**交替占用槽位**：26 列 count 出来只有 13 列实体，肉眼看到「每隔一格一个牌」。正确做法是先建一个空对象 `Onull` 当「牌」，把牌身牌面挂到空对象下，克隆器只挂这一个子对象。

验证方式：`len(cloner.GetCache() 子对象数) == count.x * count.y`。

**3. Formula 效果器的缩放通道默认是开的，值是 (0,0,0)**

`1011 S` 的值为 `(0,0,0)` 且 `1061 S_on = 1`，不显式关掉的话每个克隆被缩到零，画面只剩每个位置一个高光点。必须写：

```python
eff[1011] = c4d.Vector(1, 1, 1)
eff[1061] = False
```

Random 效果器同理，两个都要关。

**4. `px / py / pz` 就是逐克隆坐标（这条早先记错过，2026-12-05 更正）**

5×5 网格实测 `1/(1+(px*px+py*py)/10000)`：中心克隆缩放 **2.0**、中环 **1.0**、外圈 **0.4**——px/py 确实是每个克隆的位置，可以直接做径向衰减。

早先的记录写「没有逐克隆坐标，只有 `id`」，那是误判：当时那条表达式大概率超了 64 字符、静默返回 0，看起来像「所有克隆拿到同一个值」。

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

本机曾出现 Plain 和 Formula 的即时变换正常，保存重开后数值全部归零。加 `MSG_MENUPREPARE` 后，实际镜头的 Plain + Spherical 链路重开仍得到最大抬升 `3.65 cm`，关闭效果器后抬升归零。修复后的 Formula 未独立做保存重开复测。见 [俯拍麻将收拢案例](2026-12-05-mahjong-gather-case.md) 和 [Maxon MoGraph Python SDK](https://developers.maxon.net/docs/py/2026_1_0/modules/c4d.modules/mograph/index.html)。


## 麻将墙 v7：开洞与「修缝」踩到的五个硬约束

**1. Formula 效果器的表达式有 64 字符硬限制**

超过就**静默失败、返回 0**，不报错。判断方法：把表达式换成常量 `"1"` 看效果是否正常，再逐段加长定位。`1/(1+q)/(1+q)` 这种 57 字符的写法可以过，`(1/(1+q))*(1/(1+q))` 61 字符就不行。想做高阶衰减必须把变量名压到最短。

**2. 缩放通道的 S 是「增量」，不是「目标值」**

`1017 Uniform Scale = 0`（向量模式）时，实际缩放 = `1 + S`。要缩到 0.02，得写 `S = -0.98`。这一条和之前「S 默认 (0,0,0) 会把克隆缩成点」的结论看似矛盾，实际是 `1017` 的开关状态不同：
- `1017 = True`（默认，标量模式）：用 `1018 Scale`，行为是覆盖
- `1017 = False`（向量模式）：用 `1011 S`，行为是叠加增量

验证方式：读克隆矩阵 `GetMg().v1.GetLength()`，比渲染快得多。

**3. `Min/Max`（1001/1002）不是截断，但会吃掉负值**

默认 `[0,1]`。位移表达式如果输出负数，会被截成 0 而完全失效。写带符号的位移时务必设 `1001 = 1000`、`1002 = -1000`。

**4. 纯色背景只能用 `Obackground`**

实体背板（cube/plane）在标准渲染器里会被面光打爆：0.03 的红色渲染出来是 241 白，0.0003 还是 247。ACES 色调映射把高亮区的颜色全压成白。
- `Obackground` 不受光照，材质 color 直接输出（0.30 红 → 143,0,12 深红）
- `MATERIAL_LUMINANCE_*` 在标准渲染器里参数无效，设 0.22 和 0.012 都渲染成白，别浪费时间

**5. 缝隙的三个来源，按影响排序**

1. **旋转**：`hole_rot 14°` 让每张牌绕自身中心翘起，牌角离开邻牌，露出背景。零旋转是紧贴的前提
2. **深度差 + 透视**：牌后退时投影变小，相邻牌错开。把牌做成厚柱（`tile` 的 z 从 14 加到 60）后，侧面能互相遮挡
3. **中心落在缝上**：偶数网格时画面正中正好是一条通缝，会拉出一条贯穿全屏的红线。列行数取奇数即可

**6. 位移做不出「齐整的洞」——这是定论，不是参数问题**

`1/(1+q²)` 的衰减在 q=1~4 之间太慢，过渡带会拖出 3~5 圈牌的隧道（牌在后退过程中投影变小，邻牌之间必然露缝，**这个缝是方案的必然结果，不是 bug**）。

要硬边就得让衰减变陡。2026-12-05 用 5×5 最小场景逐个实测，**全部失败**：

| 写法 | 中心 | 中环 | 结论 |
| --- | --- | --- | --- |
| `1/(1+(px*px+py*py)/10000)` | 2.0 | 1.0 | ✅ 唯一可靠 |
| `1/(1+pow((px*px+py*py)/10000,8))` | 0 | 0 | ❌ `pow` 不存在，静默返回 0 |
| `1/(1+((px*px+py*py)/10000)^8)` | 0.22 | 0.20 | ❌ `^` 是**按位异或**，不是幂 |
| `1/(1+((px*px+py*py)/10000)**8)` | 2.0 | 2.0 | ❌ `**` 不被识别，返回恒 1 |
| `1/(1+A/A)`（A 展开两次） | 2.0 | 2.0 | ❌ 除法链被错误结合 |

测法：`cloner.GetCache()` 遍历子对象读 `GetMg().v1.GetLength()`（= X 轴缩放），比渲染快 10 倍。基准值是「缩放 = 1 + f」，中心应得 2.0。

**结论：效果器只能做 `1/(1+q)` 这类平缓衰减，做不出硬边。** 不要再试 q²、q⁴、阶跃函数——公式解析器只支持四则运算和 `sin/cos/abs` 一类基础函数。

MoGraph 选择集（`Tmgselection`）理论上能精确指定洞区克隆，但 Python 侧没有 `GetDataAddressW` / `SetWeight`，权重写不进去。

**7. 域崩溃来自把场景对象塞进层容器**

历史运行中，球形对象 ID 被误用于层构造，`could not allocate` 后又把 `FieldObject` 插进层列表，随即崩溃。正确的链接层类型和保存重开验证见 [MoGraph 原生域的构造与保存重开](#mograph-原生域的构造与保存重开)。

**8. Cloner 的 Object 模式在 Python 侧配不出来，别指望它**

「改 Object 模式 + 点对象剔除」听起来是最干净的方案（洞是精确几何，绝无缝）。2026-12-05 实测**跑不通**：

| 尝试 | 克隆数 |
| --- | --- |
| `cl[2010]=0` + `cl[1205]=点对象`（PolygonObject 5 点 0 面） | **0** |
| 同上，源对象 `901=1 / 902=1`（强制可见） | 0 |
| 同上，源对象作为 cloner 子级 | 0 |
| 源换成「含 1 个面的平面」/「5 点样条」/「5 个 null 子级」 | 全 0 |
| 加 `1028 Clones from Distribution = True` | 0 |
| 对照：`2010 = 1 / 2 / 3 / 4` | 3 / 5 / 9 / 50，**正常** |

`2010` 的枚举确认是 `0=Object, 1=Linear, 2=Radial, 3=Grid, 4=Honeycomb`（`bc_[c4d.DESC_CYCLE]` 读出）；`1205` 是名为 "Object" 的 LINK 参数，**赋值不报错、回读类型正确，但不产生任何克隆**。`c4d` 模块里没有 `MGCLONER_OBJECT` 常量；`2107 Distribution Type` 只有 Basic/Advanced 两档，不是克隆源。

**结论：Object 模式只能靠 GUI 拖拽配置，Python 侧配不出来。** 需要硬边就换载体，不要在这上面耗时间。

顺带一个读描述的正确姿势（本次踩了两轮才找对）：

```python
bc = obj.GetDescription(c4d.DESCFLAGS_DESC_0)
for container, did, did2 in bc:        # 迭代产出的是三元组 (BaseContainer, DescID, DescID)
    pid  = did[0].id
    name = container[c4d.DESC_NAME]
    cycle = container[c4d.DESC_CYCLE]  # 枚举型参数的可选值，dict 或列表
```

**9. 需要硬边时的三个可行载体（按可控性排序）**

1. **独立对象池**——一次性建 N 个 cube，洞内的牌 `902 = 1`（渲染隐藏）+ `901 = 1`（视口隐藏），每帧只改可见性，不重建。875 个 cube 对 Standard 渲染器无压力，每块牌还能独立旋转。代价是失去 Cloner 的实例化优化，视口会卡。
2. **整体网格**——整面墙合成一个 `PolygonObject`，洞内不生成面。渲染最快、边界最干净，但牌不能独立变换（参考里洞边的牌要向外倾斜，所以不适合本案例）。
3. **Cloner + 效果器**——最轻，但只适合洞边界本来就是渐变的情况，做不出硬边（见第 6 条）。

**取舍依据**：先问「洞边的元素要不要独立变换」。要 → 独立对象池；不要 → 整体网格。
