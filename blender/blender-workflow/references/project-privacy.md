# Blender 私库分级与惊喜保护

由主 Agent 在开工、返修、切换项目、回读证据和整理经验前主动执行。分级按项目确认一次，日常沿用。仅在项目首次出现、归属不明、请求扩大权限、材料改变或出现额外风险时单独问。分级只管资料使用，不能代替作品验收、操作现场或发布许可。

## 先看来源和目标

1. 公司中间稿不带出，不读图、不建索引、不登记。个人在家用无关素材独立复现可另立案例。局部截图须获准带出并在允许的环境中预先脱敏，再单独送审。来源不明、他人照片、姓名、私密文件名或反射文字等异常先停。不要为了分级把原图交给云端判断。
2. 确认当前项目与匿名代号的对应关系。优先沿用本机已确认的映射和当前任务上下文，不能从相似角色名猜。映射只留在仓库外。新项目先分级，尚未分类的旧记录隔离，不批量猜配。技术记忆的 --project / --asset 仍是原有的限定查询，不能代替 --local-project / --item。
3. 本机 Agent 指读取与推理都在本人允许的本机边界内。桌面客户端、MCP 本机转发或本机文件路径不能证明模型在本机。云端工具默认只读通用技术案例，不读取私库、图像、项目对照表和日志。要使用其他服务需另核对材料和目标服务的授权。
4. 入口为 scripts/experience.py，下面的命令均在本技能目录下运行。仅处理个人素材时明确传 --local-project，涉及指定素材时每次同传 --item。未知来源、公司、云端私库请求用 --source unknown / company / cloud，额外风险用 --flag，均拒绝。不得省略上下文改从原文件、旧索引、其他 Agent 或 MCP 绕行。通用技术查询独立使用不带私库上下文的 find / read，只给匿名技术症状。

## 首次设置与调整

在本机用批阅页选择级别和检索范围，导出 visual-project-policy/07 格式的 JSON。仅导入用户已核准的那一份。原始草案与代号映射保留在私库外的受控本机目录，均不进 Git。路径参数使用本机绝对路径。避免网络盘、共享盘、同步盘、链接和 Git 工作树。默认位置见[存放边界](experience.md#存放和边界)。

~~~text
python -B -X utf8 scripts/experience.py policy status
python -B -X utf8 scripts/experience.py policy import --file <已核准分级文件> --rev 0
python -B -X utf8 scripts/experience.py policy status --local-project X10
python -B -X utf8 scripts/experience.py policy check --local-project X10 --item sample
~~~

新库从 0 开始。每次更改前先看最新 policy_rev，含图片登记。项目分级版本与单项任务的 rev 独立。导入替换整份分级，保留图片登记，清空逐项批准。扩大权限要在本人明确同意后另加 --confirmed。已生效项目、单图例外不能靠旧草案删除或放宽。指定裁片变化时停止返回并另审，不能原地换图。锁定、导入或确认失败先重读状态，不自动覆盖。命令不改动 Blender、Git、MCP 配置或云端服务。

| 当前决定 | Agent 动作 |
| --- | --- |
| local | 在当前授权的本机上下文执行 [find / begin 与反馈交接](experience.md)。当前项目自己的普通图可直接沿用，无须逐张询问 |
| crop | 仅用 image 提取核准 PNG。禁附题名、路径、笔记、OCR、关键词、描述、原图或查找链接。不得从这项创建文本记录或反推案例 |
| review | 只送这一项给本人批阅。未确认时不得检索或沉淀。获准在本机暂存时，先登记待审候选，经本人确认后再按当前版本执行 approve |
| blocked、异常或缺失 | 停止相应读写，不能把失败解释成全面授权。可以继续无关工作 |
| candidate | 只允许另拟匿名方法候选。需要独立的正式整理与 Git 授权 |

普通分级为 standard，逐项审为 review，暂停为 off。仅本项目为 project，本人跨项目为 personal。跨项目从来源项目取得许可，当前项目也须可用。个人复盘在提取经验和排序前按最新策略筛选。按命中任务的 project 和 item 判断是否需要看图，跨项目用当前 --local-project 加来源 --owner。跨项目不能修改源日志、打开交接或冒用来源项目。未绑定项目的历史日志不自动迁移。

## 独立图片与特例

项目和素材都用匿名代号。项目用 P 或 X 加 2 至 4 位数字，素材用小写字母或数字开头，可含连字符和下划线，最多 40 位。不同项目不要重复使用指向不同图片的代号。图像登记前查归属与单图例外。只接收明确选中的文件，不扫目录。不向云端发送本机摘要或路径。

~~~text
python -B -X utf8 scripts/experience.py attach --local-project X10 --item frame-a --file <原图> --sha256 <已核对的小写指纹>
python -B -X utf8 scripts/experience.py attach --local-project X10 --item tile --file <已核准裁片>
python -B -X utf8 scripts/experience.py policy approve --local-project X10 --item frame-a --rev <当前版本> --confirmed
python -B -X utf8 scripts/experience.py image --local-project X10 --item tile
~~~

前两行分别示范普通图和例外图。原图 SHA-256 在本机从指定文件计算。裁片必须使用已导入例外中的指纹。图像以独立文件保存在状态目录的 visual 下，发布需本机文件系统支持硬链接。仅裁片须为扁平、无附文、8 位 RGB PNG。图片登记不覆盖不同内容。普通图支持 PNG / JPEG，原有内容和元数据可能完整保留。单次上限 64 MiB，最多一亿像素。

最后一行须由受信的本机调用方捕获二进制 stdout，不能用文本管道、对话工具回传或重定向到仓库。读取失败时丢弃结果。每次重新检查登记、当前权限与文件指纹。可按允许范围对照原图，不将字节、文件名、指纹写进反馈日志。逐项审的裁片通过后仍只给裁片。只在原项目使用逐项批准。

## 惊喜期与正式整理

当用户说要保密、准备惊喜或暂不进 Git，先开启项目保护，再处理私库。未能启用时同样按保护状态处理，停止会外泄的操作。制作完成、打印、寄出、预计日期、沉默均不能解除。本人明确确认已送达才执行 delivered。

~~~text
python -B -X utf8 scripts/experience.py policy lock --local-project X10 --rev <当前版本>
python -B -X utf8 scripts/experience.py policy delivered --local-project X10 --rev <当前版本> --confirmed
python -B -X utf8 scripts/experience.py policy check --dest git --local-project X10 --thread t7k2 --task rig-p9m
~~~

保护期保留原项目本机权限，继续在允许范围内匿名复盘。禁止跨项目召回、外发、进入仓库工作树、公开记忆、暂存、提交说明、补丁和同步包，包括名称、模型、预览、缩略图和索引。换任务时不泄露题目。保护期新增图片和新建或追加的日志标为 sealed，解除后仍限本项目。旧权限按当前分级恢复，不回填。重新收紧后暂停利用旧结果，清除本次工作上下文中不再允许复用的引用，不以旧缓存作答。

正式整理前针对每个来源执行最后一行。有素材必带 --item，有任务必带 --thread 与 --task。只有 candidate 才可继续[匿名归档复核](skill-maintenance.md)。脚本永不自动写 Git。命令边界依赖 Agent 按真实来源传参，不能管控独立程序、手工复制或撤回既有历史。发现已有副本时单独报告，未经授权不改历史。

复测可在仓库根运行 python -B -m unittest discover -s blender/blender-workflow/tests -p "test_experience*.py"。使用合成素材和独立临时目录。
