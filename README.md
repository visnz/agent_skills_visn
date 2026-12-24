# agent_skills_visn

> **每轮先查技能更新**，包括简短追问和“继续”。按[每轮检查约定](AGENTS.md#每轮第一步--检查技能更新)核对共用规则和当前任务相关技能。无变化静默复用，变化时先刷新再执行。

我的个人 Agent 技能合集。把真实协作中的操作方法、需求、已验证经验及有价值的未完成探索整理成可复用 skill 与案例，让后续助手更快理解我的工作方式，并把操作完成到可检查、可继续使用的结果。

目前包含概念设计、Blender、Cinema 4D、3D 打印、Style3D、After Effects、SpeedTree、博客等领域；后续按实际任务继续积累。**Agent 快速查库请直接读取精简路由表 [INDEX.md](INDEX.md)**。

## 技能索引

按领域组织长期积累的复用技能；临时性的综合任务单独列在下方「特殊任务」。

| 领域 | 技能 | 用途 |
| --- | --- | --- |
| 安全审计 | [agent-security-audit](personal/agent-security-audit/SKILL.md) | 外部技能、MCP、插件与依赖的安装、首次执行、更新、权限变化和异常响应，按 SEC-01 显式通知 |
| 个人思考与生活管理（跨领域） | [personal-collaboration](personal/personal-collaboration/SKILL.md) | Plan 与项目/技术方案规划、问题咨询、生活与技术讨论、选购选型、学习新知识、管理归档；价值倾向、多视角分析与权衡 |
| 技术记忆 | [external-memory](personal/external-memory/SKILL.md) | 相似故障、旧路线重试、匿名案例追溯与纠错。仅在需要时查询相关领域 |
| 跨领域执行队列 | [execution-queue-management](personal/execution-queue-management/SKILL.md) | 多来源任务汇入有限执行资源、动态匹配与重排、成本效益及时间窗、反馈与队列工具设计 |
| 代码开发 | [software-development-workflow](code-development/software-development-workflow/SKILL.md) | 软件、插件、脚本与自动化的开发和审核入口，覆盖开发优先级、兼容性、诊断、真实交互与回归验收 |
| 概念设计 | [concept-design-workflow](concept-design/concept-design-workflow/SKILL.md) | 概念设计协作总入口；已沉淀美术考究与图片选型偏好，预留氛围图、细节改进、概念脑洞联想模块，按后续实际任务逐步完善 |
| Blender | [blender-workflow](blender/blender-workflow/SKILL.md) | 按需社区专题与个人场景调度总入口；白盒/Layout/镜头校正、几何节点与物理动画、素体/五官/头发、性能优化与资产入库（明细见技能内路由） |
| Blender · 材质灯光合成 | [blender-material-lighting-compositing](blender/blender-material-lighting-compositing/SKILL.md) | 材质灯光合成技能组；贴图优先、可拆改的通道主轴、通用工具组复用、按机位部署光学工具，以及 5.3 后期层到 5.2 常规合成的迁移与依赖处理 |
| Blender | [blender-character-posing](blender/blender-character-posing/SKILL.md) | 按参考匹配相机、用骨架代理与关节投影核对大动作，适配控制器并分阶段检查手势与接触 |
| Blender | [blender-addon-maintenance](blender/addon-development/SKILL.md) | 多人协作插件开发：模块边界、注册和现场验证；父子级世界/局部PSR、既有相机与Shakify机组、动画检查及Action/NLA时间定位、Sky/Sun联动，以及撤销/重做和叠加层截图验收 |
| Houdini | [houdini-mcp-workflow](houdini/houdini-mcp-workflow/SKILL.md) | 本机 MCP 接手、海岸 FLIP 与白水解算、Houdini 到 Blender 的 Alembic 交接 |
| 3D 打印 | [3d-print-analysis](3dprinter/3d-print-analysis/SKILL.md) | 结合模型、切片、实物及过程定位问题；包含[圆润分色件外壳修复](3dprinter/3d-print-analysis/references/rounded-part-mesh-repair.md)与 Subdivision 2、3 级复查，另有 [Tripo 多版选模与初模交接](3dprinter/3d-print-analysis/references/tripo-first-pass.md)、公差布尔、[多件装入与薄边复核](3dprinter/3d-print-analysis/references/figure-assembly-checks.md)、切片与试印对照、[跨角色混盘与长期队列](3dprinter/3d-print-analysis/references/figure-print-queue.md) |
| Style3D 建模 | [style3d-garment-workflow](style3d/style3d-garment-workflow/SKILL.md) | 参考图分件、纸样与模拟验收；结合 ChatGarment 样例判断初稿价值 |
| 博客 | [blog-setup](blog_setup/SKILL.md) | Hexo 博客持续维护：媒体优化、flomo 铭记同步、内容/主题与构建检查、Git 协作 |
| 文本创作 | [writing-brief](text/writing-brief/SKILL.md) | 创作性文本先做需求澄清（用途、长度、发散度、意象程度、语体温度、人称与顺序），在用户满意的表达上拓展；供项目表述、人设卡、模组与世界文本生成复用 |
| After Effects | [ae-mcp-workflow](ae/ae-mcp-workflow/SKILL.md) | 通过 AE MCP 核对连接与当前工程，按参考视频用可编辑形状和缩放制作动效，并验证渲染交付 |
| SpeedTree | [speedtree-mcp-workflow](speedtree/speedtree-mcp-workflow/SKILL.md) | 通过本机 dcc-mcp-speedtree 以文件方式编辑 SPM 生成器图、按教程分阶段还原植物，并用官方命令行导出复核；不实时操控 GUI |
| 电脑使用 | [computer-troubleshooting](电脑使用/computer-troubleshooting/SKILL.md) | Windows 日志与进程证据采集、应用卡死/驱动异常诊断、隔离后台对照，以及跨电脑维修记录；先识别编译等待，减少用户手动复现 |
| Cinema 4D | [c4d-mcp-workflow](c4d/c4d-mcp-workflow/SKILL.md) | 通过本机 C4D MCP 的 `exec_python` 操作正在运行的 C4D：读场景、多边形建模、渐变天空与半透明材质、Standard 渲染出帧、骨骼与关键帧动画、MoGraph 群体动效和白模验证；包含相机、变形器、渲染缓存、效果器保存重开及未跑通的蒙皮形变 |

### 特殊任务

一次性或临时性的综合需求，跨多个步骤/领域，按需沉淀、不进入长期技能索引：

1. [wechat-chat-export](Special_Missions/微信聊天记录提取语料/SKILL.md) —— 微信 4.x 聊天记录解密导出，两条分支：(1) 可离线浏览的 HTML 归档（文字/图片/语音/文件/自定义表情全量还原）；(2) A/B 对话语料（切片、场景分类、隐私提示）；同一入口按需维护图片原生关联、四类书签与保存确认、全局搜索、资源缓存、社交来源合并及局域网访问边界，未完成探索另存案例。
2. [auto-collect-triage](Special_Missions/自动剪藏素材分流/SKILL.md) —— 把「剪藏 → 手动搬运进素材库」自动化成本地脚本：读剪藏链接 → 下载视频/图片 → 入库 Eagle（打标签/记来源）→ 确认成功后再删源词条。沉淀「先确认两端接口能力再定架构、本地脚本优先于服务器常驻、入库成功后确认再删源」等方法论，以及多 Python 环境/下载器去重/MCP 中文编码等踩坑。
3. [seiyuugraph-workflow](Special_Missions/seiyuugraph-workflow/SKILL.md) —— SeiyuuGraph 项目维护与交接：Bangumi 五状态同步、作品/角色/声优证据与地区、所选关系图与交互、持久缓存/闲时补齐、SQLite 迁移，以及 OSS 只读站和朋友空库发行；保留开发案例与验证边界。；Linux单用户服务器部署、完整私有数据迁移与离线校验
4. [soundsea-appearance-ingest](Special_Missions/soundsea-appearance-ingest/SKILL.md) —— 声海回廊服装与外观统一素体出图及直接 SQLite 入库：复用用户指定的 A Pose 四视图素体和完整提示词，迁移头部、肤色与服装；检查正式库与双端写入权，归档主图、原始参考、JSON、标签、缩略图和同步日志，通过可复用脚本查重与验收。
5. [pose-visual-review](Special_Missions/pose-visual-review/SKILL.md) —— 人体姿态解析、专项复核与回归案例。

## 目录约定

```text
agent_skills_visn/
├── README.md / AGENTS.md
├── docs/skill-building.md / external-skills.md
├── scripts/check_skill_updates.py
├── personal/personal-collaboration/SKILL.md
├── personal/execution-queue-management/SKILL.md
├── personal/external-memory/SKILL.md
├── memory/  技术案例与来源关联
├── code-development/software-development-workflow/SKILL.md
├── concept-design/concept-design-workflow/SKILL.md
├── blender/
│   ├── blender-workflow/SKILL.md
│   ├── blender-material-lighting-compositing/SKILL.md
│   ├── blender-character-posing/SKILL.md
│   └── addon-development/SKILL.md
├── houdini/houdini-mcp-workflow/SKILL.md
├── 3dprinter/3d-print-analysis/SKILL.md
├── style3d/style3d-garment-workflow/SKILL.md
├── ae/ae-mcp-workflow/SKILL.md
├── speedtree/speedtree-mcp-workflow/SKILL.md
├── 电脑使用/computer-troubleshooting/SKILL.md
├── c4d/c4d-mcp-workflow/SKILL.md
├── blog_setup/SKILL.md
├── text/writing-brief/SKILL.md                     # 创作性文本的需求澄清与拓展
├── Special_Missions/微信聊天记录提取语料/SKILL.md   # 微信聊天记录导出（HTML归档 + 语料两分支）
├── Special_Missions/自动剪藏素材分流/SKILL.md       # 剪藏→素材库自动化脚本（下载/入库/删源）
├── Special_Missions/seiyuugraph-workflow/SKILL.md # 声优关系图谱的开发、数据与发行交接
├── Special_Missions/soundsea-appearance-ingest/SKILL.md # 声海回廊统一素体出图、SQLite 入库与验收
├── Special_Missions/pose-visual-review/SKILL.md # 人体姿态视觉审核
└── flomo_to_moment/    旧命令兼容入口，无独立 Skill
```

按领域组织，每个可以独立使用的技能有自己的文件夹和 `SKILL.md`。文本创作入口见 [writing-brief](text/writing-brief/SKILL.md)；新增文本类技能继续使用 `text/<skill-name>/`，有实际技能时再创建，不提前堆放空模板。已有角色摆静态动作可直接读 [blender-character-posing](blender/blender-character-posing/SKILL.md)，连接和社区资料的通用规则仍由 Blender 总入口维护。

- `SKILL.md`：说明何时使用、核心决策与完成标准。
- `references/`：按需读取的流程细节和真实案例。案例中的路径、端口和参数仅代表当时现场。
- `scripts/`：反复使用且经过检查的辅助脚本，具体参数和用途在技能中说明。
- `assets/`：确实需要交付模板或其他素材时再添加。

## 使用方式

仓库是技能源文件合集，放入仓库不等于已经安装到 Agent 的技能发现目录。可以直接让助手读取指定技能：

> 请读取这个仓库的 `blender/blender-workflow/SKILL.md`，从当前选中的节点开始，把它合并进我指定的资产库文件，保留参数并制作缩略图。

### 代码开发：开工前读取

所有承担代码任务的 Agent 应先读 [代码开发与审核](code-development/software-development-workflow/SKILL.md)，再结合目标项目的协作规则与领域技能开展工作。适用范围及必读要求见 [AGENTS.md](AGENTS.md#代码开发任务必读)。

### 概念设计：按工作模块逐步完善

读取 [concept-design-workflow](concept-design/concept-design-workflow/SKILL.md)，先区分本轮是美术考究、氛围图、细节改进还是概念脑洞联想。当前已沉淀美术考究专题及图片驱动的协作偏好，其他模块只预留位置，随实际任务逐步完善。选型时按“用户提供图片 → 识别与分块 → 判断可用部分 → 推荐组合与必要调整”推进；沿用创作精度，重点排除明显冲突，不把其他概念设计工作一律转成考据。

该入口处理视觉决策；需要在具体软件中拼装或搭建时，再进入对应操作技能。未公开项目的经验只以通用方法和[脱敏情境](concept-design/concept-design-workflow/references/anonymized-scenarios.md)保留，不附原始素材或可还原的项目描述。

### Blender 社区技能：需要时由 Agent 下载

本仓库不 fork 或收存社区技能源码，只维护个人规则、专题分流、来源版本与下载器。其他 Agent clone 后读取上面的技能入口，即可分析任务、按需下载并读取相关技能，再开始执行。

```text
读取个人入口并判断任务
  → 只读查询可先用现有工具；修改/交付前下载或离线读取 blender-core
  → 下载/读取当前阶段所需专题
  → 应用个人工作流和本次用户要求
  → 检查现场、执行、验证
```

默认社区来源为 [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills)。基础技能和 21 个专题按固定 commit 下载到仓库外缓存，配套脚本、参考和许可证一起获取；下载器不执行远端代码，也不全局安装全部专题。固定版本和哈希位于 [community-skills.json](blender/blender-workflow/community-skills.json)。

在 clone 的仓库根目录下，例如资产整理需要场景和材质专题：

```powershell
python blender/blender-workflow/scripts/prepare_community_skills.py --list
python blender/blender-workflow/scripts/prepare_community_skills.py --skills blender-scene-setup blender-pbr-materials
```

`blender-core` 自动加入；Agent 必须实际读取输出 JSON 的 `load_order`，不能将“已下载”当成“已加载”。默认使用系统临时缓存；可加 `--cache-dir` 指向仓库外的持久可写目录。重复使用校验缓存，无需联网；无网络且无完整缓存时会明确失败，不伪装装载成功。Blender/MCP 运行能力仍由当前机器或宿主提供。

常见方向包括角色雕刻 `blender-sculpting`、角色绑定 `blender-character-rigging`、灯光 `blender-lighting-lookdev`、渲染 `blender-rendering`、材质 `blender-pbr-materials`、插件开发 `blender-addon-development` 等。完整分流与组合见 [社区技能分流表](blender/blender-workflow/references/community-routing.md)，经验归档和后续拆分条件见 [Blender 技能维护](blender/blender-workflow/references/skill-maintenance.md)。个人资产操作分为[节点提炼入库](blender/blender-workflow/references/asset-library.md)和[既有资产同步](blender/blender-workflow/references/asset-sync.md)，后者明确依赖检查、库内布局保留与驱动联动验证。既有场景的节点失效、效果迁移、界面简化和基础粒子改造另读[节点效果工作流](blender/blender-workflow/references/procedural-node-effects.md)，六面固定/切变/缩放与距离接口见[Box 面控制形变](blender/blender-workflow/references/bbox-face-deformation.md)；[天空、涟漪与粒子案例](blender/blender-workflow/references/2026-10-30-node-effects.md)保留本次证据及未解决的视觉/边界限制。缺少完整缓存或版本不适用时可继续独立只读查询，依赖缺失资料的修改/交付步骤暂停；筛选理由、其他候选和本机 50 项测试记录见 [来源与验证](blender/blender-workflow/references/community-sources.md)。

第三方浏览器的 Link/Append、Make Editable 与实例材质依赖另见[链接资产转换](blender/blender-workflow/references/linked-assets-editability.md)。

已有详细建筑需要删掉多余门组并接合时，读[建筑删减开间](blender/blender-workflow/references/architectural-bay-removal.md)，按结构模数保留尺度、在后台验缝后替换；接缝关闭不等于全流形或可打印。

参考图白盒搭建与比例校正按 [白盒搭建流程](blender/blender-workflow/references/whitebox-blockout.md) 执行，静态帧优先检查主相机构成与镜头内可信度，以人物和建筑尺度为基准，允许为画面调整隐藏空间；实景或多视角还原按对应约束处理；[院落案例与二维概括探索](blender/blender-workflow/references/2026-11-09-courtyard-blockout.md) 区分已验证结果与尚未跑通的生图流程。

从简笔草图或截图红线起步时，按[快速 Layout](blender/blender-workflow/references/rapid-sketch-layout.md)做可编辑色块、人物剪影和少量关键姿势，按镜头用途确定三维约束。回程交汇、正式单体和控制曲线的多视角复检按需进入后续阶段。

二次元网格头发按[参考分区与主团流程](blender/blender-workflow/references/anime-mesh-hair.md)处理，区分原图观察、隐藏接入假设与旧模型保护条件；[高马尾探索案例](blender/blender-workflow/references/2026-11-19-anime-hair-exploration.md)保留 B1/A/B/C 的局部有效结果、失败反例及未验证路线。整体造型仍未达到满意效果，不能把几何检查通过当作成功还原。

旗帜、布带等已有骨骼附件的风动与错拍按[骨骼次级运动](blender/blender-workflow/references/bone-secondary-motion.md)处理；需要物理惯性、碰撞或布条缓存重算时读[薄布条与形变烘焙](blender/blender-workflow/references/cloth-strips-and-baked-motion.md)，其中明确部分有效和未完成的视觉验收；移动局部凹点但要保留图案，或形变后出现实化穿插时，读取[变形中心与 UV](blender/blender-workflow/references/deformation-center-and-uv.md)。[旗帜与鼓皮脱敏探索](blender/blender-workflow/references/2026-12-02-flags-and-drum-exploration.md)记录局部有效结果、反例和未完成的视觉/面板验收。

### Blender 材质灯光合成

[材质灯光合成技能组](blender/blender-material-lighting-compositing/SKILL.md)维护基础材质细化、可拆改的通道主轴、通用工具组复用、按机位理解和迁移光学工具，以及[5.3 后期层降版迁移](blender/blender-material-lighting-compositing/references/compositor-effects-migration.md)。[贴图颜色选区](blender/blender-material-lighting-compositing/references/color-selection-mask.md)补充色相/完整颜色两种 Mask 及软硬边界；流程与[基础实践案例](blender/blender-material-lighting-compositing/references/2026-12-01-lookdev-foundation.md)按需读取，连接和社区装载继续沿用 Blender 总入口；迁移结构与保存结果、正式画面验收分别记录。

### 电脑使用与维修经验

[computer-troubleshooting](电脑使用/computer-troubleshooting/SKILL.md) 先自主采集证据、在授权范围内做有边界的后台对照，再请求最少的现场操作。当前带 Windows 只读采集脚本；Blender GPU 专题区分界面后端、Cycles 设备和首次/重新编译，最小后台渲染不能代替交互视口或原工程验证。

后续不同电脑的维修经历使用[维修记录模板](电脑使用/computer-troubleshooting/assets/repair-record-template.md)另存脱敏案例，区分助手实测、用户反馈、推测与未完成探索；不把单次驱动版本或恢复现象泛化为通用修复。新增系统或故障专题按真实记录补充，不提前堆放空模板。目录为技能源文件，不自动安装到仓库外的技能发现目录。
### Cinema 4D：MCP 直连正在运行的 C4D

[c4d-mcp-workflow](c4d/c4d-mcp-workflow/SKILL.md) 走本机 C4D MCP 的 `exec_python`，代码在 C4D 主线程执行，等同于在 GUI 里跑脚本——能力大但没有隔离，所以入口先定「小步、先保存、先渲一帧给用户看」的顺序。

端口与 token 不写死在技能里，默认从 `~/.workbuddy/mcp.json` 的 `mcpServers.c4d` 读取；原生工具未注入时用 [scripts/c4d_call.py](c4d/c4d-mcp-workflow/scripts/c4d_call.py) 等价调用。相机朝向、变形器层级、`render_preview_image` 缓存、渲染后文档时间偏移等实际坑，以及蒙皮形变尚未跑通的范围，见 [C4D Python 要点](c4d/c4d-mcp-workflow/references/c4d-python-notes.md) 与 [雨伞复刻案例](c4d/c4d-mcp-workflow/references/umbrella-animation-case.md)；遇到渲染全黑、变形器不生效或参考视频复刻时按需读取。

### 博客经验的持续积累

博客以 [blog-setup](blog_setup/SKILL.md) 为统一入口，媒体和 [flomo 同步](blog_setup/references/flomo-sync.md) 按需读取，原 [flomo 开发案例](blog_setup/references/2026-10-29-flomo-sync-case.md) 保留。后续博客功能优先补充流程和案例，不逐功能创建新 Skill。

flomo_to_moment 目录只保留旧命令/资料链接转接；旧命令现在默认预览，写入需 --apply。若外部已有独立 flomo 技能安装，应检查并改用 blog-setup；本次不修改用户级关联。

### 创作性文本：先对齐再写

[writing-brief](text/writing-brief/SKILL.md) 不提供句式库。流程是先确认文本用在哪、多长、发散到什么程度、意象多重、语体偏戏剧还是日常、用什么人称；用户只有模糊形象时改用引导，一次问一到两个具体问题，不问形容词；用户已写出满意句子时只做拓展，不替换；连续被否两次则转去问用户自己会怎么写。人设卡、模组与游戏内文本的生成流程，可把参数表和用户样例作为输入引用。

[人设卡的创作引导](text/writing-brief/references/character-card-guide.md) 给出车卡时的问法对照、卡住时的处理、反模式与字段顺序。

[一次项目表述迭代](text/writing-brief/references/2026-12-11-wording-iteration.md) 记录单次被否的输出、用户采用的句子及其结构观察，并明确区分已验证事实与未确认推断。

### 新会话按索引读取

在能够访问技能库的宿主中，将下列短句放入已启用的项目或全局常驻指令。仓库文件只影响已读取这些文件的会话。独立工作区需有自己的入口。

> 每轮先查个人技能库 `visnz/agent_skills_visn` 的共用规则和相关技能更新。优先用已授权的本地工作树，没有本地副本时通过已授权的 GitHub 只读访问核对 main。新会话、任务变化或索引更新时，先读根目录 AGENTS.md、INDEX.md 和 docs/work-preferences.md，按任务直接读对应 SKILL.md，即使未安装。仅刷新变化部分。无法访问时说明，禁止自动安装、提交或推送。

### 在 Codex 中关联安装个人入口

Codex 当前的用户级技能目录是 `~/.agents/skills/`，支持链接到仓库中的技能文件夹，并能在任务匹配技能描述时自动选用。[官方技能文档](https://learn.chatgpt.com/docs/build-skills)

本机采用 Windows 目录联接（junction），保持仓库为唯一维护来源：

```text
C:\Users\<user>\.agents\skills\blender-workflow
  → C:\Users\<user>\Documents\git\agent_skills_visn\blender\blender-workflow
```

新机器上可以在 PowerShell 中创建相同关联，按实际位置调整仓库路径：

```powershell
$skillSource = 'C:\Users\<user>\Documents\git\agent_skills_visn\blender\blender-workflow'
$skillsDirectory = Join-Path $env:USERPROFILE '.agents\skills'
New-Item -ItemType Directory -Path $skillsDirectory -Force
New-Item -ItemType Junction -Path (Join-Path $skillsDirectory 'blender-workflow') -Target $skillSource
```

目标位置已有同名技能时先检查，不覆盖。`agents/openai.yaml` 显式设置 `allow_implicit_invocation: true`：相关 Blender 任务可自动选用，也可通过 `$blender-workflow` 明确指定。它并不强制所有包含 Blender 字样的请求都调用技能。

以后直接编辑仓库内容，或在仓库中 `git pull --ff-only`，已安装的关联会读取同一份文件。保留仓库目录位置；若移动或删除仓库，需要更新联接。技能安装后从下一轮开始可用；若客户端列表仍未刷新，重启 Codex。此前提到的 `~/.codex/skills` 是旧路径示例，本仓库现在采用上述官方用户级位置。

Blender 技能中的端口辅助脚本只依赖 Python 标准库：

```powershell
python blender/blender-workflow/scripts/blender_rpc.py inspect --port 9875
python blender/blender-workflow/scripts/blender_rpc.py run --port 9875 --expect-file 'D:\我的资产库\资产库.blend' --code-file 'C:\工作目录\本次操作.py'
```

第二条命令会在目标 Blender 中执行脚本，应先检查脚本内容；路径校验用于防止操作到另一个同名工程，不能替代文件写入权限或用户授权。

### 在 Antigravity 中关联安装个人入口

Antigravity 的用户级自定义目录是 `~/.gemini/config/`。在 Windows 环境下实测：插件 `skills/` 目录扫描不跟随目录联接（Junction），且 `skills.json` 中 `~/` 不会自动展开，因此采用**全局 `skills.json` 绝对路径直连 + 本地规则插件**的组合，同样保持本仓库为唯一维护来源：

1. **全局技能直连（`~/.gemini/config/skills.json`，须保存为无 BOM 的 UTF-8）**：按实际仓库位置填入各领域目录的正斜杠绝对路径（将 `<user>` 替换为实际本机用户名，每个入口向下扫描一层子目录）：

```json
{
  "entries": [
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/personal" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/code-development" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/concept-design" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/blender" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/3dprinter" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/style3d" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/ae" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/speedtree" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/c4d" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/text" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/电脑使用" },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn", "include_only": ["blog_setup"] },
    { "path": "C:/Users/<user>/Documents/git/agent_skills_visn/Special_Missions" }
  ]
}
```

2. **全局常驻规则（`~/.gemini/config/plugins/visn-skills/`）**：放置最小 `plugin.json` 与 `rules/AGENTS.md`，将“每轮先核对个人技能库，新会话先查索引、命中先读 `SKILL.md`、高成本任务先粗估、收尾单次沉淀提醒、修改直接落盘源仓库”设为跨工作区常驻规则。

配置后即时生效：技能读写直接指向仓库原文件；在已登记领域目录下新增子技能会自动被发现，仅当新建全新的顶层领域目录（如 `text/`）或根目录技能时需同步补充到 `skills.json`。

## 这份合集怎样记录我的习惯

[我的工作偏好](docs/work-preferences.md) 汇总了创作、工作交接、审核验收、排查和隐私习惯，并链接到各领域的细则。

[个人思考、生活与管理协作](personal/personal-collaboration/SKILL.md)承载有实质取舍的咨询、共同规划与普通管理；[跨领域执行队列](personal/execution-queue-management/SKILL.md)承载持续竞争有限资源的动态调度。按 [AGENTS.md](AGENTS.md) 的触发规则和各入口的专题分流使用，已读取的共用资料直接复用。

从已发生的操作中提炼可执行规则，标清适用范围。本次 Blender 任务记录的需求是：

- 对“我选中的这个”先读取当前选择和界面，减少重复问路径与名称。
- 跨工程操作先核对实际文件路径，区分连接限制和产品能力。
- “入库”和“合并进主文件”要完成到对应结果，临时导出不能冒充完成。
- 保存用户当前调好的参数，让资产再次使用时有合理默认值。
- 需要缩略图时，查看实际效果并验证图片已嵌入、已保存。
- 工程卡顿分析先定位具体触发动作和实际求值分支，用对照测试支持结论；默认简报“问题位置、依据、大概原因、优先操作”，硬件和底层机制按追问展开。
- 性能分析读取 [工程性能分析](blender/blender-workflow/references/project-performance.md)；撤销等待与视口统计不符时按需读 [Rendered 撤销探索](blender/blender-workflow/references/rendered-undo-exploration.md)。创建或修改几何节点时另按 [节点效果工作流](blender/blender-workflow/references/procedural-node-effects.md) 检查高成本字段与烘焙输出边界。

这些是当前证据支持的需求；后续根据新的任务和明确反馈修订，不把一次性的参数或目录当成永久偏好。

## 技能建设约定

每次真实任务结束都可以复盘，但不要求每次新增 Skill。先判断经验是否会改善后续任务，再选择更新已有技能、补充参考资料、修正脚本、保存案例或待验证记录、新建技能，或无需修改。

- 从具体触发场景和用户目标出发，检查已有技能。同一长期项目的新功能默认归入已有入口的按需流程，开发经历另存案例；独立入口有明确收益时再新建技能。
- 区分通用规则、条件性流程、可执行脚本、历史案例和待验证判断；一次任务的路径、参数与工具行为不自动成为通用要求。
- 未成功、局部有效或暂停的探索，只要能指导后续判断就保留为案例；写明尝试状态、证据、停止理由和重试条件。相似问题先按需读旧路，避免无新依据重复试错。
- 每条规则说明必要的适用条件和验证依据。区分观察到的事实、推测原因，以及本次有效和后续实践中再次验证有效。
- 维护说明与实际能力的一致性，检查入口、引用和脚本；不宣称未验证或尚未实现的能力。
- 按任务规模记录，微调不必另建复盘文件；没有新增可复用信息时，可以明确无需修改。

详细判断问题、归档选择、验证及交付要求见 [技能建设规范](docs/skill-building.md)。Agent 在本仓库新增或更新技能前，应遵循 [AGENTS.md](AGENTS.md) 并读取该规范。README 负责介绍与导航，详细方法统一在规范中维护。

## 任务开始前先判断技能与能力缺口

Agent 在开始任务的首条回复中简短说明拟检查/使用的技能、能力是否足够或待核对，以及是否需要补充搜索。先查个人库和当前环境已有能力；缺少必要方法、工具适配或专门流程时，主动搜索相关技能，评估来源、版本、许可、依赖和适用范围，再按需下载读取。已有能力足够的简单任务不强制联网。

每轮通过[本地技能版本检查器](scripts/check_skill_updates.py)核对实际文件变化，包括未提交改动。按会话复用检查基线，只读相关变化。用户自行同步 Git，普通 Agent 不自动 pull/fetch。详见[本地技能版本检查与增量加载](docs/skill-building.md#本地技能版本检查与增量加载)。

优先复用相同版本的已读资料与有效缓存，找到合适方案就收束，不全量加载或反复下载。预计成本明显扩大时，先反馈搜索范围、能力缺口和可缩小方案，再等待用户选择高成本部分。临时读取、全局安装、改配置和执行附带脚本分别判断授权，不把下载成功当成已加载或已验证。

重要新任务可在已有成熟方案之外做有限探索：先判断增量价值、风险和成本，再挑少量相关外部技能试用；复用已有评价，不强制每次联网或更换方法。来源、版本、实际试用与采纳结论见[外部技能登记](docs/external-skills.md)，具体经验仍归到对应领域。SEC-01 将效用评价与安全审计分开；首次执行、实际安装或隔离试用前按[交接约定](docs/skill-building.md#sec-01-协作分工与执行前交接)取得独立安全结论，二者不合并评分。

详细流程统一维护在 [技能建设规范](docs/skill-building.md#任务开始前的技能判断与能力补足)，Agent 的执行要求见 [AGENTS.md](AGENTS.md)。Blender 等领域继续保留自己的按需装载、固定版本和缓存约定。这些仓库约定不自动修改用户级或其他项目的配置。

## 后续新增或更新

1. 从一项真实任务出发，说明触发条件和用户想得到的结果。
2. 把可复用规则写进技能入口，技术细节和复盘按需拆入参考文件。
3. 脚本用参数接收端口和路径，避免绑定某个工程。记录实际验证，不宣称未完成的功能。
4. 更新本页技能索引，区分已经可用与仍在规划的内容。
5. 更新前保留原有内容；未经明确要求，不代替用户提交 Git、推送仓库或扩大外部操作范围。

## License

仓库授权以 [LICENSE](LICENSE) 为准。

## 任务规模、沉淀提醒与特殊任务

- 开始执行前先粗估工作量、需要的上下文和验证成本；工作范围明显扩大时重新评估。预计涉及大批量文件、反复长链试错、长时间运行或大量资料装载时，先反馈范围、主要成本与可缩小方案，等待用户选择后开展高成本部分。不虚构精确 token 消耗。
- 较完整任务基本交付或暂停时，反向评价实际使用的技能、有效方法、重复装载、过时约束及值得沉淀的经验；只记录有价值的发现，不强制逐项打分，不将待验收结果写成已验证。详见[任务收尾与反向评估](docs/skill-building.md#任务收尾与反向评估现有技能)。
- 一项较完整、较大的任务**经用户明确验收通过或确认完结后**，若确有值得复用的新经验，再提醒一次并询问是否按本 README 及建设规范整理技能。**用户尚未验收或刚交付等待反馈时，严禁提前询问沉淀**。小修、普通问答和同一任务的中间步骤不提醒；用户已经要求整理时直接完成，无需再问。
- `Special_Missions` 允许保存任务专用流程、明确限定的环境参数与特殊经验，不要求都推广为通用技能。仍须区分事实和推测、如实声明验证范围，并保证脚本和说明一致。

这些约定适用于读到本仓库规则的 Agent。若希望其他项目也普遍遵守，应在相应项目或用户级规则中明确引用；仅修改本仓库 README 不会自动约束所有对话。
