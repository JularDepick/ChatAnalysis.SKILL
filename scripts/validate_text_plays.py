"""Validate optional text-only play outputs for chat-analysis.

Checks the optional person_cards, chat_poster and maxims manifest blocks,
required disclaimer text, maxim quote provenance against normalized input,
and static page presence. Uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DISCLAIMER = "本名片仅基于本次提供的聊天记录文本数据生成,仅反映该发送者在此记录范围内可观察到的表达与互动特征,不代表其完整形象,也不构成对其人格或现实生活的整体判断。"
AI_DISCLAIMER = "以下释义由 AI 生成,仅基于聊天文本与上下文进行理解辅助,不代表原发言人的真实意图,也不构成生活、医疗、法律或财务建议。"
REQUIRED_QUOTE_FIELDS = (
    "quote_id",
    "message_id",
    "speaker_alias",
    "time_local",
    "quote_text",
    "interpretation",
    "status",
    "certainty",
    "caveats",
)
PLAY_DEFAULTS = {
    "person_cards": ("md/person-cards.md", "person-cards"),
    "chat_poster": ("md/chat-poster.md", "chat-poster"),
    "maxims": ("md/maxims.md", "maxims"),
}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: dict[str, object] = {}

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def compact(text: str) -> str:
    return re.sub(r"\s+", "", text)


def is_safe_relative(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    text = value.strip()
    if "\\" in text:
        return False
    if text.startswith("/") or text.startswith(chr(92)) or re.match(r"^[A-Za-z]:", text):
        return False
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", text):
        return False
    return ".." not in Path(text).parts


def read_text(path: Path, report: Report) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        report.error(f"cannot read {path}: {exc}")
        return ""


def load_json(path: Path, label: str, report: Report) -> object | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report.error(f"{label}: not valid JSON or unreadable: {exc}")
        return None


def load_normalized(path: Path, report: Report) -> dict[str, dict[str, object]]:
    messages: dict[str, dict[str, object]] = {}
    if not path.is_file():
        report.error(f"normalized input not found; cannot verify text-play provenance: {path}")
        return messages
    try:
        lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report.error(f"normalized input is unreadable: {exc}")
        return messages
    if not lines or not isinstance(lines[0], dict) or lines[0].get("record_type") != "header":
        report.error("normalized input has no header record")
        return messages
    for number, message in enumerate(lines[1:], start=2):
        if not isinstance(message, dict):
            report.error(f"normalized input record {number} must be a JSON object")
            continue
        mid = message.get("message_id")
        if isinstance(mid, str):
            messages[mid] = message
    return messages


def load_manifest(output: Path, report: Report) -> dict[str, object] | None:
    path = output / "output_manifest.json"
    if not path.is_file():
        report.error("output_manifest.json not found; cannot verify optional play blocks")
        return None
    data = load_json(path, "output_manifest.json", report)
    if not isinstance(data, dict):
        report.error("output_manifest.json root must be an object")
        return None
    return data


def resolve_path(value: object, default: str) -> str:
    return value.strip() if isinstance(value, str) and value.strip() else default


def check_file(output: Path, relative: object, report: Report, context: str) -> Path | None:
    if not is_safe_relative(relative):
        report.error(f"{context}: unsafe path {relative!r}")
        return None
    path = output / str(relative).strip()
    if not path.is_file():
        report.error(f"{context}: missing file {relative}")
        return None
    return path


def page_target(output: Path, block: object, form: str, key: str) -> str:
    pages = block.get("pages") if isinstance(block, dict) else None
    if isinstance(pages, dict) and isinstance(pages.get(form), str):
        return pages[form]
    return f"html/{form}/more/{PLAY_DEFAULTS[key][1]}/index.html"


def check_pages(output: Path, report: Report, block: object, key: str, forms: list[str], mode: str | None) -> list[str]:
    pages_checked: list[str] = []
    if mode not in ("html", "all"):
        return pages_checked
    for form in forms:
        relative = page_target(output, block, form, key)
        path = check_file(output, relative, report, f"{key}.pages[{form}]")
        if path is None:
            continue
        pages_checked.append(str(relative))
        if key == "person_cards":
            text = compact(read_text(path, report))
            if compact(DISCLAIMER) not in text:
                report.error(f"{key}: required full disclaimer missing in {relative}")
        if key == "maxims":
            text = compact(read_text(path, report))
            if compact(AI_DISCLAIMER) not in text:
                report.error(f"{key}: required AI disclaimer missing in {relative}")
            copy = path.parent / "maxims.json"
            if not copy.is_file():
                report.error(f"{key}: missing maxims.json copy next to {relative}")
    return pages_checked


def check_person_cards(output: Path, report: Report, block: dict[str, object], forms: list[str], mode: str | None) -> None:
    md = resolve_path(block.get("md"), "md/person-cards.md")
    md_path = check_file(output, md, report, "person_cards.md")
    if md_path is not None:
        text = compact(read_text(md_path, report))
        if compact(DISCLAIMER) not in text:
            report.error("person_cards: required full disclaimer missing from the Markdown report")
        if "人物名片" not in text:
            report.warn("person_cards: Markdown report has no 人物名片 heading")
    pages = check_pages(output, report, block, "person_cards", forms, mode)
    report.info["person_cards"] = {"md": md, "pages": len(pages)}


def check_chat_poster(output: Path, report: Report, block: dict[str, object], forms: list[str], mode: str | None) -> None:
    md = resolve_path(block.get("md"), "md/chat-poster.md")
    md_path = check_file(output, md, report, "chat_poster.md")
    if md_path is not None and not read_text(md_path, report).strip():
        report.error("chat_poster: Markdown report is empty")
    pages = check_pages(output, report, block, "chat_poster", forms, mode)
    for relative in pages:
        raw = read_text(output / relative, report)
        if re.search(r"<(?:img|audio|video|source)\b", raw, re.IGNORECASE):
            report.error(f"chat_poster: media tag found in text-only poster {relative}")
    report.info["chat_poster"] = {"md": md, "pages": len(pages)}


def check_maxims(output: Path, report: Report, block: dict[str, object], forms: list[str], mode: str | None, messages: dict[str, dict[str, object]]) -> None:
    md = resolve_path(block.get("md"), "md/maxims.md")
    md_path = check_file(output, md, report, "maxims.md")
    if md_path is not None:
        text = compact(read_text(md_path, report))
        if compact(AI_DISCLAIMER) not in text:
            report.error("maxims: required AI disclaimer missing from the Markdown report")
    pages = check_pages(output, report, block, "maxims", forms, mode)
    data_rel = resolve_path(block.get("data"), "maxims/maxims.json")
    data_path = check_file(output, data_rel, report, "maxims.data")
    if data_path is None:
        return
    data = load_json(data_path, "maxims.json", report)
    if not isinstance(data, dict):
        report.error("maxims.json root must be an object")
        return
    if data.get("schema_version") != "chat-analysis.maxim.v1":
        report.error("maxims.json: schema_version must be chat-analysis.maxim.v1")
    disclaimer = data.get("disclaimer")
    if not isinstance(disclaimer, str) or "AI 生成" not in disclaimer:
        report.error("maxims.json: disclaimer must state that the interpretation is AI-generated")
    quotes = data.get("quotes")
    if not isinstance(quotes, list):
        report.error("maxims.json: quotes must be an array")
        return
    seen: set[str] = set()
    for index, quote in enumerate(quotes):
        label = f"maxims.json quotes[{index}]"
        if not isinstance(quote, dict):
            report.error(f"{label}: must be an object")
            continue
        for field in REQUIRED_QUOTE_FIELDS:
            if field not in quote:
                report.error(f"{label}: missing field {field}")
        qid = quote.get("quote_id")
        if isinstance(qid, str):
            if qid in seen:
                report.error(f"{label}: duplicate quote_id {qid}")
            seen.add(qid)
        if quote.get("status") not in ("selected", "candidate"):
            report.error(f"{label}: status must be selected or candidate")
        if quote.get("certainty") not in ("high", "medium", "low"):
            report.error(f"{label}: certainty must be high, medium or low")
        text = quote.get("quote_text")
        mid = quote.get("message_id")
        if not isinstance(text, str) or not text.strip():
            report.error(f"{label}: quote_text must be a non-empty string")
        if isinstance(text, str) and text.strip() and isinstance(mid, str) and messages:
            message = messages.get(mid)
            if message is None:
                report.error(f"{label}: message_id not found in normalized input: {mid}")
            else:
                original = message.get("text")
                if message.get("kind") != "text":
                    report.error(f"{label}: message_id is not a kind=text message: {mid}")
                if not isinstance(original, str) or text not in original:
                    report.error(f"{label}: quote_text is not a verbatim substring of message {mid}")
    for relative in pages:
        copied = (output / relative).parent / "maxims.json"
        if copied.is_file():
            other = load_json(copied, f"{relative} copy", report)
            if isinstance(other, dict) and isinstance(quotes, list):
                if other.get("quotes") != quotes:
                    report.error(f"{relative}: maxims.json copy differs from source maxims.json")
    report.info["maxims"] = {"md": md, "data": data_rel, "quotes": len(quotes), "pages": len(pages)}


def validate_text_plays(output: Path, normalized: Path) -> Report:
    report = Report()
    if not output.is_dir():
        report.error(f"output directory not found: {output}")
        return report
    manifest = load_manifest(output, report)
    messages = load_normalized(normalized, report)
    forms: list[str] = []
    mode: str | None = None
    if isinstance(manifest, dict):
        mode = manifest.get("output_mode") if isinstance(manifest.get("output_mode"), str) else None
        raw_forms = manifest.get("forms")
        if isinstance(raw_forms, list):
            forms = [item for item in raw_forms if isinstance(item, str)]
    if not forms and (output / "html").is_dir():
        forms = sorted(path.name for path in (output / "html").iterdir() if path.is_dir())
    for key, checker in (
        ("person_cards", check_person_cards),
        ("chat_poster", check_chat_poster),
    ):
        block = manifest.get(key) if isinstance(manifest, dict) else None
        if not isinstance(block, dict) or block.get("enabled") is not True:
            continue
        checker(output, report, block, forms, mode)
    if isinstance(manifest, dict):
        block = manifest.get("maxims")
        if isinstance(block, dict) and block.get("enabled") is True:
            check_maxims(output, report, block, forms, mode, messages)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".output"))
    parser.add_argument("--normalized", type=Path, default=None)
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--report", type=Path, help="write the result JSON to this path")
    args = parser.parse_args()
    output = args.output.resolve()
    normalized = args.normalized.resolve() if args.normalized else (output / "normalized" / "normalized.jsonl")
    report = validate_text_plays(output, normalized)
    payload = {
        "ok": not report.errors,
        "errors": report.errors,
        "warnings": report.warnings,
        "info": report.info,
    }
    if args.report:
        try:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            print(f"ERROR: cannot write --report {args.report}: {exc}", file=sys.stderr)
            return 1
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"errors: {len(report.errors)}; warnings: {len(report.warnings)}")
        for item in report.errors:
            print(f"ERROR: {item}")
        for item in report.warnings:
            print(f"WARN: {item}")
        if not report.errors:
            print("OK: text-only play checks passed")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
