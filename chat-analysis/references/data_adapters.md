# 数据适配器与格式检测

> 基线日期: 2026-12-17。适用于 Phase 0.1 的输入检测与 Phase 1 的解析器编写。本文补充并部分替代 [script_writing_guide.md](script_writing_guide.md) 中较早的两分类检测与平台假设;冲突时以本文为准。

## 容器优先的检测流程

先识别容器与目录布局,再识别内部结构,不要只按“单文件 = 文本、目录 = JSONL”分类。

1. **归档**: 检查 ZIP 魔数 `PK\x03\x04`,只读列出目录。ZIP 只能解压到 `.output/.cache/` 的专用目录;限制条目数、总大小与压缩比,拒绝加密归档、绝对路径与 `..` 条目。
2. **目录布局**: `channels.json` + `users.json` + 按日期 JSON 目录 → Slack 导出;`manifest.json` + `chunks/*.jsonl` → QCE 分块 JSONL;含 `messages/` 与 `messages.csv` 的目录 → Discord 数据包(待真实样本验证)。
3. **JSON 顶层键**: 同时有 `metadata`、`chatInfo`、`statistics`、`messages` → QCE 单文件 JSON;有 `chats` 且消息含 `date_unixtime` → Telegram Desktop JSON;有 `conversations` → ChatGPT 类 AI 对话导出(待验证)。
4. **JSONL**: 读取首行键与值类型,不要假定每行都是统一的顶层消息;QCE chunk 的字段见下文。
5. **CSV**: 用 `csv` 模块读取表头,不要按行切分。Discord 数据包字段未核实前不得凭猜测实现。
6. **文本**: 对多种日期头、发送者前缀与 QCE v6 多行 TXT 做评分。没有匹配时不得用 `max(scores)` 的默认结果冒充检测成功。

每个检测结果必须包含: `adapter_id`、置信度(0-1)、命中证据(例如命中的键、表头、正则行号)、候选列表。置信度低或并列时向用户列出前 2-3 个候选并要求确认。

## 适配器契约

每个适配器声明: `id`、`version`、`container`、`signature`、`timestamp_unit`、`timezone_mode`、`capabilities`、`sample_requirements`。适配器只负责把原始结构映射到统一消息模型;统计、聚合、渲染使用统一模型,不得为每个平台重写。

建议的适配器优先级: QCE v6(单文件 JSON、chunked JSONL、TXT) → Slack 导出 → Telegram Desktop JSON / WhatsApp 文本增强 → ChatGPT/Claude 导出 → Discord 数据包(先取得真实样本) → Matrix 已解密导出、Agent transcript(实验性)。微信数据库提取与解密不在支持范围,只接受用户已合法导出的数据。

## 统一消息模型

建议先输出 `messages.normalized.jsonl` 或内部等价物,每条至少包含以下字段;对外报告与统计使用脱敏别名。

```json
{
  "schema_version": "chat-analysis.message.v1",
  "source_format": "qce-json-v6",
  "conversation_id": "conversation-id",
  "message_id": "source-message-id",
  "sender_id": "uin:123456",
  "sender_name": "用户A",
  "timestamp_utc": "2026-01-01T12:00:00Z",
  "timestamp_unix_ms": 1767268800000,
  "source_tz_offset_minutes": 480,
  "type": "text",
  "type_raw": "text",
  "text": "归一化纯文本",
  "reply_to_id": null,
  "forwarded_from": null,
  "media": [],
  "reactions": [],
  "edited_at": null,
  "deleted": false,
  "raw_ref": {"file": "chat.json", "path": "messages[12]"}
}
```

- `sender_id` 必须是格式内稳定标识的命名空间化值: QQ 用 `uin:` 或 `uid:`,Telegram 用 `from_id`,Slack 用 `user`,Matrix 用 MXID;WhatsApp 文本只有显示名,应生成会话内稳定别名并标注“非稳定身份”。
- 同名发送者用 `(source_id)` 消歧;显示名保留别名历史,不要因改名把同一人拆开。
- 保留 `type_raw` 与规范化 `type`;将回复、转发、系统消息、媒体等映射为稳定的统计字段,不要直接透传平台枚举。

## 时间与编码

- 所有时间统一为 UTC 毫秒或带 `Z` 的 RFC 3339 字符串,另存源时区偏移。小时/星期/日期统计必须按用户确认的目标时区计算,不能使用运行机器的本地时区。
- 时间戳单位由适配器声明: 10 位整数通常为秒,13 位为毫秒,16 位为微秒;字符串尝试十进制秒或 ISO 8601。QCE 的 `timestamp` 为毫秒整数;Telegram 的 `date_unixtime` 是字符串形式的 Unix 秒,`date` 是本地时间渲染串;Slack 的 `ts` 是带小数秒的字符串,用 `Decimal` 保留精度。
- 无法解析时间时保留原值并记录 `timestamp_error` 与数量,不要静默 `None`。
- 文本读取先检测 BOM(`utf-8-sig`、UTF-16),再尝试 UTF-8 与 GB18030;失败时报告文件与字节偏移,不要用 `errors='ignore'` 静默丢字。CSV 使用标准库 `csv` 解析。

## QCE v6

- 单文件 JSON 顶层键: `metadata`、`chatInfo`、`statistics`、`messages`,可选 `avatars`、`exportOptions`;`messages` 是数组。
- 消息字段: `id`、`seq`、`timestamp`(毫秒整数)、`time`(本地化时间串)、`sender`、`type`、`content`、`recalled`、`system`,可选 `rawMessage`。
- `sender` 含 `uid`、可选 `uin`、`name`、`nickname`、`groupCard`、`remark`、`title`;`uin` 可为空,不能把 QQ 号当作必有稳定 ID。
- `content` 含 `text`、`html`、`elements[]`、`resources[]`、`mentions[]`;回复、@、转发位于 `content.elements[]` 的 `reply`、`forward` 等元素中,不是顶层 `type`。
- `resources[]` 含 `type`、`filename`、`size`、`url`、`localPath`、`width`、`height`、`duration`;媒体定位以 `localPath` 为主,保留 `url` 仅作溯源,不要直接当本地路径。
- 分块模式: 读取 `manifest.json` 的 `chunked.chunks[]`(`fileName`、`relativePath`、`start`、`end`、`count`、`bytes`、`startTsMs`、`endTsMs`),递归读取 `chunks/*.jsonl`,核对 count/bytes/总数并按 `id` 去重。
- QCE v6 TXT 是多行格式: `发送者:`、`时间:`、`内容:`,可选 `[序号]`、`类型:`、`资源:`、`提及:`、`回复:`;不是单行 `发送者: 内容`。

## Telegram Desktop JSON

- 顶层含 `chats` 等集合,消息位于每个聊天对象的 `messages` 数组。
- `date_unixtime` 是字符串形式的 Unix 秒;`date` 是本地时间渲染串,不应作为唯一时间依据。
- `text` 可以是字符串或富文本对象数组;服务消息为 `type: "service"` 与 `action`;回复字段有 `reply_to_message_id`;转发字段有 `forwarded_from` 等。
- `personal_information` 可能含电话号码等 PII,不要送入模型或复制到公开产物。

## Slack 导出

- 导出 ZIP 或目录含 `channels.json`、`users.json`,以及按频道/私信分文件夹、按日期拆分的 JSON;需要把用户与频道 ID 映射为显示名。
- 消息字段: `type`、`user`、`text`、`ts`(带小数秒的 Unix 时间字符串);子类型包括 `bot_message`、`message_changed`、`message_deleted`、`channel_join` 等;`reactions` 为数组。线程在 JSON 中可区分,TXT 导出不区分。

## WhatsApp 与微信

- WhatsApp 文本导出的日期格式受区域设置影响,可能缺时区;同一文件内可能乱序。必须提供 `daysFirst` 或用户确认,并按解析后的时间排序。系统消息 author 可为空,附件占位包括 `<Media omitted>` 与 `<attached: ...>` 等。
- 微信生态的数据库提取工具存在合规与维护风险;本 SKILL 不内置数据库提取或解密。只接受用户已合法导出的文本或其他明确格式,不把微信 4.x 的加密 SQLCipher 分片库当作可直接分析的输入。

## AI 对话与实验性格式

- ChatGPT 导出 ZIP 含 `index.html` 与 JSON 对话数据;Claude 导出可能拆成多个 ZIP,同名文件可能互相覆盖。二者应作为独立的“AI 对话”模式,先以真实样例验证字段;不要把即时通讯的线性 `sender/time` 模型直接套用。
- Matrix 只接受用户提供的已解密事件;`m.room.encrypted` 不可直接分析。
- Claude Code、Codex 等 Agent 内部 transcript 属于会变化的内部格式;只宜作为实验性适配器,优先使用官方稳定导出接口。

## 完整性与内存

- 对大文件与分块文件按 manifest/索引流式读取,记录每个来源的解析前后计数、去重数、无效时间数与缺失资源数。
- 在 `meta` 中记录 `schema_version`、`adapter_id`、`adapter_version`、`source_sha256`、`source_timezone`、`timestamp_unit`、`message_count_raw`、`message_count_parsed`、`duplicate_count`、`invalid_count`、`is_complete`、`completeness_notes`。
- 导出文件存在不等于完整。QCE 等导出可能只覆盖客户端已同步的记录;报告必须说明完整性限制,无法验证时写“未验证完整性”。
