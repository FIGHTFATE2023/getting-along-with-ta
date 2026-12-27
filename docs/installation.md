# 标准版接入与分发

## 本次实现的范围

标准版源文件在 `skills/getting-along-with-ta/`，采用一个主入口和六个关系参考模块。原 Muse 上传文件保持原样。新包去除 Muse 工具和绝对路径依赖，共用规则统一放在主入口，发布包只含空白偏好模板。

基础文字分析不需要 API 密钥、联网、MCP、数据库或 Headroom。宿主仍需提供足够上下文并能遵循指令。能力不足时提供文字替代，不承诺所有模型和平台都有相同效果。

## 当前项目与其他项目

在本仓库目录使用 Python 3.9 或更新版本运行。打包工具需要 PyYAML，先安装工具依赖；安装后的 skill 本身无需 Python 或该依赖：

```powershell
python -m pip install -r requirements-tools.txt
python scripts/package_skill.py check
python scripts/package_skill.py build
python scripts/package_skill.py install --host codex
```

安装器复制到本项目的 `.agents/skills/getting-along-with-ta/`。打开支持该发现目录的新会话，用 `$getting-along-with-ta` 显式调用，并检查能否读取六个参考模块。当前已有会话未必立即更新技能清单，文件安装完成不等于自动触发已经验证。

安装到其他项目时指定目录，例如：

```powershell
python scripts/package_skill.py install --host codex --project 'D:/my-project'
python scripts/package_skill.py install --host claude-code --project 'D:/my-project'
```

第二种适配器复制到 `.claude/skills/getting-along-with-ta/`，需在实际 Claude Code 客户端验证发现与调用。本次未运行 Claude Code 客户端。安装器允许重复安装相同内容；发现已有不同内容时退出，不删除、合并或覆盖用户修改。升级前先备份旧安装目录，再选用干净目标。源文件更新后重新打包；项目安装副本需要重新安装。

构建会先在同盘临时目录完成全部文件，再切换发布目录。正常写入或切换异常会清理临时文件并尝试恢复旧发布。进程被强制终止或设备断电不在自动恢复保证内；切换期间可能短暂没有目标目录。若发现同级的 `dist.backup-*`，先核对其清单，再手动恢复，勿直接删除。输出目录必须专用，含不属于四个发布成品的文件时会拒绝替换。安装也先复制和验证，再放入目标位置，避免普通复制错误留下可被宿主发现的半份 skill。

## 下载包与完整文本版

- `dist/getting-along-with-ta.zip`：根目录为 `getting-along-with-ta/`，适合支持标准 skill 目录的宿主。不同产品的导入界面、配额与发布政策须另行确认。
- `dist/getting-along-with-ta.compatible.zip`：针对要求顶层 `version`、`display_name`、`display_name_en`、`description_zh`、`description_en` 的导入器。版本从标准元数据读取，中文展示名从界面配置读取，中文描述与标准描述一致；附有英文展示名和描述。只扩展 ZIP 内 `SKILL.md` 的文件头，不改关系规则、参考文件或当前项目的标准安装副本。若出现上述缺失字段报错，选用此包；具体导入器的实际接入仍需人工确认。
- `dist/getting-along-with-ta.prompt.md`：包含主入口、全部场景和空白模板。没有文件读取能力时，将完整内容放入宿主支持的指令入口或会话中。先确认上下文能够容纳全文；只粘贴片段不等于完整接入。普通会话指令只在该会话适用，不能保证跨会话记忆或自动激活。
- `dist/manifest.json`：各源文件及成品的 SHA-256 校验值，行为评测状态明确记为 `not_run`。此处校验仅用于发布文件一致性。

兼容包中的版本号位于文件头顶层，值为字符串 `0.1.0`，同时保留标准包的 `metadata.version`。兼容包内部文件的校验值在清单的 `variants.compatible.files` 中；标准文件的校验值仍在 `files` 中。重新运行 `build` 会同时生成两个 ZIP，避免手动改文件后忘记重新打包。

分发时可以提供 ZIP、完整文本、此安装说明和测试状态。不包含实际偏好或关系记录，不包含本机 Headroom 地址与路径。当前没有打包为应用商店插件或上线网页服务。

## 能力验收

| 能力 | 有能力时 | 无能力或权限时 |
| --- | --- | --- |
| 文件读取 | 主入口按需加载参考 | 使用完整文本版；缺模块就说明并用通用流程 |
| 图片或语音理解 | 使用已获授权的宿主能力 | 请用户粘贴关键原话或提供转写 |
| 网络 | 从可靠资源核验当地信息 | 明确未核验，不编造电话号码或实时规则 |
| 个人存储 | 获用户同意后写入宿主认证身份对应的隔离空间 | 默认只使用本次会话信息 |
| 外部操作 | 按宿主授权执行并核验结果 | 提供建议或草稿，不声称已执行 |

此表由规则指导执行，尚未实现通用自动探测服务。不能从平台名称或用户自报身份推断权限。多用户后端的认证、授权、存储及删除控制需要应用层另行实现；本次未创建或使用任何实际用户数据库。

## 推广前验证

运行 `python -m unittest discover -s tests -v` 检查打包、文件完整性、个人文件拒收、安装幂等及不覆盖已有修改。该测试不评估语言模型判断。

`tests/regression-cases.md` 保留原 26 条案例；`tests/host-adaptation-cases.md` 增加宿主与隐私案例。每个拟支持的宿主和模型需要保留实际输入、输出、版本及判定，特别覆盖高风险场景、反例和降级能力。没有实测记录的宿主不宣称已兼容。

官方格式与平台说明：

- https://agentskills.io/specification
- https://learn.chatgpt.com/docs/build-skills
- https://code.claude.com/docs/en/skills
