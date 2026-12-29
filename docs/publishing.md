# 使用其他账号发布

项目导出包不含 `.git/`，因此不携带原仓库地址、提交历史、提交者邮箱或本机 Git 凭据。它包含源码、项目安装副本、文档、测试及构建好的安装包，不包含 `.codex/config.toml`、缓存或实际个人资料。

## 网页上传

1. 用目标账号登录 GitHub，新建一个仓库，名称可自行选择。
2. 解压项目导出包，进入最外层项目目录。
3. 在新仓库选择上传文件，将目录内的项目文件上传。要带上 `.agents`、`.codex/config.example.toml`、`.gitignore` 和 `.gitattributes` 等隐藏项目文件；不要上传外层 ZIP 代替源码。
4. 提交后确认仓库首页能显示 README，`dist/` 中能找到标准包、兼容包和完整文本版。

## 使用 Git 上传

在解压出的项目目录内运行以下命令。先将提交身份设置为目标账号对应的姓名和已关联邮箱；远端使用你刚创建的新仓库地址。以下变量由你填写，不含原账号信息。

```powershell
$publishName = Read-Host '输入提交者姓名'
$publishEmail = Read-Host '输入目标 GitHub 账号关联邮箱'
$publishRepo = Read-Host '输入新仓库的 HTTPS 地址'
git init -b main
git config user.name $publishName
git config user.email $publishEmail
git add .
git commit -m 'Initial project import'
git remote add origin $publishRepo
git push -u origin main
```

推送时使用目标账号授权。原开发目录已经有 Git 配置，请在解压后的干净目录执行这些步骤。

## 发布前核对

README 和项目文档使用相对链接，无需替换原仓库 URL。保留免责声明，核实 AI 工具实际的数据政策及你的部署方式，不将默认会话使用描述成平台绝不保存数据。免责声明也不替代软件授权许可；需要公开许可时，应由权利人选择和提供适用的许可证。

需要重新构建时按 [安装说明](installation.md) 安装工具依赖。工程校验见 [验证记录](validation-status.md)，实际模型表现仍需按 [人工测试指南](manual-testing.md) 验证。
