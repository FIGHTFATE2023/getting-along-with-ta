# Headroom 接入说明

本项目使用 Codex 的项目级 MCP 配置 `.codex/config.toml`。该配置沿用本机已安装的 Headroom 0.46.0 和正在运行的代理 `http://127.0.0.1:18787`。在本项目中开启新的 Codex 会话时加载配置；当前会话已有同名全局 MCP 工具可用。

## 可用工具

| 工具 | 用途 |
| --- | --- |
| `headroom_compress` | 处理长文本，并返回供原文取回使用的 hash |
| `headroom_retrieve` | 按 hash 取回已保存的完整内容 |
| `headroom_stats` | 查看运行模式及实际节省量 |

不同客户端可能显示带有 `mcp__headroom__` 前缀的工具名。

## 检查与启动

在 PowerShell 中检查版本和代理健康状态：

```powershell
headroom --version
Invoke-RestMethod -Uri 'http://127.0.0.1:18787/health' -TimeoutSec 5 |
    Select-Object service, status, ready, version
```

代理未启动时，可在独立终端中运行以下命令，并保持终端运行：

```powershell
headroom proxy --host 127.0.0.1 --port 18787
```

代理已运行时直接复用。MCP 的 `headroom mcp serve` 由 Codex 启动。

在新会话中调用 `headroom_stats` 验证工具连接；用合成文本调用 `headroom_compress`，再将返回的 hash 传入 `headroom_retrieve`，比对 `original_content` 与输入是否一致。

## 当前模式与范围

2026-12-26 检查时，代理健康状态为 `healthy`，运行模式为 `cache`。一次合成文本测试返回 `router:noop`，原始及处理后的 token 数均为 3507，节省量为 0；这表示该次调用保存了原文，但没有缩短文本。实际节省量以每次工具返回值为准。

本接入提供按需 MCP 工具，不代表所有模型请求都已通过代理自动压缩。没有配置模型 API 路由。

## 换机配置

`.codex/config.toml` 中的可执行文件路径对应当前 Windows 账号。换机后先安装 Headroom 的 MCP 与代理依赖，再将 `command` 改为新机器上 `Get-Command headroom` 返回的路径；代理端口变更时同步更新 `HEADROOM_PROXY_URL`。

官方 CLI 文档：<https://github.com/headroomlabs-ai/headroom/blob/main/wiki/cli.md>
