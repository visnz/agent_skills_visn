# agent_skills_visn 快速路由表（Agent 查库专用）

> 本表专供 Agent 快速定位适配技能（约 1 KB）。仓库说明与安装指南见 [README.md](README.md)；**仅在新增/更新技能或整理复盘时**才需读取 [docs/skill-building.md](docs/skill-building.md)。

## 跨领域个人协作入口

遇到问题咨询、生活或技术讨论、选购选型、学习新事物、计划、个人事务/文件/知识管理、归档清理，或需要按用户价值倾向判断取舍时，先读 [personal-collaboration](personal/personal-collaboration/SKILL.md) 及其个人偏好和相关专题；有实质取舍或尚需澄清需求时，由 [专家问询与共同决策](personal/personal-collaboration/references/consultative-dialogue.md) 引导问询、主动反证与收束。咨询未经批准不扫描其他会话或磁盘；有专门领域操作时同时选用对应技能。普通明确的事实查询或单步执行无需展开整套资料。

**Plan / 跨领域方案规划**：进入 Plan 模式，或需要共同制定任何涉及方法、路线、资源、约束或风险取舍的计划时（如 Blender 工程、代码项目、旅行行程、模组设计、生活学习；举例不限制），读取 [Plan 模式与跨领域方案规划](personal/personal-collaboration/references/planning-and-project-design.md)，同时使用有需要的领域技能。

## 生图与改图

先确认本轮交付的是造型候选、局部改图、建模参考还是可入库成图。实际生成或编辑时，使用用户指定的工具，并读取当前环境适用的生图技能（如 `imagegen`）。

- **分配参考图。** 逐张写清参考的是结构、配色、材质、姿势还是画风。局部改图以已认可的版本为底，标明修改区域和需要保留的特征。
- **按交付目的验收。** 选型看候选间是否有可判断的造型差异。改图对照底图查指定区域和保留项。建模参考核对结构可读性及多视角一致性。
- **按业务读取。** 造型探索、正背图和局部改图读 [概念设计](concept-design/concept-design-workflow/SKILL.md)。固定 A Pose 四视图和外观入库读 [声海回廊外观入库](Special_Missions/soundsea-appearance-ingest/SKILL.md)。人设卡与立绘交接读 [文本创作](text/writing-brief/SKILL.md)。
- **按实测积累。** 多轮迭代时保留已认可版本，记录这次确认的偏好、失败点和有效修正。能复用的经验先归到对应业务，多个场景重复验证后再提炼为共用做法。

## 长期领域技能

| 领域 | 技能入口 | 适用触发场景 |
| --- | --- | --- |
| 个人思考与生活管理（跨领域） | [personal-collaboration](personal/personal-collaboration/SKILL.md) | Plan 与项目/技术方案规划、问题咨询、生活与技术讨论、选购选型、学习新知识、管理归档；价值倾向、多视角分析与权衡 |
| 跨领域执行队列 | [execution-queue-management](personal/execution-queue-management/SKILL.md) | 多来源任务汇入有限执行资源、动态匹配与重排、成本效益及时间窗、反馈与队列工具设计 |
| 代码开发 | [software-development-workflow](code-development/software-development-workflow/SKILL.md) | 软件、插件代码库、长期自动化脚本的开发、缺陷修复与代码审查 |
| 概念设计 | [concept-design-workflow](concept-design/concept-design-workflow/SKILL.md) | 图片选型、美术考究、著名出处核查与概念组合建议 |
| Blender 总入口 | [blender-workflow](blender/blender-workflow/SKILL.md) | 场景/节点/几何/角色体型五官毛发/动画物理/资产入库/性能与社区按需加载 |
| Blender 材质合成 | [blender-material-lighting-compositing](blender/blender-material-lighting-compositing/SKILL.md) | 材质通道细化、贴图选区、机位光学工具与 5.3→5.2 合成迁移 |
| Blender 角色摆姿 | [blender-character-posing](blender/blender-character-posing/SKILL.md) | 已有骨架角色按参考图或意图摆静态姿势、手势与接触 |
| Blender 插件开发 | [blender-addon-maintenance](blender/addon-development/SKILL.md) | Blender 插件代码库 operator/面板开发、侧栏与跨视口导航、撤销验证与现场隔离测试 |
| Houdini | [houdini-mcp-workflow](houdini/houdini-mcp-workflow/SKILL.md) | 本机 MCP 接手、海岸 FLIP 与白水解算、Houdini 到 Blender 的 Alembic 交接 |
| 3D 打印 | [3d-print-analysis](3dprinter/3d-print-analysis/SKILL.md) | FDM 切片/实物故障定位、分色件修复、装配可打印性、跨项目混盘与长期队列 |
| Cinema 4D | [c4d-mcp-workflow](c4d/c4d-mcp-workflow/SKILL.md) | 通过 C4D MCP `exec_python` 建模、材质、渲染、骨骼与 MoGraph 动效 |
| Style3D | [style3d-garment-workflow](style3d/style3d-garment-workflow/SKILL.md) | 服装参考分件、纸样缝合模拟、多视图验收与图像转纸样评估 |
| After Effects | [ae-mcp-workflow](ae/ae-mcp-workflow/SKILL.md) | AE MCP 工程检查、参考视频可编辑动效复刻与导出色彩验证 |
| SpeedTree | [speedtree-mcp-workflow](speedtree/speedtree-mcp-workflow/SKILL.md) | 通过 `dcc-mcp-speedtree` 编辑 SPM 生成器图并命令行导出复核 |
| 博客维护 | [blog-setup](blog_setup/SKILL.md) | `hexo_visn` 博客媒体优化、flomo 同步、原稿导入、主题与 Git 协作 |
| 文本创作 | [writing-brief](text/writing-brief/SKILL.md) | 创作性文本/人设卡/世界观设定先做需求澄清与局部拓展 |
| 电脑排障 | [computer-troubleshooting](电脑使用/computer-troubleshooting/SKILL.md) | Windows 日志/进程证据采集、卡死/驱动异常诊断与维修记录 |

## 特殊任务（`Special_Missions`）

| 技能入口 | 适用触发场景 |
| --- | --- |
| [wechat-chat-export](Special_Missions/微信聊天记录提取语料/SKILL.md) | 微信 3.x/4.x 解密导出 HTML 归档 / A-B 语料，既有阅读器与社交来源维护 |
| [auto-collect-triage](Special_Missions/自动剪藏素材分流/SKILL.md) | Wolai 剪藏自动下载小红书/X 视频图片并入库 Eagle、确认后删源 |
| [seiyuugraph-workflow](Special_Missions/seiyuugraph-workflow/SKILL.md) | SeiyuuGraph 声优关系图谱开发、SQLite 迁移、OSS 只读站与空库发行 |
| [soundsea-appearance-ingest](Special_Missions/soundsea-appearance-ingest/SKILL.md) | 声海回廊服装与外观：固定素体/标准提示词、头部肤色服装还原、直接 SQLite 入库与回读验收 |
