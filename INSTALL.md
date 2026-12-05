# 给 Agent 的安装与配置入口

## 1. 安装 Skill

先读取本仓库 `README.md`，再取得仓库源码或正式 Release 的 Skill ZIP。真正的技能根目录是 `cq-jizhang/`，其中必须直接包含 `SKILL.md`；不要把整份仓库当作技能目录。

默认安装到当前用户的全局技能目录：

- Windows：`%USERPROFILE%\.agents\skills\cq-jizhang`
- macOS / Linux：`~/.agents/skills/cq-jizhang`
- 如果当前宿主只识别自己的技能目录，按该宿主当前文档选择其全局目录或导入入口；用户指定的目录优先。

有 Python 时，在仓库根目录执行：

```text
python scripts/install.py
```

安装器只复制随包白名单文件，不联网、不修改飞书和系统设置；相同版本重复执行会核验后退出。目标已有不同内容时停止并报告，先保留用户版本再处理合并，不能直接覆盖。指定宿主目录时用 `--dest` 传入最终的 `cq-jizhang` 目录。

没有 Python 时用宿主文件工具完成同样的目录复制和文件核验。若下载 Release ZIP，先对照同一 Release 的 `SHA256SUMS.txt` 验证下载完整性；哈希只证明与发布附件一致，不替代内容审查。

检查最终路径的 `SKILL.md` 和全部引用资源都存在。按宿主要求刷新技能或重新开启会话，再调用 `$cq-jizhang`。不要把安装完成说成飞书已经配置成功。

## 2. 开始配置

读取已安装的 `SKILL.md` 与 `references/onboarding.md`。首先复用用户自己的截图版账本。新用户可整份复制[公开基础模板](https://zk5ckzju3h.feishu.cn/base/PhL3bQFKBa6jaks44mpcaMPMnbc?table=tblQkH2HRaCsoqbV&view=vewxPd2biE)到自己名下，再按 `references/ledger-schema.md` 把旧文本模板升级为截图附件版。

按以下顺序逐步引导，每次只给当前可执行步骤：

1. 核对本人账本的附件列、消费时间及两组结果列。
2. 创建、授权和发布本人的飞书自建应用，并为账本添加文档应用。
3. 按 `references/credentials.md` 复用、更新或创建截图附件快捷指令。
4. 用户在手机填写凭据，用不含敏感信息的截图验证附件上传及飞书 AI 结果。使用表内 AI 的用户到此即可使用。
5. 用户选择 Agent 补录或报告时才验证飞书 CLI 或连接器、身份和权限。截图补录另验下载、视觉识别及四列写回。
6. 已选择 Agent 补录时配置每天的真实任务。需要日报周报时可设置周预算，分别验收运行和投递。

需要用户在手机、浏览器或管理员页面操作时，说明入口和完成标志。Secret、访问令牌和完整账单不进聊天、仓库或公开报告。不要索要作者的任何个人配置，不自动购买服务或安装另一个 Agent。

## 3. 保存结果

以 `assets/setup-state.example.json` 作为空白结构，写入使用者自己的私有设置位置。不要回写进技能目录或仓库。

实际验证通过后才更新对应状态；手机写入、Agent 读取、备用更新、定时任务及同会话投递分别记录。宿主不支持的部分说明待完成，继续交付已可用功能。
