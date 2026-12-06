# C4D MCP 连接与故障

## 接口形态

本机 C4D MCP 是 **HTTP + JSON-RPC**，不是 stdio：

- 端点：`http://127.0.0.1:<port>/mcp`
- 鉴权：请求头 `Authorization: Bearer <token>`
- 请求头同时带 `Content-Type: application/json` 与 `Accept: application/json, text/event-stream`
- 响应可能是普通 JSON，也可能是 SSE，逐行找 `data: ` 前缀再解析。两种都要处理，否则偶发解析失败。

在 C4D 2026 与案例 MCP 的组合上，直接 POST `tools/call` 成功，无需 `initialize` 和 `mcp-session-id`。若其他版本返回会话相关错误，按现场服务的握手要求核对；该分支尚未在案例环境验证。

## 客户端登记

WorkBuddy 的登记位置是 `~/.workbuddy/mcp.json`：

```json
{
  "mcpServers": {
    "c4d": {
      "type": "http",
      "url": "http://127.0.0.1:<port>/mcp",
      "headers": { "Authorization": "Bearer <token>" }
    }
  }
}
```

写入文件**不等于**已经接通：还需要在连接器页对新服务器点「信任」，之后才会作为原生工具注入会话。在此之前用 `scripts/c4d_call.py` 等价调用。不要把 token 写进仓库文件、案例或交付文档。

## 脚本用法

脚本只依赖 Python 标准库，端口和 token 从现场取，不绑定某台机器：

```bash
python scripts/c4d_call.py ping
python scripts/c4d_call.py tools
python scripts/c4d_call.py --timeout 120 py 建模.py
python scripts/c4d_call.py tool render_preview_image --args-file preview-args.json
```

- 默认读 `~/.workbuddy/mcp.json` 的 `mcpServers.c4d`。配置的 token 只用于配置中的 URL；切换到其他 URL 后需要鉴权时显式提供 `--token`。重定向后不会转发鉴权头，使用服务的最终 MCP 地址。全局选项放在子命令前。
- 数组、对象参数建议写入 UTF-8 JSON 文件用 `--args-file`，避免命令行引号被 shell 吃掉。
- 退出码 2 表示工具返回 `isError`，输出里有原因。

## 工具面

`list_tools` 是唯一权威。本机（插件 1.0.0.22 / C4D 2026.4.0）实测约 70 个工具，**优先用原生工具，再考虑 `exec_python`**：原生工具自带 undo 分组、参数按 DescID 校验、句柄稳定，比裸写 Python 安全。

| 类别 | 工具 | 说明 |
| --- | --- | --- |
| 基础 | `ping`、`list_tools` | 探活与读 schema |
| 执行 | `exec_python` | 主线程跑 Python，受偏好开关限制；无 undo |
| 执行 | `run_batch`、`undo`、`call_command` | 一次调用一个撤销组；调内置命令 |
| 场景 | `list_documents`、`open_document`、`new_document`、`set_active_document`、`close_document`、`save_document`、`reset_scene` | 多文档；切换文档会让旧句柄失效 |
| 对象 | `create_entity`、`remove_entity`、`clone_entity`、`move_in_hierarchy`、`list_entities` | `move_in_hierarchy` 是改层级的正路（reparent/promote/reorder，可保世界变换） |
| 参数 | `get_entity_description`、`get_parameters`、`set_parameters`、`set_transform`、`get_transform`、`set_selection`、`get_selection` | 参数用 DescID，子通道写成 `903.1000` |
| 网格 | `get_mesh`、`set_mesh`、`set_mesh_selection`、`send_modeling_command` | 建模操作优先走这里 |
| 动画 | `set_keyframe`、`list_animation_tracks`、`get_keyframes`、`remove_keyframe`、`remove_animation_track`、`set_document_settings`、`get_document_settings` | 帧率与帧范围在文档设置里 |
| 渲染 | `start_render`、`get_render_status`、`render_to_file_blocking`、`start_queued_render`、`stop_render`、`remove_queued_render`、`render_preview_image`、`capture_viewport` | 预览曾返回旧帧；按帧核对输出 |
| 渲染设置 | `create_render_data`、`create_take`、`set_take_override` | 相机走 Take |
| 资产 | `search_assets`、`insert_asset`、`list_plugins` | 资产库约 1.7 万条目；插件 3629 个 |
| 节点/材质 | `get_shader_tree`、`set_material_surface`、`apply_node_material_graph`、`apply_xpresso_graph`、`list_graph_nodes`、`set_graph_port` | 节点空间随渲染器 |
| 其他 | `list_mograph_clones`、`list_layers`、`create_layer`、`set_entity_layer`、`add_user_data`、`list_user_data` | — |

工具名和参数会随插件版本变化，换机器先 `list_tools` 重新读，不要照抄这张表。

## 卡死与恢复

现象：调用不返回、C4D 窗口点不动、`Responding` 为 `False`。

```powershell
Get-Process | Where-Object { $_.ProcessName -like '*Cinema*' } |
  Select-Object Id, ProcessName, Responding
```

`Responding=False` 且持续数分钟不恢复时，只能结束进程并重启 C4D——**未保存内容会丢**，所以结构性操作前必须先 `save_document`。

历史上调整 Skin 和伞面层级后，C4D 主线程挂起。旧记录对操作方向的描述有冲突，无法据此确定触发原因。SDK 语义为 `child.InsertUnder(parent)`，可用 `GetUp()` 核对。

- 层级调整这类结构操作，先在**临时小场景**验证方向，再对正式场景批量执行。
- 批量改动前先做小样本检查，涉及用户现场时在可恢复的阶段留检查点。

## 渲染器

雨伞案例使用用户指定的 Standard 渲染器。可用 `RenderDocument` + `BaseBitmap`，也可按适配器实际工具选择 `start_render` / `render_to_file_blocking`。交付时如实记录渲染器、分辨率、帧率与帧范围。
