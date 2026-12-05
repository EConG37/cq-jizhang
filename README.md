# CQ-jizhang｜让 Agent 带你配置飞书截图记账

把仓库链接发给你的 Agent，让它带你安装 Skill 并配置 iPhone 截图附件记账。日常上传和查看账单都可以在飞书多维表格里完成。

## 直接发给 Agent

```text
请阅读 https://github.com/EConG37/cq-jizhang 的 README.md 和 INSTALL.md，
将 cq-jizhang Skill 安装到当前用户的全局技能目录，再读取其中的 SKILL.md，
从零带我配置飞书截图记账。已有配置请复用，每次只带我完成当前一步。
手机把截图上传到附件列，默认由飞书 AI 在表内生成账单。
我选择 Agent 模式时，再配置每天读图补录。
App Secret 和访问令牌由我在安全入口填写，不要让我发到聊天里。
写入、读取及任务投递分别实测后，再报告哪些功能已启用。
```

安装说明：[INSTALL.md](INSTALL.md) · [完整配置教程](cq-jizhang/assets/公开教程.md) · [隐私检查](PRIVACY.md)

## 能做什么

- iPhone 把付款截图上传到自己账本的「附件」列。
- 默认使用飞书 AI 额度，在多维表格内识别截图并生成 AI 列。额度集中用于个人记账时，每月通常够用，实际取决于账号和使用量。
- 主动开启 Agent 模式后，每天读取截图，补写原记录的金额、花费项目、支付方式和消费类型四个「（agent）」列。
- 文字补记收入或支出，按周预算生成日报，周日附周报与下周建议。
- 分别检查手机写入、Agent 读写、真实调度和消息投递，保存进度后继续配置。

## 准备条件

需要飞书账号、可创建和授权自建应用的权限、iPhone 的「快捷指令」，以及能读取本地 Skill 并执行命令或调用授权工具的 Agent。辅助统计脚本使用 Python 3.10+ 标准库；没有 Python 时可由宿主计算工具完成相同统计。

桌面端默认通过官方 [飞书 CLI](https://github.com/larksuite/cli) 读写账本，已有安装会复用。日报需要宿主真实支持后台任务；桌面方案通常需要电脑保持在线。其他 Agent 的导入入口和云端执行能力须按实际版本检查。

## 第一次使用

安装完成后说：

```text
使用 $cq-jizhang，从零带我配置飞书截图记账，默认使用飞书 AI。
```

已有截图版账本时直接复用。新用户可整份复制[公开基础模板](https://zk5ckzju3h.feishu.cn/base/PhL3bQFKBa6jaks44mpcaMPMnbc?table=tblQkH2HRaCsoqbV&view=vewxPd2biE)到自己的飞书云文档并保留视图和仪表盘。这个链接仍是旧文本版，在本人副本按[截图版表结构](cq-jizhang/references/ledger-schema.md)升级，再按[快捷指令配置](cq-jizhang/references/credentials.md)新建或改造手机流程。

想改用 Agent 时，先验收附件读取和四列写回，再由你在飞书字段设置里按需关闭 AI 自动更新。飞书 AI 的 Auto 与三个手动模型选择见[完整配置教程](cq-jizhang/assets/公开教程.md)。

安装 Skill 本身不会登录飞书、写账、收集数据或创建定时任务。账本与配置由使用者自己保存。截图默认记录支出，收入单独告诉 Agent，不抵扣周消费预算。飞书和 Agent 的额度、费用以各自账号为准。

## 下载与验证

[下载 Skill ZIP](https://github.com/EConG37/cq-jizhang/releases/latest)；解压后只有 `cq-jizhang/` 技能目录。仓库源码另外包含离线测试、打包工具及发布说明。

```text
python -m unittest discover -s tests -p "test_*.py"
python scripts/audit_release.py
python scripts/package_release.py --version 3.8.1
```

首次接入时，分别验证手机附件上传、表内 AI 生成，以及启用 Agent 时的读图写回和定时任务。

仓库原创内容采用 [MIT License](LICENSE)。飞书、Apple 及其他平台的产品和官方资料遵循各自条款。
