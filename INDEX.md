# agent_skills_visn 快速路由表（Agent 查库专用）

> **每轮先查技能更新**，包括简短追问和“继续”。按[每轮检查约定](AGENTS.md#每轮第一步--检查技能更新)核对共用规则和当前任务相关技能。无变化静默复用，变化时先刷新再执行。

> **没有安装个人技能也从这里开始。** 按当前请求查下方长期领域和特殊任务，先核对匹配目录，再直接读链接中的 `SKILL.md`。仅在需要时展开专题。索引未命中时再查库内入口的名称和描述。

> 本表用于快速定位技能入口。项目说明与安装见 [README.md](README.md)，新增/更新技能或复盘见 [技能建设规范](docs/skill-building.md)。

检查器：[scripts/check_skill_updates.py](scripts/check_skill_updates.py)。需要补足能力或探索新方法时查 [外部技能登记及效用评价](docs/external-skills.md)（不默认装载）；首次执行/安装/隔离试用按 [SEC-01](docs/skill-building.md#sec-01-协作分工与执行前交接) 交接安全审计。

## 生图与改图

先确认本轮交付的是造型候选、局部改图、建模参考还是可入库成图。实际生成或编辑时，使用用户指定的工具，并读取当前环境适用的生图技能（如 `imagegen`）。

- **分配参考图。** 逐张写清参考的是结构、配色、材质、姿势还是画风。局部改图以已认可的版本为底，标明修改区域和需要保留的特征。
- **按交付目的验收。** 选型看候选间是否有可判断的造型差异。改图对照底图查指定区域和保留项。建模参考核对结构可读性及多视角一致性。
- **按业务读取。** 造型探索、正背图和局部改图读 [概念设计](concept-design/concept-design-workflow/SKILL.md)。固定 A Pose 四视图和外观入库读 [声海回廊外观入库](Special_Missions/soundsea-appearance-ingest/SKILL.md)。人设卡与立绘交接读 [文本创作](text/writing-brief/SKILL.md)。
- **按实测积累。** 多轮迭代时保留已认可版本，记录这次确认的偏好、失败点和有效修正。能复用的经验先归到对应业务，多个场景重复验证后再提炼为共用做法。

## 长期领域技能

| 领域 | 技能入口 | 适用触发场景 |
| --- | --- | --- |
| 安全审计 | [agent-security-audit](personal/agent-security-audit/SKILL.md) | 外部技能、MCP、插件与依赖的安装、首次执行、更新、权限变化、最小权限、防火墙设计与异常响应，按 SEC-01 显式通知 |
| 个人思考与生活管理（跨领域） | [personal-collaboration](personal/personal-collaboration/SKILL.md) | 有实质取舍的咨询、选购、学习、Plan / 共同规划、普通任务与资料管理 |
| 技术记忆 | [external-memory](personal/external-memory/SKILL.md) | 相似故障、旧路线重试、匿名案例追溯与纠错。仅在需要时查询相关领域 |
| 跨领域执行队列 | [execution-queue-management](personal/execution-queue-management/SKILL.md) | 多来源任务持续竞争有限资源、动态合批、状态与重试、队列工具设计 |
| 代码开发 | [software-development-workflow](code-development/software-development-workflow/SKILL.md) | 软件、插件代码库、长期自动化脚本的开发、缺陷修复与代码审查 |
| 概念设计 | [concept-design-workflow](concept-design/concept-design-workflow/SKILL.md) | 图片选型、美术考究、著名出处核查与概念组合建议 |
| Blender 总入口 | [blender-workflow](blender/blender-workflow/SKILL.md) | 场景/节点/几何/角色体型五官毛发/动画物理/资产入库/性能与社区按需加载、制作前主动检索、反馈与换任务收尾 |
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
| [pose-visual-review](Special_Missions/pose-visual-review/SKILL.md) | 人体姿态、投影遮挡、深度分组、蒙皮复核与入库验收 |
