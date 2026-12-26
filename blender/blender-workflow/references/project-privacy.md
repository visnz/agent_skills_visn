# Blender 本机私库与图片呈报

**默认常规，只记用户明说的例外。** 开工、返修和[经验复盘](experience.md)照常进行。无需建敏感度档案、导入设置或询问出处。不同工具制作的内容、工作中学到的方法都按技术问题和实际效果整理，不猜测或登记来自哪家公司、哪种 AI。

同一项目沿用内部匿名代号，新项目由 Agent 自行分配未占用的代号，如 X10。素材使用独立匿名代号，如 frame-a。代号仅用于本机检索、关联记录与执行已有约定。未带私库上下文的 find / read 只查通用案例。原 --project 和 --asset 仍专用于限定技术记忆查询。无项目归属的旧日志不自动归并。

## 只有图片入库时，随交付展示一次

- 从当前授权范围选有复用价值的图，普通图片按原图存入本机私库，不扫描其他目录。只汇总本次实际入库的图片，直接附缩略预览，原图或局部以用户能看到的实际画面为准。不另开审批、不等回复。没有新增图片就略过。
- 仅留局部时，只提供用户指定的裁片，不带标题、编号、笔记、路径、OCR 或原图链接。不为这张图另建文字案例。缺图或文件变化时停止提供，禁止退回原图。
- 命令在本技能目录运行。第一行示例存入一张普通图片，登记结果 report 为真才加入待展示列表，重复登记跳过。第二行示例汇总本批已存的两张图。不要把命令或内部代号当成图片呈报。

~~~text
python -B -X utf8 scripts/experience.py attach --local-project X10 --item frame-a --file <本机绝对路径>
python -B -X utf8 scripts/experience.py report --local-project X10 --item frame-a --item frame-b
~~~

report 输出离线 HTML，缩略显示实际图片，内含所选原图字节及其可能保留的元数据。单批最多 64 张、合计 64 MiB，超过时分批。image 按单个 --item 输出原图或指定裁片。只由受信本机调用方捕获二进制 stdout，在本机向本人展示，不通过云端回传。失败就说明未完成的部分，不报成功。受限图片不得借预览、旧索引、缓存或替换代号绕过限制。

## 用户明确提到例外时

在本机只记录相应限制。同一项目以后沿用，直到本人明确变更。先用 policy status 读取最新 policy_rev，以下 --rev 是私库设置版本，与任务版本分开。命令分别用于暂时保密、明确确认礼物已送达、只保留指定裁片，按需单独使用。

~~~text
python -B -X utf8 scripts/experience.py policy status
python -B -X utf8 scripts/experience.py policy lock --local-project X10 --rev <当前版本>
python -B -X utf8 scripts/experience.py policy delivered --local-project X10 --rev <当前版本> --confirmed
python -B -X utf8 scripts/experience.py policy crop --local-project X10 --item tile --file <本人指定的无字裁片> --rev <当前版本>
~~~

惊喜保护期间仅在当前项目本机按授权制作和复盘，不跨项目调用，不把名称、笔记、图片、模型、索引或可识别内容带入仓库、提交说明或同步包。验收、寄出、预计送达日期和沉默均不解除。本人确认送达后恢复原权限，不自动回填保护期的图片和记录。

已导入的 07 限制继续生效。仅在需要兼容旧设置时使用 policy import --file <原草案> --rev <当前版本>。仅在已有逐项审约定且本人确认后使用 policy approve --local-project X10 --item frame-a --rev <当前版本> --confirmed。旧草案不能解锁或删除单图例外。已有暂停、待审或保护记录不能当作普通新项目。使用原有例外时，带原项目和素材代号，核对当前权限。

## 存放和归档边界

本机私库及呈报留在 Git 工作树、共享盘和同步盘之外。已知不能带出的公司中间稿不读取、不收录、不外带。可以用个人材料独立复现。局部截图也须获准带出并在允许的环境中预先脱敏。已知限制优先于常规默认值。

本机私库只在本人允许的本机环境中处理。桌面客户端或本机 MCP 不保证推理留在本机。云端、外发、正式技术记忆与 Git 需要各自的授权。仅在准备[正式整理](skill-maintenance.md)时执行以下检查，有素材时同传 --item。

~~~text
python -B -X utf8 scripts/experience.py policy check --dest git --local-project X10 --thread t7k2 --task rig-p9m
~~~

只有 candidate 才可另拟匿名方法，不能把私库内容直接提交。命令不会操作 Git，也无法撤回已有历史或阻止其他程序复制文件。
