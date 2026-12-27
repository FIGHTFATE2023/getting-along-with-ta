# 可选的 Headroom 接入

Headroom 用于开发过程中按需处理较长的工具输出。它不是使用关系沟通 skill 的前提，也不随安装包启用。

## 本地配置

需要使用时，安装 Headroom 及其 MCP、代理依赖，再参考 [.codex/config.example.toml](../.codex/config.example.toml) 创建本地 `.codex/config.toml`。本地配置不纳入版本控制。

示例使用 `headroom` 命令和 `http://127.0.0.1:18787`。请根据实际可执行文件位置、代理地址和端口调整，避免重复启动已运行的代理。由客户端启动 MCP 服务 `headroom mcp serve`。

可在独立终端运行代理：

```powershell
headroom proxy --host 127.0.0.1 --port 18787
```

检查版本与健康状态：

```powershell
headroom --version
Invoke-RestMethod -Uri 'http://127.0.0.1:18787/health' -TimeoutSec 5 |
    Select-Object service, status, ready, version
```

## 使用与验证

| 工具 | 用途 |
| --- | --- |
| `headroom_compress` | 按需处理长文本，返回供取回原文使用的 hash |
| `headroom_retrieve` | 按 hash 取回原文 |
| `headroom_stats` | 查看运行模式和实际节省量 |

连接后，可用合成文本验证处理与原文取回是否一致。`router:noop` 或 `tokens_saved = 0` 表示该次未节省 token。缓存 hash 不作为文件备份；精确修改前仍应读取完整原文。

仅配置 MCP 工具不代表所有模型请求都已通过代理。客户端无法提供这些工具时，继续使用文件读取和定向搜索即可。

CLI 参数以安装版本为准，参考 [官方文档](https://github.com/headroomlabs-ai/headroom/blob/main/wiki/cli.md)。
