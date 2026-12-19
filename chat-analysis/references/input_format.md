# 标准输入格式 chat-analysis.input.v1

> 基线日期: 2026-12-17。本文是 ChatAnalysis.SKILL 唯一的规范化输入契约。原始聊天导出格式不限,由使用 SKILL 的 Agent 负责探测与转换;下游统计、报告与渲染只消费本文定义的标准格式,不得直接读取原始聊天文件。

## 1. 单一契约与文件位置

- 格式名称: **chat-analysis.input**,当前版本 **v1**,标识符为 `chat-analysis.input.v1`。
- 标准文件: `.output/normalized/normalized.jsonl`。转换报告写到同目录的 `conversion_report.json`,报告不是标准输入的一部分。
- 原始数据继续只读保存在 `data/`。Agent 在 Phase 0 探测原始输入,在 Phase 1 生成标准文件;用户不需要预先转换,也不应被要求自行编写转换器。
- 如果用户直接提供了符合本格式的文件,校验通过后可以直接使用,无需再次转换。
- 统计、报告、渲染与增量分析只从 `normalized.jsonl` 取消息。任何脚本都不得在统计阶段重新解析平台原始结构。
- `normalized.jsonl` 是内部中间产物,含原始显示名与原始标识,不属于交付物。对外报告、统计与文件名的脱敏按 [security.md](security.md) 执行。
- 本标准取代 [data_adapters.md](data_adapters.md) 早期草案中的消息模型;库内只存在这一套标准输入契约。

## 2. 文件、编码与每行结构

- 单个 UTF-8 文件,不带 BOM,使用 LF 换行,不出现 CR。文件末尾建议有且仅有一个换行。
- JSON Lines: 每行是一个独立的 JSON 对象,不允许注释、尾随逗号或跨行对象;除末尾换行外不允许空行。
- 第 1 行必须是 `header` 记录,之后全部是 `message` 记录。`header` 只出现一次,`message` 可以为 0 条但通常至少 1 条。
- 每个对象都有 `record_type` 字段,取值只能是 `"header"` 或 `"message"`。
- 文件按行流式读写;大文件不得为了校验而一次性载入全部消息。
- 标准文件只描述一个会话。来源导出含多个会话时,只转换任务选定的会话,其余会话在转换报告中说明。

## 3. header 记录

### 3.1 header 字段表

| 字段 | 类型 | 必需 | 说明 |
|:---:|:---:|:---:|:---:|
| `record_type` | string, 固定 `"header"` | 是 | 记录类型 |
| `schema_version` | string, 固定 `"chat-analysis.input.v1"` | 是 | 格式与主版本 |
| `conversation` | object | 是 | 会话信息,见 3.2 |
| `report_timezone` | string, IANA 时区名 | 是 | 日期、星期、小时等人类可读统计的目标时区 |
| `report_timezone_status` | enum: `user_confirmed` `metadata` `assumed` | 是 | 目标时区来源;`assumed` 必须在报告中说明 |
| `source_timezone` | string, IANA 时区名 或 null | 否 | 原始导出时间的本地时区,已知时填写 |
| `source_timezone_status` | enum: `metadata` `user_confirmed` `assumed` `unknown` | 否 | 源时区来源;默认 `unknown` |
| `senders` | array of Sender | 是 | 发送者目录,可以为 `[]` |
| `counts` | object | 是 | 记录数对账,见 3.3 |
| `sources` | array of Source, 至少 1 项 | 是 | 来源与解析指纹,见 3.4 |
| `completeness` | object | 是 | 完整性声明,见 3.5 |
| `extensions` | object | 否 | 仅允许 `x-` 前缀的扩展键 |

### 3.2 conversation

| 字段 | 类型 | 必需 | 说明 |
|:---:|:---:|:---:|:---:|
| `id` | string, 非空 | 是 | 会话稳定标识,例如 `conv:qce:123456` 或 `conv:derived:<hash>` |
| `mode` | enum: `private` `group` `unknown` | 是 | 私聊、群聊或未确认 |
| `platform` | string, 小写 slug 或 `"unknown"` | 是 | 原始平台或容器,例如 `qq` `wechat` `telegram` `slack` `discord` `whatsapp` `xlsx` `csv` `txt` |
| `title` | string 或 null | 否 | 会话标题,没有则为 null 或省略 |
| `extensions` | object | 否 | 仅 `x-` 前缀 |

`conversation.id` 优先使用平台稳定会话 ID,命名空间化;没有时用适配器名、标题与发送者集合的确定性哈希生成。同一次任务的所有批次必须使用同一个 `conversation.id`。不得把两个会话的消息写入同一个标准文件。

### 3.3 counts

| 字段 | 类型 | 必需 | 说明 |
|:---:|:---:|:---:|:---:|
| `messages_total` | integer ≥ 0 | 是 | 文件内 `message` 记录总数,必须等于实际行数 |
| `messages_with_valid_time` | integer, 0 到 `messages_total` | 是 | `timestamp_ms` 非 null 的消息数 |
| `duplicates_removed` | integer ≥ 0 | 是 | 按 6.4 去重规则删除的原始记录数 |
| `messages_excluded` | integer ≥ 0 | 是 | 因损坏、不属于所选会话等原因未写入标准文件的原始记录数 |

### 3.4 Sender

| 字段 | 类型 | 必需 | 说明 |
|:---:|:---:|:---:|:---:|
| `id` | string, 匹配 `^[a-z][a-z0-9_.-]*:\S+$` | 是 | 命名空间化的发送者 ID,全文件唯一 |
| `display_name` | string 或 null | 是 | 最后一次观察到的显示名;缺失用 null |
| `aliases` | array of string | 否 | 其他观察到的显示名,按首次出现顺序;默认 `[]` |
| `is_bot` | boolean 或 null | 否 | 来源明确标记时为 boolean;未知为 null 或省略 |
| `identity_stability` | enum: `stable` `pseudonymous` `display_name_only` `unknown` | 否 | ID 的稳定性等级;默认 `unknown` |
| `extensions` | object | 否 | 仅 `x-` 前缀 |

### 3.5 Source

| 字段 | 类型 | 必需 | 说明 |
|:---:|:---:|:---:|:---:|
| `path` | string, 相对路径 | 是 | 相对工作目录的原始文件路径,使用正斜杠 |
| `adapter` | string, 小写 slug | 是 | 实际使用的适配器 ID,例如 `qce-json-v6` `telegram-json` `xlsx-generic` `txt-generic` |
| `adapter_version` | string 或 null | 否 | 适配器版本 |
| `sha256` | string, 64 位小写十六进制 或 null | 否 | 原始文件字节的 SHA-256 |
| `bytes` | integer ≥ 0 或 null | 否 | 原始文件字节数 |
| `record_count` | integer ≥ 0 或 null | 否 | 原始候选中被检查的消息记录数 |
| `used_count` | integer ≥ 0 或 null | 否 | 该来源贡献到标准文件的记录数 |
| `extensions` | object | 否 | 仅 `x-` 前缀 |

### 3.6 completeness

| 字段 | 类型 | 必需 | 说明 |
|:---:|:---:|:---:|:---:|
| `status` | enum: `verified` `partial` `unknown` | 是 | `verified` 仅用于已与 manifest、计数或索引对账且无未解释缺口;`partial` 表示已知缺口;`unknown` 表示无法验证 |
| `notes` | array of string | 否 | 缺口、假设与不可验证原因的简短说明;默认 `[]` |

导出文件存在不等于导出完整。无法验证时 `status` 必须为 `unknown`,并在报告中写“未验证完整性”。不得用 `verified` 修饰未核对的数据。

## 4. message 记录

### 4.1 必需字段

| 字段 | 类型 | 说明 |
|:---:|:---:|:---:|
| `record_type` | string, 固定 `"message"` | 记录类型 |
| `message_id` | string, 非空、不含空白、最长 512 字符 | 文件内唯一;生成规则见第 5 节 |
| `id_origin` | enum: `source` `derived` | 消息 ID 来自源标识还是确定性派生 |
| `sender_id` | string 或 null | 必须引用 header `senders[].id`;系统或撤回消息可为 null |
| `timestamp_ms` | integer 或 null | UTC Unix 毫秒;无法解析或缺失时为 null |
| `timestamp_utc` | string 或 null | UTC RFC 3339,以 `Z` 结尾,小数秒最多 6 位;与 `timestamp_ms` 同时为 null 或同时非 null 且表示同一时刻 |
| `kind` | enum, 见 4.2 | 规范化消息主类型 |
| `text` | string | 规范化纯文本;没有文本时为 `""`,不得为 null |
| `source_seq` | integer ≥ 0 | 原始顺序号,全文件唯一;用于同时间戳的稳定排序 |

### 4.2 kind 枚举

| 值 | 含义 |
|:---:|:---:|
| `text` | 以可读文本为主体,无媒体附件 |
| `image` | 以图片为主体 |
| `video` | 以视频为主体 |
| `audio` | 以语音或音频为主体 |
| `file` | 以文件附件为主体 |
| `sticker` | 以表情或贴纸为主体 |
| `location` | 位置消息 |
| `card` | 链接、分享或富卡片 |
| `system` | 平台系统事件,例如加入、退群、改名、公告 |
| `recall` | 撤回或删除提示 |
| `other` | 已识别但不在上述枚举中的类型 |
| `unknown` | 无法分类 |

转换器按以下优先级确定 `kind`: 平台明确的 `system` 或 `recall` > 平台明确的主类型(`card`、`location`、`sticker`、媒体) > `media[0].kind` 对应的媒体类型 > 非空 `text` 的 `text` > `other` 或 `unknown`。带文字说明的媒体消息仍归媒体类型,说明保存在 `text`;文本消息统计可另按 `text` 非空计算,不得改写 `kind`。链接预览的缩略图不是主体媒体,不得据此把 `card` 改成 `image`。

### 4.3 可选字段

| 字段 | 类型 | 说明 |
|:---:|:---:|:---:|
| `source_message_id` | string 或 null | 源消息 ID 原值;`id_origin` 为 `source` 时非 null,为 `derived` 时为 null |
| `timestamp_raw` | string 或 null | 原始时间字符串;`timestamp_ms` 为 null 且源中存在时间时保留原值 |
| `timestamp_precision` | enum: `millisecond` `second` `minute` `hour` `day` `unknown` | 源时间精度;默认 `unknown` |
| `source_offset_minutes` | integer, -840 到 840,或 null | 该消息在源时区的 UTC 偏移分钟数,例如 `480` |
| `reply_to_id` | string 或 null | 已解析目标的 `message_id`,必须存在于本文件 |
| `reply_to_raw` | string 或 null | 源回复目标 ID 原值;目标不在导出中时保留 |
| `forwarded_from` | object 或 null | 转发来源,见 4.5 |
| `system_action` | string, `^[a-z][a-z0-9_]*$` 或 null | 系统事件短码,例如 `member_join` `member_leave` `topic_change` `name_change` `message_recalled` `call` `other` |
| `media` | array of Media | 附件与资源,见 4.4;默认 `[]` |
| `mentions` | array of string | 被 @ 的 `senders[].id`;默认 `[]` |
| `rich_text` | array of Span | 富文本片段,见 4.6;缺省表示仅有纯文本 |
| `reactions` | array of Reaction | 表情回应,见 4.7;默认 `[]` |
| `edited_at_ms` | integer 或 null | 编辑时刻的 UTC 毫秒 |
| `deleted` | boolean | 源是否标记已删除或撤回;默认 `false` |
| `quality_flags` | array of enum, 见 4.8 | 数据质量标记;默认 `[]` |
| `source_ref` | object 或 null | `{"path": "data/chat.json", "locator": "messages[12]"}`;path 相对工作目录 |
| `extensions` | object | 仅 `x-` 前缀 |

### 4.4 Media

| 字段 | 类型 | 必需 | 说明 |
|:---:|:---:|:---:|:---:|
| `kind` | enum: `image` `video` `audio` `file` `sticker` `other` | 是 | 资源类型 |
| `path` | string, 相对路径,或 null | 否 | 相对工作目录的本地路径,使用正斜杠;禁止绝对路径、盘符与 `..` |
| `url` | string, http 或 https,或 null | 否 | 仅作溯源;不得自动访问或下载 |
| `filename` | string 或 null | 否 | 原始文件名 |
| `mime` | string 或 null | 否 | 例如 `image/jpeg` |
| `bytes` | integer ≥ 0 或 null | 否 | 文件字节数 |
| `width` | integer ≥ 1 或 null | 否 | 像素宽 |
| `height` | integer ≥ 1 或 null | 否 | 像素高 |
| `duration_ms` | integer ≥ 0 或 null | 否 | 音视频时长毫秒 |
| `sha256` | string, 64 位小写十六进制 或 null | 否 | 文件内容哈希 |
| `availability` | enum: `present` `missing` `external` `unknown` | 否 | `present` 表示本地文件已验证存在;`external` 表示仅有外部 URL;`missing` 表示源引用但本地缺失;默认 `unknown` |
| `extensions` | object | 否 | 仅 `x-` 前缀 |

`media[]` 按主次排序,首个元素是主体附件。`path` 指向的本地文件必须位于工作目录内;若文件不存在,仍保留条目并设 `availability: "missing"`,不得静默删除。渲染时按 [security.md](security.md) 的白名单映射复制到形式目录的 `resources/`。

### 4.5 回复、转发与系统消息

- 回复是关系而不是 `kind`。有显式回复目标时写 `reply_to_raw`;目标在本文件内时写 `reply_to_id` 并指向其 `message_id`。目标不在导出中时 `reply_to_id` 为 null,`quality_flags` 必须含 `reply_target_missing`。仅有引用文本而无目标 ID 时不得编造 `reply_to_id`。
- 转发用 `forwarded_from` 表示。对象字段为 `display_name`(string 或 null)、`sender_id`(string 或 null)、`conversation_id`(string 或 null)、`message_id`(string 或 null)。四个字段都为 null 时 `quality_flags` 必须含 `forward_origin_unknown`。转发消息的 `kind` 仍描述其正文或媒体类型。
- 系统消息 `kind: "system"`,`text` 写事件描述,`sender_id` 为触发者或 null。`recall` 表示撤回或删除提示,`deleted` 可为 true。系统与撤回消息不进入文本词频与人格分析;它们计入 `N_all`/`total_messages`,但不属于 `N_V`/`valid_messages`,因此不计入 `basic.senders`、`message_types`、`user_stats` 或任何下游分析总体。

### 4.6 rich_text Span

`rich_text` 是可选的展示层结构,不参与统计。每项字段: `type`(enum: `plain` `bold` `italic` `strike` `code` `link` `mention` `spoiler` `other`)、`text`(string,必需)、`href`(string 或 null,用于 link)、`sender_id`(string 或 null,用于 mention)。当 `rich_text` 存在时,所有片段 `text` 的拼接必须与 `text` 完全相等。无法可靠还原样式时省略 `rich_text`,并在转换报告中说明。

### 4.7 Reaction

每项字段: `emoji`(string,非空)、`count`(integer ≥ 1)、`senders`(array of `senders[].id`,可选)。缺少逐人明细时只写 `emoji` 与 `count`。

### 4.8 quality_flags 枚举

| 值 | 含义 |
|:---:|:---:|
| `timestamp_missing` | 源没有时间;`timestamp_raw` 为 null |
| `timestamp_invalid` | 源有时间文本但无法解析;保留 `timestamp_raw` |
| `sender_missing` | 发送者无法识别 |
| `media_missing` | 引用的本地媒体缺失 |
| `media_external` | 仅有外部 URL,未取得本地文件 |
| `reply_target_missing` | 有回复目标原值,但目标消息不在本文件 |
| `forward_origin_unknown` | 已识别为转发,但来源字段全为空 |
| `text_lossy` | 文本经过有损转换,例如富文本样式、表情图片或引用被压平 |
| `content_truncated` | 源导出已截断内容 |
| `duplicate_conflict` | 同一消息 ID 出现内容不一致的重复记录,保留了其中一条 |
| `other_loss` | 其他已记录的转换损失 |

约束: `timestamp_ms` 为 null 时 `quality_flags` 必须含 `timestamp_missing` 或 `timestamp_invalid`;前者要求 `timestamp_raw` 为 null,后者要求 `timestamp_raw` 非 null。`sender_id` 为 null 且 `kind` 不属于 `system` `recall` `unknown` 时必须含 `sender_missing`。`kind: "text"` 时 `text` 去除空白后不得为空。

## 5. 稳定消息 ID 与发送者标识

### 5.1 message_id

- 源提供稳定且唯一的消息 ID 时: `message_id = "<namespace>:" + source_id`,`id_origin: "source"`,`source_message_id` 保存原值。namespace 使用适配器短名,例如 `qce:12345` `telegram:123456:78` `slack:1355517523.000005`。必须符合 `^\S+$`,建议只使用 ASCII 字母、数字与 `._:-`。
- 源没有消息 ID 时: `id_origin: "derived"`,`source_message_id: null`,按下式生成:

  `derived:<sha256(json.dumps([conversation_id, timestamp_ms, sender_id, kind, text, occurrence], ensure_ascii=False, separators=(",", ":")))[:24]>`

  `occurrence` 是源顺序中此前具有相同五元组的消息数,从 0 开始。这样同一秒同一人连发两条相同文本仍会得到两个不同 ID;源顺序变化前,重复运行得到相同结果。
- `message_id` 全文件唯一。不得用数组下标、行号或随机数作为唯一 ID。源 ID 冲突且内容不一致时保留先出现的一条,加 `duplicate_conflict`,并在转换报告记录两条来源。
- 回复引用与证据回查只使用 `message_id`。报告中的引文必须能通过它回到标准记录。

### 5.2 sender_id 与别名

- 优先使用源内的稳定发送者 ID,命名空间化为 `<namespace>:<source_id>`,例如 `qce:uin:123456` `telegram:user:123` `slack:U123` `discord:123` `matrix:@alice:example.org`。没有稳定 ID 时生成 `derived-name:<sha256(conversation_id + "\x00" + display_name)[:16]>`,并设 `identity_stability: "display_name_only"`。
- 同一 `sender.id` 的显示名变化时,把旧名加入 `aliases`,`display_name` 取最后观察到的名字;不得因改名拆分发送者。不同 ID 即使同名也必须是不同发送者,展示时可用 `显示名(sender_id 后 4 位)` 消歧。
- `aliases` 只记录确实观察到的名字,不推断真实身份。Bot 标记来自源字段或可核实证据,未知时 `is_bot` 为 null。
- 平台把系统事件归属于某用户时可填该用户 ID;没有人类作者时 `sender_id` 为 null。

## 6. 时间、文本、缺失、重复、排序

### 6.1 时间与时区

- `timestamp_ms` 与 `timestamp_utc` 表示同一 UTC 时刻,必须成对出现。转换器用源时区或逐条偏移把源时间换算到 UTC,不得把无时区的本地时间直接当 UTC。
- `source_offset_minutes` 记录该消息在源时区的偏移;跨夏令时变化时逐条写实际偏移。`source_timezone` 用 IANA 名保存源时区;缺失时询问用户或明确标记 `assumed`,不得使用运行机器的本地时区。
- `report_timezone` 是下游计算日期、星期、小时的唯一时区;用标准库 `zoneinfo` 计算,不得用服务器本地时区。夏令时回拨产生歧义时取较早偏移(fold=0)并在转换报告说明;春季不存在的本地时间不得静默修正为相邻时刻,应标 `timestamp_invalid`。
- `timestamp_precision` 保留源精度。只有分钟精度的消息其秒为 0,时间分布结论需说明该限制。无法解析的时间保留 `timestamp_raw`,时间置 null 并加 `timestamp_invalid`;无时间加 `timestamp_missing`。这类消息仍计入总数与发送者统计,不参与时间序列与间隔计算。

### 6.2 文本与富文本

- `text` 是统计与检索的唯一文本来源。保留内部换行,统一为 `\n`;去掉末尾换行;不得去掉有意义的行首空白;不得含 NUL。
- 媒体占位符(`[图片]` `[Image]` `<Media omitted>` 等)在媒体已写入 `media` 时必须从 `text` 移除,不得污染词频。说明文字或图片说明保留在 `text`。回复只写本条正文,不拼接被引用的原文;转发只写转发内容的正文。
- 富文本保留在可选 `rich_text`;没有可靠结构时只写 `text`,并在转换报告说明样式损失。表情图片若无法转成 Unicode,以短代码或占位记录并在报告说明,不得伪造 Unicode 表情。
- 系统消息的 `text` 写事件描述;若平台只给类型码,可用适配器内固定的中文短句,并在转换报告列出映射。

### 6.3 缺失值

- 必需字段不得省略。可选标量缺失时写 `null` 或省略;可选数组缺失时写 `[]` 或省略。空字符串只用于确实没有文本的 `text`。不得用 `"unknown"` `"N/A"` `0` `-1` 等伪值填充缺失的时间、发送者或 ID。
- 源中不存在的字段不得猜测。推断得到的字段必须在转换报告的 `assumptions` 中说明。

### 6.4 重复与排除

- 同一来源内 `source_message_id` 相同的记录视为同一条消息:保留信息更完整的一条,计数写入 `duplicates_removed`。内容不一致时保留先出现的,加 `duplicate_conflict`,报告列明冲突字段。
- 没有源 ID 时不得仅因 `(timestamp_ms, sender_id, kind, text)` 相同就删除消息;合法重复发言必须保留,由 `occurrence` 区分。
- 空记录、损坏行、不属于所选会话的记录不写入标准文件,计数写入 `messages_excluded`,并在转换报告给出样例与原因。不得把损坏行当文本消息。

### 6.5 排序

- `header` 之后的消息按 `(timestamp_ms is null, timestamp_ms or 0, source_seq, message_id)` 升序排列。无时间的消息排在最后,并保持 `source_seq` 顺序。
- `source_seq` 是所选会话在全部来源中展平后的原始顺序号,从 0 开始且全文件唯一。排序只改变行序,不改变 `message_id` 与 `source_seq`。
- 同一会话追加新批次时,合并后重新按上述规则排序、去重并更新 `counts` 与 `sources`,不得追加无序行。

### 6.6 单会话限制

- 一个标准文件只对应一个 `conversation.id`。不同群、不同私聊、不同频道的消息不得混入。源导出包含多会话时,由 Agent 选定任务会话(不清楚时询问用户),其余会话不转换并在报告说明。
- 同一会话的多个批次、分块或文件可以合并为一个标准文件,但必须使用同一 `conversation.id` 并遵循 6.4、6.5。

### 6.7 来源与完整性

- `sources[]` 记录每个原始文件的相对路径、适配器、哈希与原始字节数。`record_count` 与 `used_count` 用于和 `counts` 对账;转换报告给出逐文件明细。
- `completeness.status` 为 `verified` 仅当已与 manifest、分块计数、索引或导出统计核对一致且无未解释差额;有已知缺口用 `partial`;不能核对用 `unknown`。报告必须说明完整性限制,例如“导出只覆盖客户端已同步的记录”。
- 转换报告必须写入 `.output/normalized/conversion_report.json`,至少包含: `adapter`、`sources`、`raw_records`、`emitted_messages`、`duplicates_removed`、`records_excluded`、`invalid_timestamps`、`missing_senders`、`quality_flag_counts`、`assumptions`、`loss_notes`、`unparsed_samples`。它不是标准输入的一部分。

## 7. 版本化与扩展规则

- `schema_version` 只在 `header` 中出现,取值必须精确为 `chat-analysis.input.v1`。不得在同一文件混用版本。
- 破坏性变更必须发布 `chat-analysis.input.v2`: 删除或改名必需字段、改变字段语义或类型、收紧必需要求、改变排序或去重规则、改变 `message_id` 生成规则、向封闭枚举增加值。
- v1 内允许的向后兼容变更只有新增可选字段、可选对象字段或说明性文字;旧消费端必须忽略未知字段。消费端遇到未知枚举值不得静默归为 `text`,应拒绝该文件或显式降级为 `other`/`unknown` 并在报告说明。
- 扩展数据放在 `extensions` 对象内,键必须以 `x-` 开头,值可为任意 JSON。扩展不得改变标准字段的含义;若扩展成为分析必需,必须提升为主版本的新字段。
- 本标准以 [chat-analysis.input.v1.schema.json](chat-analysis.input.v1.schema.json) 提供 JSON Schema,描述字段形状。引用完整性、计数、排序、ID 唯一与重复规则等语义校验由使用 SKILL 的 Agent 按本规范自行编写,可参考 [validation_examples.md](validation_examples.md) 的样例;Schema 与校验实现应随版本一起维护。

## 8. 完整最小示例

以下三行即一个合法的最小文件,第 1 行 header,第 2 行起为 message。实际文件每行一个对象,不带格式化缩进。

```json
{"record_type":"header","schema_version":"chat-analysis.input.v1","conversation":{"id":"conv:demo","mode":"private","platform":"demo","title":"示例会话"},"report_timezone":"Asia/Shanghai","report_timezone_status":"user_confirmed","source_timezone":"Asia/Shanghai","source_timezone_status":"user_confirmed","senders":[{"id":"demo:user:1","display_name":"用户A","aliases":["阿A"],"is_bot":false,"identity_stability":"stable"},{"id":"demo:user:2","display_name":"用户B","aliases":[],"is_bot":false,"identity_stability":"stable"}],"counts":{"messages_total":2,"messages_with_valid_time":2,"duplicates_removed":0,"messages_excluded":0},"sources":[{"path":"data/demo.json","adapter":"demo-json","adapter_version":"1","sha256":null,"bytes":null,"record_count":2,"used_count":2}],"completeness":{"status":"unknown","notes":["示例数据,未验证完整性"]}}
{"record_type":"message","message_id":"demo:1001","id_origin":"source","source_message_id":"1001","sender_id":"demo:user:1","timestamp_ms":1767240000000,"timestamp_utc":"2026-01-01T04:00:00Z","timestamp_precision":"second","source_offset_minutes":480,"kind":"text","text":"你好,这是第一条消息。","source_seq":0,"source_ref":{"path":"data/demo.json","locator":"messages[0]"}}
{"record_type":"message","message_id":"demo:1002","id_origin":"source","source_message_id":"1002","sender_id":"demo:user:2","timestamp_ms":1767240005000,"timestamp_utc":"2026-01-01T04:00:05Z","timestamp_precision":"second","source_offset_minutes":480,"kind":"text","text":"你好,收到。","source_seq":1,"reply_to_id":"demo:1001","reply_to_raw":"1001","source_ref":{"path":"data/demo.json","locator":"messages[1]"}}
```

带媒体与转发的可选字段片段:

```json
{"record_type":"message","message_id":"demo:1003","id_origin":"derived","source_message_id":null,"sender_id":"demo:user:2","timestamp_ms":1767240010000,"timestamp_utc":"2026-01-01T04:00:10Z","timestamp_precision":"second","source_offset_minutes":480,"kind":"image","text":"看这张图","media":[{"kind":"image","path":"data/media/demo.png","filename":"demo.png","mime":"image/png","bytes":12345,"width":640,"height":480,"availability":"present"}],"quality_flags":[],"source_seq":2}
{"record_type":"message","message_id":"demo:1004","id_origin":"source","source_message_id":"1004","sender_id":"demo:user:1","timestamp_ms":1767240015000,"timestamp_utc":"2026-01-01T04:00:15Z","timestamp_precision":"second","kind":"text","text":"转发的内容","source_seq":3,"forwarded_from":{"display_name":null,"sender_id":null,"conversation_id":null,"message_id":null},"quality_flags":["forward_origin_unknown"]}
```

`demo:1003` 的派生 ID 仅为示意,实际值必须按 5.1 的哈希公式计算。

## 9. 校验

使用 SKILL 的 Agent 按本规范自行编写并运行校验,可参考 [validation_examples.md](validation_examples.md) 的样例代码改写。检查: UTF-8 无 BOM、无 CR、无空行、首行 header、版本精确、字段类型与枚举、ID 唯一、发送者引用、时间对一致性、时间排序、`source_seq` 唯一、回复目标存在、质量标记约束、`rich_text` 拼接、`media.path` 安全、`counts` 与实际记录一致。

校验未通过时逐项记录并修正,不得猜测或绕过。

转换指南与参考 Python 程序见 [input_conversion_json.md](input_conversion_json.md)、[input_conversion_excel.md](input_conversion_excel.md)、[input_conversion_text.md](input_conversion_text.md)。原始格式检测见 [data_adapters.md](data_adapters.md),下游统计与渲染脚本写法见 [script_writing_guide.md](script_writing_guide.md)。
