---
name: blender-workflow
description: 操作用户正在使用的 Blender，结合个人现场保留规则与按需社区专题，处理场景查询、工程性能分析、资源缺失排查、几何节点创建、参考图白盒、草图快速 Layout 与二次元网格头发、静态帧构图与比例校正、建模、材质、灯光、绑定、插件开发和资产整理；重点包括当前选择、多实例、跨工程复制、节点组入库与缩略图验证。
---

# Blender 个人工作流

以用户当前选中的内容、正在使用的工程和明确指定的资产库为起点。用户说“这个节点”“另一个工程”时，先读取现场，不让用户重复提供工具可以取得的信息。

需要共同制定有取舍的工程、技术或制作方案时，按 [个人协作入口](../../personal/personal-collaboration/SKILL.md) 的规划分流并用本技能；只有确有视觉概念与选型需求时才另选美术概念设计。

多镜头、多工程的渲染任务汇入有限 GPU/渲染资源或开发渲染队列工具时，另读[跨领域执行队列管理](../../personal/execution-queue-management/SKILL.md)。根据实际场景版本、渲染器、帧段、输出、缓存、显存及执行能力做兼容匹配和动态排程；渲染验收仍按相关 Blender 专题。

## 在第一次实质操作前检索，交付后保留反馈

按[制作经验与交接](references/experience.md)主动查询同领域旧例，无须等用户提醒。读到命中要核原证据，先保留已认可的部分，再设计能区分上次失误的最小对照。新阶段、新约束、被打回、准备重做或昂贵试验前补查，连续小调复用。按已授权范围随实践记录关键尝试和用户结论，换任务按同页收尾。默认常规，不询问敏感度或制作来源。用户明确限制用途或本次有图片入库时，按需查[本机私库与图片呈报](references/project-privacy.md)。下文 E 是深读历史材料的入口。

## 开始前：判断任务范围与社区加载需求

仓库只维护个人规则、社区索引和下载器，不保存第三方技能源码。本入口是调度层。先粗估操作范围、资料装载和验证成本；预计批量处理、长时间渲染/模拟或反复试错时先反馈方案，范围明显扩大时重新评估。

只读查询、版本/连接/选择检查以及任务规划可先使用现有工具，不要求为此联网下载；需要技术资料时再加载基础或相关专题。修改工程、保存/导出、渲染/模拟或执行有副作用的 Blender 脚本前，默认完成以下加载。只读脚本按其实际行为判断，不能仅因使用了 execute_code 就视为修改。

1. 分析用户要做的阶段和交付物，按 [references/community-routing.md](references/community-routing.md) 选择真正相关的专题。只读场景查询不强制下载基础技能；需要基础资料时只加载 core，不因出现“角色”就自动执行绑定或重拓扑。
2. 运行 [scripts/prepare_community_skills.py](scripts/prepare_community_skills.py)，指定选中的技能；脚本自动带上 `blender-core`。下载固定 commit 的技能、配套参考、脚本与许可证到**仓库外缓存**，不运行下载代码，不修改全局技能或 MCP 配置。网络和缓存写入依照当前环境权限执行。
3. **真正读取**脚本返回的 `load_order` 文件，顺序为 `blender-core/SKILL.md` → 所选专题 → 当前个人 `SKILL.md`。下载成功、安装完成或只看到名称，都不算已经加载指令。专题再引用其他技能时，按实际需要补充下载并读取。同一任务已读取相同版本的基础/专题时记录状态，不因最后重读个人入口而再次进入下载循环；仅补充新增阶段所需内容。
4. 最后落实本文件的个人要求，以及本次任务需要的个人参考；然后检查真实 Blender 版本、连接、选择、源与目标，开始操作。社区技能提供通用技术方法，本次用户指令、现场数据、个人路径/参数保留与授权边界优先；不能据社区示例擅自清空场景、统一比例、发布插件或修复全库。

在当前技能目录下调用（所有仓库内路径都相对此目录，不依赖作者用户名）：

```text
python scripts/prepare_community_skills.py --list
python scripts/prepare_community_skills.py --skills blender-scene-setup blender-pbr-materials
```

第二条示例适合节点资产整理；基础技能自动加入。脚本输出 JSON 包含绝对缓存路径与读取顺序。默认缓存位于系统临时目录，可用 `--cache-dir <仓库外可写目录>` 指定持久缓存；`--offline` 只使用已校验缓存。默认不追随上游 main，版本和哈希记录在 [community-skills.json](community-skills.json)。

只读取本地 skill 文件就可以完成装载，无须把全部专题全局安装到宿主。若运行环境有原生技能加载功能，可加载返回路径；否则直接读取文件及其按需引用的参考，具有相同的指令输入作用。它不会凭空提供 Blender/MCP 工具。

网络不可用但固定版本缓存完整时，校验并离线读取后继续。缓存缺失、哈希异常或社区版本不适用于现场时，如实说明缺口；可继续现有工具支持的独立只读查询和规划，暂停依赖缺失资料或能力的修改、保存、导出、渲染/模拟步骤。不要将普通知识或另一份未审阅资料冒充已完成社区加载，也不自动升级来源、安装运行时或修改全局配置。兼容方案需先核对现场和资料，说明替代依据及验证范围；必要的用户选择不重复询问。

## 按本次实际需求工作

- “节点单独入库”意味着可复用的节点组资产；“合并进资产库文件”意味着将数据追加到指定主 `.blend` 并保存。临时导出文件只是中间产物，不能当作已经完成合并。
- 区分组接口默认值、实例参数和外部连接/驱动值。按用户本次要求选择参数来源：明确保留组默认值时不以实例覆盖；明确保存当前效果时核对实例值。只在导出副本中调整，不把某次入库的选择推广到所有资产。
- 完整资产入库默认处理现有分类和缩略图；用户明确只要求检查、追加或暂不制作预览时按本次范围执行，不扩展任务。需要缩略图时优先制作能说明效果的 Blender 渲染预览，查看实际图像后再嵌入资产。
- 用户要求操作时，完成已经授权的检查、复制和验证。只有目标或内容确实无法确定时再提问；必要的权限申请遵守运行环境要求。
- 上述做法来自已发生的资产入库需求。不要据此擅自重整整个资产库、删除其他资产、覆盖同名内容或修改全局 MCP 配置。

节点解释与诊断默认简短回答结论、实际影响及必要操作；用户追问再展开。明确要求教学或逐参数说明时再详细讲解，不把每次节点查询扩成完整教程。

针对长期镜头迭代、接手旧会话或用户用截图标注局部效果时，读取 [镜头迭代、现场接手与验收](references/shot-review-and-handoff.md)。其中记录已确认的视觉关注、控制交接偏好和少图验收方式。

## 修改现有模型

- **默认在现有网格上局部修改。** 根据用户指的对象、截图标注或当前选择确定改动范围。优先移动、拉伸、桥接或补必要的面，保留范围外的轮廓、分段和拓扑。涉及 UV、材质、绑定或共享网格时，核对这些依赖和相关使用者。
- **建议重拓扑或重构时，先和用户商量。** 用户已明确要求时，按指定范围执行。若认为重拓扑、重网格化或重建部件更合适，先说明原模型上能做什么、局部方案的限制、重做的收益和会影响哪些部位与已有数据。等用户选定方案后再执行重做。范围清楚的局部编辑可以直接做。

## 连接、实例与现场

1. 优先使用现有 Blender MCP 工具；首次连接读取插件状态和场景信息。
2. 记录每个连接对应的 `bpy.data.filepath`、`bpy.data.is_dirty`，以及本次目标 Scene、View Layer、对象/集合身份与场景归属。一个文件可以有多个 Scene；窗口当前 Scene、选择和端口都不能单独证明目标正确。跨 Scene 操作用明确的数据引用，依赖上下文的操作另核对对应窗口与 View Layer。
3. 多个 Blender 实例可以使用不同端口。工具只暴露一组连接，不等于一个对话只能访问一个实例。先检查实际监听和工具能力，不要直接让用户换路径或重启全部应用。
4. 若现有工具不能选择端口，而本地插件确实提供该接口，可以使用 [scripts/blender_rpc.py](scripts/blender_rpc.py)。先 `inspect`；执行脚本时通过 `--expect-file` 校验目标。它不是越过权限或工具审批的替代通道。
5. 连接拒绝后，检查服务是否停止、端口是否变更。用户重新启动后重读文件、Scene 和目标数据，核对上次动作是否已完成，再决定续做或清理本次重复项；不沿用旧状态直接重放写脚本。
6. 从当前窗口的节点编辑器读取 `edit_tree`、选中节点和活动节点；区分节点名称、label 与其引用的 node group。需要视觉确认时获取界面或视口图像。

## 按任务选择流程

按需只读匹配条目指向的参考文件（不要把无关分支一并读入）：

### A. 场景、建筑、白盒与 Layout
- **普通场景查询或编辑**：先读相关对象、材质、修改器等状态，再实施最小必要变更，按可观察结果验证。
- **参考图白盒、固定机位叠图、既有场景重构图或固定主体镜头匹配**：读 [白盒搭建流程](references/whitebox-blockout.md)（院落生图探索与边界见 [2026-11-09 案例](references/2026-11-09-courtyard-blockout.md)）。
- **既有建筑按圈选删减门组/开间并接合**：读 [建筑删减开间与接合](references/architectural-bay-removal.md)。
- **简笔草图、分镜或截图红线快速搭建 Layout**：读 [快速 Layout 流程](references/rapid-sketch-layout.md)。
- **3D 打印圆润分色件分区闭合 / 补面修非流形**：读 [语义分区与分件闭合](../../3dprinter/3d-print-analysis/references/semantic-color-partition.md) 或 [圆润分色打印件修复](../../3dprinter/3d-print-analysis/references/rounded-part-mesh-repair.md)（配合 `blender-asset-qa`）。

### B. 几何节点、材质灯光、物理与动画
- **相机驱动场景效果**：相机裁切、分布、可见性或距离权重优先使用覆盖动画范围的静态参考相机。参见[相机参与场景计算](references/project-performance.md#相机参与场景计算)。
- **创建/修改几何节点、效果迁移、参数简化、基础粒子或积雪**：按需加载社区专题并读 [节点效果工作流](references/procedural-node-effects.md)。
- **Box 六面控制形变 / 切变 / 拉伸**：读 [Box 面控制形变](references/bbox-face-deformation.md)。
- **基础材质细化、贴图选区、机位光学工具与 5.3→5.2 合成迁移**：转入 [材质灯光合成技能组](../blender-material-lighting-compositing/SKILL.md)（5.3 后期降版读其 [效果栈迁移](../blender-material-lighting-compositing/references/compositor-effects-migration.md)）。
- **NPR 三渲二双响应材质与风格化法线**：读 [NPR 双响应基线](references/npr-dual-response.md)。
- **可重新摆姿势的独立呼吸 NLA（头肩起伏）**：读 [呼吸参数层流程与验证](references/breathing-nla.md)。
- **旗帜/布带/裙摆骨骼风动、薄布条物理烘焙或局部修形保 UV**：按需加载动画/绑定/模拟专题，并分别读 [骨骼次级运动](references/bone-secondary-motion.md)、[薄布条与形变烘焙](references/cloth-strips-and-baked-motion.md) 或 [变形中心与 UV](references/deformation-center-and-uv.md)。
- **参考视频 Layout 运镜、用贝塞尔草图描述节奏、稀疏关键帧或日式一拍二动画**：加载 `blender-animation`，读 [Layout 与动画工作流](references/layout-and-anime-animation.md)。
- **近景道具击打、落点穿插、NLA 动作接缝、布带在落槌时突然上提**：读 [道具击打、接触与回弹](references/prop-impact-and-rebound.md)。先对齐当前动作、主相机和真实求值的接触面。
- **CP 摄像机组的推拉、局部取景、世界空间移动或多段衔接，以及在已分层的机组上追加独立运镜**：读 [CP 摄像机组运镜](references/cp-camera-animation.md)。Central、Protection 和 Camera 保持基准状态，曲线写在对应的空物体层。
- **植物生长、花海错峰与路径触发**：读 [植物生长与路径动画](references/plant-growth-animation.md)。

### C. 角色素体、五官、毛发与摆姿
- **已有骨架角色摆静态动作**：转入 [blender-character-posing](../blender-character-posing/SKILL.md)（本入口继续负责连接、现场与社区装载）。
- **已有角色蒙皮体检、左右串动或关节权重修补**：加载社区绑定专题并读 [权重修复流程](references/skin-weight-repair.md)。
- **已带动画角色的近景肩颈挤压、肘腕粗细或袖子松量**：按需加载绑定与形态键专题，读 [动画角色的肩颈与袖口修形](references/shot-character-deformation.md)。
- **绑定角色按参考图校准身体素体比例、局部体态与骨骼同步**：加载 `blender-core`/`sculpting`/`character-rigging`/`facial-shapekeys`，读 [素体比例与体态拟合流程](references/character-silhouette-fitting.md)。
- **二次元脸部五官/眼睫毛/瞳距形态键、眼睛材质或通用头模迁移 Rigify**：加载上述专题与 `pbr-materials`/`rendering`，读 [脸部五官、眼睛与头模迁移流程](references/facial-shapekeys-and-eyes.md)。
- **不改关节新增偏瘦/丰腴等成套体型形态键**：加载雕刻/绑定/面部形态键专题，读 [体型形态键流程](references/body-type-shapekeys.md)。
- **二次元网格头发参考识别、主团修形或重建**：读 [二次元网格头发流程](references/anime-mesh-hair.md)（遇根部孔/鼓包或重试旧路线时再读 [马尾探索案例](references/2026-11-19-anime-hair-exploration.md)）。

### D. 资产库、链接转换与工程排查
- **botaniq / engon 等链接资产转可编辑或实例依赖核对**：读 [链接资产与可编辑转换](references/linked-assets-editability.md)。
- **节点组/集合入库、跨工程追加、缩略图或场景内集合化**：读 [资产入库流程](references/asset-library.md)；涉及多 `.blend` 库或“目录可见但资产为空”加读 [资产浏览器兼容性](references/asset-browser-compatibility.md)；同名资产与驱动系统同步加读 [既有资产同步](references/asset-sync.md)。
- **从 SVN 恢复场景中被删的个别对象**：读 [既有资产同步的局部恢复流程](references/asset-sync.md#从-svn-恢复场景内的个别对象)。
- **路径未找到、打包缺图诊断**：读 [缺失资源诊断](references/missing-resource-diagnosis.md)。
- **全文件检查、场景巡检与优化**：读[全文件性能巡检](references/project-performance.md#全文件性能巡检)，按 Scene、View Layer 和实际输出检查，再做有针对性的对照。
- **工程卡顿、节点求值慢或切换可见性延迟**：读 [工程性能分析](references/project-performance.md)。

### E. 历史复盘与技能维护（仅追溯或重试同类探索时读取）
- 水面法线入库案例：[2026-10-30-water-normal.md](references/2026-10-30-water-normal.md) ｜ 天空/涟漪/粒子案例：[2026-10-30-node-effects.md](references/2026-10-30-node-effects.md) ｜ 角色定制与 AI 头发反例：[2026-12-06-mizore-hair-face-lessons.md](references/2026-12-06-mizore-hair-face-lessons.md) ｜ 技能维护规则：[skill-maintenance.md](references/skill-maintenance.md)。

## 真实 Blender 中的实现约束

- 按节点类型寻找着色器，例如 `n.type == 'BSDF_PRINCIPLED'`，不要依赖可本地化的显示名称。
- 枚举值从 RNA 或当前运行状态发现；不同 Blender 版本的引擎、节点接口和 API 可能变化。
- 设置最终材质效果应修改着色器输入；`diffuse_color` 不能代替渲染材质。
- 对外部文件的读写、后台进程和用户偏好保存，遵守当前沙箱和审批规则。目标不在可写范围时，准备好操作脚本后申请对应权限。
- 后台辅助 Blender 以 `--background --factory-startup --python-exit-code 1` 启动；factory startup 不保证扩展缓存没有副作用。出现扩展维护日志或需要严格隔离时，按 [工程性能分析](references/project-performance.md) 设置该进程的私有用户资源目录。
- RPC 中 `exec(compile(...))` 的脚本不一定有 `__file__`；需要按脚本位置找资源时，在执行命名空间明确提供实际脚本路径。临时 helper 位于搜索路径前部时，避免 `inspect.py` 等名称覆盖标准库；先核对 traceback，不把这种导入失败当成依赖缺失。
- 需要副本时复制数据块。不要为了导出资产而改变源工程当前使用的节点组默认值或连接。
- 用户同时编辑其他对象时，首次确认后锁定本次目标身份；修改前重读目标模式与待改结构，避免当前选择变化切换操作对象。
- 多轮效果调参保留本轮前的材质、节点与实例参数快照；按用户所指版本恢复。结构/链接验证与视觉满意度分别说明，程序检查通过不能代替美术验收。

## 完成标准

按本次请求和实际执行阶段验证，不把资产入库要求套用于所有 Blender 任务。

- **通用交付**：说明查询结果或实际改动、验证依据、未完成部分和限制；涉及打开的工程时说明是否已保存。磁盘更新不代表现场窗口已经同步。
- **只读查询**：回答所问内容并说明相关现场依据；不为完成查询创建资产、保存工程或渲染。
- **场景编辑**：核对本次修改的对象、材质、节点、绑定或动画等结果，保留范围外的现场数据。只有实际修改几何时才做相关几何检查；只有要求持久化时才以磁盘保存结果作为交付依据。
- **文件、渲染或插件交付**：检查目标文件确实生成且内容可读取；图像检查实际效果，导出核对必要对象/依赖，插件验证本次功能。保存、渲染、安装和发布按各自授权执行，不因生成代码自动安装插件。
- **完整资产入库**：说明资产名、目标主文件、分类、缩略图与备份位置，展示已检查预览；验证数据内容、资产标记、分类及非空预览，并用独立后台进程读取保存文件验证持久化，详见资产入库参考。

用户只要求追加到另一个工程内存、只导出中间资产或暂不制作预览时，验证该阶段实际结果并说明保存/分类/预览中哪些未执行；不声称完整入库已完成。无法完成必要验证时如实交代，不以发出调用代替结果。
