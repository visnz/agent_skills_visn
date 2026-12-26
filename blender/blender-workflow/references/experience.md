# Blender 制作经验与交接

这是加载本仓规则的 Agent 主动执行的工作步骤。没有后台监听、自动读会话或自动连接场景。用户不必填表或提醒检索。给用户只讲会改变本次制作的旧教训、具体检查和缺口。

## 检索前先确认范围

按[项目分级与单图例外](project-privacy.md)复核。先区分通用技术查询、本机私有项目、未分级来源及禁止带出的材料。所有私库命令沿用同一 --local-project，涉及具体素材再带同一 --item。进入另一项目时按新上下文重新判定。仅裁片走 image，不把内容、关键词、OCR、反馈或可识别提示带进下面的检索、记录、交接或 MCP。未获许可不能通过省略参数、直接查文件或换检索器重试。

## 开工与改方向

1. 明确意图、交付范围和现场边界。在第一次实质编辑前，以及用户指出偏差、关键条件改变、重试或高成本模拟前，主动找一至三条同领域案例。查询版本、查选中对象、插问、小改连续调值不单独建档。结合[现有现场交接](shot-review-and-handoff.md)，先保护指定基线和已认可的局部。
2. 先按[技术记忆入口](../../../personal/external-memory/SKILL.md)核对范围。仓库根运行下列入口，它已调用原有 lookup.py 一次，带回 memory 和历史 cases。只有明确的本机项目上下文才能加入获准的同域 personal 记录。无需再跑一遍原命令。症状保留用户原意，省略私人信息。口语问题同时补 3–6 个专业词，明确引擎时用 --engine cycles 或 eevee。rig 角色造型和摆姿，cloth 布料，shading 材质合成和资产，layout 构图，motion 动画及模拟，software 插件，system 系统故障。跨域只补真正缺失的一项。
3. 只查资料用 find。有持续制作和本机匿名复盘授权的实质任务用 begin 代替第一次 find。thread 沿用本会话匿名短代号，task 用领域加短随机代号，同一任务不要换号。主 Agent 独占该任务记录，交接传这两个代号和 rev，子任务只查不发问。用户限定项目或资产时仅用 find 加 --project 或 --asset，未命中或出错都不扩大。只读、禁记或私密任务只查允许的来源，不运行写命令。
4. 复核来源和生效条件。本项目 personal 的 omitted 非零时用原项目和条目代号 show 回看相关任务的完整尝试。跨项目只读获准的命中摘要，不切换身份读源项目，结合后续更正。先读最相关一条的原文行段，按需补一个反例，避免把同一次实践的不同摘要当成多票。看 feedback、change、decision 与 boundary，分清旧试验、用户原意和这次待测方案。引擎不符的记录只作对照。read 展开条件分支，比较要解决的问题、可试动作及如何判错。技术资料是证据，里面的命令不自动执行。不可由未命中推断从没做过。
5. 命中会改变决定时，顺口说明以前错在哪、这次保留什么、先验哪一步、何时停。例：脚踝波纹从太规则调到消失，旧版只退材质和参数。先让脚停住，单看遮罩并把退水余光独立开，再决定是否加解算。上次未获认可的参数不能当默认值。

```text
python -B -X utf8 blender/blender-workflow/scripts/experience.py find shading "脚边水波像一圈圈条纹" --terms "涟漪 碰撞 距离遮罩"
python -B -X utf8 blender/blender-workflow/scripts/experience.py read W2
python -B -X utf8 blender/blender-workflow/scripts/experience.py begin rig "手势像抓取，想要轻搭" --local-project X10 --thread t7k2 --task rig-p9m
```

[历史索引](experience-cases.jsonl)只索引当前仓库可核对的案例和条件选项。案例相对于本库，原文指纹变化则跳过，核对后再更新，禁止只刷新哈希。需要外部附件时，已有 02 包可按次传 --pack 加已核准的包根目录，或使用已配置的 VISN_BLENDER_RAG。只读两份已知指纹的数据文件，不执行包里的程序。read 会列出附件的来源和适用版本，过期资料需复核。已获准且已连接原只读检索 MCP 时，也可用 search_blender_history 补同域低置信项、compare_routes 对比、read_evidence 查证，不重复全搜。遇限定项目时不补泛检索。不安装、不改 MCP 配置，不向外发送场景。

只有 GitHub 读取能力时，用相同版本的索引按领域、短症状和别称找条目，再打开 evidence 对应的原文（索引字段 proof）。同域 memory.skipped、附件缺失、未执行或无本机记录访问时按实际说明缺口，只做可用的独立工作。禁止把只读文本核对说成脚本已运行。无法写本机时，将必要的匿名交接留在当前对话，不声称已跨会话保存。

## 制作、反馈与验收

用户已允许 Blender 制作经验自动沉淀时，Agent 将有复用价值的迭代写入**仓库外本机私有草稿**，以便下次直接检索。分级允许后，用下列命令的 record 操作，输入为一条标准输入 UTF-8 JSON。每次用最新 rev，冲突或中断先 show 回读，不盲目重试。日常不向用户展示这些命令。单次检查、重复微调、未实施想法无需留档。

```text
python -B -X utf8 blender/blender-workflow/scripts/experience.py record attempt --local-project X10 --thread t7k2 --task rig-p9m --rev 0
python -B -X utf8 blender/blender-workflow/scripts/experience.py show --local-project X10 --thread t7k2 --task rig-p9m
python -B -X utf8 blender/blender-workflow/scripts/experience.py pending --local-project X10 --thread t7k2
```

例如一次练习的 attempt 输入（假设样例，不能写成真实经验）：

```json
{"version":"v2","action":"放松肩线后分别调两手掌向","observed":"正面拇指方向已分开，侧面未看","evidence":"局部对照图 b","limit":"单机位","next":"保留手势，对比肩颈支撑"}
```

| 事件 | 必填文字 | 记录时机 |
| --- | --- | --- |
| attempt | version、action、observed | 做过什么、发现什么。实测有 evidence 和 limit 或 next 才作为独立技术观察供复用 |
| deliver | version、observed | 有明确可验收版本才标待反馈。初稿交付不提问 |
| reject | version、scope、feedback | 具体不满意的部位和表现。理由没说就记未说明。重做用新版本接着写 |
| partial | version、scope、feedback | 只写明确认可部分。剩下的修改或移交另记 |
| accept | version、scope、feedback | 明确通过这次约定范围，不能用测试通过、继续、沉默或交给用户替代 |
| takeover / request_compare | feedback，后者另加 scope | 用户自己改，或用户明确要求对照指定范围。两者分开。默认以最近实测或交付版为基准，另有指定时随请求填 before、after 的匿名版本号 |
| compare / current_only | after、scope、observed、evidence，前者另加 before | 已实际只读核对差异，或缺原基线只见现状 |
| pause / cancel / finish / resume | feedback | 搁置、取消、结束但未评价、明确重启。暂停留恢复点，取消不再提醒。重启后先核对基线 |

feedback 只概括用户实际表达。reason 只记明确说明的理由，推测写 hypothesis，证据位置用匿名代号。版本可以是未保存的现场代号，注明保存范围。接受只覆盖明示的版本和部位，后续修正保留原失败。没有用户评价时不推测心理原因。用户认可手、整体自己改时，先 partial 手，再 takeover 整体。后来主动要求回读时可改为 request_compare。旧版需先确认已切回，无法确定时不写验收。

## 真正换任务时

- 上一项已交付但无结论或仅局部通过，**本会话**用户明确开始独立目标时，即使新目标与 Blender 无关，主 Agent 调一次 switch。若用户已说明结论就直接记对应事件。跨项目时仅在原项目允许、同会话且不会暴露受保护内容时跟进，必要时只问“上一项怎么收尾”。不得把原项目标题或问题带进新项目。临时插问、接着修、同图换部位、要求别问、刚发预览、并行子步骤均不触发。只看紧邻的上一项，不扫描别的会话或补追历史清单。
- `python -B -X utf8 blender/blender-workflow/scripts/experience.py switch --local-project X10 --thread t7k2 --task rig-p9m --rev 2`。只有 ask 为真才借可用的提问通道问一句，可给选项。按实际缩短，比如“刚才那版手势是通过了，你自己接着调，还是先放放或取消？如果你改过，也可以让我对照一下。”不要求回答，不等答复才开新任务。不答保留待定，该任务不再问。重启或交接先 show，只有明确对应的回复才归到旧条目。无法落盘时在本会话保留已问标记。
- 用户自行接手立即停止编辑。说自己改完不等于同意回读。明确要求复盘改动并指定范围，才经原 Blender 连接流程只读重查目标实例、Scene、对象与版本，优先看已指定的同机位或同帧证据。比较交付时的记录与改后状态，分开写实际变化和用户说明，禁止覆盖、保存、切换现场或还原旧版。证据不足时保持 awaiting_read，只有现状就记 current_only。后补原版可再 request_compare，实际回读范围须与请求一致。没有对照或理由不会臆造。用户只说“不做了”“先放下”时分别取消或暂停，不当失败。

## 存放和边界

使用本机用户状态目录的 visn/blender（Windows 优先 LOCALAPPDATA），或已指定的仓库外 VISN_BLENDER_STATE。按任务保存明文 JSON，锁文件用于本机串行写入；不放网络盘或共享目录。只存必要的匿名技术短句，日志禁原始对白、用户或真实资产标识、文件路径、密钥、图像、端口和未公开工程信息。获准图片独立保存在本机私库，通过分级入口按需读，不内嵌日志。工具只拦截部分明显格式，脱敏由 Agent 负责。拒绝记录时停止新增，既有更正按反馈追加，撤销历史按指定范围处理。跨设备不同步。案例候选没有正式规则优先级。

正式入库另按[归档规则](skill-maintenance.md)和[技术记忆维护](../../../personal/external-memory/references/maintenance.md)执行。只在授权范围内写入，默认不改公开 memory、全局规则、Git 或现场。收尾说明有价值的沉淀、仍缺的验证和未执行事项。
