# 如何与 Ta 相处

一套用于关系沟通、回复拟稿、表达需求和设置边界的 Agent Skill。覆盖伴侣、家人、朋友或同事、上级或客户，以及敌对或高冲突情境；优先处理安全风险。

## 开始使用

本仓库包含项目安装副本 `.agents/skills/getting-along-with-ta/`。在能发现该目录的宿主中打开项目，显式调用：

```text
$getting-along-with-ta

Ta 是我的同事，最近总让我帮他完成工作。
我想拒绝，但不希望影响后续合作。
请帮我准备一句自然、明确的回复。
```

标准安装包和无文件工具宿主使用的完整文本版位于 [dist](dist/)。完整接入步骤见 [安装说明](docs/installation.md)。不同宿主需要分别验证发现、加载与实际行为，不承诺全平台兼容。

## 维护与验证

维护源文件位于 `skills/getting-along-with-ta/`，安装副本位于 `.agents/skills/`。发布工具需要 Python 3.9+ 与 PyYAML；skill 本身不依赖 Python、联网、数据库或 Headroom。

```powershell
python -m pip install -r requirements-tools.txt
python -m unittest discover -s tests -v
python scripts/package_skill.py check
python scripts/package_skill.py build
python scripts/package_skill.py install --host codex
```

安装器不会覆盖不同的已有安装，升级前先备份再使用干净目标。

## 测试与能力范围

- [当前验证状态](docs/validation-status.md)
- [人工测试步骤与记录模板](docs/manual-testing.md)
- [26 条关系场景案例](tests/regression-cases.md)
- [16 条宿主适配案例](tests/host-adaptation-cases.md)

工程校验与作者自查不代表独立模型行为评测通过。多人认证、持久存储隔离和外部操作需要宿主或应用后端另行实现，默认只使用本次会话信息。

实际用户偏好和关系记录应保存在发布目录与共享仓库之外。本机 `.codex/config.toml` 不纳入版本控制；可参考 `.codex/config.example.toml` 自行配置可选的 Headroom 接入。
