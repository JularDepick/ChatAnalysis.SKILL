# 原始输入格式检测与适配器

> 基线日期: 2026-12-17。本文只负责 Phase 0.1 的原始输入探测与 Phase 1 适配器的映射依据。**唯一的标准输入契约是 [input_format.md](input_format.md) 定义的 `chat-analysis.input.v1`**;适配器的输出只能是 `.output/normalized/normalized.jsonl`。本文不定义第二套消息模型,冲突时以 input_format.md 为准。

## 单一输出契约

- 原始输入格式不限,用户不需要预先转换。Agent 在 Phase 0 探测容器与结构,在 Phase 1 编写适配器,把选定的单个会话规范化为 `.output/normalized/normalized.jsonl`。
- 每个适配器声明 `id`、`version`、`container`、`signature`、`timestamp_unit`、`timezone_mode`、`capabilities`、`sample_requirements`;它只负责把原始结构映射到 [input_format.md](input_format.md) 的字段,统计、报告与渲染只消费标准文件。
- 适配器的输出必须按 [input_format.md](input_format.md) 的规则校验:使用 SKILL 的 Agent 按 [validation_examples.md](validation_examples.md) 的样例自行编写并运行校验;转换报告写到 `.output/normalized/conversion_report.json`。
- 三种常见输入格式的探测、映射、时间处理与参考 Python 程序见 [JSON 转换指南](input_conversion_json.md)、[Excel 与 CSV 转换指南](input_conversion_excel.md)、[纯文本转换指南](input_conversion_text.md)。参考程序只是 Markdown 代码块;Agent 按实际数据改写并写入 `.output/scripts/`。

## 容器优先的检测流程

先识别容器与目录布局,再识别内部结构,不要只按“单文件 = 文本、目录 = JSONL”分类。

1. **归档**: 检查 ZIP 魔数 `PK\x03\x04`,只读列出目录。ZIP 只能解压到 `.output/.cache/` 的专用目录;限制条目数、总大小与压缩比,拒绝加密归档、绝对路径与 `..` 条目。
2. **目录布局**: `channels.json` + `users.json` + 按日期 JSON 目录 → Slack 导出;`manifest.json` + `chunks/*.jsonl` → QCE 分块 JSONL;含 `messages/` 与 `messages.csv` 的目录 → Discord 数据包(待真实样本验证)。
3. **JSON 顶层键**: 同时有 `metadata` `chatInfo` `statistics` `messages` → QCE 单文件 JSON;有 `chats` 且消息含 `date_unixtime` → Telegram Desktop JSON;有 `conversations` → ChatGPT 类 AI 对话导出(待验证)。
4. **JSONL**: 读取首行键与值类型,不要假定每行都是统一的顶层消息;QCE chunk 的字段见下文。
5. **CSV**: 用 `csv` 模块读取表头与方言,不要按行切分。Discord 数据包字段未核实前不得凭猜测实现。
6. **文本**: 对多种日期头、发送者前缀与 QCE v6 多行 TXT 做评分。没有匹配时不得用 `max(scores)` 的默认结果冒充检测成功。

每个检测结果必须包含: `adapter_id`、置信度(0-1)、命中证据(例如命中的键、表头、正则行号)、候选列表。置信度低或并列时向用户列出前 2-3 个候选并要求确认。

建议的适配器优先级: QCE v6(单文件 JSON、chunked JSONL、TXT) → Slack 导出 → Telegram Desktop JSON / WhatsApp 文本增强 → ChatGPT/Claude 导出 → Discord 数据包(先取得真实样本) → Matrix 已解密导出、Agent transcript(实验性)。微信数据库提取与解密不在支持范围,只接受用户已合法导出的数据。

## QCE v6

- 单文件 JSON 顶层键: `metadata` `chatInfo` `statistics` `messages`,可选 `avatars` `exportOptions`;`messages` 是数组。
- 消息字段: `id` `seq` `timestamp`(毫秒整数) `time`(本地化时间串) `sender` `type` `content` `recalled` `system`,可选 `rawMessage`。
- `sender` 含 `uid`、可选 `uin` `name` `nickname` `groupCard` `remark` `title`;`uin` 可为空,不能把 QQ 号当作必有稳定 ID。映射时优先 `uid` 再 `uin`,只有显示名时使用 `derived-name:<hash>`。
- `content` 含 `text` `html` `elements[]` `resources[]` `mentions[]`;回复、@、转发位于 `content.elements[]` 的 `reply` `forward` 等元素中,不是顶层 `type`。元素内具体字段名以真实样本为准。
- `resources[]` 含 `type` `filename` `size` `url` `localPath` `width` `height` `duration`;媒体定位以 `localPath` 为主,保留 `url` 仅作溯源,不要直接当本地路径。`duration` 的单位须按真实导出确认后再写 `duration_ms`。
- 分块模式: 读取 `manifest.json` 的 `chunked.chunks[]`(`fileName` `relativePath` `start` `end` `count` `bytes` `startTsMs` `endTsMs`),按清单顺序读取 `chunks/*.jsonl`,核对 count/bytes/总数并按 `id` 去重。不要递归加载所有 `*.jsonl` 而忽略 manifest。
- QCE v6 TXT 是多行格式: `发送者:` `时间:` `内容:`,可选 `[序号]` `类型:` `资源:` `提及:` `回复:`;不是单行 `发送者: 内容`。参考解析见 [纯文本转换指南](input_conversion_text.md)。
- 导出可能只覆盖客户端已同步的记录;漫游导出还可能带“结果可能不完整”标记。不能由文件存在推断完整,在 `completeness` 中如实记录。

## Telegram Desktop JSON

- 顶层含 `chats` 等集合,消息位于每个聊天对象的 `messages` 数组;`personal_information` 可能含电话号码等 PII,不要送入模型或复制到公开产物。
- `date_unixtime` 是字符串形式的 Unix 秒;`date` 是本地时间渲染串,不应作为唯一时间依据。
- `text` 可以是字符串或富文本对象数组;服务消息为 `type: "service"` 与 `action`;回复字段有 `reply_to_message_id`;转发字段有 `forwarded_from` `forwarded_from_id` 等。
- `from_id` 是稳定发送者 ID,`from` 是显示名。媒体相关字段有 `media_type` `file` `photo` `file_name` `file_size` `width` `height` `duration`;`duration` 单位需按样本确认。

## Slack 导出

- 导出 ZIP 或目录含 `channels.json` `users.json`,以及按频道或私信分文件夹、按日期拆分的 JSON;需要把用户与频道 ID 映射为显示名。
- 消息字段: `type` `user` `text` `ts`(带小数秒的 Unix 时间字符串,用 `Decimal` 保留精度);子类型包括 `bot_message` `message_changed` `message_deleted` `channel_join` 等;`reactions` 为数组。线程消息在 JSON 中可区分,TXT 导出不区分。
- 时间统计统一使用标准字段 `timestamp_ms` 与 `report_timezone`;Slack `ts` 的小数秒不能截断为整数秒。

## WhatsApp 与微信

- WhatsApp 文本导出的日期格式受区域设置影响,可能缺时区;同一文件内可能乱序。必须提供 `--date-order dmy|mdy` 或让用户确认,并按解析后的时间排序。系统消息 author 可为空,附件占位包括 `<Media omitted>` 与 `<attached: ...>` 等。
- 微信生态的数据库提取工具存在合规与维护风险;本 SKILL 不内置数据库提取或解密。只接受用户已合法导出的文本或其他明确格式,不把微信 4.x 的加密 SQLCipher 分片库当作可直接分析的输入。

## AI 对话与实验性格式

- ChatGPT 导出 ZIP 含 `index.html` 与 JSON 对话数据;Claude 导出可能拆成多个 ZIP,同名文件可能互相覆盖。二者应作为独立的“AI 对话”模式,先以真实样例验证字段;不要把即时通讯的线性 `sender/time` 模型直接套用。若无法映射为单会话线性消息,先向用户说明限制。
- Matrix 只接受用户提供的已解密事件;`m.room.encrypted` 不可直接分析。
- Claude Code、Codex 等 Agent 内部 transcript 属于会变化的内部格式;只宜作为实验性适配器,优先使用官方稳定导出接口。

## 时间、编码与字段映射

- 所有时间统一为 UTC 毫秒写 `timestamp_ms`,并写等价的 `timestamp_utc`;另存 `source_offset_minutes` 与 `source_timezone`。小时/星期/日期统计按 `report_timezone` 计算,不能使用运行机器的本地时区。
- 时间戳单位由适配器声明: 10 位整数通常为秒,13 位为毫秒,16 位为微秒;字符串尝试十进制秒或 ISO 8601。QCE 的 `timestamp` 为毫秒整数;Telegram 的 `date_unixtime` 是字符串形式的 Unix 秒;Slack 的 `ts` 是带小数秒的字符串,用 `Decimal` 保留精度。
- 无法解析时间时保留 `timestamp_raw` 并加 `timestamp_invalid`,不要静默置 null;源中无时间加 `timestamp_missing`。数量进入转换报告。
- 文本读取先检测 BOM(`utf-8-sig`、`utf-16`),再尝试 UTF-8 与 GB18030;失败时报告文件与字节偏移,不要用 `errors='ignore'` 静默丢字。CSV 使用标准库 `csv` 解析。
- 发送者、别名、消息 ID、重复与排序规则统一按 [input_format.md](input_format.md) 第 5、6 节执行。适配器不得自行另造 ID 规则或排序规则。

## 完整性与内存

- 对大文件与分块文件按 manifest 或索引流式读取,记录每个来源的解析前后计数、去重数、无效时间数与缺失资源数。
- 在 header 的 `sources[]` 中记录 `path` `adapter` `sha256` `bytes` `record_count` `used_count`;在 `counts` 中记录 `messages_total` `messages_with_valid_time` `duplicates_removed` `messages_excluded`;在 `completeness` 中记录 `status` 与 `notes`。详细逐文件对账写入转换报告。
- 导出文件存在不等于完整。QCE 等导出可能只覆盖客户端已同步的记录;报告必须说明完整性限制,无法验证时写“未验证完整性”,`completeness.status` 用 `unknown`。
- 原始数据只读保存在 `data/`;标准文件与转换报告写入 `.output/normalized/`。所有写入路径必须相对工作目录且位于工作目录内。
