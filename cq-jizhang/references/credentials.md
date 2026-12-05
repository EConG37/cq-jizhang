# 手机快捷指令参数与上传

| 参数 | 来源 | 用途 |
|---|---|---|
| App ID、App Secret | 自建应用的「凭证与基础信息」 | 填入各自的「☑️在此处粘贴替换」动作，Secret 由用户本人填写 |
| app_token | 本人副本链接 /base/ 后的值 | 作为上传素材的 parent_node，同时用于拼新增记录 API |
| table_id | 本人目标数据表链接的 table= 值 | 用于拼新增记录 API |
| 记录接口 URL | 本人 app_token 与 table_id | 填入记录接口标记，地址格式见下文 |
| tenant_access_token | 快捷指令运行时的成功鉴权响应 | 放入两次请求的 Authorization: Bearer |

新增记录地址：`https://open.feishu.cn/open-apis/bitable/v1/apps/副本app_token/tables/副本table_id/records`。wiki 链接需先定位实际 Base 和目标表。第三处记录接口标记用 API 地址；上传动作可由它提取 app_token。如当前版本另有 parent_node 标记，也填同一个 app_token。

## 手机执行顺序

没有可复用的快捷指令时，新建「截屏记账」。用三个「文本」和「设定变量」保存 App ID、App Secret 和新增记录 URL。先添加「截屏」，可用「转换图像」转 PNG，再「设定名称」为 receipt.png；用「获取文件的详细信息」取同一文件变量的文件大小（字节）。添加「获取 URL 内容」POST 到 https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal，用 JSON 字段 app_id 和 app_secret 引用用户本机变量。用「获取词典值」取 code 和 tenant_access_token，仅成功且令牌非空时继续。下方两个 URL 请求均引用该令牌。HTTP 失败仅显示脱敏错误，状态未知先查表。

用手机在不显示凭据的画面运行，按系统提示允许截图和网络访问。

1. 取得截屏图片并保留为图片文件变量，使用自建应用身份鉴权。本人副本右上角「・・・」→「添加文档应用」授予应用编辑权限。
2. 用「获取 URL 内容」POST 请求 `https://open.feishu.cn/open-apis/drive/v1/medias/upload_all`，正文类型选「表单」。按平台要求设置应用的素材上传权限和发布状态。表单内容如下。

| 键 | 类型 | 值 |
|---|---|---|
| file_name | 文本 | 截图真实文件名，建议包含实际文件扩展名 |
| parent_type | 文本 | `bitable_image` |
| parent_node | 文本 | 本人副本的 app_token 变量 |
| size | 文本或数字 | 截图文件的实际字节数，按表单提交 |
| file | 文件 | 本次原始截图文件变量 |

3. 检查飞书响应 code=0，从 data 取出 file_token。只有取得有效 file_token 才执行新增。带相同身份请求记录接口，正文类型选 JSON。快捷指令编辑器中，「附件」值用「列表」类型，即 JSON 数组。单张图仍用一个数组元素，元素为含 file_token 文本键的词典。收支字段类型按真实 schema，以下示例是旧版 v1 单选的值形状。

```json
{
  "fields": {
    "附件": [{"file_token": "前一步返回的file_token变量"}],
    "收支类型": "支出"
  }
}
```

值用本人副本的真实列名，有的副本叫「图片」。当前截图版的「消费时间」已设新增时取记录创建时间。若副本没有可用的日期默认值，按实际日期类型传入当前时间（v1 日期用毫秒时间戳）。若模板已有默认支出，按已验证配置处理。额外的必填字段按副本 schema 填写。截图快捷指令使用图片附件字段。安装旧文本版时，先切到当前无凭据截图版或按上述动作修改，再用播放标验收。查到附件是上传环节成功，另需记录接口返回成功并确认附件落在本人表格里。

## Agent 的独立授权

手机应用凭据和 CLI 用户授权各自验证。Agent 读图需读记录与下载附件权限，写回另需编辑对应 Agent 列。开通权限后按飞书要求发布并复核文档授权。部分高级权限表格需要附件下载 extra 参数，优先用 [CLI 专用命令](agent-cli.md)。Secret、访问令牌和临时下载地址仅保存在本人安全环境，不发到对话、不放入持久账本状态。

[飞书应用鉴权](https://open.feishu.cn/document/server-docs/authentication-management/access-token/tenant_access_token_internal) · [上传素材](https://open.feishu.cn/document/server-docs/docs/drive-v1/media/upload_all) · [附件上传与下载](https://open.feishu.cn/document/docs/bitable-v1/faq)
