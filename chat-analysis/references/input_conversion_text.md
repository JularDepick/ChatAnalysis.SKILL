# 纯文本输入转换指南

> 基线日期: 2026-12-17。本文面向 Phase 1 的规范化转换。输出必须符合 [input_format.md](input_format.md)。参考程序只是 Markdown 代码块;Agent 按真实日志改写正则并测试,不随 SKILL 分发可执行转换器。

## 1. 适用范围与输入探测

覆盖 `.txt` 以及实际为纯文本的日志文件。常见形态: Telegram/QQ 风格 `[YYYY-MM-DD HH:MM:SS] 发送者: 内容`;带日期头的 `## YYYY-MM-DD HH:MM` 后接 `发送者: 内容`;QCE v6 多行 `发送者:` `时间:` `内容:`;WhatsApp 的 `DD/MM/YYYY, HH:MM - 发送者: 内容`。参考程序提供 `bracket` `header` `qce` `whatsapp` 四种 profile。

探测步骤:

1. **编码**: 先看 BOM(`utf-8-sig`、`utf-16`),再尝试 `utf-8` `gb18030`;最后 `cp1252` 兜底。含 NUL 字节时尝试 `utf-16-le`/`utf-16-be`。不要用 `errors="ignore"` 静默丢字;解码失败要报告文件与字节位置。
2. **行模式**: 读取前 100-200 行,对候选日期头、发送者前缀、QCE 标签做多模式评分;记录命中行号与比例。最高分低于阈值或并列时,向用户列出前 2-3 个候选确认,不得默认取 `max(scores)`。
3. **块结构**: 识别日期头与消息的关系;一条消息可能跨多行,续行应并入上一条文本,不要把续行当新消息。空行可能是消息内的空行或块分隔,需按样本判断。
4. **QCE v6 TXT**: 每个消息多行: `发送者:`、`时间:`、`内容:`,可选 `[序号]`、`类型:`、`资源:`、`提及:`、`回复:`;不是单行 `发送者: 内容`。空文本消息可能用 `[图片消息]` 等占位。
5. **WhatsApp**: 日期顺序受区域设置影响,可能缺时区,且同一文件内可能乱序。必须确认 `--date-order`(`dmy` 或 `mdy`);自动判断遇到歧义会把该条记入 `unparsed_samples`,不得静默选一种。附件占位包括 `<Media omitted>` 与 `<attached: 文件名>`。
6. **会话选择**: 一个文本文件若含多个会话标题或明显切换,先与用户确认任务会话;不要把多个会话混入一个标准文件。

## 2. 字段映射

| 标准字段 | 纯文本来源 | 处理要点 |
|:---:|:---:|:---:|
| `message_id` | 通常没有 | 用 5.1 的 `derived:<hash>`;不得用行号作为 ID;有稳定 `序号` 且能证明稳定时才可用源 ID |
| `sender_id` | 显示名 | 生成 `derived-name:<hash>`,`identity_stability: display_name_only`;同名未必同人,改名也未必是同一人,需在报告说明 |
| `timestamp_ms` | 日期头/行首时间 | 用 `--source-tz` 本地化后转 UTC;日期顺序歧义见第 3 节 |
| `kind` | 文本、占位符、类型标签 | 占位符如 `[图片]` `<Media omitted>` → 对应媒体类型;系统提示 → `system`;QCE `类型:` 标签映射 |
| `text` | 消息正文 | 续行用 `\n` 拼接;去掉媒体占位符;去掉末尾换行;保留行首空白 |
| `reply_to_raw` | QCE `回复:` 等显式字段 | 纯文本没有目标 ID 时不得编造 `reply_to_id`;引用块可留在 `text`,在报告说明关系丢失 |
| `forwarded_from` | 转发提示文本 | 只有提示文本无法确认来源时,可置全 null 并加 `forward_origin_unknown` |
| `media` | `资源:` 行或附件占位 | `资源:` 的格式以真实样本为准;占位符无路径时 `availability: unknown` |
| `system_action` | 系统提示文本 | 只对无发送者或明确系统提示分类;不要把人类说的“撤回了一条消息”误判为系统事件 |

## 3. 时间与时区

- 纯文本时间几乎都是本地时间,没有可靠时区。`--source-tz` 必填,来源不明时向用户确认并记录 `source_timezone_status: assumed`;`report_timezone` 是下游统计时区,不能用运行机器的本地时区。
- 日期格式受区域设置影响。`YYYY-MM-DD` `YYYY/MM/DD` `YYYY.MM.DD` 可优先识别;`DD/MM/YYYY` 与 `MM/DD/YYYY` 同时成立且日期不同时属于歧义,必须询问用户或显式传 `--date-order`。两位年份按 Python `%y` 规则处理(00-68 → 2000-2068,69-99 → 1969-1999),跨世纪数据需人工确认。
- 带 AM/PM 的 12 小时制要按 `%I` 解析;无时区的 ISO 字符串同样按 `source_timezone` 解释。带 `+08:00` 或 `Z` 的字符串保留其偏移并换算 UTC。
- 记录 `timestamp_precision`: 有秒为 `second`,只有分钟为 `minute`,只有日期为 `day`。无法解析的时间保留 `timestamp_raw` 并加 `timestamp_invalid`;缺少时间加 `timestamp_missing`。
- 纯文本可能在文件内乱序(尤其 WhatsApp)。规范化后统一按 `timestamp_ms` 排序,不要保持原行序作为最终顺序;`source_seq` 保留原始顺序。

## 4. 消息分类与特殊内容

- 媒体占位符: `[图片]` `[图片消息]` `[Image]` `[Photo]` → `image`;`[视频]` `[Video]` → `video`;`[语音]` `[音频]` `[Audio]` → `audio`;`[文件]` `[File]` → `file`;`[动画表情]` `[Sticker]` → `sticker`;`<Media omitted>` 无法判断类型时 `kind: other`,`media[].kind: other`;`<attached: photo.jpg>` 按扩展名判断并记录文件名。若占位符与 `media` 对应,从 `text` 移除,避免污染词频。
- 系统提示: 加入/退出群聊、修改群名、撤回、通话、端到端加密提示等只在发送者为空或明确是系统账号时归 `system`;有作者的系统事件可保留 `sender_id` 作为触发者。`system_action` 用短码,未知用 `other`。
- QCE `资源:` 行与 `提及:` `回复:` 的字段格式必须按真实导出核对。参考程序把 `资源:` 中带扩展名或 URL 的片段转 `media`;`回复:` 原值放 `reply_to_raw`。若回复指向 `[序号]` 而序号不是稳定消息 ID,参考程序会把它标为 `reply_target_missing`,这是诚实的结果;不要用序号伪造稳定引用。
- 文本导出没有消息 ID: 派生 ID 由 `conversation_id`、`timestamp_ms`、`sender_id`、`kind`、`text` 与 `occurrence` 计算;同一秒同一人连发两条相同文本会得到两个不同 ID。更改文本或重新导出可能导致派生 ID 改变,报告不得声称可跨导出追踪。

## 5. 参考程序与输出

参考程序输出 `.output/normalized/normalized.jsonl` 与 `.output/normalized/conversion_report.json`。报告含 `raw_records` `emitted_messages` `duplicates_removed` `records_excluded` `invalid_timestamps` `missing_timestamps` `missing_senders` `quality_flag_counts` `assumptions` `loss_notes` `unparsed_samples`。纯文本的 `loss_notes` 必须写明: 无源消息 ID、富文本样式丢失、回复关系无法恢复、时区依赖用户确认等。

调用示例:

```text
python -B convert_text.py data/chat.txt --out .output/normalized --report-tz Asia/Shanghai --source-tz Asia/Shanghai --profile auto --date-order auto
python -B convert_text.py data/whatsapp.txt --profile whatsapp --date-order dmy --out .output/normalized --report-tz Asia/Shanghai --source-tz Asia/Shanghai
# 校验：按 input_format.md 与 validation_examples.md 自行编写并运行
```

### 5.1 参考 Python 程序

依赖: 仅 Python 3.11+ 标准库(`argparse` `codecs` `hashlib` `json` `re` `pathlib` `datetime` `zoneinfo`)。不依赖第三方文本解析库。

限制: 正则按常见格式编写,不能覆盖所有平台变体;自动探测只在前 300 行评分,真实日志需人工确认;没有回复 ID 与转发来源恢复;QCE `资源:` 语法按样本适配;WhatsApp 日期顺序必须确认。参考程序把无法解析的时间与日期顺序歧义写入 `unparsed_samples`,Agent 必须查看并决定重跑或询问用户。

```python
#!/usr/bin/env python3
"""Reference only: plain-text chat logs -> chat-analysis.input.v1 (Python 3.11+, stdlib only).

Profiles: bracket ([ts] sender: text), header (## ts then sender: text),
qce-block (QCE v6 多行 发送者/时间/内容), whatsapp (dd/mm/yyyy, hh:mm - sender: text).
Always inspect 20-50 real lines first and adapt the regexes.
"""

from __future__ import annotations

import argparse
import codecs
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
    "text": "text", "文本": "text", "plain": "text",
    "image": "image", "图片": "image", "photo": "image",
    "video": "video", "视频": "video",
    "audio": "audio", "audio ": "audio", "语音": "audio", "音频": "audio", "voice": "audio",
    "file": "file", "文件": "file", "document": "file",
    "sticker": "sticker", "表情": "sticker", "表情包": "sticker",
    "location": "location", "位置": "location",
    "card": "card", "卡片": "card", "link": "card",
    "system": "system", "系统": "system", "系统消息": "system", "service": "system",
    "recall": "recall", "撤回": "recall", "recalled": "recall",
    "other": "other", "unknown": "unknown",
}
MEDIA_EXT = {
    ".jpg": "image", ".jpeg": "image", ".png": "image", ".gif": "image", ".webp": "image", ".bmp": "image",
    ".mp4": "video", ".mov": "video", ".mkv": "video", ".webm": "video",
    ".mp3": "audio", ".wav": "audio", ".ogg": "audio", ".m4a": "audio", ".amr": "audio", ".silk": "audio",
    ".pdf": "file", ".doc": "file", ".docx": "file", ".zip": "file", ".txt": "file",
}
MEDIA_PLACEHOLDERS = {"[图片]", "[图片消息]", "[Image]", "[Photo]", "[视频]", "[Video]", "[语音]", "[音频]", "[Audio]", "[文件]", "[File]", "[动画表情]", "[Sticker]", "<Media omitted>", "<media omitted>"}
SYSTEM_NAMES = {"系统", "系统消息", "system", "System"}
SYSTEM_HINTS = [
    (re.compile(r"撤回了一条消息|撤回了一条|recalled a message|deleted this message|This message was deleted", re.I), "message_recalled"),
    (re.compile(r"加入了群聊|joined the group|joined using this group", re.I), "member_join"),
    (re.compile(r"退出了群聊|left the group", re.I), "member_leave"),
    (re.compile(r"修改群名|changed the group name|changed the subject", re.I), "name_change"),
    (re.compile(r"拍了拍|nudged|戳了戳", re.I), "other"),
    (re.compile(r"红包", re.I), "other"),
    (re.compile(r"通话|voice call|video call", re.I), "call"),
    (re.compile(r"end-to-end encrypted|端到端加密", re.I), "other"),
]


class BadTime(ValueError):
    pass


def utc_from_ms(ms: int) -> str:
    dt = datetime.fromtimestamp(ms / 1000, tz=UTC)
    base = dt.strftime("%Y-%m-%dT%H:%M:%S")
    return base + (f".{ms % 1000:03d}" if ms % 1000 else "") + "Z"


def decode_text(raw: bytes, encoding: str | None = None) -> str:
    if encoding:
        return raw.decode(encoding)
    if raw.startswith(codecs.BOM_UTF8):
        return raw.decode("utf-8-sig")
    if raw.startswith(codecs.BOM_UTF16_LE) or raw.startswith(codecs.BOM_UTF16_BE):
        return raw.decode("utf-16")
    if b"\x00" in raw[:200]:
        for candidate in ("utf-16-le", "utf-16-be"):
            try:
                return raw.decode(candidate)
            except UnicodeDecodeError:
                continue
    for candidate in ("utf-8", "gb18030", "cp1252"):
        try:
            return raw.decode(candidate)
        except UnicodeDecodeError:
            continue
    raise SystemExit("cannot decode text; pass --encoding explicitly")


def build_formats():
    ymd = ["%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"]
    dmy = ["%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"]
    mdy = ["%m/%d/%Y", "%m-%d-%Y", "%m.%d.%Y"]
    times = [" %H:%M:%S", " %H:%M", " %I:%M:%S %p", " %I:%M %p"]
    def expand(dates):
        result = []
        for date in dates:
            for time in times:
                result.append(date + time)
            result.append(date)
            if "%Y" in date:
                result.append(date.replace("%Y", "%y"))
        return result
    return expand(ymd), expand(dmy), expand(mdy)


YMD_FORMATS, DMY_FORMATS, MDY_FORMATS = build_formats()


def parse_time_text(text: str, date_order: str) -> datetime:
    iso = text.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(iso)
    except ValueError:
        pass
    def attempt(formats):
        for fmt in formats:
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        return None
    result = attempt(YMD_FORMATS)
    if result is not None:
        return result
    if date_order == "dmy":
        result = attempt(DMY_FORMATS)
    elif date_order == "mdy":
        result = attempt(MDY_FORMATS)
    else:
        first = attempt(DMY_FORMATS)
        second = attempt(MDY_FORMATS)
        if first and second and first != second:
            raise BadTime("ambiguous date order; pass --date-order dmy or mdy")
        result = first or second
    if result is None:
        raise BadTime(f"unrecognized time text: {text!r}")
    return result


def parse_time(value: str, source_tz: str, date_order: str) -> tuple[int, str, int]:
    parsed = parse_time_text(str(value).strip(), date_order)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(source_tz))
    offset = parsed.utcoffset()
    text = str(value)
    precision = "millisecond" if re.search(r"\d{2}:\d{2}:\d{2}\.\d+", text) else "second" if re.search(r"\d{2}:\d{2}:\d{2}", text) else "minute" if re.search(r"\d{2}:\d{2}", text) else "day"
    return int(round(parsed.timestamp() * 1000)), precision, int(offset.total_seconds() // 60)


def safe_media_path(value: str, input_path: Path, workdir: Path) -> tuple[str | None, str]:
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = input_path.parent / candidate
    try:
        resolved = candidate.resolve()
        relative = resolved.relative_to(workdir.resolve()).as_posix()
    except (ValueError, OSError):
        return None, "missing"
    return (relative, "present") if resolved.exists() else (relative, "missing")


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
            sid, stability = key, "stable"
        else:
            digest = hashlib.sha256((self.args.conversation_id + "\x00" + (name or "")).encode("utf-8")).hexdigest()[:16]
            sid, stability = "derived-name:" + digest, "display_name_only"
        entry = self.senders.get(sid)
        if entry is None:
            self.senders[sid] = {"id": sid, "display_name": name, "aliases": [], "is_bot": None, "identity_stability": stability}
        elif name and name != entry["display_name"]:
            if entry["display_name"] and entry["display_name"] not in entry["aliases"]:
                entry["aliases"].append(entry["display_name"])
            if name in entry["aliases"]:
                entry["aliases"].remove(name)
            entry["display_name"] = name
        return sid

    def add_message(self, *, raw_id, sender_key, sender_name, timestamp, text, kind, **extra) -> dict:
        ms, precision, offset = timestamp
        sender_id = self.ensure_sender(sender_key, sender_name) if (sender_key or sender_name) else None
        rec = {"record_type": "message", "message_id": None, "id_origin": None, "sender_id": sender_id,
               "timestamp_ms": ms, "timestamp_utc": utc_from_ms(ms) if ms is not None else None,
               "kind": kind, "text": text if isinstance(text, str) else "", "source_seq": self.source_seq}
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
                key = json.dumps(base, ensure_ascii=False, separators=(",", ":"))
                n = occurrence[key]
                occurrence[key] += 1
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
                if (old["timestamp_ms"], old["sender_id"], old["kind"], old["text"]) != (rec["timestamp_ms"], rec["sender_id"], rec["kind"], rec["text"]):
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
        counts = {"messages_total": len(final), "messages_with_valid_time": sum(1 for r in final if r["timestamp_ms"] is not None),
                  "duplicates_removed": self.duplicates_removed, "messages_excluded": self.excluded}
        senders = []
        for entry in self.senders.values():
            item = {"id": entry["id"], "display_name": entry["display_name"], "aliases": entry["aliases"], "identity_stability": entry["identity_stability"]}
            if entry["is_bot"] is not None:
                item["is_bot"] = entry["is_bot"]
            senders.append(item)
        if self.args.mode in {"private", "group"}:
            mode = self.args.mode
        else:
            mode = "private" if len(self.senders) == 2 else "group" if len(self.senders) > 2 else "unknown"
        header = {
            "record_type": "header", "schema_version": SCHEMA_VERSION,
            "conversation": {"id": self.args.conversation_id, "mode": mode, "platform": self.args.platform},
            "report_timezone": self.args.report_tz, "report_timezone_status": self.args.report_tz_status,
            "source_timezone": self.args.source_tz, "source_timezone_status": self.args.source_tz_status,
            "senders": senders, "counts": counts,
            "sources": [{"path": self.relative_input(), "adapter": self.adapter, "adapter_version": "reference-1",
                         "sha256": hashlib.sha256(self.raw).hexdigest(), "bytes": len(self.raw),
                         "record_count": self.raw_records, "used_count": len(final)}],
            "completeness": {"status": self.args.completeness, "notes": self.args.note},
        }
        if self.title:
            header["conversation"]["title"] = self.title
        out_dir.mkdir(parents=True, exist_ok=True)
        with open(out_dir / "normalized.jsonl", "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(header, ensure_ascii=False, separators=(",", ":")) + "\n")
            for rec in final:
                handle.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
        report = {
            "schema_version": SCHEMA_VERSION, "adapter": self.adapter, "sources": [self.relative_input()],
            "raw_records": self.raw_records, "emitted_messages": len(final), "duplicates_removed": self.duplicates_removed,
            "records_excluded": self.excluded,
            "invalid_timestamps": sum(1 for r in final if "timestamp_invalid" in r.get("quality_flags", [])),
            "missing_timestamps": sum(1 for r in final if "timestamp_missing" in r.get("quality_flags", [])),
            "missing_senders": sum(1 for r in final if "sender_missing" in r.get("quality_flags", [])),
            "quality_flag_counts": dict(self.flag_counts), "assumptions": self.assumptions,
            "loss_notes": self.loss_notes, "unparsed_samples": self.unparsed_samples[:20],
        }
        with open(out_dir / "conversion_report.json", "w", encoding="utf-8", newline="\n") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        return report


def media_from_placeholder(text: str):
    stripped = text.strip()
    if stripped in MEDIA_PLACEHOLDERS:
        kind = {"[图片]": "image", "[图片消息]": "image", "[Image]": "image", "[Photo]": "image", "[视频]": "video", "[Video]": "video", "[语音]": "audio", "[音频]": "audio", "[Audio]": "audio", "[文件]": "file", "[File]": "file", "[动画表情]": "sticker", "[Sticker]": "sticker", "<Media omitted>": "other", "<media omitted>": "other"}.get(stripped, "other")
        return kind, [{"kind": kind if kind in {"image", "video", "audio", "file", "sticker"} else "other", "availability": "unknown"}], ""
    match = re.match(r"^<attached:\s*(.+?)>$", stripped)
    if match:
        name = match.group(1)
        kind = MEDIA_EXT.get(Path(name).suffix.lower(), "file")
        return kind, [{"kind": kind, "filename": name, "availability": "unknown"}], ""
    match = re.match(r"^(image|video|audio|sticker|document|GIF) omitted$", stripped, re.I)
    if match:
        kind = {"image": "image", "video": "video", "audio": "audio", "sticker": "sticker", "document": "file", "gif": "image"}[match.group(1).lower()]
        return kind, [{"kind": kind, "availability": "unknown"}], ""
    return None


def system_hint(text: str) -> str | None:
    for pattern, action in SYSTEM_HINTS:
        if pattern.search(text):
            return action
    return None


def qce_media(values: list[str], input_path: Path, workdir: Path) -> list[dict]:
    result = []
    for value in values:
        for token in re.split(r"[;|]+", value):
            token = token.strip()
            if not token:
                continue
            match = re.match(r"^(?P<label>[^:：]+)[:：]\s*(?P<rest>.+)$", token)
            rest = match.group("rest").strip() if match else token
            label = match.group("label").strip().lower() if match else ""
            if rest.startswith(("http://", "https://")):
                kind = MEDIA_EXT.get(Path(rest.split("?")[0]).suffix.lower(), "file")
                result.append({"kind": kind, "availability": "external", "url": rest, "filename": Path(rest.split("?")[0]).name})
                continue
            if "." not in rest and "/" not in rest:
                continue
            kind = KIND_ALIASES.get(label) or MEDIA_EXT.get(Path(rest.replace("\\", "/")).suffix.lower(), "file")
            if kind not in {"image", "video", "audio", "file", "sticker"}:
                kind = MEDIA_EXT.get(Path(rest.replace("\\", "/")).suffix.lower(), "file")
            relative, availability = safe_media_path(rest, input_path, workdir)
            item = {"kind": kind, "availability": availability, "filename": Path(rest.replace("\\", "/")).name}
            if relative:
                item["path"] = relative
            result.append(item)
    return result


BRACKET_RE = re.compile(r"^\[(?P<ts>\d{4}[-/.]\d{1,2}[-/.]\d{1,2}[ T]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d{1,6})?)\]\s*(?:(?P<sender>[^:：\n]{1,80}?)\s*[:：]\s?)?(?P<text>.*)$")
HEADER_RE = re.compile(r"^#{1,3}\s*(?P<ts>\d{4}[-/.]\d{1,2}[-/.]\d{1,2}(?:[ T]\d{1,2}:\d{2}(?::\d{2})?)?)\s*$")
HEADER_MSG_RE = re.compile(r"^(?P<sender>[^:：\n]{1,80}?)\s*[:：]\s?(?P<text>.*)$")
QCE_SEQ_RE = re.compile(r"^\[(?:序号\s*[:：]?\s*)?(?P<seq>\d+)\]\s*$")
QCE_LABEL_RE = re.compile(r"^(?P<label>发送者|时间|内容|类型|资源|提及|回复|序号)\s*[:：]\s?(?P<value>.*)$")
WA_RE = re.compile(r"^\[?(?P<date>\d{1,2}[/.]\d{1,2}[/.]\d{2,4}),?\s+(?P<time>\d{1,2}:\d{2}(?::\d{2})?)(?:\s*(?P<ampm>[AaPp]\.?[Mm]\.?))?\]?\s+-\s+(?P<rest>.*)$")
WA_SENDER_RE = re.compile(r"^(?P<sender>[^:：\n]{1,80}?)\s*[:：]\s?(?P<text>.*)$")


def parse_bracket(text: str) -> list[dict]:
    messages: list[dict] = []
    current = None
    for number, line in enumerate(text.splitlines(), 1):
        match = BRACKET_RE.match(line)
        if match:
            if current:
                messages.append(current)
            current = {"ts": match.group("ts"), "sender": match.group("sender"), "text": match.group("text"), "line": number}
        elif current is not None:
            current["text"] += "\n" + line
    if current:
        messages.append(current)
    return messages


def parse_header(text: str) -> list[dict]:
    messages: list[dict] = []
    current = None
    current_ts = None
    for number, line in enumerate(text.splitlines(), 1):
        header = HEADER_RE.match(line)
        if header:
            if current:
                messages.append(current)
                current = None
            current_ts = header.group("ts")
            continue
        if current_ts is None:
            continue
        match = HEADER_MSG_RE.match(line)
        if match:
            if current:
                messages.append(current)
            current = {"ts": current_ts, "sender": match.group("sender"), "text": match.group("text"), "line": number}
        elif current is not None:
            current["text"] += "\n" + line
        elif line.strip():
            current = {"ts": current_ts, "sender": None, "text": line, "line": number}
    if current:
        messages.append(current)
    return messages


def parse_qce(text: str) -> list[dict]:
    messages: list[dict] = []
    current: dict = {}

    def flush():
        nonlocal current
        if current and any(key in current for key in ("sender", "time", "content")):
            messages.append(current)
        current = {}

    for number, line in enumerate(text.splitlines(), 1):
        seq = QCE_SEQ_RE.match(line.strip())
        if seq:
            flush()
            current["seq"] = seq.group("seq")
            current["line"] = number
            continue
        label = QCE_LABEL_RE.match(line)
        if label:
            name, value = label.group("label"), label.group("value")
            if name == "发送者" and "sender" in current:
                flush()
                current["line"] = number
            if name == "发送者":
                current["sender"] = value
            elif name == "时间":
                current["time"] = value
            elif name == "内容":
                current["content"] = (current.get("content", "") + "\n" + value).lstrip("\n")
            elif name == "类型":
                current["type"] = value
            elif name == "资源":
                current.setdefault("resources", []).append(value)
            elif name == "回复":
                current["reply"] = value
            elif name == "提及":
                current.setdefault("mentions", []).append(value)
            elif name == "序号":
                current["seq"] = value
            continue
        if current and "content" in current:
            current["content"] += "\n" + line
        elif line.strip() and not current:
            current = {"text": line, "line": number}
    flush()
    return messages


def parse_whatsapp(text: str) -> list[dict]:
    messages: list[dict] = []
    current = None
    for number, line in enumerate(text.splitlines(), 1):
        match = WA_RE.match(line)
        if match:
            if current:
                messages.append(current)
            rest = match.group("rest")
            sender_match = WA_SENDER_RE.match(rest)
            if sender_match:
                sender, content = sender_match.group("sender"), sender_match.group("text")
            else:
                sender, content = None, rest
            current = {"date": match.group("date"), "time": match.group("time"), "ampm": match.group("ampm"), "sender": sender, "text": content, "line": number}
        elif current is not None:
            current["text"] += "\n" + line
    if current:
        messages.append(current)
    return messages


def detect_profile(text: str) -> tuple[str, dict]:
    lines = [line for line in text.splitlines()[:300] if line.strip()]
    scores = {
        "bracket": sum(1 for line in lines if re.match(r"^\[\d{4}[-/.]\d{1,2}[-/.]\d{1,2}[ T]\d{1,2}:\d{2}", line)),
        "header": sum(1 for line in lines if HEADER_RE.match(line)),
        "qce": sum(1 for line in lines if QCE_SEQ_RE.match(line.strip()) or re.match(r"^发送者\s*[:：]", line)),
        "whatsapp": sum(1 for line in lines if WA_RE.match(line)),
    }
    best = max(scores, key=scores.get)
    return best, scores


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="raw .txt chat log")
    parser.add_argument("--out", default=".output/normalized")
    parser.add_argument("--workdir", default=".")
    parser.add_argument("--report-tz", required=True)
    parser.add_argument("--report-tz-status", default="assumed", choices=["user_confirmed", "metadata", "assumed"])
    parser.add_argument("--source-tz", required=True)
    parser.add_argument("--source-tz-status", default="assumed", choices=["metadata", "user_confirmed", "assumed", "unknown"])
    parser.add_argument("--profile", default="auto", choices=["auto", "bracket", "header", "qce", "whatsapp"])
    parser.add_argument("--date-order", default="auto", choices=["auto", "dmy", "mdy"])
    parser.add_argument("--conversation-id", default=None)
    parser.add_argument("--platform", default="txt")
    parser.add_argument("--mode", default="auto", choices=["auto", "private", "group"])
    parser.add_argument("--encoding", default=None)
    parser.add_argument("--completeness", default="unknown", choices=["verified", "partial", "unknown"])
    parser.add_argument("--note", action="append", default=[])
    args = parser.parse_args()

    path = Path(args.input)
    raw = path.read_bytes()
    text = decode_text(raw, args.encoding)
    if args.profile == "auto":
        profile, scores = detect_profile(text)
        print(json.dumps({"profile_scores": scores, "chosen": profile}, ensure_ascii=False))
        best = scores[profile]
        if best < 2 or sorted(scores.values())[-2] == best:
            raise SystemExit("profile detection is weak or tied; inspect the sample and pass --profile explicitly")
    else:
        profile = args.profile
    parsed = {"bracket": parse_bracket, "header": parse_header, "qce": parse_qce, "whatsapp": parse_whatsapp}[profile](text)
    if not args.conversation_id:
        args.conversation_id = "conv:txt-" + profile + ":" + hashlib.sha256(raw).hexdigest()[:16]
    builder = Builder(args, "txt-" + profile, raw, "txt")
    builder.title = path.stem
    builder.loss_notes.append("纯文本转换无法恢复源消息 ID 与真实回复目标;回复关系未编造,使用确定性派生 ID")
    builder.loss_notes.append("纯文本富文本样式与部分媒体类型无法恢复")
    builder.assumptions.append(f"文本时间按 source_timezone={args.source_tz} 解释为本地时间")
    if args.date_order == "auto":
        builder.assumptions.append("日期顺序自动判断;遇到歧义会进入 unparsed_samples 并需 --date-order 明确指定")

    for index, item in enumerate(parsed):
        builder.raw_records += 1
        raw_ts = None
        timestamp = (None, "unknown", None)
        if profile == "whatsapp":
            raw_ts = f"{item.get('date', '')} {item.get('time', '')} {item.get('ampm') or ''}".strip()
        else:
            raw_ts = item.get("ts") or item.get("time")
        if raw_ts:
            try:
                timestamp = parse_time(raw_ts, args.source_tz, args.date_order)
            except BadTime as exc:
                builder.unparsed_samples.append({"line": item.get("line"), "value": raw_ts, "error": str(exc)})
        sender_name = item.get("sender")
        text_value = item.get("text") if "text" in item else item.get("content", "")
        text_value = text_value if isinstance(text_value, str) else ""
        raw_type = str(item.get("type") or "").strip().lower()
        kind = KIND_ALIASES.get(raw_type, "unknown")
        media = []
        if profile == "qce":
            media = qce_media(item.get("resources", []), path, Path(args.workdir).resolve())
        placeholder = media_from_placeholder(text_value)
        if placeholder:
            kind_hint, placeholder_media, cleaned = placeholder
            if kind in {"unknown", ""}:
                kind = kind_hint
            if not media:
                media = placeholder_media
            text_value = cleaned
        if kind in {"unknown", ""}:
            if media:
                kind = media[0]["kind"]
            elif text_value.strip():
                kind = "text"
        hint = system_hint(text_value)
        if hint and (sender_name is None or sender_name in SYSTEM_NAMES):
            kind = "system"
            if sender_name in SYSTEM_NAMES:
                sender_name = None
        extra: dict = {"source_ref": {"path": builder.relative_input(), "locator": f"line {item.get('line')}"}}
        if media:
            extra["media"] = media
        if kind == "system":
            extra["system_action"] = hint or "other"
        if profile == "qce" and item.get("reply"):
            extra["reply_to_raw"] = item["reply"]
        if profile == "qce" and item.get("seq"):
            pass
        rec = builder.add_message(raw_id=None, sender_key=None, sender_name=sender_name, timestamp=timestamp, text=text_value, kind=kind, **extra)
        builder.finish_message(rec, raw_ts if timestamp[0] is None else None)

    report = builder.write(Path(args.out))
    print(json.dumps({"adapter": "txt-" + profile, "emitted_messages": report["emitted_messages"], "quality_flag_counts": report["quality_flag_counts"], "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## 6. 转换检查清单

- 已读取前 100-200 行并给出 profile 评分与证据;低置信度已让用户确认。
- 编码检测正确;续行已并入上一条消息;没有把空行或日期头当正文。
- `source_timezone` 与 `report_timezone` 已确认或标记 `assumed`;日期顺序歧义已处理;`unparsed_samples` 已查看。
- 媒体占位符已映射并从 `text` 移除;系统提示未混入普通文本;`kind` 无默认 `text` 兜底。
- 派生 ID 与 `source_seq` 符合规则;排序按时间升序;`counts` 与实际行数一致。
- 已按 [input_format.md](input_format.md) 与 [validation_examples.md](validation_examples.md) 自行编写校验并通过;`loss_notes` 已写入交付限制说明。