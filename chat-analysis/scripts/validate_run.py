"""Validate a ChatAnalysis output directory using only the Python standard library."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

REQUIRED_TOP = ("meta", "basic", "time", "content", "interaction", "media", "keywords", "keywords_by_sender", "user_stats", "top_users")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: dict[str, object] = {}

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def sum_values(mapping: object, label: str, report: Report) -> float | None:
    if not isinstance(mapping, dict):
        report.error(f"{label}: expected object")
        return None
    total = 0.0
    for key, value in mapping.items():
        if not is_number(value) or value < 0:
            report.error(f"{label}.{key}: expected non-negative number")
            return None
        total += float(value)
    return total


def parse_date(value: object) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def validate_stats(stats_path: Path, report: Report) -> None:
    if not stats_path.is_file():
        report.error(f"missing {stats_path}")
        return
    try:
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        report.error(f"chat_stats.json is not valid JSON: {exc}")
        return
    if not isinstance(stats, dict):
        report.error("chat_stats.json root must be an object")
        return
    for key in REQUIRED_TOP:
        if key not in stats:
            report.error(f"chat_stats.json missing top-level key: {key}")
    basic = stats.get("basic", {})
    time = stats.get("time", {})
    media = stats.get("media", {})
    user_stats = stats.get("user_stats", {})
    if not all(isinstance(item, dict) for item in (basic, time, media, user_stats)):
        report.error("basic/time/media/user_stats must be objects")
        return
    total = basic.get("total_messages")
    valid = basic.get("valid_messages")
    if not isinstance(total, int) or total < 0:
        report.error("basic.total_messages must be a non-negative integer")
        total = None
    if not isinstance(valid, int) or valid < 0:
        report.error("basic.valid_messages must be a non-negative integer")
        valid = None
    if total is not None and valid is not None and valid > total:
        report.error("basic.valid_messages must not exceed basic.total_messages")
    senders = basic.get("senders")
    sender_total = sum_values(senders, "basic.senders", report)
    if total is not None and sender_total is not None and int(sender_total) != total:
        report.error(f"basic.senders sum {int(sender_total)} does not equal basic.total_messages {total}")
    message_types = basic.get("message_types")
    type_total = sum_values(message_types, "basic.message_types", report)
    if valid is not None and type_total is not None and int(type_total) != valid:
        report.error(f"basic.message_types sum {int(type_total)} does not equal basic.valid_messages {valid}")
    dates = basic.get("dates")
    if isinstance(dates, list):
        if basic.get("active_days") != len(dates):
            report.error(f"basic.active_days {basic.get('active_days')} does not equal len(basic.dates) {len(dates)}")
    else:
        report.warn("basic.dates is not a list; active_days consistency was not checked")
    date_range = basic.get("date_range")
    if isinstance(date_range, dict):
        start = parse_date(date_range.get("start"))
        end = parse_date(date_range.get("end"))
        if start is None or end is None:
            report.error("basic.date_range.start/end must be ISO dates")
        elif start > end:
            report.error("basic.date_range.start is after end")
        elif isinstance(dates, list) and dates:
            parsed_dates = [parse_date(item) for item in dates]
            if all(item is not None for item in parsed_dates):
                if min(parsed_dates) != start or max(parsed_dates) != end:
                    report.error("basic.date_range does not match basic.dates")
    else:
        report.error("basic.date_range must be an object")
    sums: dict[str, int] = {}
    for key in ("hourly", "weekday", "monthly", "daily"):
        if key not in time:
            continue
        subtotal = sum_values(time[key], f"time.{key}", report)
        if subtotal is not None:
            if valid is not None and int(subtotal) > valid:
                report.error(f"time.{key} sum {int(subtotal)} exceeds valid_messages {valid}")
            sums[key] = int(subtotal)
    if len(set(sums.values())) > 1:
        report.error(f"time aggregates have different totals: {sums}")
    for child, parent in (("daily_per_sender", "daily"), ("hourly_per_sender", "hourly")):
        if child in time and isinstance(time[child], dict) and parent in sums:
            child_total = 0
            for owner, mapping in time[child].items():
                subtotal = sum_values(mapping, f"time.{child}.{owner}", report)
                if subtotal is not None:
                    child_total += int(subtotal)
            if child_total != sums[parent]:
                report.error(f"time.{child} sum {child_total} does not equal time.{parent} {sums[parent]}")
    images = media.get("total_images")
    if isinstance(images, int) and images >= 0:
        for key in ("images_by_sender", "images_by_date"):
            if key in media:
                subtotal = sum_values(media[key], f"media.{key}", report)
                if subtotal is not None and int(subtotal) != images:
                    report.error(f"media.{key} sum {int(subtotal)} does not equal media.total_images {images}")
        total_text = media.get("total_text")
        ratio = media.get("image_text_ratio")
        if isinstance(total_text, (int, float)) and total_text > 0 and is_number(ratio):
            expected = images / total_text
            if abs(float(ratio) - expected) > 0.01:
                report.error(f"media.image_text_ratio {ratio} is inconsistent with total_images / total_text ({expected:.4f})")
    else:
        report.error("media.total_images must be a non-negative integer")
    user_total = 0
    for owner, entry in user_stats.items():
        if not isinstance(entry, dict):
            report.error(f"user_stats.{owner} must be an object")
            continue
        count = entry.get("total_messages")
        if isinstance(count, int) and count >= 0:
            user_total += count
        else:
            report.error(f"user_stats.{owner}.total_messages must be a non-negative integer")
    if user_stats and total is not None and user_total != total:
        report.error(f"user_stats total {user_total} does not equal basic.total_messages {total}")
    if isinstance(senders, dict) and user_stats and set(senders) != set(user_stats):
        report.warn("basic.senders and user_stats have different user keys")
    top_users = stats.get("top_users")
    if isinstance(top_users, list) and isinstance(user_stats, dict):
        unknown = [item for item in top_users if item not in user_stats]
        if unknown:
            report.error(f"top_users contains unknown user keys: {unknown}")
    report.info["stats"] = {"total_messages": total, "valid_messages": valid, "users": len(user_stats)}


class HtmlCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))


def validate_markdown(output: Path, report: Report) -> None:
    md_dir = output / "md"
    if not md_dir.is_dir():
        report.error(f"missing {md_dir}")
        return
    files = sorted(md_dir.rglob("*.md"))
    if not files:
        report.error("no Markdown reports found under .output/md")
        return
    for md in files:
        text = md.read_text(encoding="utf-8", errors="replace")
        starts = len(re.findall(r"<!--\s*sensitive-start\b", text))
        ends = len(re.findall(r"<!--\s*sensitive-end\b", text))
        if starts != ends:
            report.error(f"{md.relative_to(output)}: sensitive markers are not balanced ({starts} start, {ends} end)")
    report.info["markdown_files"] = len(files)


def validate_html(output: Path, report: Report) -> None:
    html_dir = output / "html"
    if not html_dir.is_dir():
        report.warn("no html directory found; HTML checks skipped")
        return
    full_index = html_dir / ".full" / "index.html"
    if not full_index.is_file():
        report.error(f"missing {full_index}")
    html_files = sorted(html_dir.rglob("*.html"))
    if not html_files:
        report.error("no HTML files found under .output/html")
        return
    for page in html_files:
        form_root = page.parent
        while form_root.parent != html_dir and form_root.parent != form_root:
            form_root = form_root.parent
        if form_root.parent != html_dir:
            form_root = html_dir
        raw = page.read_text(encoding="utf-8", errors="replace")
        if "<meta charset" not in raw.lower():
            report.error(f"{page.relative_to(output)}: missing meta charset")
        collector = HtmlCollector()
        try:
            collector.feed(raw)
        except Exception as exc:
            report.error(f"{page.relative_to(output)}: HTML parse error: {exc}")
            continue
        html_tags = [attrs for tag, attrs in collector.tags if tag == "html"]
        if not html_tags or not html_tags[0].get("lang"):
            report.error(f"{page.relative_to(output)}: html lang attribute missing")
        for tag, attrs in collector.tags:
            for name, value in attrs.items():
                if name.lower().startswith("on"):
                    report.error(f"{page.relative_to(output)}: event handler attribute {name} on <{tag}>")
                if name.lower() not in {"href", "src"} or not value:
                    continue
                target = value.strip()
                if target.startswith("#"):
                    continue
                parsed = urlparse(target)
                scheme = parsed.scheme.lower()
                if scheme in {"javascript", "data", "vbscript", "file", "blob"}:
                    report.error(f"{page.relative_to(output)}: unsafe URL scheme {scheme} in <{tag} {name}>")
                    continue
                if scheme in {"http", "https"}:
                    if name.lower() == "src":
                        report.error(f"{page.relative_to(output)}: external resource {target} in <{tag} src>")
                    else:
                        report.warn(f"{page.relative_to(output)}: external link {target}")
                    continue
                if scheme:
                    continue
                path_part = unquote(parsed.path)
                if not path_part:
                    continue
                if path_part.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", path_part):
                    report.error(f"{page.relative_to(output)}: absolute path {target}")
                    continue
                candidate = (page.parent / path_part).resolve()
                try:
                    candidate.relative_to(form_root.resolve())
                except ValueError:
                    report.error(f"{page.relative_to(output)}: path escapes its form directory: {target}")
                    continue
                if candidate.is_dir():
                    candidate = candidate / "index.html"
                if not candidate.exists():
                    report.error(f"{page.relative_to(output)}: broken {name} target {target}")
    report.info["html_files"] = len(html_files)


def validate_output(output: Path, stage: str) -> Report:
    report = Report()
    if not output.is_dir():
        report.error(f"output directory not found: {output}")
        return report
    if stage in {"stats", "all"}:
        validate_stats(output / "chat_stats.json", report)
    if stage in {"reports", "all"}:
        validate_markdown(output, report)
    if stage == "all":
        validate_html(output, report)
        if not (output / "README.ai.md").is_file():
            report.error("missing .output/README.ai.md")
        cache = output / ".cache"
        if cache.exists() and any(cache.iterdir()):
            report.warn(".output/.cache still contains files after cleanup")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".output"))
    parser.add_argument("--stage", choices=("stats", "reports", "all"), default="all")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--report", type=Path, help="write the result JSON to this path")
    args = parser.parse_args()
    report = validate_output(args.output.resolve(), args.stage)
    payload = {"ok": not report.errors, "stage": args.stage, "errors": report.errors, "warnings": report.warnings, "info": report.info}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"stage: {args.stage}; errors: {len(report.errors)}; warnings: {len(report.warnings)}")
        for item in report.errors:
            print(f"ERROR: {item}")
        for item in report.warnings:
            print(f"WARN: {item}")
        if not report.errors:
            print("OK: output checks passed")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
