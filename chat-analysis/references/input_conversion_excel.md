# Excel 与 CSV 输入转换指南

> 基线日期: 2026-12-17。本文面向 Phase 1 的规范化转换。输出必须符合 [input_format.md](input_format.md)。参考程序只是 Markdown 代码块;Agent 按真实表头改写并测试,不随 SKILL 分发可执行转换器。

## 1. 适用范围与输入探测

覆盖 `.xlsx` `.xlsm` 与 `.csv`。`.xls` 是旧二进制格式,本参考程序不读取;可请用户另存为 `.xlsx` 或 `.csv`,或在用户已有读取库时另写适配器。当前环境检查结果: `openpyxl` 与 `pandas` 均未安装;参考程序只用标准库 `zipfile` `xml.etree.ElementTree` `csv`,不依赖它们。

探测步骤:

1. **文件指纹**: `.xlsx` 是 ZIP 容器,检查 `PK\x03\x04` 与 `xl/workbook.xml`;`.csv` 是文本,检查 BOM、分隔符与表头。
2. **工作表**: 用 `zipfile` 读取 `xl/workbook.xml` 列出所有 `sheet` 名与关系 ID,不要假设只有第一个工作表。多工作表时确认任务会话对应哪一个;不要把多个群或多个表混进同一标准文件。
3. **表头**: 读取前 10-20 行,找出真正的表头行;合并单元格、双行表头与说明行需要先人工确认映射。检查列名与样例值是否一致,例如“时间”列里是否混有说明文字。
4. **编码与方言**: CSV 先看 BOM(`utf-8-sig`、`utf-16`),再尝试 `utf-8` `gb18030`;最后才用 `cp1252` 兜底。用 `csv` 模块与 `Sniffer` 检测逗号、分号、制表符或竖线,不要按行切分;引号内可含换行与逗号。
5. **置信度**: 若表头无法匹配或时间列全为异常值,先向用户确认列含义;不要直接跳过该列继续统计。

`convert_excel.py` 自动打印工作表与列映射;可用 `--sheet` `--header-row` `--column-map` 覆盖。

## 2. 字段映射

| 标准字段 | 常见列名 | 处理要点 |
|:---:|:---:|:---:|
| `id` | `id` `message_id` `msg_id` `消息ID` `序号` | 命名空间化为 `xlsx:<id>` 或 `csv:<id>`;没有 ID 列时按 5.1 生成派生 ID |
| `timestamp` | `timestamp` `time` `datetime` `date` `时间` `发送时间` `日期时间` | Excel 日期单元格转 `datetime`;字符串按日期顺序解析;明确时区 |
| `sender` | `sender` `from` `author` `发送者` `发送人` `发言人` `昵称` | 显示名;仅有显示名时用 `derived-name:<hash>`,`identity_stability: display_name_only` |
| `sender_id` | `sender_id` `user_id` `uin` `uid` `发送者ID` | 有稳定 ID 时必须优先于显示名 |
| `text` | `text` `content` `message` `内容` `消息内容` `正文` | 合并单元格缺失文本时不要自动继承;公式取缓存值 |
| `kind` | `kind` `type` `msg_type` `类型` `消息类型` | 映射到 `kind` 枚举;空值时由媒体列与占位符推断 |
| `reply_to` | `reply_to` `reply_to_id` `回复ID` `引用ID` | 保存原值 `reply_to_raw`;同文件内可解析才写 `reply_to_id` |
| `forward` | `forwarded_from` `转发来源` `转发` | 字符串作为来源显示名;只写“是”时置全 null 并加 `forward_origin_unknown` |
| `media` | `media` `attachment` `file` `image` `图片` `附件` `文件名` | 多值用分号或竖线分隔;按扩展名判断媒体类型;路径相对工作目录 |
| `edited_at` | `edited_at` `edited` `编辑时间` | 解析为 UTC 毫秒 |

列名自动匹配只是参考;实际表格表头可能完全不同。用 `--column-map '{"timestamp":"发送时间","text":"内容"}'` 明确指定。若同一含义有多列(例如“发送时间”与“时间”),先看样例再选。

## 3. 时间与时区

- `.xlsx` 日期单元格可能是 Excel 序列号。1900 日期系统中 `serial 1` 是 1900-01-01;因 Excel 保留了不存在的 1900-02-29,参考程序对 `serial < 60` 用 1899-12-31 为基准,`serial ≥ 60` 用 1899-12-30。工作簿可声明 `date1904`,需改用 1904 基准。不要自己把序列号当 Unix 时间。
- `datetime` 单元格没有时区:必须用用户确认的 `source_timezone` 或标记 `assumed` 后本地化到 UTC;`report_timezone` 单独保存,不能使用机器本地时区。
- CSV 时间可能是 ISO 8601、`YYYY-MM-DD HH:MM:SS`、带 AM/PM 的 12 小时制、两位年份或 `DD/MM/YYYY` 与 `MM/DD/YYYY` 歧义格式。`--date-order auto` 遇到两种解释都成立且日期不同的文本会记入 `unparsed_samples`;此时询问用户并传 `--date-order dmy` 或 `mdy`,不要静默选一种。
- 只有分钟精度的文本按 `timestamp_precision: minute` 记录;Excel 日期时间通常按秒记录。数值 Unix 时间戳按位数区分秒、毫秒、微秒。
- 无法解析的值保留 `timestamp_raw` 并加 `timestamp_invalid`;空单元格加 `timestamp_missing`。

## 4. 消息分类、媒体与重复

- 类型列有值时按 `kind` 枚举映射;空值时: 有媒体列则取首个媒体类型;文本是 `[图片]` `[视频]` `[语音]` `[文件]` 等占位符时归对应类型并清空 `text`;否则有文本归 `text`。
- 媒体列通常是文件名、相对路径或 URL。按扩展名判断 `kind`;文件名相对输入文件所在目录解析,结果写成相对工作目录的路径。文件不存在时保留条目并设 `availability: "missing"`;URL 仅作溯源并设 `external`,不得下载。
- 回复列保存为 `reply_to_raw`;若对应 `id` 在本文件内存在则解析 `reply_to_id`,否则加 `reply_target_missing`。
- 重复消息按 `id` 判断;重复表头行会被计入 `messages_excluded`。没有 `id` 列时,相同文本与时间可能是合法重复发言,不得去重。
- 缺失发送者、缺失时间、空行与坏行分别处理: 空行跳过,坏行计入排除,缺失值加质量标记,不把 `"未知"` 当 ID。

## 5. 参考程序的结构与限制

参考程序分三部分: `read_xlsx` 用 `zipfile` + `ElementTree` 读取工作表、共享字符串与日期样式;`read_csv` 用 `csv` + 方言探测;其余映射与标准输出共用 `Builder`。可直接运行观察列映射,再按真实数据改写 `COLUMN_ALIASES` 与 `--column-map`。

已知限制:

- 不读取旧 `.xls`;不计算公式,只读 `<v>` 缓存值;无缓存值的公式单元格为 null。
- 不填充合并单元格,不处理隐藏行与多行表头;富文本格式与批注忽略。
- 只选一个工作表;不把多表拼成一个会话。
- Excel 日期样式识别基于内置日期格式与自定义格式中的 `y m d h s` 字母;特殊本地化格式可能识别失败,可改用文本日期或显式指定。
- 不解析图片对象本身,只读取表格中的媒体文件名或路径。

## 6. 输出、转换报告与调用

输出 `.output/normalized/normalized.jsonl` 与 `.output/normalized/conversion_report.json`。报告字段与 JSON 指南一致: `raw_records` `emitted_messages` `duplicates_removed` `records_excluded` `invalid_timestamps` `missing_timestamps` `missing_senders` `quality_flag_counts` `assumptions` `loss_notes` `unparsed_samples`。

```text
python -B convert_excel.py data/chat.xlsx --out .output/normalized --report-tz Asia/Shanghai --source-tz Asia/Shanghai --source-tz-status assumed --date-order auto
python -B convert_excel.py data/chat.csv --out .output/normalized --report-tz Asia/Shanghai --source-tz Asia/Shanghai --date-order dmy --column-map '{"timestamp":"发送时间","sender":"发送者","text":"内容"}'
# 校验：按 input_format.md 与 validation_examples.md 自行编写并运行
```

### 6.1 参考 Python 程序

依赖: 仅 Python 3.11+ 标准库。当前环境没有 `openpyxl` 与 `pandas`,因此采用标准库 `zipfile` + `ElementTree` 方案;若用户环境已装 `openpyxl`,也可以改用它读取,但必须说明依赖并在缺失时不影响本方案。

```python
#!/usr/bin/env python3
"""Reference only: .xlsx / .csv -> chat-analysis.input.v1 (Python 3.11+, stdlib only).

.xlsx is read directly from OOXML with zipfile + ElementTree, so openpyxl/pandas are not required.
Limits: no .xls, no formula evaluation (cached values only), no merged-cell filling, first sheet by default.
"""

from __future__ import annotations

import argparse
import codecs
import csv
import hashlib
import io
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SCHEMA_VERSION = "chat-analysis.input.v1"
UTC = timezone.utc
NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

KIND_ALIASES = {
    "text": "text", "plain": "text", "message": "text",
    "image": "image", "photo": "image", "picture": "image", "图片": "image",
    "video": "video", "视频": "video",
    "audio": "audio", "voice": "audio", "语音": "audio", "音频": "audio",
    "file": "file", "document": "file", "attachment": "file", "文件": "file", "附件": "file",
    "sticker": "sticker", "表情": "sticker", "表情包": "sticker",
    "location": "location", "位置": "location",
    "card": "card", "link": "card", "卡片": "card", "链接": "card",
    "system": "system", "service": "system", "系统": "system", "系统消息": "system",
    "recall": "recall", "recalled": "recall", "撤回": "recall",
    "other": "other", "unknown": "unknown",
}
MEDIA_EXT = {
    ".jpg": "image", ".jpeg": "image", ".png": "image", ".gif": "image", ".webp": "image", ".bmp": "image",
    ".mp4": "video", ".mov": "video", ".mkv": "video", ".webm": "video",
    ".mp3": "audio", ".wav": "audio", ".ogg": "audio", ".m4a": "audio", ".amr": "audio", ".silk": "audio",
    ".pdf": "file", ".doc": "file", ".docx": "file", ".xls": "file", ".xlsx": "file", ".ppt": "file", ".pptx": "file", ".zip": "file", ".txt": "file",
}
MEDIA_PLACEHOLDERS = {"[图片]", "[图片消息]", "[Image]", "[Photo]", "[视频]", "[Video]", "[语音]", "[音频]", "[Audio]", "[文件]", "[File]", "[动画表情]", "[Sticker]", "<Media omitted>", "<media omitted>"}
COLUMN_ALIASES = {
    "id": ["id", "message_id", "msg_id", "消息id", "消息编号", "序号"],
    "timestamp": ["timestamp", "time", "datetime", "date", "时间", "发送时间", "日期时间", "发送日期"],
    "sender": ["sender", "sender_name", "from", "author", "name", "发送者", "发送人", "发言人", "昵称", "用户"],
    "sender_id": ["sender_id", "user_id", "author_id", "uin", "uid", "发送者id", "用户id"],
    "text": ["text", "content", "message", "body", "内容", "消息", "消息内容", "正文"],
    "kind": ["kind", "type", "msg_type", "消息类型", "类型"],
    "reply_to": ["reply_to", "reply_to_id", "reply_to_message_id", "回复", "回复id", "引用id"],
    "forward": ["forwarded_from", "forward_from", "转发来源", "转发"],
    "media": ["media", "attachment", "attachments", "file", "image", "图片", "附件", "文件名"],
    "edited_at": ["edited_at", "edited", "编辑时间"],
}


class BadTime(ValueError):
    pass


def utc_from_ms(ms: int) -> str:
    dt = datetime.fromtimestamp(ms / 1000, tz=UTC)
    base = dt.strftime("%Y-%m-%dT%H:%M:%S")
    return base + (f".{ms % 1000:03d}" if ms % 1000 else "") + "Z"


def excel_serial_to_datetime(serial: float, date1904: bool) -> datetime:
    if date1904:
        base = datetime(1904, 1, 1)
    else:
        base = datetime(1899, 12, 30) if serial >= 60 else datetime(1899, 12, 31)
    days = int(serial)
    fraction = serial - days
    return base + timedelta(days=days, seconds=round(fraction * 86400))


def is_date_format(code: str) -> bool:
    cleaned = re.sub(r"\[[^\]]*\]", "", code)
    cleaned = re.sub(r'"[^"]*"', "", cleaned)
    cleaned = re.sub(r"\\.", "", cleaned)
    return bool(re.search(r"[ymdhs]", cleaned.lower()))


def read_xlsx(path: Path, sheet_name: str | None) -> tuple[list[list], list[str], list[str]]:
    notes = ["xlsx 由 zipfile/ElementTree 直读: 仅缓存值、不计算公式、不填充合并单元格、默认首个工作表"]
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        sheets = []
        for sheet in workbook.findall(f".//{{{NS}}}sheet"):
            sheets.append((sheet.get("name"), sheet.get(f"{{{NS_REL}}}id")))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        relmap = {rel.get("Id"): rel.get("Target") for rel in rels}
        workbook_pr = workbook.find(f"{{{NS}}}workbookPr")
        date1904 = workbook_pr is not None and workbook_pr.get("date1904") in ("1", "true")
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            sst = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for item in sst.findall(f"{{{NS}}}si"):
                shared.append("".join(t.text or "" for t in item.iter(f"{{{NS}}}t")))
        date_styles: set[int] = set()
        if "xl/styles.xml" in names:
            styles = ET.fromstring(archive.read("xl/styles.xml"))
            custom: dict[int, str] = {}
            numfmts = styles.find(f"{{{NS}}}numFmts")
            if numfmts is not None:
                for numfmt in numfmts.findall(f"{{{NS}}}numFmt"):
                    custom[int(numfmt.get("numFmtId"))] = numfmt.get("formatCode", "")
            xfs = styles.find(f"{{{NS}}}cellXfs")
            if xfs is not None:
                for index, xf in enumerate(xfs.findall(f"{{{NS}}}xf")):
                    fmt_id = int(xf.get("numFmtId", "0"))
                    code = custom.get(fmt_id, "")
                    if 14 <= fmt_id <= 22 or 45 <= fmt_id <= 47 or (code and is_date_format(code)):
                        date_styles.add(index)
        target_sheet = sheets[0] if sheets else None
        if sheet_name:
            for item in sheets:
                if item[0] == sheet_name:
                    target_sheet = item
                    break
            if target_sheet is None or target_sheet[0] != sheet_name:
                raise SystemExit(f"sheet not found: {sheet_name}; available: {[s[0] for s in sheets]}")
        if target_sheet is None:
            raise SystemExit("workbook has no sheets")
        target = relmap.get(target_sheet[1], "")
        if target.startswith("/"):
            target = target.lstrip("/")
        elif not target.startswith("xl/"):
            target = "xl/" + target
        root = ET.fromstring(archive.read(target))
        rows: list[list] = []
        for row in root.iter(f"{{{NS}}}row"):
            cells: dict[int, object] = {}
            for cell in row.findall(f"{{{NS}}}c"):
                ref = cell.get("r", "")
                match = re.match(r"([A-Z]+)", ref)
                if match:
                    column = 0
                    for char in match.group(1):
                        column = column * 26 + ord(char) - 64
                    column -= 1
                else:
                    column = len(cells)
                cell_type = cell.get("t", "n")
                value_el = cell.find(f"{{{NS}}}v")
                if cell_type == "s" and value_el is not None and value_el.text is not None:
                    value = shared[int(value_el.text)]
                elif cell_type == "inlineStr":
                    inline = cell.find(f"{{{NS}}}is")
                    value = "".join(t.text or "" for t in inline.iter(f"{{{NS}}}t")) if inline is not None else ""
                elif cell_type == "str":
                    value = value_el.text if value_el is not None else ""
                elif cell_type == "b":
                    value = value_el is not None and value_el.text == "1"
                elif cell_type == "e":
                    value = None
                else:
                    if value_el is None or value_el.text in (None, ""):
                        value = None
                    else:
                        try:
                            number = float(value_el.text)
                        except ValueError:
                            value = value_el.text
                        else:
                            if int(cell.get("s", "0")) in date_styles:
                                value = excel_serial_to_datetime(number, date1904)
                            else:
                                value = int(number) if number.is_integer() else number
                cells[column] = value
            if cells:
                rows.append([cells.get(i) for i in range(max(cells) + 1)])
    width = max((len(row) for row in rows), default=0)
    rows = [row + [None] * (width - len(row)) for row in rows]
    return rows, [name for name, _ in sheets], notes


def decode_bytes(raw: bytes, encoding: str | None = None) -> str:
    if encoding:
        return raw.decode(encoding)
    if raw.startswith(codecs.BOM_UTF8):
        return raw.decode("utf-8-sig")
    if raw.startswith(codecs.BOM_UTF16_LE) or raw.startswith(codecs.BOM_UTF16_BE):
        return raw.decode("utf-16")
    for candidate in ("utf-8", "gb18030", "cp1252"):
        try:
            return raw.decode(candidate)
        except UnicodeDecodeError:
            continue
    raise SystemExit("cannot decode CSV; pass --encoding explicitly")


def read_csv(path: Path, encoding: str | None) -> tuple[list[list], list[str]]:
    text = decode_bytes(path.read_bytes(), encoding)
    sample = text[:65536]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = [row for row in csv.reader(io.StringIO(text), dialect) if any(str(c).strip() for c in row)]
    return rows, ["CSV 使用 csv 模块按方言解析;首行为表头,引号内换行按 RFC 4180 处理"]


def norm_header(value: str) -> str:
    return re.sub(r"[\s_\-]+", "", str(value)).lower()


def resolve_columns(headers: list[str], overrides: dict[str, str]) -> dict[str, int]:
    lookup: dict[str, int] = {}
    for index, header in enumerate(headers):
        lookup.setdefault(norm_header(header), index)
    result: dict[str, int] = {}
    for field, names in COLUMN_ALIASES.items():
        for name in names:
            key = norm_header(name)
            if key in lookup:
                result[field] = lookup[key]
                break
    for field, header in overrides.items():
        if header not in headers:
            raise SystemExit(f"column-map target not found: {header!r}")
        result[field] = headers.index(header)
    return result


def cell_to_str(value) -> str:
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    return str(value).strip()


def parse_time_text(text: str, date_order: str) -> datetime:
    iso = text.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(iso)
    except ValueError:
        pass
    ymd = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y.%m.%d %H:%M:%S", "%Y.%m.%d %H:%M", "%Y-%m-%d", "%Y/%m/%d", "%Y.%m.%d"]
    dmy = ["%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"]
    mdy = ["%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%m-%d-%Y %H:%M:%S", "%m-%d-%Y %H:%M", "%m.%d.%Y %H:%M:%S", "%m.%d.%Y %H:%M", "%m/%d/%Y", "%m-%d-%Y", "%m.%d.%Y"]

    def attempt(formats):
        for fmt in formats:
            try:
                return datetime.strptime(text, fmt)
            except ValueError:
                continue
        return None

    result = attempt(ymd)
    if result is not None:
        return result
    if date_order == "dmy":
        result = attempt(dmy)
    elif date_order == "mdy":
        result = attempt(mdy)
    else:
        first = attempt(dmy)
        second = attempt(mdy)
        if first and second and first != second:
            raise BadTime("ambiguous date order; pass --date-order dmy or mdy")
        result = first or second
    if result is None:
        raise BadTime(f"unrecognized time text: {text!r}")
    return result


def parse_time(value, source_tz: str, date_order: str) -> tuple[int, str, int]:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=ZoneInfo(source_tz))
        offset = value.utcoffset()
        return int(round(value.timestamp() * 1000)), "second", int(offset.total_seconds() // 60)
    if isinstance(value, bool):
        raise BadTime("boolean is not a time")
    if isinstance(value, (int, float)):
        number = float(value)
        if abs(number) >= 10**14:
            return int(round(number / 1000)), "millisecond", None
        if abs(number) >= 10**11:
            return int(round(number)), "millisecond", None
        if abs(number) >= 10**9:
            return int(round(number * 1000)), "second", None
        raise BadTime("numeric value is not a recognized Unix timestamp")
    text = str(value).strip()
    if re.fullmatch(r"-?\d{10}(?:\.\d+)?", text):
        return int(round(float(text) * 1000)), "second", None
    if re.fullmatch(r"-?\d{13}", text):
        return int(text), "millisecond", None
    parsed = parse_time_text(text, date_order)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo(source_tz))
    offset = parsed.utcoffset()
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


def infer_kind_from_media_name(value: str) -> str:
    return MEDIA_EXT.get(Path(value.split("?")[0]).suffix.lower(), "file")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="raw .xlsx or .csv file")
    parser.add_argument("--out", default=".output/normalized")
    parser.add_argument("--workdir", default=".")
    parser.add_argument("--report-tz", required=True)
    parser.add_argument("--report-tz-status", default="assumed", choices=["user_confirmed", "metadata", "assumed"])
    parser.add_argument("--source-tz", required=True)
    parser.add_argument("--source-tz-status", default="assumed", choices=["metadata", "user_confirmed", "assumed", "unknown"])
    parser.add_argument("--conversation-id", default=None)
    parser.add_argument("--platform", default=None)
    parser.add_argument("--mode", default="auto", choices=["auto", "private", "group"])
    parser.add_argument("--date-order", default="auto", choices=["auto", "dmy", "mdy"])
    parser.add_argument("--sheet", default=None)
    parser.add_argument("--header-row", type=int, default=1)
    parser.add_argument("--encoding", default=None, help="CSV encoding override")
    parser.add_argument("--column-map", default=None, help='JSON override, e.g. {"timestamp":"发送时间"}')
    parser.add_argument("--completeness", default="unknown", choices=["verified", "partial", "unknown"])
    parser.add_argument("--note", action="append", default=[])
    args = parser.parse_args()

    path = Path(args.input)
    raw = path.read_bytes()
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xlsm"}:
        rows, sheets, notes = read_xlsx(path, args.sheet)
        adapter, namespace = "xlsx-generic", "xlsx"
    elif suffix == ".csv":
        rows, notes = read_csv(path, args.encoding)
        sheets = []
        adapter, namespace = "csv-generic", "csv"
    else:
        raise SystemExit("only .xlsx/.xlsm/.csv are supported by this reference program; .xls needs conversion first")
    if not rows or args.header_row < 1 or args.header_row > len(rows):
        raise SystemExit("header row out of range")
    headers = [cell_to_str(value) or f"column_{index + 1}" for index, value in enumerate(rows[args.header_row - 1])]
    overrides = json.loads(args.column_map) if args.column_map else {}
    columns = resolve_columns(headers, overrides)
    print(json.dumps({"sheets": sheets, "columns": {k: headers[v] for k, v in columns.items()}}, ensure_ascii=False))
    if not args.conversation_id:
        args.conversation_id = "conv:" + adapter + ":" + hashlib.sha256(raw).hexdigest()[:16]
    if not args.platform:
        args.platform = "xlsx" if adapter.startswith("xlsx") else "csv"
    builder = Builder(args, adapter, raw, namespace)
    builder.title = path.stem
    builder.loss_notes.extend(notes)
    builder.loss_notes.append("列名按常见别名自动匹配;实际表头需用 --column-map 确认")
    if "timestamp" not in columns:
        builder.assumptions.append("未识别到时间列,全部消息标记 timestamp_missing")

    def value(row, field):
        index = columns.get(field)
        return row[index] if index is not None and index < len(row) else None

    for row_index in range(args.header_row, len(rows)):
        row = rows[row_index]
        if all(cell_to_str(value) == "" for value in row):
            continue
        if [norm_header(cell_to_str(v)) for v in row] == [norm_header(h) for h in headers]:
            builder.excluded += 1
            continue
        builder.raw_records += 1
        raw_ts = value(row, "timestamp")
        timestamp = (None, "unknown", None)
        if raw_ts not in (None, ""):
            try:
                timestamp = parse_time(raw_ts, args.source_tz, args.date_order)
            except BadTime as exc:
                builder.unparsed_samples.append({"row": row_index + 1, "value": cell_to_str(raw_ts), "error": str(exc)})
        text = cell_to_str(value(row, "text"))
        raw_kind = cell_to_str(value(row, "kind")).lower()
        kind = KIND_ALIASES.get(raw_kind, "unknown")
        media_cell = cell_to_str(value(row, "media"))
        media = []
        if media_cell:
            for piece in re.split(r"[;|\n]+", media_cell):
                piece = piece.strip()
                if not piece or ("." not in piece and "/" not in piece):
                    continue
                if piece.startswith(("http://", "https://")):
                    media.append({"kind": infer_kind_from_media_name(piece), "availability": "external", "url": piece, "filename": Path(piece.split("?")[0]).name})
                else:
                    relative, availability = safe_media_path(piece, path, Path(args.workdir).resolve())
                    item = {"kind": infer_kind_from_media_name(piece), "availability": availability, "filename": Path(piece.replace("\\", "/")).name}
                    if relative:
                        item["path"] = relative
                    media.append(item)
        if media and text.strip() in MEDIA_PLACEHOLDERS:
            text = ""
        if kind in {"unknown", ""}:
            if media:
                kind = media[0]["kind"]
            elif text.strip() in {"[图片]", "[视频]", "[语音]", "[文件]"}:
                kind = {"[图片]": "image", "[视频]": "video", "[语音]": "audio", "[文件]": "file"}[text.strip()]
            elif text.strip():
                kind = "text"
        if text.strip() in MEDIA_PLACEHOLDERS and not media:
            placeholder_kind = {"[图片]": "image", "[图片消息]": "image", "[Image]": "image", "[Photo]": "image", "[视频]": "video", "[Video]": "video", "[语音]": "audio", "[音频]": "audio", "[Audio]": "audio", "[文件]": "file", "[File]": "file", "[动画表情]": "sticker", "[Sticker]": "sticker", "<Media omitted>": "file"}.get(text.strip())
            if placeholder_kind:
                kind = placeholder_kind
                media = [{"kind": placeholder_kind, "availability": "unknown"}]
                text = ""
        sender_id_text = cell_to_str(value(row, "sender_id"))
        sender_name = cell_to_str(value(row, "sender")) or None
        sender_key = f"{namespace}:{sender_id_text}" if sender_id_text else None
        extra: dict = {"source_ref": {"path": builder.relative_input(), "locator": f"row {row_index + 1}"}}
        if media:
            extra["media"] = media
        reply_raw = cell_to_str(value(row, "reply_to"))
        if reply_raw:
            extra["reply_to_raw"] = reply_raw
        forward_raw = cell_to_str(value(row, "forward"))
        if forward_raw:
            if forward_raw.lower() in {"是", "true", "1", "yes", "y"}:
                extra["forwarded_from"] = {"display_name": None, "sender_id": None, "conversation_id": None, "message_id": None}
            else:
                extra["forwarded_from"] = {"display_name": forward_raw, "sender_id": None, "conversation_id": None, "message_id": None}
        if kind == "system":
            extra["system_action"] = "other"
        edited_raw = value(row, "edited_at")
        if edited_raw not in (None, ""):
            try:
                extra["edited_at_ms"] = parse_time(edited_raw, args.source_tz, args.date_order)[0]
            except BadTime:
                pass
        raw_id = cell_to_str(value(row, "id")) or None
        rec = builder.add_message(raw_id=raw_id, sender_key=sender_key, sender_name=sender_name, timestamp=timestamp, text=text, kind=kind, **extra)
        builder.finish_message(rec, cell_to_str(raw_ts) if timestamp[0] is None else None)
        if isinstance(rec.get("forwarded_from"), dict) and not any(rec["forwarded_from"].values()):
            builder.flag(rec, "forward_origin_unknown")
        if not raw_id:
            pass
    report = builder.write(Path(args.out))
    print(json.dumps({"adapter": adapter, "emitted_messages": report["emitted_messages"], "quality_flag_counts": report["quality_flag_counts"], "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

## 7. 转换检查清单

- 已列出工作表并确认所选表与会话对应;表头行正确;列映射已用样例核对。
- Excel 序列号与 `date1904` 处理正确;CSV 编码与分隔符正确;歧义日期已询问用户。
- 媒体路径相对工作目录且未越界;缺失媒体已标记;未下载 URL。
- 重复 ID、重复表头、空行与坏行分别计数;没有把合法重复发言误删。
- 已按 [input_format.md](input_format.md) 与 [validation_examples.md](validation_examples.md) 自行编写校验并通过;`loss_notes` 中说明了公式、合并单元格等限制。