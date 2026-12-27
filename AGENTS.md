# 项目协作规则

## Headroom

本项目通过 `.codex/config.toml` 接入本机 Headroom MCP，复用 `http://127.0.0.1:18787` 的代理。

- 读取大量日志、搜索结果或批量资料后，按需调用 `headroom_compress`，保留返回的 hash 和源文件路径，后续上下文优先引用压缩结果。
- 需要精确文本、完整条目或编辑文件时，调用 `headroom_retrieve` 取回原文，或重新读取源文件后再操作。
- `SKILL.md`、`skill.yaml`、`personal-preferences.md` 和回归测试中的具体要求，应以完整原文为准；不得仅凭摘要修改。
- 用 `headroom_stats` 检查实际运行状态。若返回 `router:noop` 或 `tokens_saved = 0`，如实说明本次未节省 token。
- Headroom 不可用时，继续用文件读取和定向搜索完成任务，并说明状态；不得将缓存 hash 当作长期文件备份。

接入、检查及环境迁移说明见 `docs/headroom.md`。

## 关系沟通 skill

标准版源文件为 `skills/getting-along-with-ta/SKILL.md`，项目安装副本为 `.agents/skills/getting-along-with-ta/SKILL.md`。当用户请求分析关系、准备回复、拒绝、道歉、设边界或处理人际冲突时，读取主入口及相关参考文件；普通项目开发任务无需加载。用户也可显式调用 `$getting-along-with-ta`。

维护时修改 `skills/` 中的源文件，按 `docs/installation.md` 验证并重新打包、安装。实际用户偏好和关系记录不得写入 skill、发布包或共享仓库。
