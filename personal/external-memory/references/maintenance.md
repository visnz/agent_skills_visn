# 记录与恢复

## 入库前

- 仓库公开。应用[现有隐私与脱敏检查](../../../docs/skill-building.md#隐私与脱敏检查)，逐条核对身份、项目、时间、资产、路径及细节组合。未公开的工程、原图、私聊、个人生活、授权和凭据不进库。匿名编号与原件的映射留在库外，不能以改名替代审查。
- 按[安全审计入口](../../agent-security-audit/SKILL.md)和 [SEC-01 操作规范](../../agent-security-audit/references/SEC-01.md)核对触发条件、权限范围和显式回执。对外部技能、插件、脚本和新增依赖只读核查来源及执行链。缺可信依据时暂停相关外部执行，不从记忆继承授权。安全入口缺失时显式提示，暂停受影响的外部执行。内置风险词检查仅作补充。
- 发现不适合公开、跨域访问、文件变化或审计材料缺失，向用户显式说明受影响的范围、原因、已发生的动作和下一步。隐藏私人正文。出现安全规则时按原编号与状态回执，不能把普通查询未命中当警报。
- 先查现存记录，分辨独立证据与重复引用。只有确有价值的失败、修正、实测、决策或技术协作经验才记录。用户无需日常填表。

## 操作

在根目录运行。输入草稿放仓库外。Agent 可参考 tests/correction.json 的字段构造单条 UTF-8 JSON，不能照抄测试编号。技术记录位于 memory/experience/领域。缺少假设或明确失败路线时，hypothesis 或 failed 填空字符串，卡片不显示空项。首次省略 memory_id 会自动产生 m- 前缀的随机编号。重试前先检查是否已成功，并复用原 ID。新记录 supersedes 为 null。纠错指向当前同域同项目旧 ID，并用 find 返回的旧 sha256 作为 --expect。冲突后先复读，禁止盲目覆盖。确实完成公开审阅才可以设置 review 为 public-technical 并传 --reviewed。

```text
python -B -X utf8 personal/external-memory/scripts/vault.py memory find fdm --history
python -B -X utf8 personal/external-memory/scripts/vault.py memory add <仓库外审核稿> --reviewed
python -B -X utf8 personal/external-memory/scripts/vault.py memory add <纠错稿> --reviewed --expect <旧正文指纹>
python -B -X utf8 personal/external-memory/scripts/vault.py memory index fdm
python -B -X utf8 personal/external-memory/scripts/lookup.py audit
python -B -X utf8 personal/external-memory/scripts/vault.py memory preview
```

- 仅用匿名代号。project_id 可空，asset_ids 可空，资产必须隶属单一项目。evidence 用独立来源代号。state 可为 observation、hypothesis、single、cross、rejected。单项目验证不能直接升级到跨项目，两个不同证据代号也需要人工核实独立性。未达标的技术路线仍作为观察检索，已否决的记录及被替代版本仅在历史查询中出现。
- source 为空表示没有仓库内来源的独立技术观察。存量案例的 source 依次为已审核相对路径、首行、末行、行段 SHA-256。行段按 UTF-8 与 LF 拼接、不带结尾换行。scripts/sources.json 列出允许的参考路径、分域及整篇指纹，原文仅归一 CRLF。来源改动先核对差异和原因，再按范围更新指纹、纠错或撤销。不可自动信任当前目录。无法核实则停止使用该条。find 和 index 仅供维护查看原始记录，使用前要走 lookup 的来源核验。
- 查询实时读取获准资料，缓存仅供查看，不参与判定。每域最多返回三条，按症状、双字和同义词排序，评分低于 16 的结果丢弃。相近时优先显示可追溯卡片，分数不代表正确概率。相同源文档的多个症状仍分别存档。
- preview 只列记忆记录与控制文件，不操作 Git。修改技能入口、维护清单和测试需另查差异。未经授权不暂存、提交或推送。获准时按原流程检查暂存差异、其他 Agent 的变更和隐私，禁止全量暂存。多人共用工作树时先串行协调 Git 操作，记录写锁不保护外部 Git 命令。

## 恢复

单机协作写锁串行化写入、快照和导出，同目录临时文件完成后原子替换。系统在进程退出后释放锁。保留锁文件，使用期间不删除 .cache。中断后先回查 ID 和磁盘正文，未安装的临时文件不会被发布，不直接转正。网络盘、多机写入、外部编辑和断电不在验证范围内。

```text
python -B -X utf8 personal/external-memory/scripts/vault.py memory backup <仓库外新文件.zip>
python -B -X utf8 personal/external-memory/scripts/vault.py <仓库外全新目录> restore <备份.zip> --sha256 <保存的校验值>
python -B -X utf8 personal/external-memory/tests/test_memory.py
```

明文备份只含记录和控制文件，校验值另存可信位置。需保留同版技能仓库以恢复来源与工具。恢复先在临时目录验证成员、字节、替代链与索引，最后写入全新目标。核对后再决定是否回填。禁止覆盖在用目录。未配置异盘或定时备份。

## 撤回尚未提交的安装补丁

仅在需要整体撤回且确认没有后续编辑时使用。先停止所有写入，备份新增记录，将 memory/.cache 整体移到仓库外，保留备查。先用 git apply -R --check 检查原补丁，再用 git apply -R 撤回，最后核对 git status。发现文件已变更或有未归档的新卡时先停止，保留现场。单条纠错用追加替代记录，避免回退整个工作树。
