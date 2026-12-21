# fxhoudinimcp 连接和验收

适用于要从 Codex 操作 Houdini、已装插件但没有连接，或一个工作站同时开了多个实例。历史连接记录来自 Windows、Houdini 22.0 和 fxhoudinimcp 2.32.1。下列包含现场排障方法与独立试件的验收建议；当前归档未保留各阶段的逐项输出，不能据此称新安装、建图与保存重开全部重新验证。其他版本先查项目的现行参数和工具名。[fxhoudinimcp](https://github.com/healkeiser/fxhoudinimcp)

## 从安装到连通

1. 核对 Houdini 安装版本、实际用户 packages 目录和 Codex 的 MCP 注册。经授权安装时，可把 Python 服务放在单独的虚拟环境中，用其绝对 Python 路径注册客户端。项目安装器支持 dry run 和按 Houdini 目录、客户端限定安装范围。
2. Houdini 加载 `fxhoudinimcp.json` 后，服务应在当前实例启动。用应用日志确认包被读取。包安装前打开的旧窗口要保留其未保存编辑，可另开隔离测试实例。Codex CLI 的 `mcp get` 显示注册，MCP 的 `get_houdini_connection_status` 显示实际连接。
3. Windows 上若 Houdini `hwebserver` 报端口无法启动，而且监听列表没有进程占用，用 `Get-NetTCPConnection` 和 `netsh interface ipv4 show excludedportrange protocol=tcp` 核对实际监听与系统保留范围。发现默认端口被保留时，先实测一个可绑定的回环端口。授权范围内把 Houdini 端的 `FXHOUDINIMCP_PORT` 与客户端的 `HOUDINI_PORT` 配到同一端口。检查配置保存后回环地址、PID 与服务响应一致。端口按现场发现。
4. 多开时后启动的包可能另选端口。连接前把 `get_houdini_connection_status` 返回的 PID、版本、`hip_file` 和 `get_cook_status` 返回的未保存状态与目标核对。客户端设了固定端口时，切换实例需要明确指定服务。当前聊天没有加载命名工具时，可通过已注册的本地 Codex MCP 客户端执行同样的调用并保留证据。

## 简短的端到端测试

在空的隔离 HIP 里搭 `Box → Copy and Transform → Null`。用实际节点卡核对参数，改变复制数量，读回输出的点面数与重新烹饪状态。需要验证持久化时把试件保存到单独文件，重新打开核对同一参数和几何。连接成功也应验证目标是否是该测试实例。包安装、工具枚举、实际建图和重开是不同的验收点。

## 历史记录与复验边界

保留端口无法启动、监听列表无占用、系统保留端口查询和多实例身份核对的排查线索。复验时分别记录安装/注册、端口与 PID、连接目标 HIP、实际建图和烹饪、试件磁盘重开。历史记录未附各项数值或重开报告，按当前实例实际返回区分通过与未测。
