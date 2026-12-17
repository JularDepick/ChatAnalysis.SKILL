# JSON 输入转换指南

> 基线日期: 2026-12-17。本文面向 Phase 1 的规范化转换。输出必须符合 [input_format.md](input_format.md);原始格式探测背景见 [data_adapters.md](data_adapters.md)。参考程序只是 Markdown 代码块,不是随 SKILL 分发的可执行转换器;Agent 按真实输入改写后写到 `.output/scripts/` 并测试。

## 1. 适用范围与输入探测

本指南覆盖 `.json`、`.jsonl`、JSON 导出目录与 ZIP 中的 JSON。默认允许任何输入,用户不需要预先转换;是否可转换、如何映射由 Agent 判断。

探测顺序:

1. **只读抽样**: 查看文件大小、前 20-50 条记录或前 100 行,不要先全量载入;不要修改 `data/`。
2. **容器**: 扩展名不可信。ZIP 检查魔数 `PK\x03\x04`,只读列出目录;目录检查清单文件;单个文件看首个非空白字符是 `{` 还是 `[`。
3. **结构指纹**:
   - 顶层同时有 `metadata` `chatInfo` `statistics` `messages` → QCE v6 单文件 JSON。
   - 顶层有 `chats` 且聊天内消息含 `date_unixtime` → Telegram Desktop JSON。
   - 顶层有 `conversations` → ChatGPT 类 AI 对话导出,按独立模式处理,不要直接套即时通讯模型。
   - 目录含 `channels.json` `users.json` 且频道目录按日期放 JSON → Slack 导出。
   - `.jsonl` 每行一个 JSON 对象;可能是通用消息流,也可能是 QCE chunk 的一行。
4. **置信度与证据**: 记录命中的键、数组路径与样例行号。低置信度或两个候选并列时,向用户列出前 2-3 个候选确认;不得用 `max(scores)` 默认猜一个。
5. **选定会话**: 一个标准文件只对应一个会话。多会话导出只转换任务选中的会话,其余写入转换报告的排除计数。

`convert_json.py` 的 `--profile auto` 只识别 QCE v6、Telegram Desktop 与通用消息 JSON;其他结构请按真实样例改写映射函数。

## 2. 字段映射

### 2.1 通用 JSON 与 JSONL

| 标准字段 | 常见源字段 | 处理要点 |
|:---:|:---:|:---:|
| `message_id` | `id` `message_id` `msg_id` | 命名空间化为 `generic:<id>`;无 ID 时按 5.1 生成派生 ID |
| `sender_id` | `sender.id` `sender.uid` `sender.uin` `from` | 先取稳定 ID 再取显示名;只有名字时用 `derived-name:<hash>` |
| `timestamp` | `timestamp` `timestamp_ms` `time` `datetime` `date` `ts` | 明确单位;数字与 ISO 字符串分别处理;带偏移的保留偏移 |
| `text` | `text` `content` `message` `body` | 数组或对象内容先投影为纯文本;样式可放 `rich_text` |
| `kind` | `type` `kind` `msg_type` | 映射到 12 个 `kind` 枚举;未知值写 `unknown`,不得写 `text` |
| `reply_to_raw` | `reply_to_id` `reply_to` `reply_to_message_id` `quote_id` | 保留原值;解析成功才写 `reply_to_id` |
| `forwarded_from` | `forwarded_from` `forward_from` `forward` | 字符串来源名放 `display_name`;未知来源置全 null 并加 `forward_origin_unknown` |
| `media` | `media` `attachments` `resources` | 只记录真实附件;路径必须相对工作目录,URL 只作溯源 |

通用 JSON 没有统一契约。先看真实字段,把 `convert_json.py` 的 `adapt_generic` 与 `KIND_ALIASES` 改成实际映射;不要凭字段名猜测并批量转换。

### 2.2 QCE v6 单文件 JSON

已核实结构: 顶层 `metadata` `chatInfo` `statistics` `messages`;消息含 `id` `seq` `timestamp`(毫秒整数) `time` `sender` `type` `content` `recalled` `system`;`sender` 含 `uid` 可选 `uin` `name` `nickname` `groupCard` `remark` `title`;`content` 含 `text` `html` `elements[]` `resources[]` `mentions[]`。

| 标准字段 | QCE 来源 | 处理要点 |
|:---:|:---:|:---:|
| `message_id` | `messages[].id` | `qce:<id>`;`source_message_id` 保存原值 |
| `sender_id` | `sender.uid` 优先,否则 `sender.uin` | `qce:uid:<uid>` 或 `qce:uin:<uin>`;`uin` 可为空,不得假定 QQ 号必有 |
| `sender.display_name` | `groupCard` `name` `nickname` `remark` | 取最后观察到的名字,旧名进 `aliases` |
| `timestamp_ms` | `timestamp` | 毫秒整数;`time` 只作本地渲染参考或缺失时的后备 |
| `kind` | `recalled` `system` 或 `type`/`content.resources[]` | 回复、@、转发在 `content.elements[]`,不是顶层 `type`;含资源时以媒体为主类型 |
| `text` | `content.text` | 保留可读文本;媒体占位符如 `[图片消息]` 在媒体入 `media` 后移除 |
| `media` | `content.resources[]` | `type` → `media.kind`;`localPath` 定位本地文件,`url` 只作溯源;`size` `width` `height` 对应 `bytes` `width` `height` |
| `reply_to_raw` | `content.elements[]` 中 `type == "reply"` 的目标 ID | 元素内字段名以真实样本为准;解析后写 `reply_to_id` |
| `forwarded_from` | `content.elements[]` 中 `type == "forward"` | 来源信息不完整时全 null 并加 `forward_origin_unknown` |
| `source_ref` | 数组下标 | `messages[12]`;`source_seq` 用展平后的原始顺序 |

分块 JSONL 的 `manifest.json` 含 `chunked.chunks[]`(`fileName` `relativePath` `start` `end` `count` `bytes` `startTsMs` `endTsMs`)。按 manifest 顺序读取 `chunks/*.jsonl`,核对 `count`/`bytes` 与总数,按 `id` 去重后再合并成消息数组;参考程序未实现该流程,需按 manifest 扩写。不要递归加载所有 `*.jsonl` 而不读清单。

### 2.3 Telegram Desktop JSON

顶层 `chats` 是聊天数组,每个聊天的 `messages` 才有消息;`personal_information` 含电话号码等 PII,不要送入模型或写入产物。

| 标准字段 | Telegram 来源 | 处理要点 |
|:---:|:---:|:---:|
| `message_id` | `chats[].messages[].id` | `telegram:<chat_id>:<message_id>` 或带聊天选择;`source_message_id` 存 `id` |
| `sender_id` | `from_id` | `telegram:<from_id>`;`from` 是显示名,不能当稳定 ID |
| `timestamp_ms` | `date_unixtime` | 字符串形式的 Unix 秒,按秒解析;`date` 是本地渲染串,仅后备 |
| `kind` | `type == "service"` 或 `media_type` | 服务消息为 `system`;`action` 转 `system_action`;富文本数组投影为纯文本 |
| `text` | `text` 字符串或对象数组 | 数组按顺序拼接 `text`;链接、加粗等样式未保留时在报告说明 |
| `media` | `media_type` `file` `photo` `file_name` `file_size` `width` `height` | 只记录实际附件;`file` 路径相对导出目录 |
| `reply_to_raw` | `reply_to_message_id` | 同聊天内解析为 `reply_to_id` |
| `forwarded_from` | `forwarded_from` `forwarded_from_id` | 来源显示名与 ID 分开填;缺失时不编造 |
| `edited_at_ms` | `edited_unixtime` | Unix 秒转毫秒 |

### 2.4 Slack、ChatGPT 与其他 JSON

- **Slack 导出**: 目录或 ZIP 含 `channels.json` `users.json`,频道或私信目录下按日期拆 JSON。用 `users.json` 把 `user` 映射为显示名;`ts` 是带小数秒的字符串,用 `Decimal` 或字符串拆分保留微秒;`reactions` 是数组;`message_changed` `message_deleted` 与 `bot_message` 等 `subtype` 决定编辑、删除与 Bot 标记。参考程序不直接实现,按同一 Builder 骨架扩展。
- **ChatGPT / Claude 导出**: 属于 AI 对话而非即时通讯。ChatGPT 导出含 `conversations` 树结构;Claude 可能拆成多个 ZIP,同名文件不能互相覆盖。先以真实样本验证字段,再决定分支选择与角色映射;不要直接把线性 `sender/time` 模型套上去。本指南只要求最终仍产出 `chat-analysis.input.v1`;无法映射到单会话线性消息时先向用户说明限制。
- **Discord 数据包**: 官方字段未核实前不得凭猜测实现;先取得真实 `messages.csv` 表头与样例行。

## 3. 时间与时区

- 先声明单位: 10 位整数通常为秒,13 位为毫秒,16 位为微秒;字符串可能是 Unix 秒或 ISO 8601。QCE 的 `timestamp` 是毫秒;Telegram 的 `date_unixtime` 是字符串秒。通用 JSON 的 `--timestamp-unit auto` 只是参考启发式,真实适配器应显式声明。
- 所有时间换算为 UTC 毫秒写 `timestamp_ms`,并写等价的 UTC RFC 3339 `timestamp_utc`。不得用运行机器的本地时区。
- `source_timezone` 缺失时必须询问用户或标记 `assumed`;带偏移的 ISO 时间直接用其偏移。`source_offset_minutes` 记录该消息在源时区的实际偏移,跨夏令时逐条计算。
- `report_timezone` 由用户确认或明确标记 `assumed`,下游日期、星期、小时统计只使用它。
- 时间精度写入 `timestamp_precision`;只有分钟精度的消息不能伪造秒级精度。
- 无法解析时保留 `timestamp_raw`,`timestamp_ms` 与 `timestamp_utc` 置 null,加 `timestamp_invalid`;源中没有时间则加 `timestamp_missing`。这类消息保留在总数中,但不参与时间分布。

## 4. 消息分类、文本与关系

- `kind` 按 [input_format.md](input_format.md) 4.2 的优先级确定。QCE 的 `type: "text"` 但含 `resources[]` 时,参考程序将 `kind` 改为首个资源的类型;回复与转发是关系字段,不占 `kind`。
- `text` 只保存可读文本: 数组富文本按顺序拼接;媒体占位符在媒体入 `media` 后移除;不把 HTML 标签、JSON 结构或文件名混入词频。样式无法可靠还原时省略 `rich_text` 并在转换报告说明。
- 回复: 只保留源中的目标原值 `reply_to_raw`,目标在本文件内才写 `reply_to_id`;目标缺失加 `reply_target_missing`。转发: `forwarded_from` 四个字段都未知时置 null 并加 `forward_origin_unknown`。
- 系统消息: `kind: "system"`,写 `system_action` 短码;`sender_id` 为触发者或 null。`recalled` 或删除提示归 `recall`。系统与撤回消息不进入文本词频。
- 媒体: `path` 相对工作目录且使用正斜杠;缺失文件保留条目并设 `availability: "missing"`;只有 URL 时设 `external`,不得自动下载。

## 5. 缺失、重复与排序

- 缺失的可选字段用 null 或省略;数组用 `[]`;不要用 `"unknown"` `0` `-1` 填充。`kind` 无法判断时写 `unknown`,不得默认为 `text`。
- 源 ID 相同视为同一条消息: 保留先出现的,`duplicates_removed` 加一;内容不一致加 `duplicate_conflict` 并在报告列明。无源 ID 时用 `occurrence` 区分合法重复发言,不得按文本相同去重。
- 损坏记录、非所选会话记录计入 `messages_excluded` 并在报告给样例;不要把坏行当文本。
- 最终按 `(timestamp_ms is null, timestamp_ms or 0, source_seq, message_id)` 升序写入。`source_seq` 是展平后的原始顺序号,全文件唯一;无时间消息排最后。

## 6. 输出、转换报告与参考程序

参考程序把标准文件写到 `.output/normalized/normalized.jsonl`,并写 `.output/normalized/conversion_report.json`。报告含 `raw_records` `emitted_messages` `duplicates_removed` `records_excluded` `invalid_timestamps` `missing_timestamps` `missing_senders` `quality_flag_counts` `assumptions` `loss_notes` `unparsed_samples`。这些损耗提示必须进入 Phase 1 的用户确认与报告限制说明,不能只留在日志里。

调用示例:

```text
python -B convert_json.py data/qce.json --out .output/normalized --report-tz Asia/Shanghai --source-tz Asia/Shanghai --source-tz-status metadata --profile qce-v6 --conversation-id conv:qce:123456
python -B convert_json.py data/telegram.json --profile telegram --chat-id 555 --out .output/normalized --report-tz Asia/Shanghai --source-tz Asia/Shanghai
python -B convert_json.py data/messages.jsonl --profile generic --timestamp-unit ms --out .output/normalized --report-tz Asia/Shanghai --source-tz Asia/Shanghai
# 校验：按 input_format.md 与 validation_examples.md 自行编写并运行
```

### 6.1 参考 Python 程序

依赖: 仅 Python 3.11+ 标准库(`argparse` `hashlib` `json` `re` `pathlib` `datetime` `zoneinfo`)。不需要 `pandas` 或第三方 JSON 库。当前环境没有 `openpyxl` 与 `pandas`,本程序不使用它们,因此不受缺失影响。

限制: 通用映射按常见别名推断;QCE 的 `elements` 回复/转发内部字段与 `manifest` 分块流程未完整实现;Telegram 富文本只投影纯文本;Slack、ChatGPT 未实现。遇到真实样本请先改映射再运行。

```python
#!/usr/bin/env python3
"""Reference only: JSON / JSONL -> chat-analysis.input.v1 (Python 3.11+, stdlib only).

Adapt the PROFILE mapping to the real export after inspecting 20-50 records.
The program never fetches URLs and never writes outside --out.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SCHEMA_VERSION = "chat-analysis.input.v1"
UTC = timezone.utc

KIND_ALIASES = {
    "text": "text", "plain": "text", "message": "text",
    "image": "image", "photo": "image", "picture": "image", "pic": "image",
    "video": "video", "animation": "video",
    "audio": "audio", "voice": "audio", "voice_message": "audio", "audio_file": "audio",
    "file": "file", "document": "file", "attachment": "file",
    "sticker": "sticker", "emoji": "sticker",
    "location": "location",
    "card": "card", "link": "card", "share": "card", "forward": "card",
    "system": "system", "service": "system", "notice": "system",
    "recall": "recall", "recalled": "recall", "deleted": "recall",
    "other": "other", "unknown": "unknown",
}


def utc_from_ms(ms: int) -> str:
    dt = datetime.fromtimestamp(ms / 1000, tz=UTC)
    base = dt.strftime("%Y-%m-%dT%H:%M:%S")
    return base + (f".{ms % 1000:03d}" if ms % 1000 else "") + "Z"


def offset_at(ms: int, tz_name: str | None) -> int | None:
    if not tz_name:
        return None
    offset = datetime.fromtimestamp(ms / 1000, tz=ZoneInfo(tz_name)).utcoffset()
    return int(offset.total_seconds() // 60) if offset is not None else None


def parse_timestamp(value, unit: str, source_tz: str | None):
    """Return (timestamp_ms, precision, source_offset_minutes)."""
    if value is None or value == "":
        return None, "unknown", None
    if isinstance(value, bool):
        return None, "unknown", None
    if isinstance(value, (int, float)):
        number = float(value)
        chosen = unit
        if chosen == "auto":
            chosen = "us" if abs(number) >= 10**14 else "ms" if abs(number) >= 10**11 else "s"
        if chosen == "s":
            return int(round(number * 1000)), "second", None
        if chosen == "ms":
            return int(round(number)), "millisecond", None
        if chosen == "us":
            return int(round(number / 1000)), "millisecond", None
        return None, "unknown", None
    text = str(value).strip()
    if re.fullmatch(r"-?\d+(?:\.\d+)?", text):
        return parse_timestamp(float(text) if "." in text else int(text), unit, source_tz)
    iso = text.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(iso)
    except ValueError:
        return None, "unknown", None
    if parsed.tzinfo is None:
        if not source_tz:
            return None, "unknown", None
        parsed = parsed.replace(tzinfo=ZoneInfo(source_tz))
    offset = parsed.utcoffset()
    ms = int(round(parsed.timestamp() * 1000))
    if re.search(r"T?\d{2}:\d{2}:\d{2}\.\d+", text):
        precision = "millisecond"
    elif re.search(r"\d{2}:\d{2}:\d{2}", text):
        precision = "second"
    elif re.search(r"\d{2}:\d{2}", text):
        precision = "minute"
    else:
        precision = "day"
    return ms, precision, int(offset.total_seconds() // 60) if offset is not None else None


def first_value(mapping, keys):
    if not isinstance(mapping, dict):
        return None
    for key in keys:
        value = mapping.get(key)
        if value not in (None, ""):
            return value
    return None


def safe_media_path(local_path, input_path: Path, workdir: Path) -> tuple[str | None, str]:
    """Return (relative posix path or None, availability)."""
    if not local_path:
        return None, "unknown"
    candidate = Path(str(local_path))
    if not candidate.is_absolute():
        candidate = (input_path.parent / candidate)
    try:
        candidate = candidate.resolve()
        relative = candidate.relative_to(workdir.resolve()).as_posix()
    except (ValueError, OSError):
        return None, "missing"
    return (relative, "present") if candidate.exists() else (relative, "missing")


class Builder:
    def __init__(self, args, adapter: str, raw: bytes, namespace: str):
        self.args = args
        self.adapter = adapter
        self.namespace = namespace
        self.raw = raw
        self.workdir = Path(args.workdir).resolve()
        self.input_path = Path(args.input).resolve()
        self.senders: dict[str, dict] = {}
        self.pending: list[dict] = []
        self.source_seq = 0
        self.duplicates_removed = 0
        self.excluded = 0
        self.raw_records = 0
        self.flag_counts: Counter = Counter()
        self.loss_notes: list[str] = []
        self.assumptions: list[str] = []
        self.unparsed_samples: list[dict] = []
        self.title: str | None = None

    def flag(self, rec: dict, name: str) -> None:
        flags = rec.setdefault("quality_flags", [])
        if name not in flags:
            flags.append(name)
        self.flag_counts[name] += 1

    def ensure_sender(self, key: str | None, name: str | None) -> str:
        if key:
            sid = key
            stability = "stable"
        else:
            digest = hashlib.sha256((self.args.conversation_id + "\x00" + (name or "")).encode("utf-8")).hexdigest()[:16]
            sid = "derived-name:" + digest
            stability = "display_name_only"
        entry = self.senders.get(sid)
        if entry is None:
            entry = {"id": sid, "display_name": name, "aliases": [], "is_bot": None, "identity_stability": stability}
            self.senders[sid] = entry
        elif name and name != entry["display_name"]:
            if entry["display_name"] and entry["display_name"] not in entry["aliases"]:
                entry["aliases"].append(entry["display_name"])
            if name in entry["aliases"]:
                entry["aliases"].remove(name)
            entry["display_name"] = name
        return sid

    def add_message(self, *, raw_id, sender_key, sender_name, timestamp, text, kind, **extra) -> dict:
        ms, precision, offset = timestamp
        sender_id = None
        if sender_key or sender_name:
            sender_id = self.ensure_sender(sender_key, sender_name)
        rec = {
            "record_type": "message",
            "message_id": None,
            "id_origin": None,
            "sender_id": sender_id,
            "timestamp_ms": ms,
            "timestamp_utc": utc_from_ms(ms) if ms is not None else None,
            "kind": kind,
            "text": text if isinstance(text, str) else "",
            "source_seq": self.source_seq,
        }
        self.source_seq += 1
        if raw_id not in (None, ""):
            rec["source_message_id"] = str(raw_id)
            rec["id_origin"] = "source"
        else:
            rec["source_message_id"] = None
            rec["id_origin"] = "derived"
        if precision != "unknown":
            rec["timestamp_precision"] = precision
        if offset is not None:
            rec["source_offset_minutes"] = offset
        for key, value in extra.items():
            if value is not None and value != [] and value != "":
                rec[key] = value
        self.pending.append(rec)
        return rec

    def finish_message(self, rec: dict, raw_timestamp) -> None:
        if rec["timestamp_ms"] is None:
            rec["timestamp_raw"] = None if raw_timestamp in (None, "") else str(raw_timestamp)
            self.flag(rec, "timestamp_invalid" if raw_timestamp not in (None, "") else "timestamp_missing")
        if rec["sender_id"] is None and rec["kind"] not in {"system", "recall", "unknown"}:
            self.flag(rec, "sender_missing")

    def finalize(self) -> list[dict]:
        occurrence: Counter = Counter()
        for rec in self.pending:
            if rec["id_origin"] == "derived":
                base = [self.args.conversation_id, rec["timestamp_ms"], rec["sender_id"], rec["kind"], rec["text"]]
                n = occurrence[json.dumps(base, ensure_ascii=False, separators=(",", ":"))]
                occurrence[json.dumps(base, ensure_ascii=False, separators=(",", ":"))] += 1
                digest = hashlib.sha256(json.dumps(base + [n], ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()[:24]
                rec["message_id"] = "derived:" + digest
            else:
                rec["message_id"] = f"{self.namespace}:{rec['source_message_id']}"

        seen: dict[str, dict] = {}
        final: list[dict] = []
        for rec in self.pending:
            mid = rec["message_id"]
            if mid in seen:
                self.duplicates_removed += 1
                old = seen[mid]
                fingerprint = (old["timestamp_ms"], old["sender_id"], old["kind"], old["text"])
                other = (rec["timestamp_ms"], rec["sender_id"], rec["kind"], rec["text"])
                if fingerprint != other:
                    self.flag(old, "duplicate_conflict")
                continue
            seen[mid] = rec
            final.append(rec)

        raw_to_mid = {str(r["source_message_id"]): r["message_id"] for r in final if r["id_origin"] == "source"}
        for rec in final:
            raw_reply = rec.get("reply_to_raw")
            if raw_reply not in (None, ""):
                target = raw_to_mid.get(str(raw_reply))
                if target:
                    rec["reply_to_id"] = target
                else:
                    self.flag(rec, "reply_target_missing")

        final.sort(key=lambda r: (r["timestamp_ms"] is None, r["timestamp_ms"] or 0, r["source_seq"], r["message_id"]))
        for rec in final:
            if not rec.get("quality_flags"):
                rec.pop("quality_flags", None)
            if rec.get("media") == []:
                rec.pop("media", None)
            for key in list(rec):
                if rec[key] is None and key not in {"sender_id", "timestamp_ms", "timestamp_utc", "source_message_id"}:
                    rec.pop(key)
        return final

    def relative_input(self) -> str:
        try:
            return self.input_path.relative_to(self.workdir).as_posix()
        except ValueError:
            return self.input_path.name

    def write(self, out_dir: Path) -> dict:
        final = self.finalize()
        counts = {
            "messages_total": len(final),
            "messages_with_valid_time": sum(1 for r in final if r["timestamp_ms"] is not None),
            "duplicates_removed": self.duplicates_removed,
            "messages_excluded": self.excluded,
        }
        senders = []
        for entry in self.senders.values():
            item = {"id": entry["id"], "display_name": entry["display_name"], "aliases": entry["aliases"], "identity_stability": entry["identity_stability"]}
            if entry["is_bot"] is not None:
                item["is_bot"] = entry["is_bot"]
            senders.append(item)
        if self.args.mode in {"private", "group"}:
            mode = self.args.mode
        else:
            human = len(self.senders)
            mode = "private" if human == 2 else "group" if human > 2 else "unknown"
        header = {
            "record_type": "header",
            "schema_version": SCHEMA_VERSION,
            "conversation": {"id": self.args.conversation_id, "mode": mode, "platform": self.args.platform},
            "report_timezone": self.args.report_tz,
            "report_timezone_status": self.args.report_tz_status,
            "source_timezone": self.args.source_tz,
            "source_timezone_status": self.args.source_tz_status if self.args.source_tz else "unknown",
            "senders": senders,
            "counts": counts,
            "sources": [{
                "path": self.relative_input(),
                "adapter": self.adapter,
                "adapter_version": "reference-1",
                "sha256": hashlib.sha256(self.raw).hexdigest(),
                "bytes": len(self.raw),
                "record_count": self.raw_records,
                "used_count": len(final),
            }],
            "completeness": {"status": self.args.completeness, "notes": self.notes},
        }
        if self.title:
            header["conversation"]["title"] = self.title
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "normalized.jsonl", "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(header, ensure_ascii=False, separators=(",", ":")) + "\n")
            for rec in final:
                handle.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
        report = {
            "schema_version": SCHEMA_VERSION,
            "adapter": self.adapter,
            "sources": [self.relative_input()],
            "raw_records": self.raw_records,
            "emitted_messages": len(final),
            "duplicates_removed": self.duplicates_removed,
            "records_excluded": self.excluded,
            "invalid_timestamps": sum(1 for r in final if "timestamp_invalid" in r.get("quality_flags", [])),
            "missing_timestamps": sum(1 for r in final if "timestamp_missing" in r.get("quality_flags", [])),
            "missing_senders": sum(1 for r in final if "sender_missing" in r.get("quality_flags", [])),
            "quality_flag_counts": dict(self.flag_counts),
            "assumptions": self.assumptions,
            "loss_notes": self.loss_notes,
            "unparsed_samples": self.unparsed_samples[:20],
        }
        with open(out_dir / "conversion_report.json", "w", encoding="utf-8", newline="\n") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        return report


def media_kind(value) -> str:
    mapped = KIND_ALIASES.get(str(value or "").lower())
    return mapped if mapped in {"image", "video", "audio", "file", "sticker"} else "other"


MEDIA_PLACEHOLDERS = {"[图片]", "[图片消息]", "[Image]", "[Photo]", "[视频]", "[Video]", "[语音]", "[音频]", "[Audio]", "[文件]", "[File]", "[动画表情]", "[Sticker]", "<Media omitted>", "<media omitted>"}


def strip_media_placeholder(text: str, media: list) -> str:
    if media and text.strip() in MEDIA_PLACEHOLDERS:
        return ""
    return text


def qce_media(resource: dict, b: Builder) -> dict:
    kind = media_kind(resource.get("type"))
    if kind not in {"image", "video", "audio", "file", "sticker", "other"}:
        kind = "other"
    path, availability = safe_media_path(resource.get("localPath"), b.input_path, b.workdir)
    url = resource.get("url") or None
    if path is None and url:
        availability = "external"
    item = {"kind": kind, "availability": availability}
    if path:
        item["path"] = path
    if url:
        item["url"] = url
    for src, dst in (("filename", "filename"), ("size", "bytes"), ("width", "width"), ("height", "height")):
        value = resource.get(src)
        if isinstance(value, (int, float)) and src == "size":
            item[dst] = int(value)
        elif isinstance(value, int) and src in {"width", "height"}:
            item[dst] = value
        elif isinstance(value, str) and value:
            item[dst] = value
    return item


def adapt_qce(obj: dict, b: Builder) -> None:
    chat = obj.get("chatInfo") if isinstance(obj.get("chatInfo"), dict) else {}
    b.title = first_value(chat, ["name", "title", "groupName", "chatName"])
    messages = obj.get("messages")
    if not isinstance(messages, list):
        raise SystemExit("qce-v6: top-level messages array not found")
    b.loss_notes.append("QCE 富文本 html 与 elements 细节仅投影为纯文本;提及与部分元素未映射")
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            b.excluded += 1
            continue
        b.raw_records += 1
        sender = message.get("sender") if isinstance(message.get("sender"), dict) else {}
        uid, uin = sender.get("uid"), sender.get("uin")
        key = f"qce:uid:{uid}" if uid not in (None, "") else f"qce:uin:{uin}" if uin not in (None, "") else None
        name = first_value(sender, ["groupCard", "name", "nickname", "remark"])
        raw_ts = message.get("timestamp")
        if raw_ts not in (None, ""):
            timestamp = parse_timestamp(raw_ts, "ms", b.args.source_tz)
            if timestamp[0] is not None and timestamp[2] is None:
                timestamp = (timestamp[0], timestamp[1], offset_at(timestamp[0], b.args.source_tz))
        else:
            raw_ts = message.get("time")
            timestamp = parse_timestamp(raw_ts, "auto", b.args.source_tz) if raw_ts else (None, "unknown", None)
        content = message.get("content") if isinstance(message.get("content"), dict) else {}
        text = content.get("text") if isinstance(content.get("text"), str) else ""
        resources = content.get("resources") if isinstance(content.get("resources"), list) else []
        media = [qce_media(item, b) for item in resources if isinstance(item, dict)]
        elements = content.get("elements") if isinstance(content.get("elements"), list) else []
        reply_raw = first_value(message, ["reply_to_id", "reply_to", "reply_id"])
        forward_seen = bool(message.get("forward"))
        for element in elements:
            if not isinstance(element, dict):
                continue
            etype = str(element.get("type") or "").lower()
            if etype == "reply" and reply_raw in (None, ""):
                reply_raw = first_value(element, ["messageId", "message_id", "targetId", "id", "replyTo"])
            if etype in {"forward", "forwarded"}:
                forward_seen = True
        if message.get("recalled"):
            kind = "recall"
        elif message.get("system"):
            kind = "system"
        else:
            raw_type = str(message.get("type") or "").lower()
            kind = KIND_ALIASES.get(raw_type)
            if kind in (None, "unknown") or (kind == "text" and media):
                kind = media[0]["kind"] if media else ("text" if text.strip() else "unknown")
        text = strip_media_placeholder(text, media)
        extra = {"source_ref": {"path": b.relative_input(), "locator": f"messages[{index}]"}}
        if media:
            extra["media"] = media
        if reply_raw not in (None, ""):
            extra["reply_to_raw"] = str(reply_raw)
        if forward_seen:
            extra["forwarded_from"] = {"display_name": None, "sender_id": None, "conversation_id": None, "message_id": None}
        if kind == "system":
            extra["system_action"] = "other"
        if kind == "recall":
            extra["system_action"] = "message_recalled"
            extra["deleted"] = True
        rec = b.add_message(raw_id=message.get("id"), sender_key=key, sender_name=name, timestamp=timestamp, text=text, kind=kind, **extra)
        b.finish_message(rec, raw_ts if timestamp[0] is None else None)
        if forward_seen:
            b.flag(rec, "forward_origin_unknown")


def telegram_media(message: dict, b: Builder) -> list[dict]:
    media_type = str(message.get("media_type") or "").lower()
    if not media_type:
        return []
    kind = media_kind(media_type)
    if kind not in {"image", "video", "audio", "file", "sticker", "other"}:
        if "photo" in media_type:
            kind = "image"
        elif "video" in media_type or "animation" in media_type:
            kind = "video"
        elif "voice" in media_type or "audio" in media_type:
            kind = "audio"
        elif "sticker" in media_type:
            kind = "sticker"
        else:
            kind = "file"
    path, availability = safe_media_path(message.get("file") or message.get("photo"), b.input_path, b.workdir)
    item = {"kind": kind, "availability": availability}
    if path:
        item["path"] = path
    if message.get("file_name"):
        item["filename"] = str(message["file_name"])
    for src, dst in (("file_size", "bytes"), ("width", "width"), ("height", "height")):
        value = message.get(src)
        if isinstance(value, int) and value >= 0:
            item[dst] = value
    duration = message.get("duration")
    if isinstance(duration, int) and duration >= 0:
        item["duration_ms"] = duration * 1000
    return [item]


def adapt_telegram(obj: dict, b: Builder) -> None:
    chats = obj.get("chats")
    if not isinstance(chats, list) or not chats:
        raise SystemExit("telegram: top-level chats array not found")
    chat_index, chat = 0, None
    for i, candidate in enumerate(chats):
        if not isinstance(candidate, dict):
            continue
        if b.args.chat_id and str(candidate.get("id")) != str(b.args.chat_id):
            continue
        if isinstance(candidate.get("messages"), list) and candidate["messages"]:
            chat_index, chat = i, candidate
            break
    if chat is None:
        raise SystemExit("telegram: no chat with messages matched --chat-id")
    b.title = first_value(chat, ["name", "title"])
    messages = chat.get("messages") or []
    b.loss_notes.append("Telegram 富文本实体仅投影为纯文本;未保留链接目标与样式")
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            b.excluded += 1
            continue
        b.raw_records += 1
        raw_ts = message.get("date_unixtime")
        if raw_ts not in (None, ""):
            timestamp = parse_timestamp(str(raw_ts), "s", b.args.source_tz)
        else:
            raw_ts = message.get("date")
            timestamp = parse_timestamp(raw_ts, "auto", b.args.source_tz) if raw_ts else (None, "unknown", None)
        text_value = message.get("text")
        if isinstance(text_value, str):
            text = text_value
        elif isinstance(text_value, list):
            parts = []
            for part in text_value:
                if isinstance(part, str):
                    parts.append(part)
                elif isinstance(part, dict) and isinstance(part.get("text"), str):
                    parts.append(part["text"])
            text = "".join(parts)
        else:
            text = ""
        from_id = message.get("from_id")
        sender_name = message.get("from") or message.get("actor")
        sender_key = f"telegram:{from_id}" if from_id not in (None, "") else None
        if message.get("type") == "service":
            kind = "system"
        else:
            media = telegram_media(message, b)
            if media:
                kind = media[0]["kind"]
            elif text.strip():
                kind = "text"
            else:
                kind = "unknown"
        extra = {"source_ref": {"path": b.relative_input(), "locator": f"chats[{chat_index}].messages[{index}]"}}
        if message.get("type") != "service":
            media = telegram_media(message, b)
            if media:
                extra["media"] = media
        if message.get("reply_to_message_id") not in (None, ""):
            extra["reply_to_raw"] = str(message["reply_to_message_id"])
        forwarded_name = message.get("forwarded_from")
        forwarded_id = message.get("forwarded_from_id")
        if forwarded_name or forwarded_id:
            extra["forwarded_from"] = {
                "display_name": forwarded_name if isinstance(forwarded_name, str) else None,
                "sender_id": f"telegram:{forwarded_id}" if forwarded_id not in (None, "") else None,
                "conversation_id": None,
                "message_id": None,
            }
        if message.get("type") == "service":
            action = str(message.get("action") or "other").lower()
            extra["system_action"] = re.sub(r"[^a-z0-9]+", "_", action).strip("_") or "other"
        edited = message.get("edited_unixtime")
        if edited not in (None, ""):
            parsed_edit = parse_timestamp(str(edited), "s", b.args.source_tz)
            if parsed_edit[0] is not None:
                extra["edited_at_ms"] = parsed_edit[0]
        rec = b.add_message(raw_id=message.get("id"), sender_key=sender_key, sender_name=sender_name, timestamp=timestamp, text=text, kind=kind, **extra)
        b.finish_message(rec, raw_ts if timestamp[0] is None else None)
        if "forwarded_from" in extra and not any(extra["forwarded_from"].values()):
            b.flag(rec, "forward_origin_unknown")


def generic_sender(message: dict) -> tuple[str | None, str | None]:
    sender = message.get("sender", message.get("from", message.get("author")))
    if isinstance(sender, str):
        return None, sender
    if isinstance(sender, dict):
        raw = first_value(sender, ["id", "uid", "uin", "user_id", "sender_id"])
        name = first_value(sender, ["display_name", "name", "nickname", "groupCard", "username"])
        return (f"generic:{raw}" if raw not in (None, "") else None), name
    return None, None


def generic_text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "".join(generic_text(v) if isinstance(v, str) else str(v.get("text", "")) if isinstance(v, dict) else "" for v in value)
    if isinstance(value, dict):
        return generic_text(value.get("text", ""))
    return ""


def adapt_generic(records: list, b: Builder) -> None:
    b.loss_notes.append("通用 JSON 映射按常见字段别名推断;实际导出需按真实样例改写")
    for index, message in enumerate(records):
        if not isinstance(message, dict):
            b.excluded += 1
            continue
        b.raw_records += 1
        raw_id = first_value(message, ["id", "message_id", "msg_id", "mid"])
        sender_key, sender_name = generic_sender(message)
        raw_ts = first_value(message, ["timestamp_ms", "timestamp", "time", "datetime", "date", "ts"])
        unit = "ms" if "timestamp_ms" in message else b.args.timestamp_unit
        timestamp = parse_timestamp(raw_ts, unit, b.args.source_tz) if raw_ts not in (None, "") else (None, "unknown", None)
        text = generic_text(first_value(message, ["text", "content", "message", "body"]))
        raw_kind = str(first_value(message, ["type", "kind", "msg_type"]) or "").lower()
        kind = KIND_ALIASES.get(raw_kind, "unknown")
        media = []
        for item in message.get("media") or message.get("attachments") or message.get("resources") or []:
            if not isinstance(item, dict):
                continue
            item_kind = media_kind(first_value(item, ["kind", "type"]))
            path, availability = safe_media_path(first_value(item, ["path", "localPath", "file"]), b.input_path, b.workdir)
            media_item = {"kind": item_kind, "availability": availability}
            if path:
                media_item["path"] = path
            if first_value(item, ["url"]):
                media_item["url"] = str(first_value(item, ["url"]))
                if not path:
                    media_item["availability"] = "external"
            for src, dst in (("filename", "filename"), ("name", "filename"), ("mime", "mime"), ("mime_type", "mime")):
                value = item.get(src)
                if isinstance(value, str) and value and dst not in media_item:
                    media_item[dst] = value
            for src, dst in (("bytes", "bytes"), ("size", "bytes"), ("width", "width"), ("height", "height"), ("duration_ms", "duration_ms")):
                value = item.get(src)
                if isinstance(value, int) and value >= 0 and dst not in media_item:
                    media_item[dst] = value
            media.append(media_item)
        if kind in {"unknown", ""}:
            kind = media[0]["kind"] if media else ("text" if text.strip() else "unknown")
        if raw_kind in {"system", "service"}:
            kind = "system"
        extra = {"source_ref": {"path": b.relative_input(), "locator": f"messages[{index}]"}}
        if media:
            extra["media"] = media
        reply_raw = first_value(message, ["reply_to_id", "reply_to", "reply_to_message_id", "quote_id"])
        if isinstance(reply_raw, dict):
            reply_raw = first_value(reply_raw, ["id", "message_id"])
        if reply_raw not in (None, ""):
            extra["reply_to_raw"] = str(reply_raw)
        forwarded = message.get("forwarded_from", message.get("forward_from", message.get("forward")))
        if isinstance(forwarded, str):
            extra["forwarded_from"] = {"display_name": forwarded, "sender_id": None, "conversation_id": None, "message_id": None}
        elif isinstance(forwarded, dict):
            extra["forwarded_from"] = {
                "display_name": first_value(forwarded, ["display_name", "name", "from"]),
                "sender_id": first_value(forwarded, ["sender_id", "id"]),
                "conversation_id": first_value(forwarded, ["conversation_id", "chat_id"]),
                "message_id": first_value(forwarded, ["message_id", "id"]),
            }
        elif forwarded is True:
            extra["forwarded_from"] = {"display_name": None, "sender_id": None, "conversation_id": None, "message_id": None}
        if kind == "system":
            action = str(first_value(message, ["system_action", "action", "subtype"]) or "other").lower()
            extra["system_action"] = re.sub(r"[^a-z0-9]+", "_", action).strip("_") or "other"
        rec = b.add_message(raw_id=raw_id, sender_key=sender_key, sender_name=sender_name, timestamp=timestamp, text=text, kind=kind, **extra)
        b.finish_message(rec, raw_ts if timestamp[0] is None else None)
        if isinstance(rec.get("forwarded_from"), dict) and not any(rec["forwarded_from"].values()):
            b.flag(rec, "forward_origin_unknown")


def detect_profile(obj, suffix: str) -> str:
    if suffix == ".jsonl":
        return "jsonl"
    if isinstance(obj, dict):
        if all(k in obj for k in ("metadata", "chatInfo", "statistics", "messages")):
            return "qce-v6"
        if isinstance(obj.get("chats"), list):
            return "telegram"
        if isinstance(obj.get("messages"), list):
            return "generic"
    if isinstance(obj, list):
        return "generic"
    return "unknown"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="raw .json or .jsonl file")
    parser.add_argument("--out", default=".output/normalized")
    parser.add_argument("--workdir", default=".")
    parser.add_argument("--report-tz", required=True)
    parser.add_argument("--report-tz-status", default="assumed", choices=["user_confirmed", "metadata", "assumed"])
    parser.add_argument("--source-tz", default=None)
    parser.add_argument("--source-tz-status", default="assumed", choices=["metadata", "user_confirmed", "assumed", "unknown"])
    parser.add_argument("--profile", default="auto", choices=["auto", "qce-v6", "telegram", "generic", "jsonl"])
    parser.add_argument("--conversation-id", default=None)
    parser.add_argument("--platform", default=None)
    parser.add_argument("--mode", default="auto", choices=["auto", "private", "group"])
    parser.add_argument("--chat-id", default=None)
    parser.add_argument("--timestamp-unit", default="auto", choices=["auto", "s", "ms", "us"])
    parser.add_argument("--completeness", default="unknown", choices=["verified", "partial", "unknown"])
    parser.add_argument("--note", action="append", default=[], help="completeness note; repeatable")
    args = parser.parse_args()

    path = Path(args.input)
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig")
    if path.suffix.lower() == ".jsonl":
        obj = [json.loads(line) for line in text.splitlines() if line.strip()]
        suffix = ".jsonl"
    else:
        obj = json.loads(text)
        suffix = path.suffix.lower()
    profile = detect_profile(obj, suffix) if args.profile == "auto" else args.profile
    if profile == "jsonl":
        profile = "generic"
    if profile not in {"qce-v6", "telegram", "generic"}:
        raise SystemExit("unrecognized JSON shape; inspect the file and adapt the mapping")
    if not args.conversation_id:
        args.conversation_id = "conv:" + profile + ":" + hashlib.sha256(raw).hexdigest()[:16]
    if not args.platform:
        args.platform = {"qce-v6": "qq", "telegram": "telegram", "generic": "unknown"}[profile]
    namespace = {"qce-v6": "qce", "telegram": "telegram", "generic": "generic"}[profile]
    builder = Builder(args, profile, raw, namespace)
    builder.notes = args.note
    if profile == "qce-v6":
        adapt_qce(obj, builder)
    elif profile == "telegram":
        adapt_telegram(obj, builder)
    else:
        records = obj if isinstance(obj, list) else obj.get("messages", [])
        adapt_generic(records, builder)
    report = builder.write(Path(args.out))
    print(json.dumps({"adapter": profile, "emitted_messages": report["emitted_messages"], "quality_flag_counts": report["quality_flag_counts"], "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## 7. 转换检查清单

- 探测有命中证据与置信度;多会话只选一个;用户没有被要求自行转换。
- 每条消息有唯一 `message_id`;发送者 ID 已命名空间化;同名不同 ID 未合并。
- `timestamp_ms` 与 `timestamp_utc` 一致;`report_timezone` 不是本机时区;无法解析的时间有标记。
- `kind` 与 `media` 对应;`text` 无媒体占位符;回复、转发、系统消息字段正确。
- `counts` 与实际行数一致;重复与排除有报告;排序符合 6.5。
- 已按 [input_format.md](input_format.md) 与 [validation_examples.md](validation_examples.md) 自行编写校验并通过;转换报告的 `assumptions` 与 `loss_notes` 已写入交付限制说明。