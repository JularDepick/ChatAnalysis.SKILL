"""Validate a ChatAnalysis output directory using only the Python standard library.

Checks chat_stats invariants, Markdown sensitive markers, output_manifest.json,
static HTML forms, and VitePress dist/published trees when the manifest records them.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
import tempfile
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

REQUIRED_TOP = ("meta", "basic", "time", "content", "interaction", "media", "keywords", "keywords_by_sender", "user_stats", "top_users")
ALLOWED_MODES = {"md", "html", "all"}
ALLOWED_ROUTES = {"static", "vitepress"}
ALLOWED_FORMS = (".full", ".pure", ".parts", ".whole", ".sensitive")
SENSITIVE_AWARD_FORMS = (".sensitive", ".parts")
SENSITIVE_AWARD_DETAIL_MODES = ("full_details", "categories_only")
SENSITIVE_AWARD_DETAILS_MIN_CHARS = 20
SENSITIVE_AWARD_EXCERPT_MIN_CHARS = 60
SENSITIVE_AWARD_LONG_TEXT_MIN_CHARS = 400
STATIC_LAYOUTS = {"Standard", "Wide", "Magazine", "Compact"}
STATIC_THEMES = {"Apple", "Nord", "Dracula", "Gruvbox", "Solarized"}
THEME_PALETTE_SIGNATURES = {
    "apple": ("#0065d3", "#0056b3", "#1d1d1f", "#f5f5f7", "#2b94ff", "#98989f"),
    "nord": ("#eceff4", "#2e3440", "#466488", "#8fc4d3", "#8fbcbb", "#d8dee9"),
    "dracula": ("#282a36", "#f8f8f2", "#8d4aa8", "#c29cf9", "#bd93f9", "#ff7575"),
    "gruvbox": ("#fbf1c7", "#282828", "#86570f", "#e4b250", "#fabd2f", "#bdc027"),
    "solarized": ("#fdf6e3", "#002b36", "#1b6193", "#6fb4e5", "#32c0b5", "#eee8d5"),
}
DANGEROUS_URL_SCHEMES = {"javascript", "data", "vbscript", "file", "blob"}
URL_ATTRIBUTES = {
    "href", "src", "poster", "data", "action", "formaction", "cite", "background",
    "longdesc", "usemap", "manifest", "profile", "codebase", "classid", "xlink:href",
}
SRCSET_ATTRIBUTES = {"srcset", "imagesrcset"}
INTERNAL_ARTIFACT_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:chat_stats(?:\.json)?|normalized\.jsonl|conversion_report\.json|"
    r"deep_analysis\.json|README\.ai\.md|output_manifest\.json|validation\.json|"
    r"scripts[/\\][A-Za-z0-9_.-]+\.py)(?![A-Za-z0-9_.-])",
    re.IGNORECASE,
)
INTERNAL_PATH_RE = re.compile(r"(?<![A-Za-z0-9_.-])(?:\.output|\.cache|md|scripts|normalized|vitepress)[/\\]")
PROVENANCE_MARKER_RE = re.compile(
    r"(?:数据来源|统计来源|数据出处|来源说明|数据来自|数据源于|统计来自|统计源于|"
    r"完整数据(?:详)?见|完整数据参?见|数据明细(?:详)?见|原始数据(?:详)?见|"
    r"生成自|生成于|读取自|引用自|详见|参见|详情见|(?:数据)?来源\s*[:：]|source\s*[:：])",
    re.IGNORECASE,
)
FILE_EXT_RE = re.compile(r"\.(json|jsonl|md|py|csv|txt|ts|js|html?)$", re.IGNORECASE)
ESCAPE_PATH_RE = re.compile(r"(?<!\.)\.\.[/\\]")
FILE_URI_RE = re.compile(r"file://[^\s<>\"']+", re.IGNORECASE)
ABSOLUTE_DRIVE_RE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[/\\][^\s<>\"']*")
PROVENANCE_QUOTE_CLASSES = {
    "quote", "quote-text", "chat-quote", "message-text", "chat-text", "chat-message",
    "message-body", "msg-body", "original-text", "transcript",
}
HUMAN_VISIBLE_FIELD_RULES = (
    ("message_id", re.compile(r"(?<![A-Za-z0-9_])message_id(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("derived ID", re.compile(r"(?<![A-Za-z0-9_])derived\s*[:：]\s*#?[0-9a-fA-F]{4,}(?![0-9a-fA-F])", re.IGNORECASE)),
    ("event_id", re.compile(r"(?<![A-Za-z0-9_])event_id(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("interval_id", re.compile(r"(?<![A-Za-z0-9_])interval_id(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("fragment_id", re.compile(r"(?<![A-Za-z0-9_])fragment_id(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("quote_id", re.compile(r"(?<![A-Za-z0-9_])quote_id(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("timestamp_ms", re.compile(r"(?<![A-Za-z0-9_])timestamp_ms(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("timestamp_utc", re.compile(r"(?<![A-Za-z0-9_])timestamp_utc(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("stats_path", re.compile(r"(?<![A-Za-z0-9_])stats_path(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("N_* field", re.compile(r"(?<![A-Za-z0-9_])N_(?:all|V|H|T|E)(?![A-Za-z0-9_])")),
    ("review_method", re.compile(r"(?<![A-Za-z0-9_])review_method(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("stratum assignment", re.compile(r"(?<![A-Za-z0-9_])stratum\s*[=:：]", re.IGNORECASE)),
    ("candidate_shortlist", re.compile(r"(?<![A-Za-z0-9_])candidate_shortlist(?![A-Za-z0-9_])", re.IGNORECASE)),
    ("seed assignment", re.compile(r"(?<![A-Za-z0-9_])seed\s*[=:：]", re.IGNORECASE)),
    ("coverage assignment", re.compile(r"(?<![A-Za-z0-9_])coverage\s*[=:：]", re.IGNORECASE)),
)
HUMAN_QUOTE_CLASSES = frozenset(PROVENANCE_QUOTE_CLASSES) | frozenset({
    "msg", "msg-text", "message", "message-content", "chat-msg", "chat-bubble", "bubble",
    "quote-block", "original-quote",
})
HUMAN_SKIP_TAGS = frozenset({"head", "script", "style", "template", "blockquote", "pre", "code", "kbd", "samp"})
STYLE_COLOR_LITERAL_RE = re.compile(
    r"#[0-9a-fA-F]{3,8}\b|(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch)\s*\(",
    re.IGNORECASE,
)
INLINE_LINK_START_RE = re.compile(r"(?<!\\)(!?)\[([^\]\n]*)\]\(")
AUTOLINK_RE = re.compile(r"<([A-Za-z][A-Za-z0-9+.\-]{1,31}:[^<>\s]+)>")
HTML_TAG_RE = re.compile(r"<(?:[A-Za-z][A-Za-z0-9:-]*)(?:\s[^<>]*)?/?>")
CSS_URL_RE = re.compile(r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)]*))\s*\)", re.IGNORECASE)
CSS_IMPORT_RE = re.compile(r"@import\s+(?:\"([^\"]*)\"|'([^']*)')", re.IGNORECASE)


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
    if "top_users" in stats and not isinstance(top_users, list):
        report.error("top_users must be an array")
    elif isinstance(top_users, list):
        seen_top_users: set[str] = set()
        for index, item in enumerate(top_users):
            if isinstance(item, str):
                report.warn(f"top_users[{index}] uses the legacy string form; prefer an object with alias, messages and share_pct")
                alias: object = item
            elif isinstance(item, dict):
                alias = item.get("alias")
                if not isinstance(alias, str) or not alias.strip():
                    report.error(f"top_users[{index}].alias must be a non-empty string")
                    alias = None
                messages = item.get("messages")
                if "messages" not in item:
                    report.error(f"top_users[{index}].messages is required")
                elif not isinstance(messages, int) or isinstance(messages, bool) or messages < 0:
                    report.error(f"top_users[{index}].messages must be a non-negative integer")
                share = item.get("share_pct")
                if "share_pct" not in item:
                    report.error(f"top_users[{index}].share_pct is required")
                elif not is_number(share) or not math.isfinite(float(share)) or not 0 <= float(share) <= 100:
                    report.error(f"top_users[{index}].share_pct must be a finite number from 0 to 100")
            else:
                report.error(f"top_users[{index}] must be an object with alias, messages and share_pct")
                continue
            if isinstance(alias, str) and alias.strip():
                if isinstance(user_stats, dict) and alias not in user_stats:
                    report.error(f"top_users[{index}].alias references an unknown user_stats key: {alias!r}")
                if alias in seen_top_users:
                    report.error(f"top_users[{index}].alias is duplicated: {alias!r}")
                seen_top_users.add(alias)
    report.info["stats"] = {"total_messages": total, "valid_messages": valid, "users": len(user_stats)}


class HtmlNode:
    __slots__ = ("tag", "attrs", "parent", "children", "text_parts", "in_head", "in_body")

    def __init__(self, tag: str, attrs: dict[str, str | None], parent: "HtmlNode | None", in_head: bool, in_body: bool) -> None:
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.children: list[HtmlNode] = []
        self.text_parts: list[str] = []
        self.in_head = in_head
        self.in_body = in_body


VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class HtmlCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.nodes: list[HtmlNode] = []
        self.comments: list[str] = []
        self.doctype: str | None = None
        self._stack: list[HtmlNode] = []
        self._in_head = False
        self._in_body = False

    def _add_node(self, tag: str, attrs: list[tuple[str, str | None]]) -> HtmlNode:
        attr_dict = dict(attrs)
        parent = self._stack[-1] if self._stack else None
        node = HtmlNode(tag, attr_dict, parent, self._in_head, self._in_body)
        if parent is not None:
            parent.children.append(node)
        self.nodes.append(node)
        self.tags.append((tag, attr_dict))
        return node

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = self._add_node(tag, attrs)
        if tag == "head":
            self._in_head = True
        elif tag == "body":
            self._in_body = True
        if tag not in VOID_TAGS:
            self._stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._add_node(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index].tag == tag:
                del self._stack[index:]
                break
        if tag == "head":
            self._in_head = False
        elif tag == "body":
            self._in_body = False

    def handle_data(self, data: str) -> None:
        if self._stack:
            self._stack[-1].text_parts.append(data)

    def handle_comment(self, data: str) -> None:
        self.comments.append(data)

    def handle_decl(self, decl: str) -> None:
        if decl.lower().startswith("doctype"):
            self.doctype = decl


def node_text(node: HtmlNode, skip_tags: tuple[str, ...] = ("script", "style")) -> str:
    if node.tag in skip_tags:
        return ""
    parts = list(node.text_parts)
    for child in node.children:
        parts.append(node_text(child, skip_tags))
    return "".join(parts)


def has_class(node: HtmlNode, class_name: str) -> bool:
    value = node.attrs.get("class")
    return isinstance(value, str) and class_name in value.split()


def has_ancestor(node: HtmlNode, tag: str | None = None, class_name: str | None = None) -> bool:
    current = node.parent
    while current is not None:
        if tag is not None and current.tag != tag:
            current = current.parent
            continue
        if class_name is not None and not has_class(current, class_name):
            current = current.parent
            continue
        return True
    return False


def descendants(node: HtmlNode) -> list[HtmlNode]:
    result: list[HtmlNode] = []
    for child in node.children:
        result.append(child)
        result.extend(descendants(child))
    return result


def content_roots(collector: HtmlCollector) -> list[HtmlNode]:
    roots = [node for node in collector.nodes if has_class(node, "vp-doc")]
    if not roots:
        roots = [node for node in collector.nodes if node.tag == "main"]
    if roots:
        return roots
    return [node for node in collector.nodes if node.parent is None]


def content_nodes(collector: HtmlCollector) -> list[HtmlNode]:
    roots = content_roots(collector)
    if roots and any(root.in_body or has_class(root, "vp-doc") for root in roots):
        result: list[HtmlNode] = []
        for root in roots:
            result.append(root)
            result.extend(descendants(root))
        return result
    return [node for node in collector.nodes if node.in_body]


def content_text(collector: HtmlCollector) -> str:
    roots = content_roots(collector)
    if roots:
        return "\n".join(node_text(root) for root in roots)
    return "\n".join(node_text(node) for node in collector.nodes if node.parent is None)


def _blank_match(match: re.Match[str]) -> str:
    return re.sub(r"[^\n]", " ", match.group(0))


def _blank_line(line: str) -> str:
    return re.sub(r"[^\n]", " ", line)


def _strip_blockquote_prefix(line: str) -> str:
    while True:
        match = re.match(r"^[ \t]{0,3}>[ \t]?", line)
        if not match:
            return line
        line = line[match.end():]


def _mask_markdown(text: str) -> str:
    masked_lines: list[str] = []
    fence: str | None = None
    for line in text.splitlines(keepends=True):
        view = _strip_blockquote_prefix(line.rstrip("\r\n"))
        stripped = view.strip()
        if fence is not None:
            masked_lines.append(_blank_line(line))
            if re.fullmatch(re.escape(fence[0]) + "{" + str(len(fence)) + ",}", stripped):
                fence = None
            continue
        opening = re.match(r"^[ \t]*(`{3,}|~{3,})", view)
        if opening:
            fence = opening.group(1)
            masked_lines.append(_blank_line(line))
            continue
        masked_lines.append(line)
    masked = "".join(masked_lines)
    masked = re.sub(r"<!--.*?-->", _blank_match, masked, flags=re.DOTALL)
    masked = re.sub(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", _blank_match, masked, flags=re.DOTALL)
    return masked


def markdown_provenance_text(masked: str) -> str:
    lines: list[str] = []
    for line in masked.splitlines(keepends=True):
        if re.match(r"^[ \t]{0,3}>", line) or re.match(r"^ {0,3}\[[^\]]+\]:", line):
            lines.append(_blank_line(line))
        else:
            lines.append(line)
    text = "".join(lines)
    text = re.sub(
        r"<(pre|blockquote|script|style|template)\b[^>]*>.*?</\1\s*>",
        _blank_match,
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    text = re.sub(r"(?<!\\)!?\[([^\]\n]*)\]\([^)\n]*\)", r"\1", text)
    text = re.sub(r"<[^<>]+>", " ", text)
    return text


def _text_snippet(text: str, start: int, end: int, pad: int = 40) -> str:
    segment = text[max(0, start - pad):min(len(text), end + pad)]
    return re.sub(r"\s+", " ", segment).strip()


def _looks_like_disallowed_source_path(token: str) -> bool:
    lowered = token.lower()
    if re.match(r"^(?:https?://|file://)", lowered):
        return True
    if re.match(r"^(?:\.{1,2}[/\\]|[/\\]|[A-Za-z]:[/\\])", token):
        return True
    if re.match(r"^(?:\.output|md|scripts|normalized|html|vitepress)[/\\]", token):
        return True
    if FILE_EXT_RE.search(token):
        if "/" in token or "\\" in token:
            return True
        return token.rsplit(".", 1)[-1].lower() != "md"
    return False


def inspect_visible_provenance(text: str, label: str, report: Report) -> None:
    for match in INTERNAL_ARTIFACT_RE.finditer(text):
        window = text[max(0, match.start() - 80):min(len(text), match.end() + 80)]
        if PROVENANCE_MARKER_RE.search(window):
            report.error(
                f"{label}: visible text cites internal artifact {match.group(0)} beside a data-source marker: "
                f"{_text_snippet(text, match.start(), match.end())!r}"
            )
        else:
            report.warn(
                f"{label}: visible text mentions internal artifact {match.group(0)}; "
                "delivered reports must not reference internal files"
            )
    for match in INTERNAL_PATH_RE.finditer(text):
        report.error(
            f"{label}: visible text references internal output path {match.group(0)!r}: "
            f"{_text_snippet(text, match.start(), match.end())!r}"
        )
    for match in ESCAPE_PATH_RE.finditer(text):
        report.error(
            f"{label}: visible text contains a parent-directory path: "
            f"{_text_snippet(text, match.start(), match.end())!r}"
        )
    for match in FILE_URI_RE.finditer(text):
        report.error(f"{label}: visible text contains a file URL: {match.group(0)!r}")
    for match in ABSOLUTE_DRIVE_RE.finditer(text):
        report.error(f"{label}: visible text contains an absolute file path: {match.group(0)!r}")
    for match in PROVENANCE_MARKER_RE.finditer(text):
        tail = text[match.end():match.end() + 120]
        if re.match(r"[\s*_`]*[:：]?[\s*_`]*https?://", tail, re.IGNORECASE):
            report.error(
                f"{label}: external data-source annotation near {match.group(0)!r}: "
                f"{_text_snippet(text, match.start(), match.end() + 80)!r}"
            )
            continue
        token_match = re.match(r"[\s*_`]*[:：]?[\s*_`]*(<[^>\n]+>|`[^`\n]+`|[^\s,;，；。:：)\]]+)", tail)
        if not token_match:
            continue
        token = token_match.group(1).strip("<>`*_\"'")
        token = token.rstrip(".,;:!?）】)")
        if not token or INTERNAL_ARTIFACT_RE.search(token) or INTERNAL_PATH_RE.search(token):
            continue
        if _looks_like_disallowed_source_path(token):
            report.error(
                f"{label}: data-source marker {match.group(0)!r} points to a file path {token!r}; "
                "delivered reports must not cite internal or external files"
            )


def inspect_markdown_external_text(text: str, label: str, report: Report) -> None:
    for match in re.finditer(r"https?://[^\s<>\"'`]+", text, re.IGNORECASE):
        url = match.group(0).rstrip(".,;:!?)]}")
        report.error(f"{label}: external URL {url} appears in delivered Markdown text; remove it or keep it inside code")


def parse_srcset(value: str) -> list[str]:
    urls: list[str] = []
    for part in value.split(","):
        candidate = part.strip().split()
        if candidate:
            urls.append(candidate[0])
    return urls


def parse_meta_refresh(content: str) -> str | None:
    match = re.search(r"url\s*=\s*(.+)", content, re.IGNORECASE | re.DOTALL)
    if not match:
        return None
    value = match.group(1).strip()
    if value[:1] in {"'", '"'}:
        quote = value[0]
        end = value.find(quote, 1)
        value = value[1:end] if end != -1 else value[1:]
    else:
        value = value.split(";", 1)[0].strip()
    return value or None


def iter_url_attribute_values(tag: str, attrs: dict[str, str | None]) -> list[tuple[str, str]]:
    values: list[tuple[str, str]] = []
    lower_attrs = {str(name).lower(): value for name, value in attrs.items()}
    for raw_name, raw_value in attrs.items():
        if raw_value is None:
            continue
        name = str(raw_name).lower()
        value = raw_value.strip()
        if not value:
            continue
        if name in SRCSET_ATTRIBUTES:
            for candidate in parse_srcset(value):
                values.append((name, candidate))
        elif name in URL_ATTRIBUTES:
            values.append((name, value))
        elif name == "content" and tag.lower() == "meta" and str(lower_attrs.get("http-equiv") or "").strip().lower() == "refresh":
            refresh_url = parse_meta_refresh(value)
            if refresh_url:
                values.append(("content(refresh)", refresh_url))
    return values


def extract_css_urls(css: str) -> list[str]:
    cleaned = re.sub(r"/\*.*?\*/", " ", css, flags=re.DOTALL)
    urls: list[str] = []
    for match in CSS_URL_RE.finditer(cleaned):
        value = (match.group(1) or match.group(2) or match.group(3) or "").strip()
        if value:
            urls.append(value)
    for match in CSS_IMPORT_RE.finditer(cleaned):
        value = (match.group(1) or match.group(2) or "").strip()
        if value:
            urls.append(value)
    return urls


def iter_page_css_urls(collector: HtmlCollector) -> list[str]:
    urls: list[str] = []
    for node in collector.nodes:
        style = node.attrs.get("style")
        if isinstance(style, str):
            urls.extend(extract_css_urls(style))
        if node.tag == "style":
            urls.extend(extract_css_urls("".join(node.text_parts)))
    return urls


def html_provenance_text(collector: HtmlCollector) -> str:
    parts: list[str] = []

    def walk(node: HtmlNode) -> None:
        if node.tag in {"head", "script", "style", "template", "blockquote", "pre"}:
            return
        if "hidden" in node.attrs:
            return
        classes = set(str(node.attrs.get("class") or "").split())
        if classes & PROVENANCE_QUOTE_CLASSES:
            return
        if node.text_parts:
            parts.append("".join(node.text_parts))
        for child in node.children:
            walk(child)

    for node in collector.nodes:
        if node.parent is None:
            walk(node)
    return "\n".join(parts)


def _is_table_header_node(node: HtmlNode) -> bool:
    if node.tag == "th":
        return True
    if str(node.attrs.get("role") or "").strip().lower() == "columnheader":
        return True
    return node.tag == "td" and has_ancestor(node, tag="thead")


def _human_node_is_hidden(node: HtmlNode) -> bool:
    current = node
    while current is not None:
        if current.tag in HUMAN_SKIP_TAGS:
            return True
        if "hidden" in current.attrs or str(current.attrs.get("aria-hidden") or "").strip().lower() == "true":
            return True
        classes = set(str(current.attrs.get("class") or "").split())
        if classes & HUMAN_QUOTE_CLASSES:
            return True
        current = current.parent
    return False


def human_visible_text(collector: HtmlCollector) -> str:
    parts: list[str] = []

    def walk(node: HtmlNode) -> None:
        if node.tag in HUMAN_SKIP_TAGS:
            return
        if "hidden" in node.attrs or str(node.attrs.get("aria-hidden") or "").strip().lower() == "true":
            return
        classes = set(str(node.attrs.get("class") or "").split())
        if classes & HUMAN_QUOTE_CLASSES:
            return
        if _is_table_header_node(node):
            return
        if node.text_parts:
            parts.append("".join(node.text_parts))
        for child in node.children:
            walk(child)

    for node in collector.nodes:
        if node.parent is None:
            walk(node)
    return "\n".join(parts)


def _nearest_time_group(node: HtmlNode) -> HtmlNode | None:
    current = node.parent
    while current is not None:
        if has_class(current, "time-group"):
            return current
        current = current.parent
    return None


def time_group_repeat_groups(collector: HtmlCollector) -> list[tuple[int, int]]:
    groups: list[tuple[int, int]] = []
    for node in collector.nodes:
        if not has_class(node, "time-group"):
            continue
        messages = [child for child in descendants(node) if has_class(child, "msg") and _nearest_time_group(child) is node]
        times = [child for child in descendants(node) if child.tag == "time" and _nearest_time_group(child) is node]
        if len(messages) > 1 and len(times) > 1:
            groups.append((len(messages), len(times)))
    return groups


def validate_human_presentation(
    label: str,
    collector: HtmlCollector,
    report: Report,
    summary: dict[str, object],
) -> None:
    reported: set[tuple[str, str]] = set()
    header_issues = summary.setdefault("table_header_issues", [])
    assert isinstance(header_issues, list)
    for node in collector.nodes:
        if not _is_table_header_node(node):
            continue
        text = node_text(node)
        for field_name, pattern in HUMAN_VISIBLE_FIELD_RULES:
            for match in pattern.finditer(text):
                key = (field_name, match.group(0).lower())
                if key in reported:
                    continue
                reported.add(key)
                report.error(
                    f"{label}: html table header exposes internal field {field_name!r} ({match.group(0)!r}); "
                    "use a human-readable column label instead"
                )
                header_issues.append({"page": label, "field": field_name, "match": match.group(0)})
    attribute_issues = summary.setdefault("attribute_issues", [])
    assert isinstance(attribute_issues, list)
    for node in collector.nodes:
        if _human_node_is_hidden(node):
            continue
        for attr_name in ("aria-label", "title", "alt"):
            value = node.attrs.get(attr_name)
            if not isinstance(value, str) or not value.strip():
                continue
            for field_name, pattern in HUMAN_VISIBLE_FIELD_RULES:
                for match in pattern.finditer(value):
                    key = (field_name, match.group(0).lower())
                    if key in reported:
                        continue
                    reported.add(key)
                    report.error(
                        f"{label}: visible {attr_name} attribute exposes internal field {field_name!r}: {match.group(0)!r}"
                    )
                    attribute_issues.append({"page": label, "attribute": attr_name, "field": field_name, "match": match.group(0)})
    visible_issues = summary.setdefault("visible_text_issues", [])
    assert isinstance(visible_issues, list)
    text = human_visible_text(collector)
    for field_name, pattern in HUMAN_VISIBLE_FIELD_RULES:
        for match in pattern.finditer(text):
            key = (field_name, match.group(0).lower())
            if key in reported:
                continue
            reported.add(key)
            report.error(
                f"{label}: visible text exposes internal field {field_name!r}: "
                f"{_text_snippet(text, match.start(), match.end())!r}"
            )
            visible_issues.append({"page": label, "field": field_name, "match": match.group(0)})
    time_groups = summary.setdefault("time_group_warnings", [])
    assert isinstance(time_groups, list)
    for message_count, time_count in time_group_repeat_groups(collector):
        report.warn(
            f"{label}: time-group has {message_count} .msg elements and {time_count} <time> elements; "
            "a separate <time> per message repeats the group time — keep one group-level <time>"
        )
        time_groups.append({"page": label, "messages": message_count, "times": time_count})


def markdown_reference_entries(text: str) -> list[tuple[int, str, str]]:
    entries: list[tuple[int, str, str]] = []
    for match in INLINE_LINK_START_RE.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        kind = "image" if match.group(1) else "link"
        index = match.end()
        while index < len(text) and text[index] in " \t\r\n":
            index += 1
        if index < len(text) and text[index] == "<":
            end = text.find(">", index + 1)
            if end != -1:
                dest = text[index + 1:end].strip()
                if dest:
                    entries.append((line, kind, dest))
            continue
        start = index
        depth = 0
        while index < len(text):
            char = text[index]
            if char == "\\":
                index += 2
                continue
            if char == "(":
                depth += 1
            elif char == ")":
                if depth == 0:
                    break
                depth -= 1
            elif char.isspace() and depth == 0:
                break
            index += 1
        dest = text[start:index]
        if dest:
            entries.append((line, kind, dest))
    for line_number, line_text in enumerate(text.splitlines(), 1):
        match = re.match(r"^ {0,3}\[([^\]]+)\]:[ \t]*(?:<([^>\n]+)>|(\S+))", line_text)
        if match:
            dest = match.group(2) or match.group(3)
            if dest:
                entries.append((line_number, "reference definition", dest))
    for match in AUTOLINK_RE.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        entries.append((line, "autolink", match.group(1)))
    for match in HTML_TAG_RE.finditer(text):
        parser = HtmlCollector()
        try:
            parser.feed(match.group(0))
        except Exception:
            continue
        line = text.count("\n", 0, match.start()) + 1
        for tag, attrs in parser.tags:
            for attr_name, value in iter_url_attribute_values(tag, attrs):
                entries.append((line, f"HTML <{tag} {attr_name}>", value))
            style = attrs.get("style")
            if isinstance(style, str):
                for css_url in extract_css_urls(style):
                    entries.append((line, f"HTML <{tag} style url()>", css_url))
    entries.sort(key=lambda item: item[0])
    return entries


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root.resolve())
        return True
    except ValueError:
        return False


def has_internal_artifact_reference(value: str) -> bool:
    return bool(INTERNAL_ARTIFACT_RE.search(value)) or bool(INTERNAL_PATH_RE.search(value))


def validate_markdown_reference(dest: str, base_dir: Path, md_root: Path, prefix: str, report: Report) -> bool:
    kind, detail, path_part = classify_reference(dest)
    if kind in {"anchor", "empty"}:
        return True
    if kind == "dangerous":
        report.error(f"{prefix}: unsafe URL scheme {detail} in delivered Markdown")
        return False
    if kind == "external":
        report.error(f"{prefix}: external URL {detail} is not allowed; delivered Markdown must stay inside md/")
        return False
    if kind == "absolute":
        report.error(f"{prefix}: absolute path {detail} is not allowed in delivered Markdown")
        return False
    candidate = (base_dir / path_part.replace("\\", "/")).resolve()
    if not _is_within(candidate, md_root):
        report.error(f"{prefix}: link target escapes md/ root: {detail}")
        return False
    if has_internal_artifact_reference(path_part):
        report.error(f"{prefix}: link references an internal artifact path: {detail}")
        return False
    if not candidate.exists():
        report.error(f"{prefix}: broken link target: {detail}")
        return False
    return True


def verify_isolated_markdown_copy(md_dir: Path) -> bool:
    try:
        with tempfile.TemporaryDirectory(prefix="chat-analysis-md-isolation-") as temporary:
            destination = Path(temporary) / "nested" / "deploy" / "md"
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(md_dir, destination)
            root = destination.resolve()
            for md in sorted(root.rglob("*.md")):
                text = md.read_text(encoding="utf-8", errors="replace")
                masked = _mask_markdown(text)
                for _, _, dest in markdown_reference_entries(masked):
                    kind, _, path_part = classify_reference(dest)
                    if kind in {"anchor", "empty"}:
                        continue
                    if kind != "local":
                        return False
                    candidate = (md.parent / path_part.replace("\\", "/")).resolve()
                    if not _is_within(candidate, root) or not candidate.exists():
                        return False
            return True
    except OSError:
        return False


def record_isolation(report: Report, system: str, ok: bool) -> None:
    summary = report.info.get("delivery_isolation")
    if not isinstance(summary, dict):
        summary = {"systems_checked": [], "isolated_copy_ok": True, "failed_systems": []}
        report.info["delivery_isolation"] = summary
    systems = summary["systems_checked"]
    if isinstance(systems, list) and system not in systems:
        systems.append(system)
    if not ok:
        summary["isolated_copy_ok"] = False
        failed = summary["failed_systems"]
        if isinstance(failed, list) and system not in failed:
            failed.append(system)


def validate_markdown(output: Path, report: Report) -> None:
    md_dir = output / "md"
    if not md_dir.is_dir():
        report.error(f"missing {md_dir}")
        return
    files = sorted(md_dir.rglob("*.md"))
    if not files:
        report.error(f"no Markdown reports found under {md_dir}")
        return
    md_root = md_dir.resolve()
    links_ok = True
    for md in files:
        text = md.read_text(encoding="utf-8", errors="replace")
        starts = len(re.findall(r"<!--\s*sensitive-start\b", text))
        ends = len(re.findall(r"<!--\s*sensitive-end\b", text))
        if starts != ends:
            report.error(f"{md.relative_to(output)}: sensitive markers are not balanced ({starts} start, {ends} end)")
        label = md.relative_to(output).as_posix()
        masked = _mask_markdown(text)
        for line, kind, dest in markdown_reference_entries(masked):
            prefix = f"{label}:{line} ({kind})"
            if not validate_markdown_reference(dest, md.parent, md_root, prefix, report):
                links_ok = False
        prose = markdown_provenance_text(masked)
        inspect_visible_provenance(prose, label, report)
        inspect_markdown_external_text(prose, label, report)
    report.info["markdown_files"] = len(files)
    copy_ok = verify_isolated_markdown_copy(md_dir) if links_ok else False
    if links_ok and not copy_ok:
        report.error("md: isolated-copy validation failed; a relative target is missing or escapes the copied md/ directory")
    record_isolation(report, "md", links_ok and copy_ok)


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


def css_has_reduced_motion(css: str) -> bool:
    pattern = re.compile(r"@media[^{]*prefers-reduced-motion\s*:\s*reduce[^{]*\{", re.IGNORECASE)
    for match in pattern.finditer(css):
        index = match.end() - 1
        depth = 0
        end = index
        while end < len(css):
            if css[end] == "{":
                depth += 1
            elif css[end] == "}":
                depth -= 1
                if depth == 0:
                    break
            end += 1
        block = css[index:end + 1]
        if re.search(r"(?:animation|transition)(?:-duration)?\s*:", block, re.IGNORECASE):
            return True
    return False


def css_has_focus_visible_outline(css: str) -> bool:
    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", css, re.DOTALL):
        selector, body = match.groups()
        if ":focus-visible" not in selector:
            continue
        for declaration in body.split(";"):
            outline = re.match(r"\s*outline(?:-color|-style|-width)?\s*:\s*(.*)", declaration, re.IGNORECASE | re.DOTALL)
            if outline and not re.match(r"(?:none|0(?:\s|!|$)|transparent)", outline.group(1).strip(), re.IGNORECASE):
                return True
    return False


def css_has_danger_title_pseudo_content(css: str) -> bool:
    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", css, re.DOTALL):
        selector, body = match.groups()
        if re.search(r"\.danger-title(?:::?before|:::?after)", selector, re.IGNORECASE) and re.search(r"content\s*:", body, re.IGNORECASE):
            return True
    return False


def is_focusable(node: HtmlNode) -> bool:
    attrs = node.attrs
    if "disabled" in attrs:
        return False
    if node.tag in {"button", "select", "textarea", "summary"}:
        return True
    if node.tag == "input":
        return str(attrs.get("type") or "").lower() != "hidden"
    if node.tag in {"a", "area"} and attrs.get("href") is not None:
        return True
    if node.tag in {"iframe", "object", "embed"}:
        return True
    if node.tag in {"audio", "video"} and "controls" in attrs:
        return True
    tabindex = attrs.get("tabindex")
    if tabindex is not None:
        try:
            return int(str(tabindex)) >= 0
        except ValueError:
            return False
    return False


def is_sensitive_details(node: HtmlNode) -> bool:
    if node.tag != "details":
        return False
    for child in descendants(node):
        if child.tag == "summary" and "敏感" in node_text(child):
            return True
        if has_class(child, "danger-block"):
            return True
    return False


def count_sensitive_details(collector: HtmlCollector) -> int:
    return sum(1 for node in content_nodes(collector) if is_sensitive_details(node))


def count_ordinary_blockquotes(collector: HtmlCollector) -> int:
    return sum(1 for node in content_nodes(collector) if node.tag == "blockquote" and not has_ancestor(node, tag="details"))


def _ui_issue(report: Report, strict: bool, message: str) -> None:
    if strict:
        report.error(message)
    else:
        report.warn(message)


def validate_page_ui(page: Path, rel_page: str, form_root: Path, collector: HtmlCollector, route: str, strict_static: bool, report: Report) -> None:
    label = str(rel_page).replace(chr(92), "/")
    if not collector.doctype:
        _ui_issue(report, strict_static, f"{label}: missing <!doctype html>")
    viewport = [node for node in collector.nodes if node.tag == "meta" and str(node.attrs.get("name") or "").lower() == "viewport"]
    if not viewport:
        _ui_issue(report, strict_static, f"{label}: missing viewport meta")
    elif "width=device-width" not in str(viewport[0].attrs.get("content") or "").lower():
        _ui_issue(report, strict_static, f"{label}: viewport meta must include width=device-width")
    if route == "static":
        skip_links = [node for node in collector.nodes if node.tag == "a" and has_class(node, "skip-link")]
        if not skip_links:
            _ui_issue(report, strict_static, f"{label}: missing <a class=\"skip-link\">")
        else:
            skip = skip_links[0]
            if skip.attrs.get("href") != "#main-content":
                _ui_issue(report, strict_static, f"{label}: skip-link must target #main-content")
            if not skip.in_body:
                _ui_issue(report, strict_static, f"{label}: skip-link must be inside body")
            first_focusable = next((node for node in collector.nodes if node.in_body and is_focusable(node)), None)
            if first_focusable is not skip:
                _ui_issue(report, strict_static, f"{label}: skip-link must be the first focusable element in body")
        mains = [node for node in collector.nodes if node.tag == "main"]
        main_targets = [node for node in mains if node.attrs.get("id") == "main-content"]
        if not main_targets:
            _ui_issue(report, strict_static, f"{label}: missing <main id=\"main-content\">")
        elif main_targets[0].attrs.get("tabindex") != "-1":
            _ui_issue(report, strict_static, f"{label}: <main id=\"main-content\"> must have tabindex=\"-1\"")
        if len(main_targets) > 1:
            _ui_issue(report, strict_static, f"{label}: multiple <main id=\"main-content\"> elements")
        style_links = []
        theme_scripts = []
        for node in collector.nodes:
            if node.tag == "link" and "stylesheet" in str(node.attrs.get("rel") or "").lower().split() and node.attrs.get("href"):
                href = str(node.attrs.get("href"))
                parsed_href = urlparse(href)
                if not parsed_href.scheme and not parsed_href.path.startswith("/"):
                    target = (page.parent / unquote(parsed_href.path)).resolve()
                    if target == (form_root / ".assets" / "style.css").resolve():
                        style_links.append(node)
            if node.tag == "script" and node.attrs.get("src"):
                src = str(node.attrs.get("src"))
                parsed_src = urlparse(src)
                if Path(unquote(parsed_src.path)).name == "theme.js":
                    theme_scripts.append(node)
                    if parsed_src.scheme or parsed_src.path.startswith("/") or parsed_src.path.startswith(chr(92)) or re.match(r"^[A-Za-z]:", parsed_src.path):
                        _ui_issue(report, strict_static, f"{label}: theme.js must use a relative path")
                    else:
                        target = (page.parent / unquote(parsed_src.path)).resolve()
                        if target != (form_root / ".assets" / "theme.js").resolve():
                            _ui_issue(report, strict_static, f"{label}: theme.js must resolve to this form's .assets/theme.js")
                    if not node.in_head:
                        _ui_issue(report, strict_static, f"{label}: theme.js must be loaded in head")
                    if "defer" in node.attrs or "async" in node.attrs:
                        _ui_issue(report, strict_static, f"{label}: theme.js must be synchronous, without defer or async")
        if not style_links:
            _ui_issue(report, strict_static, f"{label}: missing stylesheet link to this form's .assets/style.css")
        elif not any(node.in_head for node in style_links):
            _ui_issue(report, strict_static, f"{label}: .assets/style.css should be linked in head")
        if len(theme_scripts) != 1:
            _ui_issue(report, strict_static, f"{label}: expected exactly one theme.js script, found {len(theme_scripts)}")
    else:
        for node in collector.nodes:
            for attr_name in node.attrs:
                if attr_name.lower() == "data-theme":
                    report.error(f"{label}: VitePress must not inject a data-theme attribute")
            if node.tag == "script":
                src = str(node.attrs.get("src") or "")
                if src and Path(unquote(urlparse(src).path)).name == "theme.js":
                    report.error(f"{label}: VitePress must not load the static theme.js script")
                if not src and "data-theme" in "".join(node.text_parts):
                    report.error(f"{label}: VitePress must not inject data-theme initialization")
        skip_links = [node for node in collector.nodes if node.tag == "a" and (has_class(node, "skip-link") or has_class(node, "VPSkipLink"))]
        if not skip_links:
            report.warn(f"{label}: VitePress page has no skip link")
        else:
            href = str(skip_links[0].attrs.get("href") or "")
            if href.startswith("#") and href[1:]:
                target = next((node for node in collector.nodes if node.attrs.get("id") == href[1:]), None)
                if target is None:
                    report.warn(f"{label}: VitePress skip link target {href} is missing")
                elif not is_focusable(target) and target.attrs.get("tabindex") != "-1":
                    report.warn(f"{label}: VitePress skip link target {href} is not focusable; keyboard users may not reach main content")
        if not any(node.tag == "main" for node in collector.nodes):
            report.warn(f"{label}: VitePress page has no <main> landmark")
    for table in [node for node in content_nodes(collector) if node.tag == "table"]:
        table_issue = report.error if strict_static else report.warn
        captions = [node for node in descendants(table) if node.tag == "caption" and node_text(node).strip()]
        if not captions:
            table_issue(f"{label}: table is missing a non-empty <caption>")
        for header in [node for node in descendants(table) if node.tag == "th"]:
            if str(header.attrs.get("scope") or "").lower() not in {"col", "row", "colgroup", "rowgroup"}:
                table_issue(f"{label}: <th> is missing a valid scope")
        wrappers = []
        current = table.parent
        while current is not None:
            if has_class(current, "table-scroll"):
                wrappers.append(current)
            current = current.parent
        if not wrappers:
            table_issue(f"{label}: table is not wrapped in .table-scroll")
        else:
            wrapper = wrappers[0]
            if wrapper.attrs.get("tabindex") != "0":
                table_issue(f"{label}: .table-scroll must have tabindex=\"0\"")
            if not (str(wrapper.attrs.get("aria-label") or "").strip() or str(wrapper.attrs.get("aria-labelledby") or "").strip()):
                table_issue(f"{label}: .table-scroll needs aria-label or aria-labelledby")
    for node in content_nodes(collector):
        if has_class(node, "danger-block"):
            visible = any((has_class(child, "danger-title") or child.tag == "summary") and node_text(child).strip() for child in descendants(node))
            if not visible:
                current = node.parent
                while current is not None and not visible:
                    if current.tag == "details":
                        visible = any(child.tag == "summary" and node_text(child).strip() for child in current.children)
                    current = current.parent
            if not visible:
                report.error(f"{label}: .danger-block lacks visible .danger-title or summary text")
        if has_class(node, "danger-title") and not node_text(node).strip():
            report.error(f"{label}: .danger-title must contain visible text")


def validate_form_assets(report: Report, form: str, form_root: Path, pages: list[tuple[Path, str, HtmlCollector]], route: str, strict_static: bool) -> None:
    css_parts: list[str] = []
    for path in sorted(form_root.rglob("*.css")):
        if path.is_file():
            try:
                css_parts.append(path.read_text(encoding="utf-8", errors="replace"))
            except OSError as exc:
                report.warn(f"{form}: cannot read stylesheet {path.name}: {exc}")
    for _, _, collector in pages:
        for node in collector.nodes:
            if node.tag == "style":
                css_parts.append("".join(node.text_parts))
    css = "\n".join(css_parts)
    if not css_has_reduced_motion(css):
        _ui_issue(report, strict_static, f"{form}: CSS has no @media (prefers-reduced-motion: reduce) rule disabling animation or transition")
    if not css_has_focus_visible_outline(css):
        _ui_issue(report, strict_static, f"{form}: CSS has no visible :focus-visible outline")
    if css_has_danger_title_pseudo_content(css):
        report.error(f"{form}: .danger-title text must be a real text node, not generated by CSS ::before/::after content")
    if route == "static":
        theme_path = form_root / ".assets" / "theme.js"
        if theme_path.is_file():
            try:
                theme_text = theme_path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                report.warn(f"{form}: cannot read theme.js: {exc}")
                theme_text = ""
            if theme_text:
                required = ("data-theme", "prefers-color-scheme", "localStorage", "beforeprint", "afterprint")
                missing = [token for token in required if token not in theme_text]
                if missing:
                    _ui_issue(report, strict_static, f"{form}: theme.js is missing required behavior hooks: {', '.join(missing)}")


def _strip_css_noise(css: str) -> str:
    cleaned = re.sub(r"/\*.*?\*/", " ", css, flags=re.DOTALL)
    return re.sub(r"url\([^)]*\)", "url()", cleaned, flags=re.IGNORECASE)


def css_color_literal(text: str) -> str | None:
    match = STYLE_COLOR_LITERAL_RE.search(_strip_css_noise(text))
    return match.group(0) if match else None


def _is_colorish_variable(name: str) -> bool:
    return bool(re.search(r"colou?r|(?:^|-)bg(?:-|$)|background|surface|ink|text|accent|link|focus|border|shadow|fill|stroke|theme|warn|danger|success|muted", name))


def _private_style_color_issue(css: str) -> str | None:
    cleaned = _strip_css_noise(css)
    bodies = [match.group(1) for match in re.finditer(r"\{([^{}]*)\}", cleaned)]
    for body in bodies:
        literal = STYLE_COLOR_LITERAL_RE.search(body)
        if literal:
            return f"hardcoded color {literal.group(0)!r}"
    for body in bodies:
        for match in re.finditer(r"(?:^|;)\s*([A-Za-z][A-Za-z0-9-]*)\s*:\s*([^;]*)", body):
            name = match.group(1).lower()
            if name not in {"background", "fill", "stroke", "box-shadow", "text-shadow"} and not name.endswith("color"):
                continue
            value = match.group(2).strip().lower()
            if value.startswith("var(") or value in {"inherit", "currentcolor", "transparent", "unset", "revert", "revert-layer", "initial"}:
                continue
            return f"color declaration {name!r}"
    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", cleaned, re.DOTALL):
        selector, body = match.group(1), match.group(2)
        if not re.search(r":root\b|\bhtml\b|\[data-theme", selector, re.IGNORECASE):
            continue
        for var in re.finditer(r"(?:^|;)\s*(--[A-Za-z0-9_-]+)\s*:\s*([^;]*)", body):
            if _is_colorish_variable(var.group(1).lower()):
                return f"theme color variable {var.group(1)!r}"
    return None


def css_theme_definition_evidence(css: str) -> tuple[bool, bool]:
    cleaned = re.sub(r"/\*.*?\*/", " ", css, flags=re.DOTALL)
    dark = bool(re.search(r"data-theme\s*=\s*[\"']?dark\b|prefers-color-scheme\s*:\s*dark\b|color-scheme\s*:[^;{}]*\bdark\b|[^A-Za-z0-9_-]\.dark(?![A-Za-z0-9_-])", cleaned, re.IGNORECASE))
    light = bool(re.search(r"data-theme\s*=\s*[\"']?light\b|prefers-color-scheme\s*:\s*light\b|color-scheme\s*:[^;{}]*\blight\b", cleaned, re.IGNORECASE))
    if not light:
        for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", cleaned, re.DOTALL):
            selector, body = match.group(1), match.group(2)
            if not re.search(r":root\b|\bhtml\b", selector, re.IGNORECASE):
                continue
            if css_color_literal(body) or re.search(r"(?:^|;)\s*--[A-Za-z0-9_-]+\s*:", body) or re.search(r"color-scheme\s*:", body, re.IGNORECASE):
                light = True
                break
    return light, dark


def _form_relative_label(target: Path, output: Path) -> str:
    try:
        return target.resolve().relative_to(output.resolve()).as_posix()
    except ValueError:
        return str(target)


def validate_theme_consistency(
    output: Path,
    report: Report,
    form_name: str,
    form_root: Path,
    pages: list[tuple[Path, str, HtmlCollector]],
    route: str,
    strict_static: bool,
) -> dict[str, object]:
    stylesheets: dict[str, set[str]] = {}
    theme_scripts: dict[str, set[str]] = {}
    page_stylesheets: dict[str, list[str]] = {}
    page_themes: dict[str, list[str]] = {}
    private_issues: list[dict[str, str]] = []
    inline_issues: list[dict[str, str]] = []
    errors_before = len(report.errors)
    warnings_before = len(report.warnings)
    for page, rel, collector in pages:
        label = f"html/{form_name}/{rel}"
        page_style_names: list[str] = []
        page_theme_names: list[str] = []
        for node in collector.nodes:
            href = node.attrs.get("href")
            if node.tag == "link" and "stylesheet" in str(node.attrs.get("rel") or "").lower().split() and href:
                parsed = urlparse(str(href))
                if not parsed.scheme and not parsed.netloc and parsed.path:
                    target = (page.parent / unquote(parsed.path)).resolve()
                    name = _form_relative_label(target, output)
                    stylesheets.setdefault(name, set()).add(label)
                    if name not in page_style_names:
                        page_style_names.append(name)
            src = node.attrs.get("src")
            if node.tag == "script" and src:
                parsed = urlparse(str(src))
                if (
                    not parsed.scheme
                    and not parsed.netloc
                    and parsed.path
                    and Path(unquote(parsed.path)).name.lower() == "theme.js"
                ):
                    target = (page.parent / unquote(parsed.path)).resolve()
                    name = _form_relative_label(target, output)
                    theme_scripts.setdefault(name, set()).add(label)
                    if name not in page_theme_names:
                        page_theme_names.append(name)
            if node.tag == "style" and not has_ancestor(node, tag="template"):
                issue = _private_style_color_issue("".join(node.text_parts))
                if issue:
                    report.error(f"{label}: page-private <style> overrides theme colors: {issue}")
                    private_issues.append({"page": label, "detail": issue})
            style_attr = node.attrs.get("style")
            if isinstance(style_attr, str) and style_attr.strip():
                literal = css_color_literal(style_attr)
                if literal:
                    report.error(f"{label}: inline style contains hardcoded color {literal!r}")
                    inline_issues.append({"page": label, "color": literal})
        page_stylesheets[label] = page_style_names
        page_themes[label] = page_theme_names
    style_names = sorted(stylesheets)
    theme_names = sorted(theme_scripts)
    theme_definitions: dict[str, bool] | None = None
    missing_style_pages: list[str] = []
    missing_theme_pages: list[str] = []
    if route == "static":
        shared_css = _form_relative_label((form_root / ".assets" / "style.css").resolve(), output)
        shared_theme = _form_relative_label((form_root / ".assets" / "theme.js").resolve(), output)
        missing_style_pages = [name for name, values in page_stylesheets.items() if shared_css not in values]
        missing_theme_pages = [name for name, values in page_themes.items() if shared_theme not in values]
        for page_label in missing_style_pages:
            found = page_stylesheets[page_label]
            _ui_issue(
                report,
                strict_static,
                f"theme consistency: {page_label} does not link the shared stylesheet {shared_css} "
                f"(found {', '.join(found) if found else 'no stylesheet link'}); depth-adjusted relative paths must still resolve to it",
            )
        for page_label in missing_theme_pages:
            found = page_themes[page_label]
            _ui_issue(
                report,
                strict_static,
                f"theme consistency: {page_label} does not load the shared theme script {shared_theme} "
                f"(found {', '.join(found) if found else 'no theme.js script'}); depth-adjusted relative paths must still resolve to it",
            )
        if not stylesheets:
            _ui_issue(report, strict_static, f"theme consistency: html/{form_name} pages load no shared stylesheet; expected {shared_css}")
        elif shared_css not in stylesheets:
            _ui_issue(report, strict_static, f"theme consistency: html/{form_name} pages do not load the shared stylesheet {shared_css} (found {', '.join(style_names)})")
        if len(stylesheets) > 1:
            _ui_issue(report, strict_static, f"theme consistency: html/{form_name} pages reference {len(stylesheets)} different stylesheet paths; every page must share one .assets/style.css ({', '.join(style_names)})")
        if not theme_scripts:
            _ui_issue(report, strict_static, f"theme consistency: html/{form_name} pages load no shared theme script; expected {shared_theme}")
        elif shared_theme not in theme_scripts:
            _ui_issue(report, strict_static, f"theme consistency: html/{form_name} pages do not load the shared theme script {shared_theme} (found {', '.join(theme_names)})")
        if len(theme_scripts) > 1:
            _ui_issue(report, strict_static, f"theme consistency: html/{form_name} pages reference {len(theme_scripts)} different theme scripts; every page must share one .assets/theme.js ({', '.join(theme_names)})")
        style_path = form_root / ".assets" / "style.css"
        if not style_path.is_file():
            _ui_issue(report, strict_static, f"theme consistency: html/{form_name} is missing shared stylesheet .assets/style.css")
        else:
            try:
                css_text = style_path.read_text(encoding="utf-8", errors="replace")
            except OSError as exc:
                report.warn(f"theme consistency: html/{form_name}/.assets/style.css cannot be read: {exc}")
                css_text = ""
            light, dark = css_theme_definition_evidence(css_text) if css_text else (False, False)
            theme_definitions = {"light": light, "dark": dark}
            if not (light and dark):
                missing = [name for name, ok in (("light", light), ("dark", dark)) if not ok]
                _ui_issue(
                    report,
                    strict_static,
                    f"theme consistency: html/{form_name}/.assets/style.css lacks explicit {' and '.join(missing)} theme definition evidence; "
                    "expected a light :root palette and a dark [data-theme=\"dark\"] or prefers-color-scheme: dark definition",
                )
        theme_path = form_root / ".assets" / "theme.js"
        if not theme_path.is_file():
            _ui_issue(report, strict_static, f"theme consistency: html/{form_name} is missing shared theme script .assets/theme.js")
    ok = len(report.errors) == errors_before and len(report.warnings) == warnings_before
    return {
        "pages": len(pages),
        "ok": ok,
        "stylesheets": style_names,
        "theme_scripts": theme_names,
        "theme_definitions": theme_definitions,
        "page_private_style_overrides": len(private_issues),
        "inline_style_color_overrides": len(inline_issues),
        "pages_missing_shared_stylesheet": len(missing_style_pages),
        "pages_missing_shared_theme_script": len(missing_theme_pages),
        "missing_stylesheet_pages": missing_style_pages,
        "missing_theme_script_pages": missing_theme_pages,
        "private_style_issues": private_issues,
        "inline_style_issues": inline_issues,
    }


def validate_vitepress_manifest(output: Path, report: Report, forms: list[str], vp: object) -> list[dict[str, object]]:
    if not isinstance(vp, dict):
        report.error("output_manifest.json: vitepress must be an object for the vitepress route")
        return []
    version = vp.get("version")
    if not isinstance(version, str) or not version.strip():
        report.error("output_manifest.json: vitepress.version is required")
    base = vp.get("base")
    base_is_relative = base == "./"
    if not base_is_relative:
        if isinstance(base, str) and base.startswith("/"):
            detail = f"vitepress.base {base!r} is root-absolute, root-absolute output fails the relative-path gate"
        else:
            detail = f"vitepress.base must be './' (got {base!r})"
        report.error(
            f"output_manifest.json: {detail}; "
            "root-absolute output fails the relative-path gate; "
            "use base './' or disable build-time hash/post-processing"
        )
    relocatable = vp.get("relocatable")
    if not isinstance(relocatable, bool):
        report.error("output_manifest.json: vitepress.relocatable must be a boolean")
    elif base_is_relative and not relocatable:
        report.error("output_manifest.json: vitepress.relocatable must be true exactly when base is ./")
    elif not base_is_relative and relocatable:
        report.warn("output_manifest.json: vitepress.relocatable should be false when base is not './'")
    if vp.get("clean_urls") is True:
        report.warn("output_manifest.json: VitePress clean_urls is true; server rewrite support is required and link checks may be incomplete")
    if not isinstance(vp.get("install_authorized"), bool):
        report.warn("output_manifest.json: vitepress.install_authorized should be a boolean")
    sites = vp.get("sites")
    if not isinstance(sites, list) or not sites:
        report.error("output_manifest.json: vitepress.sites must be a non-empty array")
        return []
    valid_sites: list[dict[str, object]] = []
    seen: set[str] = set()
    for index, site in enumerate(sites):
        if not isinstance(site, dict):
            report.error(f"output_manifest.json: vitepress.sites[{index}] must be an object")
            continue
        form = site.get("form")
        if form not in ALLOWED_FORMS:
            report.error(f"output_manifest.json: vitepress.sites[{index}].form is invalid: {form!r}")
            continue
        if form not in forms:
            report.error(f"output_manifest.json: vitepress.sites[{index}].form {form} is not listed in forms")
        if form in seen:
            report.error(f"output_manifest.json: duplicate VitePress site for {form}")
        seen.add(form)
        entry = site.get("entry")
        if not is_safe_relative(entry):
            report.error(f"output_manifest.json: vitepress.sites[{index}].entry must be a safe relative path")
        for key in ("source", "dist", "published"):
            value = site.get(key)
            if not is_safe_relative(value):
                report.error(f"output_manifest.json: vitepress.sites[{index}].{key} must be a safe relative path")
                continue
            directory = output / str(value)
            if not directory.is_dir():
                report.error(f"missing VitePress {key} directory: {value}")
            if key in {"dist", "published"} and is_safe_relative(entry):
                if not (directory / str(entry)).is_file():
                    report.error(f"missing VitePress {key} entry: {value}/{entry}")
        source = site.get("source")
        if is_safe_relative(source):
            source_dir = output / str(source)
            if source_dir.is_dir():
                if not (source_dir / ".vitepress").is_dir():
                    report.error(f"VitePress source missing .vitepress directory: {source}")
                if not any(source_dir.rglob("*.md")):
                    report.error(f"VitePress source has no Markdown pages: {source}")
        valid_sites.append(site)
    for form in forms:
        if form not in seen:
            report.error(f"output_manifest.json: selected form {form} has no VitePress site mapping")
    return valid_sites


def markdown_sensitive_marker_count(output: Path) -> int:
    md_dir = output / "md"
    if not md_dir.is_dir():
        return 0
    total = 0
    for md in md_dir.rglob("*.md"):
        try:
            text = md.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        total += len(re.findall(r"<!--\s*sensitive-start\b", text))
    return total


def has_substantive_content(collector: HtmlCollector) -> bool:
    for node in content_nodes(collector):
        if node.tag in {"p", "blockquote", "pre", "td", "th", "li", "figcaption", "caption"} and node_text(node).strip():
            return True
        if node.tag in {"svg", "canvas"}:
            return True
    return False


def json_list_length(path: Path, key: str) -> int | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(data, dict) and isinstance(data.get(key), list):
        return len(data[key])
    return None


def validate_content_invariants(output: Path, report: Report, manifest: dict[str, object] | None, pages_by_form: dict[str, list[tuple[Path, str, HtmlCollector]]], route: str) -> None:
    markers = markdown_sensitive_marker_count(output)
    full_pages = pages_by_form.get(".full", [])
    pure_pages = pages_by_form.get(".pure", [])
    issue = report.error if manifest is not None else report.warn
    for _, rel, collector in full_pages:
        if any(re.search(r"sensitive-(?:start|end)\b", comment, re.IGNORECASE) for comment in collector.comments):
            issue(f"html/.full/{rel}: controlled sensitive marker remains an HTML comment; convert each marker to an independent <details>")
    for _, rel, collector in pure_pages:
        if any(re.search(r"sensitive-(?:start|end)\b", comment, re.IGNORECASE) for comment in collector.comments):
            issue(f"html/.pure/{rel}: sensitive marker comment remains after filtering")
    if markers > 0:
        if full_pages:
            sensitive_details = sum(count_sensitive_details(collector) for _, _, collector in full_pages)
            if sensitive_details < markers:
                issue(f"html/.full: found {sensitive_details} sensitive <details> block(s) for {markers} Markdown marker(s); every marker needs its own visible <details> block")
        else:
            report.warn("Markdown has sensitive markers but html/.full is absent; HTML conversion was not checked")
        if pure_pages:
            leaked = sum(count_sensitive_details(collector) for _, _, collector in pure_pages)
            if leaked:
                issue(f"html/.pure: found {leaked} sensitive <details> block(s); .pure must remove every sensitive block")
    full_by_rel = {rel: collector for _, rel, collector in full_pages if rel != "404.html"}
    for _, rel, pure_collector in pure_pages:
        if rel == "404.html" or rel not in full_by_rel:
            continue
        full_quotes = count_ordinary_blockquotes(full_by_rel[rel])
        pure_quotes = count_ordinary_blockquotes(pure_collector)
        if full_quotes > 0 and pure_quotes == 0:
            issue(f"html/.pure/{rel}: all {full_quotes} ordinary blockquote(s) from the same .full page were removed; evidence quotes or scope statements may have been lost")
        elif pure_quotes < full_quotes:
            report.warn(f"html/.pure/{rel}: {pure_quotes} ordinary blockquote(s) versus {full_quotes} in .full; verify that no evidence quote or scope statement was removed")


def validate_optional_html(output: Path, report: Report, manifest: dict[str, object] | None, pages_by_form: dict[str, list[tuple[Path, str, HtmlCollector]]], route: str) -> None:
    if not manifest:
        return
    raw_forms = manifest.get("forms")
    forms = [form for form in raw_forms if isinstance(form, str)] if isinstance(raw_forms, list) else []
    defaults = {"event_timeline": "event-timeline", "person_cards": "person-cards", "chat_poster": "chat-poster", "maxims": "maxims"}
    for key, slug in defaults.items():
        block = manifest.get(key)
        if not isinstance(block, dict) or block.get("enabled") is not True:
            continue
        pages_map = block.get("pages") if isinstance(block.get("pages"), dict) else {}
        for form in forms:
            entries = pages_by_form.get(form, [])
            if not entries:
                continue
            chosen: tuple[Path, str, HtmlCollector] | None = None
            mapped = pages_map.get(form)
            if is_safe_relative(mapped):
                target = (output / str(mapped)).resolve()
                chosen = next((entry for entry in entries if entry[0].resolve() == target), None)
            if chosen is None:
                default_rel = f"more/{slug}/index.html"
                chosen = next((entry for entry in entries if entry[1] == default_rel), None)
            if chosen is None:
                continue
            _, rel, collector = chosen
            label = f"html/{form}/{rel}"
            nodes = content_nodes(collector)
            text = content_text(collector)
            if not has_substantive_content(collector):
                report.error(f"{label}: {key} is enabled but the page has no substantive content beyond headings")
            if key == "event_timeline":
                event_count = json_list_length(output / "html" / form / "more" / "event-timeline" / "events.json", "events")
                require_structure = event_count is None or event_count > 0
                if route == "static" and require_structure:
                    missing: list[str] = []
                    if not any(node.tag == "article" for node in nodes):
                        missing.append("per-event <article>")
                    if not any(node.tag == "time" and node.attrs.get("datetime") for node in nodes):
                        missing.append("<time datetime>")
                    if not any(node.tag == "ol" and has_class(node, "event-intervals") for node in nodes):
                        missing.append("<ol class=\"event-intervals\">")
                    if not any(node.tag in {"details", "pre"} for node in nodes):
                        missing.append("<details> or <pre> fragment")
                    if missing:
                        report.error(f"{label}: event_timeline enabled but event structure is incomplete; missing {', '.join(missing)}")
                elif route == "vitepress" and require_structure:
                    structured = any(node.tag in {"table", "ol", "ul", "article", "time", "details", "pre", "blockquote"} and node_text(node).strip() for node in nodes)
                    if not structured:
                        report.error(f"{label}: event_timeline enabled but page has no table, list, time, article or fragment structure")
            elif key == "maxims":
                quote_count = json_list_length(output / "html" / form / "more" / "maxims" / "maxims.json", "quotes")
                require_quotes = quote_count is None or quote_count > 0
                if require_quotes:
                    missing = []
                    if not any(node.tag in {"blockquote", "pre"} and node_text(node).strip() for node in nodes):
                        missing.append("original quote in <blockquote> or <pre>")
                    if "AI 生成" not in text:
                        missing.append("visible AI 生成 label")
                    if "语境" not in text:
                        missing.append("语境 field")
                    if "确定性" not in text:
                        missing.append("确定性 field")
                    if route == "static" and not any(node.tag == "article" for node in nodes):
                        missing.append("per-quote <article>")
                    if missing:
                        report.error(f"{label}: maxims enabled but key content is missing: {', '.join(missing)}")
            elif key == "person_cards":
                if route == "static" and ("参与概况" in text or "边界与缺口" in text):
                    missing = []
                    if not any(node.tag == "article" and has_class(node, "person-card") for node in nodes):
                        missing.append("<article class=\"person-card\">")
                    if "本名片仅基于本次提供的聊天记录文本数据生成" not in text:
                        missing.append("required visible scope statement")
                    if missing:
                        report.error(f"{label}: person_cards enabled but key content is missing: {', '.join(missing)}")
            elif key == "chat_poster":
                structured = any(node.tag in {"table", "ul", "ol", "svg", "figure", "canvas"} and (node.tag in {"svg", "figure", "canvas"} or node_text(node).strip()) for node in nodes)
                if not structured:
                    for node in nodes:
                        classes = str(node.attrs.get("class") or "").lower().split()
                        if any("stat" in token or "bar" in token or "heat" in token or "poster" in token or "metric" in token for token in classes):
                            structured = True
                            break
                if not structured:
                    report.error(f"{label}: chat_poster enabled but page has no table, list, SVG, figure, stat card or CSS chart structure")


def _theme_source_texts(output: Path, sites: list[object]) -> list[tuple[Path, str]]:
    results: list[tuple[Path, str]] = []
    for site in sites:
        if not isinstance(site, dict):
            continue
        source = site.get("source")
        if not is_safe_relative(source):
            continue
        theme_dir = output / str(source) / ".vitepress" / "theme"
        if not theme_dir.is_dir():
            continue
        for path in sorted(theme_dir.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in {".ts", ".js", ".mts", ".cts", ".tsx", ".jsx", ".vue", ".css", ".scss", ".sass"}:
                continue
            try:
                results.append((path, path.read_text(encoding="utf-8", errors="replace")))
            except OSError:
                continue
    return results


def is_vitepress_default_marker(value: str) -> bool:
    text = value.strip().lower()
    compact = re.sub(r"[\s_]+", "-", text)
    if any(token in compact for token in ("vitepress-default", "default-docs", "default-doc", "default-theme", "docs-default", "default-appearance")):
        return True
    if compact in {"default", "defaults", "default-layout", "default-site", "docs-site", "vitepress"}:
        return True
    return any(token in value for token in ("默认主题", "默认文档", "默认外观"))


def vitepress_custom_theme_evidence(output: Path, sites: list[object]) -> bool:
    sources = _theme_source_texts(output, sites)
    if not sources:
        return False
    entry_wired = False
    implementation = False
    for path, text in sources:
        suffix = path.suffix.lower()
        name = path.name.lower()
        if path.parent.name.lower() == "theme" and name.startswith("index.") and suffix in {".ts", ".js", ".mts", ".cts", ".tsx", ".jsx"}:
            if re.search(r"(?:\bfrom\s+|import\s*\(\s*)['\"]\.\.?/", text):
                entry_wired = True
            if re.search(r"\bLayout\b\s*(?::|,|\})", text) or "defineComponent" in text or re.search(r"\bh\s*\(", text) or "createApp" in text:
                entry_wired = True
        if suffix == ".vue":
            template = re.search(r"<template[^>]*>(.*?)</template>", text, re.DOTALL | re.IGNORECASE)
            if template and re.search(r"<[A-Za-z][^>]*>", template.group(1)):
                implementation = True
            if re.search(r"<script[^>]*>[\s\S]{20,}?</script>", text, re.IGNORECASE):
                implementation = True
        elif suffix in {".ts", ".js", ".mts", ".cts", ".tsx", ".jsx"}:
            if re.search(r"\bdefineComponent\s*\(|\bh\s*\(|render\s*:", text) or re.search(r"data-layout|magazine-grid|wide-layout|stat-band|person-card|event-detail|margin-note", text, re.IGNORECASE):
                implementation = True
    return entry_wired and implementation


def vitepress_theme_evidence(output: Path, sites: list[object], theme: str) -> str | None:
    combined = "\n".join(text for _, text in _theme_source_texts(output, sites)).lower()
    if not combined.strip():
        return None
    signature = THEME_PALETTE_SIGNATURES.get(theme.strip().lower())
    if signature:
        hits = [color for color in signature if color in combined]
        if len(hits) >= 2:
            return f"palette colors {', '.join(hits[:3])}"
    token = re.escape(theme.strip().lower())
    for pattern in (rf"--[a-z0-9_-]*{token}", rf"['\"]{token}['\"]\s*:", rf"\b{token}\s*:\s*\{{"):
        match = re.search(pattern, combined)
        if match:
            return f"theme token {match.group(0)!r}"
    return None


def vitepress_layout_evidence(output: Path, sites: list[object], layout: str) -> bool:
    combined = "\n".join(text for _, text in _theme_source_texts(output, sites)).lower()
    if not combined.strip():
        return False
    tokens = {
        "magazine": ("magazine-grid", "magazine-card", "data-layout=\"magazine\"", "data-layout='magazine'", "magazine-layout"),
        "wide": ("wide-layout", "data-layout=\"wide\"", "data-layout='wide'", "toc-sidebar"),
        "compact": ("data-layout=\"compact\"", "data-layout='compact'", "compact-layout", ".compact"),
        "standard": ("data-layout=\"standard\"", "data-layout='standard'", "standard-layout"),
    }
    expected = tokens.get(layout.lower(), (layout.lower(),))
    return any(token.lower() in combined for token in expected)


def validate_design_manifest(output: Path, report: Report, manifest: dict[str, object]) -> None:
    route = manifest.get("html_route")
    mode = manifest.get("output_mode")
    html_task = mode in {"html", "all"} or route in ALLOWED_ROUTES
    design = manifest.get("design")
    if design is None:
        if html_task:
            report.error("output_manifest.json: design is required for html/all; design.requested must record the selected layout and theme and design.effective must equal it")
            if route == "vitepress":
                if manifest.get("layout") is not None or manifest.get("theme") is not None:
                    report.warn("output_manifest.json: legacy top-level layout/theme are not effective declarations; add design.requested, design.effective and design.custom_theme=true with a custom theme")
                else:
                    report.warn("output_manifest.json: design is missing; VitePress effective layout/theme was not verified")
        return
    if not isinstance(design, dict):
        report.error("output_manifest.json: design must be an object")
        return
    requested = design.get("requested")
    effective = design.get("effective")
    if not isinstance(requested, dict):
        report.error("output_manifest.json: design.requested must be an object")
        requested = {}
    if not isinstance(effective, dict):
        report.error("output_manifest.json: design.effective must be an object")
        effective = {}
    req_layout = requested.get("layout")
    req_theme = requested.get("theme")
    req_layout_ok = False
    if isinstance(req_layout, str) and req_layout.strip():
        req_layout_ok = True
    elif req_layout is None:
        if html_task:
            report.error("output_manifest.json: design.requested.layout must be a non-empty string for html/all; null is not allowed")
    else:
        report.error("output_manifest.json: design.requested.layout must be a non-empty string")
        req_layout = None
    req_theme_ok = False
    if isinstance(req_theme, list):
        if req_theme and all(isinstance(item, str) and item.strip() for item in req_theme):
            req_theme_ok = True
        else:
            report.error("output_manifest.json: design.requested.theme must be a non-empty string or a non-empty array of non-empty strings")
            req_theme = None
    elif isinstance(req_theme, str) and req_theme.strip():
        req_theme_ok = True
    elif req_theme is None:
        if html_task:
            report.error("output_manifest.json: design.requested.theme must be a non-empty string or non-empty string array for html/all; null is not allowed")
    else:
        report.error("output_manifest.json: design.requested.theme must be a non-empty string or a non-empty string array")
        req_theme = None
    eff_layout = effective.get("layout")
    eff_theme = effective.get("theme")
    if not isinstance(eff_layout, str) or not eff_layout.strip():
        report.error("output_manifest.json: design.effective.layout must be a non-empty string")
        eff_layout = None
    if not isinstance(eff_theme, str) or not eff_theme.strip():
        report.error("output_manifest.json: design.effective.theme must be a non-empty string")
        eff_theme = None
    custom_present = "custom_theme" in design
    custom_claim = design.get("custom_theme")
    if custom_present and not isinstance(custom_claim, bool):
        report.error("output_manifest.json: design.custom_theme must be a boolean")
        custom_claim = False
    custom = custom_claim is True
    vp = manifest.get("vitepress")
    sites = vp.get("sites") if isinstance(vp, dict) and isinstance(vp.get("sites"), list) else []
    if route == "vitepress":
        for field_name, value in (("layout", eff_layout), ("theme", eff_theme)):
            if value is not None and is_vitepress_default_marker(value):
                report.error(f"output_manifest.json: design.effective.{field_name} {value!r} is a VitePress default docs marker; VitePress must implement the selected design system through a custom Vue theme, not the default theme")
        if not custom:
            report.error("output_manifest.json: VitePress route requires design.custom_theme=true with a real custom Vue theme implementing the selected design system; the default VitePress theme is only a build skeleton and is not a valid delivery")
        else:
            if not vitepress_custom_theme_evidence(output, sites):
                report.error("output_manifest.json: design.custom_theme is true but no custom VitePress theme implementation was found; the default theme entry or variable-only CSS is not a custom theme")
            if eff_layout is not None and not is_vitepress_default_marker(eff_layout) and not vitepress_layout_evidence(output, sites, eff_layout):
                report.error(f"output_manifest.json: design.effective.layout {eff_layout!r} has no matching custom theme layout evidence")
            if eff_theme is not None and not is_vitepress_default_marker(eff_theme):
                evidence = vitepress_theme_evidence(output, sites, eff_theme)
                if evidence is None:
                    if eff_theme.strip().lower() in THEME_PALETTE_SIGNATURES:
                        reason = "expected at least two palette colors from frontend_spec 2.3 or a theme-named token such as --apple-accent"
                    else:
                        reason = "the value is not one of the five frontend_spec themes, so no palette signature was checked"
                    report.warn(f"output_manifest.json: design.effective.theme {eff_theme!r} has no palette or theme-variable evidence in the custom VitePress theme sources; {reason}; verify that the selected theme is actually implemented")
                else:
                    report.info["design_theme_evidence"] = evidence
    elif custom:
        report.warn("output_manifest.json: design.custom_theme only applies to the VitePress route")
    if req_layout_ok and eff_layout is not None and req_layout != eff_layout:
        report.error(f"output_manifest.json: design.effective.layout {eff_layout!r} does not equal design.requested.layout {req_layout!r}; both routes must implement the selected layout, and design.differences cannot exempt an unimplemented design; after explicit user agreement rewrite design.requested to the agreed value")
    if req_theme_ok and eff_theme is not None:
        theme_matches = (isinstance(req_theme, str) and req_theme == eff_theme) or (isinstance(req_theme, list) and len(req_theme) == 1 and req_theme[0] == eff_theme)
        if not theme_matches:
            report.error(f"output_manifest.json: design.effective.theme {eff_theme!r} does not equal design.requested.theme {req_theme!r}; both routes must implement the selected theme, and design.differences cannot exempt an unimplemented design; after explicit user agreement rewrite design.requested to the agreed value")
    differences = design.get("differences")
    if differences is not None and (not isinstance(differences, list) or not all(isinstance(item, str) and item.strip() for item in differences)):
        report.error("output_manifest.json: design.differences must be an array of non-empty strings")


def validate_manifest(output: Path, report: Report, allow_legacy: bool = False) -> dict[str, object] | None:
    path = output / "output_manifest.json"
    if not path.is_file():
        if allow_legacy:
            report.warn(f"missing {path}; using legacy layout checks")
        else:
            report.error(f"missing {path} (new tasks require it; pass --allow-legacy only for legacy outputs)")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        report.error(f"output_manifest.json is not valid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        report.error("output_manifest.json root must be an object")
        return None
    if data.get("schema_version") != 1:
        report.error("output_manifest.json: schema_version must be 1")
    if data.get("skill") != "chat-analysis":
        report.error("output_manifest.json: skill must be chat-analysis")
    mode = data.get("output_mode")
    if not isinstance(mode, str) or mode not in ALLOWED_MODES:
        report.error(f"output_manifest.json: output_mode is invalid: {mode!r}")
    forms = data.get("forms")
    forms_list: list[str] = []
    if not isinstance(forms, list):
        report.error("output_manifest.json: forms must be an array")
    else:
        for form in forms:
            if form not in ALLOWED_FORMS:
                report.error(f"output_manifest.json: unknown form directory: {form!r}")
            elif form in forms_list:
                report.error(f"output_manifest.json: duplicate form directory: {form}")
            else:
                forms_list.append(form)
    entry = data.get("entry")
    route = data.get("html_route")
    if isinstance(mode, str) and mode in {"html", "all"}:
        if not isinstance(route, str) or route not in ALLOWED_ROUTES:
            report.error(f"output_manifest.json: html_route is invalid: {route!r}")
        if not forms_list:
            report.error("output_manifest.json: forms must list at least one form for html/all")
        if not is_safe_relative(entry):
            report.error("output_manifest.json: entry must be a safe relative path")
        else:
            entry_path = output / str(entry)
            parts = Path(str(entry)).parts
            if len(parts) < 3 or parts[0] != "html" or parts[1] not in ALLOWED_FORMS:
                report.error(f"output_manifest.json: entry must be an HTML file under html/<selected form>/: {entry}")
            elif parts[1] not in forms_list:
                report.error(f"output_manifest.json: entry form {parts[1]} is not listed in forms")
            elif Path(str(entry)).suffix.lower() not in {".html", ".htm"}:
                report.error(f"output_manifest.json: entry must be an HTML file: {entry}")
            elif not entry_path.is_file():
                report.error(f"output_manifest.json: entry does not exist: {entry}")
            elif not _is_within(entry_path.resolve(), (output / "html" / parts[1]).resolve()):
                report.error(f"output_manifest.json: entry escapes its form directory: {entry}")
        for form in forms_list:
            if not (output / "html" / form).is_dir():
                report.error(f"missing selected form directory: html/{form}")
        if route == "vitepress":
            validate_vitepress_manifest(output, report, forms_list, data.get("vitepress"))
        elif data.get("vitepress") is not None:
            report.warn("output_manifest.json: vitepress should be null for the static route")
    elif mode == "md":
        if route not in (None, ""):
            report.error("output_manifest.json: html_route must be null for md mode")
        if forms_list:
            report.error("output_manifest.json: forms must be empty for md mode")
        if entry not in (None, ""):
            report.error("output_manifest.json: entry must be null for md mode")
        if data.get("vitepress") is not None:
            report.error("output_manifest.json: vitepress must be null for md mode")
    validation = data.get("validation")
    if "validation" not in data:
        report.error("output_manifest.json: validation is required (use null only before the record exists)")
    elif validation is None:
        report.warn("output_manifest.json: validation is null; record the final validation before delivery")
    elif not is_safe_relative(validation):
        report.error("output_manifest.json: validation must be a safe relative path or null")
    elif not (output / str(validation)).is_file():
        report.error(f"output_manifest.json: referenced validation record is missing: {validation}")
    md_layout = data.get("md_layout")
    if md_layout not in (None, "flat", "grouped"):
        report.warn(f"output_manifest.json: unknown md_layout: {md_layout!r}")
    if mode in {"html", "all"} or "design" in data or route == "vitepress":
        validate_design_manifest(output, report, data)
    report.info["manifest"] = {"output_mode": mode, "html_route": route, "forms": forms_list}
    return data


def directory_listing(root: Path) -> dict[str, int]:
    listing: dict[str, int] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            listing[path.relative_to(root).as_posix()] = path.stat().st_size
    return listing


def validate_vitepress_trees(output: Path, report: Report, sites: list[dict[str, object]]) -> None:
    for site in sites:
        if not isinstance(site, dict):
            continue
        dist = site.get("dist")
        published = site.get("published")
        form = site.get("form")
        if not is_safe_relative(dist) or not is_safe_relative(published):
            continue
        dist_dir = output / str(dist)
        published_dir = output / str(published)
        if not dist_dir.is_dir() or not published_dir.is_dir():
            continue
        dist_files = directory_listing(dist_dir)
        published_files = directory_listing(published_dir)
        missing = sorted(set(dist_files) - set(published_files))
        extra = sorted(set(published_files) - set(dist_files))
        if missing:
            report.error(f"{form}: published form is missing {len(missing)} file(s) from dist, e.g. {missing[0]}")
        if extra:
            report.error(f"{form}: published form has {len(extra)} file(s) not in dist, e.g. {extra[0]}")
        changed = sorted(name for name in set(dist_files) & set(published_files) if dist_files[name] != published_files[name])
        if changed:
            report.error(f"{form}: {len(changed)} published file(s) differ in size from dist, e.g. {changed[0]}")
        report.info.setdefault("vitepress_sites", []).append({"form": form, "dist_files": len(dist_files), "published_files": len(published_files)})


def classify_reference(value: object) -> tuple[str, str, str]:
    if not isinstance(value, str) or not value.strip():
        return "empty", "", ""
    target = value.strip()
    if target.startswith("#"):
        return "anchor", "", ""
    if target.startswith("/") or target.startswith(chr(92)) or re.match(r"^[A-Za-z]:", target):
        return "absolute", target, ""
    parsed = urlparse(target)
    scheme = parsed.scheme.lower()
    if scheme in DANGEROUS_URL_SCHEMES:
        return "dangerous", scheme, ""
    if scheme:
        return "external", target, ""
    path_part = unquote(parsed.path)
    if not path_part:
        return "empty", target, ""
    return "local", target, path_part


def has_vitepress_generator(raw: str) -> bool:
    for match in re.finditer(r"<meta[^>]*>", raw, re.IGNORECASE):
        tag = match.group(0)
        if re.search(r"name=[\"']generator[\"']", tag, re.IGNORECASE) and "VitePress" in tag:
            return True
    return False


def verify_isolated_form_copy(
    form_root: Path,
    entries: list[tuple[Path, str, HtmlCollector]],
    route: str,
    clean_urls: bool,
) -> bool:
    def target_ok(value: str, base_dir: Path, root: Path, allow_data: bool = False) -> bool:
        kind, detail, path_part = classify_reference(value)
        if kind in {"anchor", "empty"}:
            return True
        if kind == "dangerous":
            return allow_data and detail == "data"
        if kind != "local":
            return False
        candidate = (base_dir / path_part.replace("\\", "/")).resolve()
        if not _is_within(candidate, root):
            return False
        if candidate.is_dir():
            candidate = candidate / "index.html"
        if not candidate.exists() and route == "vitepress" and clean_urls and candidate.suffix == "":
            alt = candidate.with_suffix(".html")
            if alt.exists():
                candidate = alt
        return candidate.exists()

    try:
        with tempfile.TemporaryDirectory(prefix="chat-analysis-html-isolation-") as temporary:
            destination = Path(temporary) / "nested" / "deploy" / form_root.name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(form_root, destination)
            root = destination.resolve()
            for _, rel, collector in entries:
                copied_page = root / rel
                for node in collector.nodes:
                    for _, value in iter_url_attribute_values(node.tag, node.attrs):
                        if not target_ok(value, copied_page.parent, root):
                            return False
                for css_url in iter_page_css_urls(collector):
                    if not target_ok(css_url, copied_page.parent, root, allow_data=True):
                        return False
            for css_path in sorted(root.rglob("*.css")):
                try:
                    css_text = css_path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    return False
                for css_url in extract_css_urls(css_text):
                    if not target_ok(css_url, css_path.parent, root, allow_data=True):
                        return False
            return True
    except OSError:
        return False


def validate_html(output: Path, report: Report, manifest: dict[str, object] | None) -> None:
    report.info.setdefault("human_presentation", {
        "ok": True,
        "pages_checked": 0,
        "error_count": 0,
        "warning_count": 0,
        "visible_text_issues": [],
        "table_header_issues": [],
        "attribute_issues": [],
        "time_group_warnings": [],
    })
    report.info.setdefault("theme_consistency", {"route": None, "ok": True, "forms": {}})
    html_dir = output / "html"
    mode = manifest.get("output_mode") if manifest else None
    if mode == "md":
        if html_dir.exists():
            report.warn("html directory exists although output_mode is md")
        report.info["html_route"] = "none"
        return
    if not html_dir.is_dir():
        if manifest is not None:
            report.error(f"missing {html_dir} for html/all mode")
        else:
            report.warn("no html directory found; HTML checks skipped")
        return
    raw_route = manifest.get("html_route") if manifest else None
    route = raw_route if isinstance(raw_route, str) and raw_route in ALLOWED_ROUTES else "static"
    vp = manifest.get("vitepress") if manifest else None
    vp = vp if isinstance(vp, dict) else {}
    clean_urls = bool(vp.get("clean_urls"))
    sites = vp.get("sites") if isinstance(vp.get("sites"), list) else []
    if manifest is None:
        for candidate in (html_dir / ".full" / "index.html", html_dir / ".pure" / "index.html"):
            if candidate.is_file() and has_vitepress_generator(candidate.read_text(encoding="utf-8", errors="replace")):
                route = "vitepress"
                report.warn("VitePress HTML detected without output_manifest.json; relative href/src are required")
                break
    if manifest is None and route == "static":
        full_index = html_dir / ".full" / "index.html"
        if not full_index.is_file():
            report.error(f"missing {full_index}")
    raw_forms = manifest.get("forms") if manifest and isinstance(manifest.get("forms"), list) else []
    forms = [form for form in raw_forms if isinstance(form, str)]
    if forms:
        actual_forms = {path.name for path in html_dir.iterdir() if path.is_dir() and path.name in ALLOWED_FORMS}
        for form in sorted(actual_forms - set(forms)):
            report.warn(f"form directory not listed in output_manifest.json: html/{form}")
    html_files = sorted(html_dir.rglob("*.html"))
    if not html_files:
        report.error(f"no HTML files found under {html_dir}")
        return
    vitepress_generator_found = False
    strict_static = manifest is not None and route == "static"
    nginx_subpath_ok = True
    pages_by_form: dict[str, list[tuple[Path, str, HtmlCollector]]] = {}
    form_links_ok: dict[str, bool] = {}
    human_summary: dict[str, object] = {
        "pages_checked": 0,
        "visible_text_issues": [],
        "table_header_issues": [],
        "attribute_issues": [],
        "time_group_warnings": [],
    }
    theme_summary: dict[str, object] = {"route": route, "ok": True, "forms": {}}

    def check_reference(
        value: str,
        base_dir: Path,
        form_root: Path,
        page_label: str,
        name: str,
        context: str,
        allow_data: bool = False,
    ) -> bool:
        nonlocal nginx_subpath_ok
        kind, detail, path_part = classify_reference(value)
        if kind in {"anchor", "empty"}:
            return True
        if kind == "dangerous":
            if allow_data and detail == "data":
                return True
            report.error(f"{page_label}: unsafe URL scheme {detail} in {context}")
            return False
        if kind == "external":
            descriptor = "external resource" if name == "src" and not allow_data else "external link"
            report.error(f"{page_label}: {descriptor} {detail} in {context}; delivered forms may not reference external URLs")
            return False
        if kind == "absolute":
            report.error(
                f"{page_label}: root-absolute path {detail} is not allowed; "
                "nginx subpath deployment requires relative href/src"
            )
            nginx_subpath_ok = False
            return False
        candidate = (base_dir / path_part.replace("\\", "/")).resolve()
        if not _is_within(candidate, form_root):
            report.error(f"{page_label}: path escapes its form directory: {detail}")
            nginx_subpath_ok = False
            return False
        if has_internal_artifact_reference(path_part):
            report.error(f"{page_label}: {context} references an internal artifact path: {detail}")
            return False
        if candidate.is_dir():
            candidate = candidate / "index.html"
        if not candidate.exists() and route == "vitepress" and clean_urls and candidate.suffix == "":
            alt = candidate.with_suffix(".html")
            if alt.exists():
                candidate = alt
        if not candidate.exists():
            report.error(f"{page_label}: broken {name} target {detail}")
            nginx_subpath_ok = False
            return False
        return True

    for page in html_files:
        rel_page = page.relative_to(html_dir)
        form_root = None
        if len(rel_page.parts) >= 2 and rel_page.parts[0] in ALLOWED_FORMS:
            form_root = html_dir / rel_page.parts[0]
        if form_root is None:
            report.error(f"{page.relative_to(output)}: HTML page is outside a .xxx form directory")
            continue
        raw = page.read_text(encoding="utf-8", errors="replace")
        if has_vitepress_generator(raw):
            vitepress_generator_found = True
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
        pages_by_form.setdefault(form_root.name, []).append((page, page.relative_to(form_root).as_posix(), collector))
        form_links_ok.setdefault(form_root.name, True)
        page_label = page.relative_to(output).as_posix()
        for node in collector.nodes:
            for name in node.attrs:
                if str(name).lower().startswith("on"):
                    report.error(f"{page_label}: event handler attribute {name} on <{node.tag}>")
            for attr_name, url_value in iter_url_attribute_values(node.tag, node.attrs):
                if not check_reference(url_value, page.parent, form_root, page_label, attr_name, f"<{node.tag} {attr_name}>"):
                    form_links_ok[form_root.name] = False
        for css_url in iter_page_css_urls(collector):
            if not check_reference(css_url, page.parent, form_root, page_label, "url()", "CSS url()", allow_data=True):
                form_links_ok[form_root.name] = False
        inspect_visible_provenance(html_provenance_text(collector), page_label, report)
        validate_human_presentation(page_label, collector, report, human_summary)
        human_summary["pages_checked"] = int(human_summary["pages_checked"]) + 1
    report.info["nginx_subpath_equivalence"] = (
        "passed: all local URL references are relative and resolve within their form"
        if nginx_subpath_ok
        else "failed: see root-absolute, escaping or broken local URL reference errors"
    )
    for form_name, entries in pages_by_form.items():
        form_root = html_dir / form_name
        for css_path in sorted(form_root.rglob("*.css")):
            try:
                css_text = css_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            css_label = css_path.relative_to(output).as_posix()
            for css_url in extract_css_urls(css_text):
                if not check_reference(css_url, css_path.parent, form_root, css_label, "url()", "CSS url()", allow_data=True):
                    form_links_ok[form_name] = False
        validate_form_assets(report, form_name, form_root, entries, route, strict_static)
        for page, _, collector in entries:
            validate_page_ui(page, page.relative_to(output).as_posix(), form_root, collector, route, strict_static, report)
        forms_info = theme_summary.get("forms")
        assert isinstance(forms_info, dict)
        forms_info[form_name] = validate_theme_consistency(output, report, form_name, form_root, entries, route, strict_static)
        links_ok = form_links_ok.get(form_name, True)
        copy_ok = verify_isolated_form_copy(form_root, entries, route, clean_urls) if links_ok else False
        if links_ok and not copy_ok:
            report.error(f"html/{form_name}: isolated-copy validation failed; a relative URL target is missing or escapes the copied form directory")
        record_isolation(report, f"html/{form_name}", links_ok and copy_ok)
    validate_content_invariants(output, report, manifest, pages_by_form, route)
    validate_optional_html(output, report, manifest, pages_by_form, route)
    if route == "vitepress":
        if not vitepress_generator_found:
            report.warn("manifest says vitepress but no VitePress generator meta tag was found")
        if not sites:
            report.warn("VitePress route has no site mappings in the manifest")
    elif vitepress_generator_found:
        report.warn("VitePress generator meta tag found in static route output")
    report.info["html_route"] = route
    report.info["html_files"] = len(html_files)
    report.info["forms"] = forms
    human_errors = len(human_summary["visible_text_issues"]) + len(human_summary["table_header_issues"]) + len(human_summary["attribute_issues"])
    human_warnings = len(human_summary["time_group_warnings"])
    human_summary.update({"error_count": human_errors, "warning_count": human_warnings, "ok": human_errors == 0})
    report.info["human_presentation"] = human_summary
    forms_info = theme_summary.get("forms")
    if isinstance(forms_info, dict):
        theme_summary["ok"] = all(isinstance(item, dict) and bool(item.get("ok")) for item in forms_info.values())
    report.info["theme_consistency"] = theme_summary


def _compact_text(text: str) -> str:
    return re.sub(r"\s+", "", text)


def sensitive_award_has_detail_evidence(collector: HtmlCollector) -> bool:
    nodes = content_nodes(collector)
    for node in nodes:
        if node.tag == "details" and len(_compact_text(node_text(node))) >= SENSITIVE_AWARD_DETAILS_MIN_CHARS:
            return True
        if has_class(node, "danger-block") and _compact_text(node_text(node)):
            return True
    if len(_compact_text(content_text(collector))) >= SENSITIVE_AWARD_LONG_TEXT_MIN_CHARS:
        return True
    for node in nodes:
        if node.tag in {"pre", "blockquote"} and len(_compact_text(node_text(node))) >= SENSITIVE_AWARD_EXCERPT_MIN_CHARS:
            return True
    return False


def _sensitive_award_page(output: Path, block: dict[str, object], form: str) -> tuple[Path, str] | None:
    form_root = (output / "html" / form).resolve()
    pages = block.get("pages")
    mapped = pages.get(form) if isinstance(pages, dict) else None
    if is_safe_relative(mapped):
        candidate = (output / str(mapped)).resolve()
        if _is_within(candidate, form_root) and candidate.is_file():
            return candidate, str(mapped)
    fallback = form_root / "index.html"
    if fallback.is_file():
        return fallback, f"html/{form}/index.html"
    return None


def validate_sensitive_award(output: Path, report: Report, manifest: dict[str, object], allow_legacy: bool = False) -> None:
    raw_forms = manifest.get("forms")
    forms = [form for form in raw_forms if isinstance(form, str)] if isinstance(raw_forms, list) else []
    award_forms = [form for form in SENSITIVE_AWARD_FORMS if form in forms]
    block = manifest.get("sensitive_award")
    if block is None:
        if not award_forms:
            return
        message = (
            "output_manifest.json: forms include " + ", ".join(award_forms) + " but sensitive_award is missing; "
            ".sensitive/.parts require enabled=true and detail_mode set to the user's explicit sensitive_award_detail choice "
            "(full_details or categories_only)"
        )
        if allow_legacy:
            report.warn("legacy output: " + message)
        else:
            report.error(message)
        return
    if not isinstance(block, dict):
        report.error("output_manifest.json: sensitive_award must be an object")
        return
    enabled = block.get("enabled")
    detail_mode = block.get("detail_mode")
    record: dict[str, object] = {
        "enabled": enabled if isinstance(enabled, bool) else None,
        "detail_mode": detail_mode if detail_mode in SENSITIVE_AWARD_DETAIL_MODES else None,
    }
    report.info["sensitive_award"] = record
    if isinstance(detail_mode, str) and detail_mode in SENSITIVE_AWARD_DETAIL_MODES:
        report.info["sensitive_award_detail_mode"] = detail_mode
    if enabled is False:
        if award_forms:
            report.error(
                "output_manifest.json: sensitive_award.enabled is false but forms include " + ", ".join(award_forms) +
                "; only generate .sensitive/.parts after the user explicitly enables sensitive_award_detail"
            )
        return
    if enabled is not True:
        report.error(
            "output_manifest.json: sensitive_award.enabled must be true when the sensitive content award is used; "
            "forms containing .sensitive/.parts or enabled=true require the user's explicit sensitive_award_detail choice"
        )
        return
    if detail_mode not in SENSITIVE_AWARD_DETAIL_MODES:
        if "detail_mode" not in block:
            report.error(
                "output_manifest.json: sensitive_award.detail_mode is required; record the user's explicit "
                "sensitive_award_detail choice as full_details or categories_only"
            )
        else:
            report.error(
                f"output_manifest.json: sensitive_award.detail_mode is invalid: {detail_mode!r}; "
                "it must be the user's explicit sensitive_award_detail choice: full_details or categories_only"
            )
    pages = block.get("pages")
    if pages is not None:
        if not isinstance(pages, dict):
            report.error("output_manifest.json: sensitive_award.pages must be an object mapping form to relative HTML page path")
        else:
            for form, relative in pages.items():
                if form not in SENSITIVE_AWARD_FORMS:
                    report.error(f"output_manifest.json: sensitive_award.pages[{form!r}] is not allowed; pages may only map .sensitive or .parts")
                    continue
                if form not in forms:
                    report.warn(f"output_manifest.json: sensitive_award.pages[{form}] is not listed in forms")
                if not is_safe_relative(relative):
                    report.error(f"output_manifest.json: sensitive_award.pages[{form}] must be a safe relative path")
                    continue
                target = output / str(relative)
                if not target.is_file():
                    report.error(f"output_manifest.json: sensitive_award.pages[{form}] does not exist: {relative}")
                    continue
                if not _is_within(target.resolve(), (output / "html" / form).resolve()):
                    report.warn(f"output_manifest.json: sensitive_award.pages[{form}] {relative} is outside html/{form}")
    if detail_mode == "categories_only":
        report.warn(
            "sensitive_award.detail_mode is categories_only; the validator cannot judge semantic leakage, "
            "so manually confirm html/.sensitive and html/.parts show categories only and contain no original sensitive excerpts"
        )
    elif detail_mode == "full_details":
        page = _sensitive_award_page(output, block, ".sensitive")
        if page is not None:
            page_path, rel_page = page
            try:
                raw = page_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                raw = ""
            collector = HtmlCollector()
            parsed = True
            try:
                collector.feed(raw)
            except Exception:
                parsed = False
            if parsed and not sensitive_award_has_detail_evidence(collector):
                report.warn(
                    f"sensitive_award.detail_mode is full_details but {rel_page} visible content is short and has no "
                    "<details>, .danger-block, substantial blockquote/pre excerpt or long text; the page may only be a "
                    "category summary; verify that the award actually shows the requested full sensitive details"
                )


def validate_optional_blocks(output: Path, report: Report, manifest: dict[str, object] | None, allow_legacy: bool = False) -> None:
    if not manifest:
        return
    mode = manifest.get("output_mode")
    raw_forms = manifest.get("forms")
    forms = raw_forms if isinstance(raw_forms, list) else []
    for key in ("event_timeline", "person_cards", "chat_poster", "maxims"):
        block = manifest.get(key)
        if block is None:
            continue
        if not isinstance(block, dict):
            report.error(f"output_manifest.json: {key} must be an object")
            continue
        enabled = block.get("enabled")
        if enabled is False:
            continue
        if enabled is not True:
            report.error(f"output_manifest.json: {key}.enabled must be true or false")
            continue
        for field in ("md", "data"):
            if field not in block:
                continue
            value = block.get(field)
            if not is_safe_relative(value):
                report.error(f"output_manifest.json: {key}.{field} must be a safe relative path")
            elif not (output / str(value)).is_file():
                report.error(f"output_manifest.json: {key}.{field} does not exist: {value}")
        if key == "event_timeline":
            if block.get("schema_version") != "chat-analysis.event-timeline.v1":
                report.error("output_manifest.json: event_timeline.schema_version must be chat-analysis.event-timeline.v1")
        elif "md" not in block:
            report.warn(f"output_manifest.json: {key}.md is missing; checking by default paths only")
        if key == "maxims" and "data" not in block:
            report.warn("output_manifest.json: maxims.data is missing; checking by default paths only")
        pages = block.get("pages")
        if isinstance(pages, dict):
            for form, relative in pages.items():
                if form not in forms:
                    report.warn(f"output_manifest.json: {key}.pages[{form}] is not listed in forms")
                if not is_safe_relative(relative):
                    report.error(f"output_manifest.json: {key}.pages[{form}] must be a safe relative path")
                elif not (output / str(relative)).is_file():
                    report.error(f"output_manifest.json: {key}.pages[{form}] does not exist: {relative}")
        elif isinstance(mode, str) and mode in {"html", "all"}:
            report.warn(f"output_manifest.json: {key}.pages is missing; page checks skipped")
        if key == "event_timeline" and isinstance(mode, str) and mode in {"html", "all"}:
            for form in forms:
                copy_rel = f"html/{form}/more/event-timeline/events.json"
                if not (output / copy_rel).is_file():
                    report.error(f"output_manifest.json: event_timeline missing self-contained data copy: {copy_rel}")
    report.info["optional_blocks"] = [key for key in ("event_timeline", "person_cards", "chat_poster", "maxims") if isinstance(manifest.get(key), dict)]
    validate_sensitive_award(output, report, manifest, allow_legacy)


def validate_output(output: Path, stage: str, allow_legacy: bool = False) -> Report:
    report = Report()
    report.info["human_presentation"] = {
        "ok": True,
        "pages_checked": 0,
        "error_count": 0,
        "warning_count": 0,
        "visible_text_issues": [],
        "table_header_issues": [],
        "attribute_issues": [],
        "time_group_warnings": [],
    }
    report.info["theme_consistency"] = {"route": None, "ok": True, "forms": {}}
    if not output.is_dir():
        report.error(f"output directory not found: {output}")
        return report
    if stage in {"stats", "all"}:
        validate_stats(output / "chat_stats.json", report)
    if stage in {"reports", "all"}:
        validate_markdown(output, report)
    if stage == "all":
        manifest = validate_manifest(output, report, allow_legacy)
        validate_optional_blocks(output, report, manifest, allow_legacy)
        validate_html(output, report, manifest)
        if manifest and manifest.get("html_route") == "vitepress":
            vp = manifest.get("vitepress")
            if isinstance(vp, dict) and isinstance(vp.get("sites"), list):
                validate_vitepress_trees(output, report, vp["sites"])
        if not (output / "README.ai.md").is_file():
            report.error(f"missing {output / 'README.ai.md'}")
        cache = output / ".cache"
        if cache.exists() and any(cache.iterdir()):
            report.warn(f"{cache} still contains files after cleanup")
        vite_cache = output / "vitepress" / "cache"
        if vite_cache.exists() and any(vite_cache.iterdir()):
            report.warn(f"{vite_cache} still contains files after cleanup")
    return report


INCOMPLETE_MARKER = "validation record incomplete:"


def _ui_check_failures(ui_checks: object) -> list[str]:
    if not isinstance(ui_checks, list) or not ui_checks:
        return ["ui_checks must be a non-empty array of executed UI checks"]
    failures: list[str] = []
    for index, item in enumerate(ui_checks):
        if not isinstance(item, dict):
            failures.append(f"ui_checks[{index}] must be an object")
            continue
        status = item.get("status")
        if status != "pass":
            identifier = item.get("id")
            label = identifier if isinstance(identifier, str) and identifier else str(index)
            failures.append(f"ui_checks[{label}] has status {status!r}, not 'pass'")
    return failures


def merge_validation_record(existing: dict[str, object] | None, payload: dict[str, object]) -> dict[str, object]:
    prior_errors: list[str] = []
    prior_warnings: list[str] = []
    if isinstance(existing, dict):
        raw_errors = existing.get("errors")
        if isinstance(raw_errors, list):
            prior_errors = [item for item in raw_errors if isinstance(item, str)]
        raw_warnings = existing.get("warnings")
        if isinstance(raw_warnings, list):
            prior_warnings = [item for item in raw_warnings if isinstance(item, str)]
    had_incomplete_marker = any(item.startswith(INCOMPLETE_MARKER) for item in prior_errors)
    prior_ok_blocked = isinstance(existing, dict) and existing.get("ok") is False and not had_incomplete_marker
    merged: dict[str, object] = dict(existing) if isinstance(existing, dict) else {}
    errors: list[str] = []
    for item in prior_errors + [str(item) for item in payload["errors"]]:
        if item.startswith(INCOMPLETE_MARKER):
            continue
        if item not in errors:
            errors.append(item)
    warnings: list[str] = []
    for item in prior_warnings + [str(item) for item in payload["warnings"]]:
        if item not in warnings:
            warnings.append(item)
    prior_info = existing.get("info") if isinstance(existing, dict) else None
    info: dict[str, object] = dict(prior_info) if isinstance(prior_info, dict) else {}
    info.update(payload["info"])
    merged.update({"stage": payload["stage"], "errors": errors, "warnings": warnings, "info": info})
    failures = _ui_check_failures(merged.get("ui_checks"))
    if failures:
        errors.append(INCOMPLETE_MARKER + " top-level ok cannot be true without passing UI checks: " + "; ".join(failures))
    if prior_ok_blocked:
        errors.append(INCOMPLETE_MARKER + " existing validation record has ok=false; resolve or update it before rerun")
    merged["ok"] = not errors
    return merged


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".output"))
    parser.add_argument("--stage", choices=("stats", "reports", "all"), default="all")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--report", type=Path, help="merge the result into the validation record at this path")
    parser.add_argument("--allow-legacy", action="store_true", help="allow outputs without output_manifest.json (legacy layout only)")
    args = parser.parse_args()
    report = validate_output(args.output.resolve(), args.stage, args.allow_legacy)
    payload: dict[str, object] = {"ok": not report.errors, "stage": args.stage, "errors": report.errors, "warnings": report.warnings, "info": report.info}
    if args.report:
        existing: dict[str, object] | None = None
        try:
            has_existing = args.report.exists()
            loaded = json.loads(args.report.read_text(encoding="utf-8")) if has_existing else None
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            print(f"ERROR: cannot read existing validation record {args.report}: {exc}", file=sys.stderr)
            return 1
        if has_existing:
            if not isinstance(loaded, dict):
                print(f"ERROR: existing validation record {args.report} root must be a JSON object", file=sys.stderr)
                return 1
            existing = loaded
        payload = merge_validation_record(existing, payload)
        try:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            print(f"ERROR: cannot write --report {args.report}: {exc}", file=sys.stderr)
            return 1
    errors = [str(item) for item in payload["errors"]]
    warnings = [str(item) for item in payload["warnings"]]
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"stage: {args.stage}; errors: {len(errors)}; warnings: {len(warnings)}")
        for item in errors:
            print(f"ERROR: {item}")
        for item in warnings:
            print(f"WARN: {item}")
        if not errors and bool(payload.get("ok")):
            print("OK: output checks passed")
    return 0 if payload.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
