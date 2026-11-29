# 安装与验证记录

记录时间：2026-11-29。路径和端口为本机当时现场，换机或升级后先重新确认。

## 本机安装

| 项目 | 现场 |
| --- | --- |
| SpeedTree | Cinema v9.3.0，`C:\Program Files\SpeedTree\SpeedTree Cinema v9.3.0\win64\SpeedTree_Modeler_Cinema.exe` |
| 适配器源码 | `C:\Users\zyvis\Documents\git\dcc-mcp-speedtree`（GitHub `dcc-mcp/dcc-mcp-speedtree` main 浅克隆，v0.1.4） |
| Python 环境 | 仓库内 `.venv`（uv 创建，Python 3.13；`uv pip install -e .`，带入 dcc-mcp-core/server 0.22.2） |
| 服务 | `dcc-mcp-speedtree --port 18765 --version 9.3.0`，Streamable HTTP `http://127.0.0.1:18765/mcp`；首次启动会拉起机器级 gateway（端口 9765） |
| Antigravity | `~/.gemini/config/mcp_config.json` → `speedtree.url` |
| WorkBuddy | `~/.workbuddy/mcp.json` → `mcpServers.speedtree` `{type: http, url: http://127.0.0.1:18765/mcp}`；技能以目录联接 `~/.workbuddy/skills/speedtree-mcp-workflow` 指向本仓库，单一来源 |

重装步骤：

```powershell
cd $env:USERPROFILE\Documents\git
git clone --depth 1 https://github.com/dcc-mcp/dcc-mcp-speedtree.git
cd dcc-mcp-speedtree
uv venv .venv --python 3.13
uv pip install --python .venv\Scripts\python.exe -e .
# 然后重新应用下方本地补丁
```

## 本地补丁（上游未包含）

上游只接受 `SpeedTree_Modeler.exe`；Cinema 9.x 的可执行文件名为 `SpeedTree_Modeler_Cinema.exe`，否则服务启动即报 “Expected the official SpeedTree_Modeler executable”。已在本地克隆中把该名称加入：

- `src/dcc_mcp_speedtree/export.py` 的 `modeler_executable()` 白名单；
- `src/dcc_mcp_speedtree/runtime.py` 的 GUI 绑定白名单（仅 GUI 绑定模式使用）。

`git pull` 更新上游后检查补丁是否仍需要、是否冲突。

## 已验证

- 安装目录 99 个 SPM/STT 中 96 个可被图解析器读取；失败的 3 个是 `app_data/Simplified*.stt` 内部文件（根版本 `5.000000`），不影响模板使用。9.3 的 SPM 根版本为 `8`。
- Cinema 9.3 支持命令行 `-export`（直接导出蘑菇样例 OBJ + 贴图成功）。9.3 未自带 `export_presets`；适配器要求 INI 含 `[General] Type=VFX|Game`，最小预设 `assets/VFX_minimal.ini` 可用（单位、坐标轴等使用默认，未核对）。
- 通过 MCP：`discover_templates`（62 项）、`inspect_graph`（`_Flower.spm` 8 个生成器）、`export_batch` OBJ 成功。
- 编辑往返：对 `_Flower.spm` 用 `edit_graph` 删除 Cap 生成器 → 导出，顶点/面 682/737 → 651/695，确认文件编辑能被 9.3 Modeler 重新生成。

## 未验证 / 限制

- 属性修改（尤其曲线分量）在 9.3 上的生成效果尚未逐项验证；新增模板生成器（`add`）在 9.3 上未测。
- Modeler GUI 打开 MCP 生成的 SPM 尚未由用户确认。
- live 工具（截图、保存、撤销）需 dcc-cua 宿主授权会话，本机未配置，视为不可用。
- `scripts/speedtree_mcp.py` 每次调用新建 MCP 会话，不接收服务端推送通知。
