# Layout 最小原型、稀疏贝塞尔运镜与日式一拍二动画

在 Blender 中执行以下任务前读取本参考：
- 根据参考视频还原人物动作、双人接触与推拉运镜（Layout）；
- 制作日式 3DCG「摄影一拍一 + 角色一拍二」动画或 MAD 风格运镜；
- 需要保证动画曲线可由用户继续手调（禁止密集逐帧烘焙）。

如果还在从简笔画选择构图或梳理人物路线，先用[快速 Layout](rapid-sketch-layout.md)定画面、空间和动作范围。

> **前置社区技能装载**：修改工程或 K 帧前，按 [community-routing.md](community-routing.md) 装载 `blender-core` + `blender-animation`（需要打光或出图检查时补充 `blender-lighting-lookdev` / `blender-rendering`）。Blender 5.x 动作写入统一使用 slotted/layered actions（`anim_utils.action_ensure_channelbag_for_slot`）。

---

## 1. 禁止密集烘焙：稀疏关键帧 + 贝塞尔切线

**核心原则**：无论临摹参考还是制作日式一拍二，**禁止把每帧或隔帧采样结果直接烘焙成密集关键帧**。密集关键帧会让用户在 Graph Editor 中无法接手微调。

- **摄像机运镜**：只保留少量结构关键帧（起幅、转折/预备、极速推拉、落幅、缓漂，通常 5–7 帧）。
- **消除速度曲线突变尖刺**：起拉点与落幅点不要使用带陡峭折角的默认手柄，应设为 `ALIGNED` 连续切线（例如起拉端保持水平切线 $v(t^-) = v(t^+) = 0$，落幅端斜率平滑衔接到后段缓漂斜率），保证速度曲线 $C^1$ 连续（可结合 `blender_speed_curve` 检查）。
- **角色关键张**：同样只保留核心原画帧（Golden Keys + 必要 Breakdown，通常 7–10 帧）；四元数旋转写入前做半球符号连续化（`prev.dot(q) < 0` 时取反），避免插值绕远圈。

---

## 2. 保护式摄像机层级约定（`Camera Protection`）

当场景中已经存在 `Camera Central` → `Camera Protection` → `Camera` 保护层级时：

1. **禁止直接在 `Camera` 对象上 K 动画**，保持 `Camera` 局部变换为 `0 / 0 / 1` 且无 `animation_data`。
2. 如需在追踪约束之外叠加局部倾斜（Dutch Roll）或局部偏移：在真实 3D 视口上下文中单选 `Camera`，调用用户插件算子 `bpy.ops.object.parent_to_empty_visn()`（「所选物体 到上级」）创建新空物体（如 `Camera_Sub_Protection`），并将局部动画 K 在该新空物体上。
   - **MCP/脚本调用注意**：`temp_override` 仅覆盖 `window / screen / area / region`，不要覆盖 `object` 或 `selected_objects`，否则单选判断可能异常（参见插件测试参考）。

---

## 3. 日式一拍二（`2s`）的非破坏性实现与双场景工作流

### 非破坏性「摄影一拍一 + 角色一拍二」
- **摄影一拍一（`1s`）**：摄像机与焦点空物体保持稀疏贝塞尔平滑插值（每帧连续移动），避免低帧率推拉产生眩晕与撕裂感；可按参考加入短促的反向预备微推、凌厉 `Tsume` 急拉与轻微过冲回弹。
- **角色一拍二（`2s`）**：**不烘焙阶梯点**，在角色稀疏原画关键帧（含明确的反向预备蓄力 `Anticipation`、爆发抽帧张、过冲极值张与落幅）之上，为 F-Curve 挂载非破坏性 `STEPPED` 修改器：
  ```python
  mod = fc.modifiers.new(type='STEPPED')
  mod.frame_step = 2.0
  mod.frame_offset = 1.0  # 奇数帧起拍
  ```
  > **Blender 5.3 API 实测提示**：`FModifierStepped` 的步长属性名是 **`frame_step`**（不是 `step_size`）。
  这样播放时呈现一拍二律动，用户接手时只需调整少数关键帧，静音或删除修改器即可一键切回平滑版。

### 分步双场景推荐流程
- 带复杂推拉或双人接触的镜头，优先两步推进：
  1. **`01_临摹还原`**：先按参考做好稀疏贝塞尔还原原型，经三维与主视角检查通过后，单独保存一份副本（如 `LO_01_临摹还原.blend`）。
  2. **`02_日式一拍二`**：在已验证的场景上执行 `bpy.ops.scene.new(type='FULL_COPY')` 新建场景，再叠加夸张剪影、蓄力/过冲关键张与 `STEPPED` 修改器，不破坏第一版基线。
- 单人纯肢体表演镜头，可视需要直接从稀疏关键张 + `STEPPED` 修改器起步。

---

## 4. Layout 最小原型原则与三维解剖防扭曲检查

1. **最小原型边界**：首轮只交付**摄像机运镜、四肢与头部大剪影、关键接触（如双手相握）与空间逻辑**；收尾点头、挥手等次级碎动作在最小原型阶段先不做，待大结构确认后再加。
2. **第三方 3/4 检查机位（强制自检）**：主相机视角容易掩盖反折肘、穿模或骨骼扭曲。在 `Setup` 集合中添加 1–2 台不参与正式渲染的辅助相机（`hide_render = True`，如左右前俯视 3/4 机位），每次 K 完关键姿势后先渲染第三方机位核对三维结构合理性，再出主镜头对比图。
3. **双骨生理铰链约束**：用 FK 解析双骨（肩—肘—腕）时，肘部极向量必须放在人体生理自然方向（如垂臂/前方牵手时肘尖朝向后下方，而非肩膀上方），并对齐前臂局部轴向与肘窝屈曲平面，避免出现反人类折肘。

---

## 5. 实践出处与验证范围（2026-11-28）

- 依据 `LO basic.blend`（Blender 5.3.0，双 Mixamo 65 骨 Xbot + `Camera Central / Camera Protection / Camera` 三层架构）对 3 秒推拉双人镜头（`clip.mp4`）及日式 3DCG 一拍二风格片（`clip2.mp4`）的实测迭代。
- **已验证**：`parent_to_empty_visn` 生成 `Camera_Sub_Protection` 保持 `Camera` 零动画；`01_临摹还原`（相机 5 键、角色 7 键 $C^1$ 贝塞尔）与 `02_日式一拍二`（相机 7 键 `1s` + 角色 10 键 `FModifierStepped(frame_step=2)`）双场景同工程保存；左右 3/4 第三方检查机位与速度曲线平滑验证。
- **适用边界**：该流程针对 Layout 阶段轻量化骨架与摄像机控制；具体角色的精细面部表情、头发/布料物理与最终材质渲染不在此流程范围内。
