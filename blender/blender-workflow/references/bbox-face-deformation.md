# Box 六面控制：固定 A、调整 B

在用户需要按包围盒选择固定面、切变对面、缩放面内尺寸或拉伸 A–B 距离时读取。本方案是一个几何节点组的 Mesh POINT 域形变；六面属于控制 Box，不要求原网格恰好有六个面。实例、曲线等输入需另外明确转换和验证。

## 坐标与控制范围

自动 Box 从**进入本组、尚未形变的几何**计算对象空间 min/max。手动 Box 使用 Cube Empty，约定其控制范围为 `[-1,1]^3`。初始化时将 Empty 设为目标对象子级、parent inverse 为单位矩阵，本地中心为 `(min+max)/2`、本地 scale 为 `(max-min)/2`；随后用户可移动、旋转、缩放锚点匹配范围。不要为简化计算 Apply 用户已有变换。

设目标对象世界矩阵为 M，控制框架世界矩阵为 F。自动模式 F=M；手动模式 F 为锚点世界矩阵：

```text
p_box = inverse(F) * M * p_object
```

保留完整矩阵可处理父级、非均匀缩放及其组合。节点中 Self Object → Object Info（Original）仅读取 Transform，不读取自身 Geometry，避免把控制变换变成自引用几何依赖。输出再经 `inverse(M) * F` 回到对象空间。

## 形变公式

在 Box 空间，n 是所选 A 面的单位外法线，a 是 A 面中心，c 是 Box 中心，D 是**原始** A–B 间距；B 为 A 的对面。对位置 p：

```text
t = clamp(dot(p-a, -n) / D, 0, 1)
q = (p-c) - n * dot(p-c, n)
f = distance_percentage / 100
p_new = p + t * [shear_offset + (B_scale-1)*q - n*D*(f-1)]
```

A 上 t=0，因此保持固定；B 上 t=1，因此接受全部调整。q 仅在 A/B 的面内，B_scale 不改变法向深度。距离 100% 保持原距、50% 缩为一半、150% 拉长为 1.5 倍；权重仍用形变前的 D。Box 外沿法向的权重饱和，这不是任意方向的空间裁切。

切变距离若声明为世界距离，不能直接将局部单位方向乘数值。为 X/Y/Z 两侧面分别选 U 为 Y/Z/X，取 `V=(-n)×U`；由 F 的线性部分转换到世界后正交化：

```text
Uw = normalize(F_linear * U)
Vr = F_linear * V
Vw = normalize(Vr - Uw * dot(Vr, Uw))
direction_world = Uw*cos(angle) + Vw*sin(angle)
shear_offset = inverse(F)_linear * (distance * direction_world)
```

这样距离和方向角定义在世界中的面内正交基，避免非均匀缩放使切变量随轴变化。角度 0 沿 U；反向面按上述 V 约定转向。距离是 Blender 世界坐标单位，按 scene units 显示，不无条件解释为米。D 为零、必要矩阵不可逆时应返回原几何；具体退化阈值按模型尺度设定。

## 可复刻的接口契约

| 接口 | 类型 / 默认值 | 含义 |
| --- | --- | --- |
| Geometry 输入、输出 | Geometry | 保留输入网格拓扑，仅移动点；预览分支另外加入线框 |
| 固定面 A | 六选项 Menu | ±X、±Y、±Z，方向属于 Box 坐标 |
| 切变量 | Float / DISTANCE，0 | 世界面内平移距离，可正可负 |
| 切变角度 | Float / ANGLE，0 | 内部弧度，UI 按角度显示 |
| B 面缩放 | Float，1 | 面内等比缩放；1 为中性 |
| Box 锚点 | Object，None | 手动 Box 的 Cube Empty |
| 使用锚点 Box | Bool，False | 自动 / 手动计算框架 |
| 预览 Box | **一个 Bool**，False | 关闭为正常几何，开启为本体＋线框 Box |
| A–B 距离 | Float / PERCENTAGE，**100** | 存储 100，再除以 100 进入公式 |

本体与 Box 使用同一位移场。预览是明确的几何输出分支，会参与后续修改器及渲染；若需要仅视口显示，另做并验证该行为。不要在用户只要求一个叠加开关时继续暴露“仅 Box”等第三模式。

## 构建与回归中的陷阱

- Blender 5.2.5 实测，三个独立 Menu Switch 即使项目文本相同，连接到同一菜单接口仍出现无效链接。有效做法是**一个 Menu Switch 输出整数索引，再用 Index Switch 分别选 n/U/V**；不要通过显示名称推断菜单定义兼容。
- 扩展现有组时保留其他 socket identifier 和实例值，以名称查 identifier 后访问 `modifier.properties.inputs.<identifier>.value`；运行时差异和兼容读取见[节点效果工作流](procedural-node-effects.md)。预览 Menu 改为 Bool 时只迁移该控制，别重置其余参数。nodebpy 的 `TreeBuilder.tree` 才是应赋给修改器的真实数据块。
- 比较坐标前核对拓扑及索引对应。一次实时距离检查因后续 Bevel 改变顶点数量/顺序，产生约 4.35 世界单位的假失配。可临时绕过**本组之后**的拓扑修改器，在同帧测本组输出；finally 恢复原 flags，再检查完整栈的中性结果。不要将 Bevel 输出顶点按原索引硬配。
- 回退不只恢复节点组：同时恢复实例参数、修改器 flags、数据引用及最终命名。临时回退组名不应成为最终交付名称。

## 已验证范围

匿名证据 `BOX-DEFORM-01`：Blender 5.2.5 / nodebpy，自动与手动框架、六面及代表切变/缩放共 60 组数值用例，最大误差约 1.71e-6；真实网格中性误差约 8.13e-7。奇异锚点与平面输入的退化测试通过。

距离接口追加后，50% 和 150% 的独立检查误差约 7.15e-7 / 1.13e-6；预览换为单 Bool 后正常输出未改变，其他输入保留。后两轮未重新覆盖所有六面与参数组合。这次维护仅核对历史报告与实现，不能据此宣称所有几何类型、组合或版本都已测试。
