# Agent 与飞书 CLI 接入

只在用户需要 Agent 看图、补记或报告时接入。手机截图入表和表内 AI 可独立使用。复用当前 Agent 及其模型额度；CLI 提供飞书授权、读表、下载图片与更新记录。在 Coze、ZCode、WorkBuddy、Codex 或豆包工作中，先验证负责定时推理的环境能读托管附件。用户选用且实测通过的原生连接器也可执行相同流程。

## 账号、权限和 schema

检查实际运行端已有 CLI 及当前版本帮助。已可执行时直接复用；缺失按 [官方安装](https://github.com/larksuite/cli) 指引安装并验收。默认用户身份，核对登录账号及组织与本人账本一致。应用身份单独登记应用与副本授权。同名昵称或共享账本可读只能确认当前读权限。每项检查实际通过后再写入持久状态。

```text
lark-cli --version
lark-cli auth status --json --verify
lark-cli base +field-list --base-token BASE --table-id TABLE --as user
```

需要授权时，按当前命令要求选择范围；读记录、下载与更新分别检查所需权限和文档 ACL。用户按 CLI 的设备授权链接或二维码确认；失效后更新授权。应用敏感凭据保存在宿主安全配置，日志仅保留权限状态。遇到系统凭据无法访问时，修复实际执行端授权，保留本人账本和账户身份。

将「附件」、「消费时间」、收支类型、启用路线的实际列名或 ID 保存到用户映射，保留正确的字段选项及类型。下列 CLI 用法以本机 --help 为准。字段投影参数按业务需要重复添加。

```text
lark-cli base +record-list --base-token BASE --table-id TABLE --field-id 附件 --field-id 消费时间 --field-id 收支类型 --field-id AMOUNT_FIELD --format ndjson --output ./private/records.ndjson --as user
lark-cli base +record-get --base-token BASE --table-id TABLE --record-id RECORD --format ndjson --output ./private/record.ndjson --as user
```

补写阶段投影全部四个 Agent 目标列；报告投影附件元数据、日期、收支、选定路线的结果，以及存在的手填和历史结果列。读取结果看 manifest，按 has_more 和 next_offset 继续完整分页。NDJSON 平铺行可通过 `scripts/lark_adapter.py` 转统计格式，传入实际模式，以及 attachment_field、date_field、native_fields 和 agent_fields 的精确字段映射。收支单选的唯一值转普通字符串；日期保留时区。飞书 AI 模式的报告只读附件元数据用于区分截图行和手填行，无需下载原图。

## 下载一张截图

从原记录「附件」拿 file_token，直接指定该 token，从当前私有运行目录下载。输出路径由宿主生成，避免碰撞。执行前用 --help 核对当前版本支持的路径要求。

```text
lark-cli base +record-download-attachment --base-token BASE --table-id TABLE --record-id RECORD --file-token FILE_TOKEN --output ./private/run-image.png --as user
```

扩展名按已知文件格式选择，读图前确认文件有效。优先把该文件直接交给具备视觉能力的 Agent。只有下载结果和视觉理解分别成功才标已通过。走原生 HTTP 时，用记录查询返回的 file_token 调用下载素材；高级权限表按记录查询返回的下载参数或官方格式传入编码过的 extra。遵照 [飞书附件下载](https://open.feishu.cn/document/docs/bitable-v1/faq)。临时下载 URL 和图片不要放进公开产物或通用日志。

## 回写四个 Agent 字段

先按 [截图提案规则](screenshot-agent.md) 核对同一记录附件指纹和最新缺项。以下 JSON 仅展示已确认全部缺项时的形式，实际只提交当前有证据、仍空的列。选择字段用包含已存在选项的数组，文本字段用字符串。金额用数字。旧 v1 API 的字段协议单独核对。

```json
{"update_records":{"recExample":{"金额（agent）":28.5,"花费项目（agent）":"午餐","支付方式（agent）":"微信零钱","消费类型（agent）":["餐饮美食"]}}}
```

用 JSON 序列化结果保存至本次私有运行目录，再调用：

```text
lark-cli base +record-batch-update --base-token BASE --table-id TABLE --json @./private/repair-patch.json --as user
```

CLI 以退出码和 ok=true 识别接口成功。检查 ignored_fields，按原 record_id 读回验证；批量更新响应本身不证明记录存在或字段已正确保存。正式写入权限和字段类型以实际空列更新与读回验收。单条串行，重试沿用原记录。

## 持久运行与 Coze

桌面宿主核对实际后台任务可执行、电脑在线和休眠行为。云端宿主核对任务实际可读取持久配置并获取短期授权，下载后的文件可交给同一推理模型。仅用系统定时器调用 CLI 不能完成读图推理。

Coze 可先验证桌面项目的 [官方本地目录连接](https://docs.coze.cn/local-project)，在选定项目中 @ 云端 Agent，检查能否执行已授权的本机 CLI、下载图片并让 Coze 模型看见图片。电脑和连接服务需要在线。也可采用真实云端执行环境，或已部署的 [HTTP MCP](https://docs.coze.cn/mcp) / API 桥接。桥接限于本人账本 schema、限定范围的读记录、下载指定记录的附件、更新该记录的空白 Agent 列和读回；这套 Skill 提供接入方案，运行依赖实际部署与授权。扣子作为入口且由本地 Agent 推理时，费用依实际推理端。各宿主以当前套餐、视觉能力和任务实测为准。ZCode、WorkBuddy 可使用其当前技能导入入口。
