---
name: speedtree-mcp-workflow
description: 通过本机 dcc-mcp-speedtree 服务操作 SpeedTree Modeler/Cinema：检查与编辑 SPM 生成器图、按教程分阶段还原花草树木，并用官方命令行导出复核几何。适用于“在 SpeedTree 里做/还原/修改某个植物”“读取 SPM 结构”“批量导出”；不提供实时操控正在打开的 Modeler 窗口。
---

# SpeedTree MCP 工作流

## 能力边界（先读）

- 本方案基于开源 [dcc-mcp-speedtree](https://github.com/dcc-mcp/dcc-mcp-speedtree)：**以文件方式**编辑 `.spm`/`.stt` 生成器图（增删、连接、复制、改名、隐藏、修改已存在的标量/曲线属性），每次写出**新文件**，再用 Modeler 命令行重新生成并导出验证。
- **不能实时操控 GUI**：不会修改 Modeler 中已打开的文档，也没有可用的实时截图/保存（live 工具需 dcc-cua 宿主，本机未配置）。用户需在 Modeler 中打开（或重新打开）新生成的 SPM 查看。
- SPM XML 格式是观察所得而非官方 SDK；上游在 10.1 验证，本机 9.3 的验证范围见 [安装与验证记录](references/install.md)。
- 材质贴图编辑、网格资产导入、手绘/节点级覆盖、Force、风等不在文件编辑覆盖范围内；遇到教程中的这些步骤，说明并请用户在 GUI 完成，或寻找已有属性后再小步验证，不宣称已完成。

## 连接

1. 检查服务：当前会话出现 `speedtree` MCP 工具则直接用；否则运行
   `python scripts/speedtree_mcp.py list` 检查 `http://127.0.0.1:18765/mcp`。
2. 未运行时用 `scripts/start_speedtree_mcp.ps1` 以常驻任务启动（会阻塞；已有监听时直接退出）。客户端一侧的登记位置随宿主不同：WorkBuddy 为 `~/.workbuddy/mcp.json`（`mcpServers.speedtree.url`），Antigravity 为 `~/.gemini/config/mcp_config.json`。服务晚于客户端启动时需在 MCP 面板刷新；本会话没有注入工具时，用 `scripts/speedtree_mcp.py call <tool> --load <skill>` 等价调用。

   工具参数名以 `--load` 后返回的 schema 为准，例如 `inspect_graph` 用 `source_path`（不是 `spm_path`）；写错会返回 `missing required field`。
3. 工具按 Skill 渐进加载：`speedtree-nodes`（inspect_graph / inspect_properties / discover_templates / inspect_authoring_catalog / edit_graph）、`speedtree-export`（export_batch / export_status / verify_export）、`speedtree-discovery`。CLI 每次是新会话，需在同一命令中 `--load`。
4. PowerShell 会吃掉内联 JSON 的引号：数组/对象参数一律写入 UTF-8 JSON 文件后用 `--args-file`。

## 按教程还原植物

1. **拆教程**：把视频/图文步骤整理成“生成器层级 + 每层关键属性 + 视觉目标”表，标出哪些步骤无法用文件编辑完成。用户提供参考图时同时记录形态要点。
2. **选起点**：`discover_templates` 查已安装模板；花卉优先看 `tree_templates/_Flower.spm`、`_Plant.spm`，生成器模板在 `templates/`。不要修改安装目录内文件。
3. **先读后改**：`inspect_graph` 取 ID 与连接，`inspect_properties` 取真实属性名和曲线分量路径；**不猜属性名**，属性含义不确定时对比 SpeedTree 官方属性文档或用小改动 + 导出对照确认。
4. **分阶段写新文件**：每完成教程一个阶段就 `edit_graph` 输出 `<项目目录>/stages/NN_<阶段名>.spm`，源文件保持不变；记录每阶段操作。
5. **导出复核**：`export_batch`（VFX、`obj`，预设可用 [assets/VFX_minimal.ini](assets/VFX_minimal.ini)，输出目录必须是新目录），轮询 `jobs_get_status`，比较顶点/面数变化是否与操作一致。导出成功只证明可再生成，不等于外观正确。
6. **视觉验收**：请用户在 Modeler 打开阶段文件截图反馈；或把 OBJ 导入 Blender 渲染多视角（按 blender-workflow 技能）。依据反馈继续调整，直到用户认可。

## 完成标准

交付最终 SPM 路径、阶段文件与操作记录、导出复核数据，以及未能用文件编辑完成、需用户在 GUI 处理的步骤清单。如实区分“文件结构已验证 / 命令行导出已验证 / 外观经用户确认”。
