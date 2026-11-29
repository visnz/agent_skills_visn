# 在编辑器里自绘叠加层（draw handler）并证明它真的画出来了

给 Graph Editor、Dope Sheet、时间轴或 3D 视图加 GPU 叠加绘制时读；也用于「回调确实在跑、统计也有数，但屏幕上什么都没有 / 线是锯齿」这类排查。以下方法在 Blender 5.3 本机验证过，坐标与 API 细节按当前版本重新确认。

## 先分清能不能用后台验证

`blender -b --python` 没有 window / region / GPU，draw handler 根本不会执行。后台实例只能验证采样、缓存、props 这些数据层；绘制要走一次性 GUI 实例：不带 `-b` 的 `--factory-startup --python script.py`，脚本里自己切区域、强制重绘、截图、退出。

```python
area = max(bpy.context.window.screen.areas, key=lambda a: a.width * a.height)
area.type = "GRAPH_EDITOR"          # 时间轴用 DOPESHEET_EDITOR + spaces.active.ui_mode
bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=3)   # 每次迭代都会跑回调
bpy.ops.screen.screenshot(filepath=PNG)                       # 没有 full 参数，传了报 TypeError
bpy.ops.wm.quit_blender()
```

同一脚本里多次 `redraw_timer` 时，统计要按轮次重置或标记，否则分不清「这一帧画了几条」。截图是整屏、左上原点，Windows 高 DPI 下像素不一定等于逻辑像素。

## 别用眼睛判断画没画、平不平

把截图读成数组，按目标颜色做掩码，统计像素数与「每列 y 的极差」，比人眼或视觉模型描述可靠得多：

```python
sub = im[a0:a1, x0:x1]                      # 只看目标区域，避开面板里的同色色块
mask = (r > 170) & (b > 130) & (g < 130)    # 颜色阈值按实际线色取
ys, xs = np.where(mask)
spread = np.array([ys[xs == x].max() - ys[xs == x].min() for x in np.unique(xs)])
```

- 像素数 0 = 没画出来；横跨帧范围明显小于预期 = 端点映射错。
- 每列跨度中位数 ≈ 线宽 = 平滑；p90 突然变大 = 锯齿或竖线状噪点。
- 本轮就是靠 p90/最大值把「量化噪声锯齿」和「关键帧处真尖峰」区分开的，截图肉眼看不出这个差别。

## 三个坐标系，不能混用一套

**Graph Editor** 的 `POST_VIEW` 是视图坐标（x=帧，y=数值），`batch_for_shader(shader, "LINE_STRIP", {"pos": [...]})` 直接吃。

**Dope Sheet / 时间轴 / Action Editor** 是同一个 `SpaceDopeSheetEditor`（`ui_mode` 区分），但遗留视图矩阵的 y 只有 0~1，不是数值轴；`view_to_region` 实测不可信（−14.4 帧返回 x=12000，区域宽只有 2100）。改成取两端帧做线性插值，纵向自己接管像素投影：

```python
fx0, fx1 = region_to_view(0, 0)[0], region_to_view(region.width, 0)[0]
x = (frame - fx0) / (fx1 - fx0) * region.width
# 纵向：自己设像素正交投影，finally 里 pop 并恢复 line_width / blend
gpu.matrix.push(); gpu.matrix.load_projection_matrix(
    Matrix(((2 / w, 0, 0, -1), (0, 2 / h, 0, -1), (0, 0, 1, 0), (0, 0, 0, 1))))
```

顶部是帧号刻度，纵向映射要留出那条，不要把曲线压到数字上。比例尺按**可见范围**的 min/max 自适应时，0 不一定在中线，这点要在面板文案里写清，否则用户会当成画错。

## 静默失败：按阶段计数

症状：handler 每帧都在跑，无异常，但屏幕空白。这时只看最终结果没有信息量，要在管线每个阶段留计数——候选曲线数 → 采样成功数 → 生成 batch 数 → 实际 draw 调用数。本轮的真实读数 `取到=3 / 缓存=0 / batches=0` 直接指向「采样从未发生」。

两个配套习惯：

- **每帧清空**诊断字符串（`why` / `err`），否则上一帧的原因会留在面板上把人引向错误方向。
- 把诊断直接画进用户可见的面板（条数、步长、耗时、原因），让用户截图当证据，省掉「你说没画 / 我看不到」的往返。

本轮的根因是 `queue.append((0 if dirty else 1, fc, ...))` 把排序键解包进了 `dirty` 布尔，脏曲线永远被跳过；`sort(key=lambda row: not row[0])` 才是对的写法。**元组排序键和解包循环极易错位，宁可用 dataclass 或显式 dict。**

## 对求值曲线做数值微分的噪声底

`FCurve.evaluate()` 返回 float32，4.19 这个量级的量化台阶约 4.8e-7。二阶中心差分要除以 h²：h=0.02 帧时假加速度约 1e-3，比真实加速度（匀速段 6e-4）还大，曲线就是一片锯齿。

选 h 之前先估 `量化台阶 / h²`（一阶差分是 `台阶 / h`），要求它远小于目标信号。本轮加速度取 h=0.25 帧。另外关键帧尖峰补点离关键帧只有 0.02~0.03 帧，用宽窗口在这些点上求二阶差分会跨过拐点，炸出几十倍的假尖刺；只在均匀网格上算，补点用插值。

## 5.x 的分段式 Action

Blender 5.3 里 `Action.fcurves` 已不存在。取曲线走 `action.layers[].strips[].channelbag(slot).fcurves`，但 slot bag 可能为空并**静默返回 0 条**，表现为「选中了骨骼却没有曲线」。可靠写法是逐层回退：slot bag → 该 strip 的所有 `channelbags` → NLA strip → 最后才报空。API 形态不要凭记忆，用 `--python` 探针打印 `dir()` / `bl_rna` 当场确认。

## 缓存键与热重载

- 缓存键要含**可见范围 + 步长 + 开关**（如 `(ptr, xmin, xmax, step, with_accel)`）。曲线编辑器和时间轴宽度不同，共用一份会每帧互相顶掉、反复重采样，看起来像性能问题。
- F8 热重载会重置模块全局变量，但旧 draw handler 仍挂在 space 上。句柄存进 `bpy.app.driver_namespace`，注册时比较回调的 `__code__`，不一致就 `draw_handler_remove` 掉旧的，否则每重载一次就多画一遍。
- handler 拿到的 `context.scene` 未必是面板所在的 scene。面板绘制时把 props 绑到模块级变量（例如 `bind_ui_props(props)`），回调统一从那里取。

案例与实测数据见 [Motion Style 内置案例](2026-11-29-motionstyle-curve.md)。

## 侧栏面板页签不出现：别让面板互相继承

同一功能的两个面板挂在不同编辑器（曲线编辑器 GRAPH_EDITOR + 时间轴 DOPESHEET_EDITOR）
时，很容易写成子类复用 `draw`：

```python
class BEKKAN_PT_motionstyle(bpy.types.Panel):
    bl_space_type = "GRAPH_EDITOR"
class BEKKAN_PT_motionstyle_timeline(BEKKAN_PT_motionstyle):   # ✗
    bl_space_type = "DOPESHEET_EDITOR"
```

先注册父类再注册继承它的子类时，**父类的 PanelType 会被从自己的 space 面板表里挤掉**：
时间轴那边有页签，曲线编辑器那边永远没有。`register_class` 不报错，重启也没用，
曲线照样画（绘制回调在 core 层），日志干净得像什么都没发生。

实测三组（同一 session 内先全注销再看区域页签枚举）：

| 注册顺序 | GRAPH_EDITOR 的「动画」页签 |
|---|---|
| 只注册父类 | 在 |
| 父类 → 子类 | 消失 |
| 子类 → 父类 | 在 |

修法：共用代码放进**不继承 `bpy.types.Panel`** 的 mixin，两个面板做兄弟。

```python
class _MotionStylePanelBase:          # 纯 mixin：bl_label/region/category/poll/绘制助手
    ...
class BEKKAN_PT_motionstyle(_MotionStylePanelBase, bpy.types.Panel):
    bl_space_type = "GRAPH_EDITOR"
class BEKKAN_PT_motionstyle_timeline(_MotionStylePanelBase, bpy.types.Panel):
    bl_space_type = "DOPESHEET_EDITOR"
```

### 怎么确认「面板到底有没有进面板表」

- `bpy.types.<名字>.poll` / `.bl_space_type` **拿不到是正常现象**，内置面板（如
  `VIEW3D_PT_overlay`）同样没有。判据用 `bpy.types.Panel.bl_rna_get_subclass_py(名字)`
  —— 它返回 Python 类就说明注册成功了。
- 页面是否真出现，看区域的动态枚举：

```python
ui = next(r for r in area.regions if r.type == "UI")
try:    ui.active_panel_category = "动画"
except Exception as e:  print(e)   # 失败信息里会列出当前合法页签，例如 ('View', 'Anim_RT')
```

  能赋值成功 = 该页签存在。这个比截图快得多，也不需要开窗口。
- `area.tag_redraw()` 不重建页签表；`bpy.utils.register_class()` 一个新面板会。
  所以「随便注册个面板页签就冒出来了」是缓存/注册顺序问题的典型味道。
