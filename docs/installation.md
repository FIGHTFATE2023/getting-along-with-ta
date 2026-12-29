# 安装与维护

## 选择安装文件

所有分发形式使用相同的关系规则，并包含免责声明。根据解析器要求选择，不必全部安装。

| 文件 | 目录结构与用途 |
| --- | --- |
| [根目录导入包](../dist/getting-along-with-ta.import.zip) | ZIP 根目录直接包含 `SKILL.md`；带六项顶层元数据、作者和中英文示例，适合严格检查根目录的解析器 |
| [元数据兼容包](../dist/getting-along-with-ta.compatible.zip) | 带相同扩展元数据，文件位于 `getting-along-with-ta/` 外层目录内 |
| [标准包](../dist/getting-along-with-ta.zip) | 标准 skill 目录；版本位于 `metadata.version`，界面信息位于 `agents/openai.yaml` |
| [完整文本版](../dist/getting-along-with-ta.prompt.md) | 主入口、免责声明和参考模块全部内嵌，供没有配套文件读取能力的工具加载 |

六项顶层元数据为 `version`、`display_name`、`display_name_en`、`description_zh`、`description_en` 和 `author`。兼容版本号与标准元数据同步；元数据变化不改变规则正文。

通过 Git 仓库地址导入时，将根目录导入包的内容直接放入目标仓库根目录。根目录应能看到 `SKILL.md`、`DISCLAIMER.md`、`references/`、`assets/` 和 `agents/`。不要仅上传 ZIP 或额外套一层目录。

完整文本版需要足够的上下文空间，普通会话中加载的内容不保证跨会话保留。不同 Agent 的发现、调用和工具能力需要分别验证。

## 项目内使用

仓库带有 `.agents/skills/getting-along-with-ta/` 安装副本，可供支持该目录的 Codex 环境发现。在新会话中用 `$getting-along-with-ta` 显式调用，再确认实际加载了相关参考文件。

手动安装到其他项目时，可复制完整的 `skills/getting-along-with-ta/` 目录到 Codex 项目的 `.agents/skills/` 或 Claude Code 项目的 `.claude/skills/` 下。具体客户端是否发现和正确调用，以实际测试为准。

## 维护和重新构建

源文件位于 `skills/getting-along-with-ta/`。维护工具需要 Python 3.9+ 和 PyYAML，安装后的 skill 不依赖 Python。

```powershell
python -m pip install -r requirements-tools.txt
python -m unittest discover -s tests -v
python scripts/package_skill.py check
python scripts/package_skill.py build
python scripts/package_skill.py install --host codex
```

安装到指定项目：

```powershell
python scripts/package_skill.py install --host codex --project 'D:/my-project'
python scripts/package_skill.py install --host claude-code --project 'D:/my-project'
```

安装器不会覆盖不同的已有内容。升级前先备份原安装目录，核对修改后使用干净目标。

构建会生成三个 ZIP、完整文本和 `manifest.json`。清单的 `files` 对应标准源，`variants` 对应两种兼容布局，`artifacts` 对应成品。发布目录应专用；正常失败的保护及恢复范围见 [验证记录](validation-status.md)。

## 能力与数据

图片、语音、联网、存储和外部操作由宿主及实际授权决定；缺少能力时使用文字替代或说明限制。默认不持久保存个人资料，宿主仍可能保留对话和文件。实际偏好及关系记录放在发布目录和共享仓库之外。

使用范围见 [免责声明](../DISCLAIMER.md)，行为测试见 [人工测试指南](manual-testing.md)。协议与平台格式参考 [Agent Skills](https://agentskills.io/specification)、[Codex](https://learn.chatgpt.com/docs/build-skills) 和 [Claude Code](https://code.claude.com/docs/en/skills)。
