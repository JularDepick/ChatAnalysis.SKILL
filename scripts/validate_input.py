"""Validate chat-analysis.input.v1 normalized JSONL files using only the standard library."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones

SCHEMA_VERSION = "chat-analysis.input.v1"
UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z$")
SENDER_ID_RE = re.compile(r"^[a-z][a-z0-9_.-]*:\S+$")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")
ACTION_RE = re.compile(r"^[a-z][a-z0-9_]*$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
EXT_KEY_RE = re.compile(r"^x-[a-z0-9][a-z0-9_-]*$")
MESSAGE_ID_RE = re.compile(r"^\S+$")

MODES = {"private", "group", "unknown"}
TZ_STATUS = {"user_confirmed", "metadata", "assumed"}
SOURCE_TZ_STATUS = {"metadata", "user_confirmed", "assumed", "unknown"}
STABILITY = {"stable", "pseudonymous", "display_name_only", "unknown"}
COMPLETENESS = {"verified", "partial", "unknown"}
KINDS = {"text", "image", "video", "audio", "file", "sticker", "location", "card", "system", "recall", "other", "unknown"}
MEDIA_KINDS = {"image", "video", "audio", "file", "sticker", "other"}
AVAILABILITY = {"present", "missing", "external", "unknown"}
SPAN_TYPES = {"plain", "bold", "italic", "strike", "code", "link", "mention", "spoiler", "other"}
PRECISION = {"millisecond", "second", "minute", "hour", "day", "unknown"}
FLAGS = {
    "timestamp_missing",
    "timestamp_invalid",
    "sender_missing",
    "media_missing",
    "media_external",
    "reply_target_missing",
    "forward_origin_unknown",
    "text_lossy",
    "content_truncated",
    "duplicate_conflict",
    "other_loss",
}
HEADER_REQUIRED = (
    "record_type",
    "schema_version",
    "conversation",
    "report_timezone",
    "report_timezone_status",
    "senders",
    "counts",
    "sources",
    "completeness",
)
MESSAGE_REQUIRED = (
    "record_type",
    "message_id",
    "id_origin",
    "sender_id",
    "timestamp_ms",
    "timestamp_utc",
    "kind",
    "text",
    "source_seq",
)


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_member(value: object, allowed: set[str]) -> bool:
    return isinstance(value, str) and value in allowed


def reject_explicit_nulls(mapping: dict, keys: tuple[str, ...], where: str, errors: list[str]) -> None:
    for key in keys:
        if key in mapping and mapping[key] is None:
            errors.append(f"{where}.{key}: explicit null is not allowed by the schema; omit the key to use its default")


def is_safe_relative_path(value: str) -> bool:
    if not value or value.startswith(("/", "\\")) or "\\" in value:
        return False
    if re.match(r"^[A-Za-z]:", value):
        return False
    return ".." not in value.split("/")


def check_timezone(name: object, where: str, errors: list[str]) -> None:
    if not isinstance(name, str) or not name:
        errors.append(f"{where}: timezone must be a non-empty IANA name")
        return
    if not available_timezones():
        errors.append(f"{where}: cannot validate IANA timezone {name!r}: no timezone database is available; install tzdata")
        return
    try:
        ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        errors.append(f"{where}: unknown IANA timezone {name!r}")


def check_extensions(value: object, where: str, errors: list[str]) -> None:
    if value is None:
        return
    if not isinstance(value, dict):
        errors.append(f"{where}: extensions must be an object")
        return
    for key in value:
        if not isinstance(key, str) or not EXT_KEY_RE.match(key):
            errors.append(f"{where}: extension key {key!r} must match x-...")


def check_string_or_null(value: object, where: str, errors: list[str]) -> None:
    if value is not None and not isinstance(value, str):
        errors.append(f"{where}: expected string or null")


def check_int_or_null(value: object, where: str, errors: list[str], minimum: int | None = None, maximum: int | None = None) -> None:
    if value is None:
        return
    if not is_int(value):
        errors.append(f"{where}: expected integer or null")
        return
    if minimum is not None and value < minimum:
        errors.append(f"{where}: must be >= {minimum}")
    if maximum is not None and value > maximum:
        errors.append(f"{where}: must be <= {maximum}")


def validate_header(header: dict, errors: list[str]) -> dict:
    for key in HEADER_REQUIRED:
        if key not in header:
            errors.append(f"header: missing required field {key!r}")
    if header.get("record_type") != "header":
        errors.append("header: record_type must be 'header'")
    if header.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"header: schema_version must be {SCHEMA_VERSION!r}")

    conversation = header.get("conversation")
    if not isinstance(conversation, dict):
        errors.append("header.conversation: must be an object")
    else:
        reject_explicit_nulls(conversation, ("extensions",), "header.conversation", errors)
        for key in ("id", "mode", "platform"):
            if key not in conversation:
                errors.append(f"header.conversation: missing required field {key!r}")
        if not isinstance(conversation.get("id"), str) or not conversation.get("id"):
            errors.append("header.conversation.id: must be a non-empty string")
        if not is_member(conversation.get("mode"), MODES):
            errors.append(f"header.conversation.mode: must be one of {sorted(MODES)}")
        platform = conversation.get("platform")
        if not isinstance(platform, str) or not SLUG_RE.match(platform):
            errors.append("header.conversation.platform: must be a lowercase slug")
        check_string_or_null(conversation.get("title"), "header.conversation.title", errors)
        check_extensions(conversation.get("extensions"), "header.conversation.extensions", errors)

    check_timezone(header.get("report_timezone"), "header.report_timezone", errors)
    if not is_member(header.get("report_timezone_status"), TZ_STATUS):
        errors.append(f"header.report_timezone_status: must be one of {sorted(TZ_STATUS)}")
    if header.get("source_timezone") is not None:
        check_timezone(header.get("source_timezone"), "header.source_timezone", errors)
    if header.get("source_timezone_status") is not None and not is_member(header.get("source_timezone_status"), SOURCE_TZ_STATUS):
        errors.append(f"header.source_timezone_status: must be one of {sorted(SOURCE_TZ_STATUS)}")
    reject_explicit_nulls(header, ("source_timezone_status", "extensions"), "header", errors)

    senders = header.get("senders")
    sender_ids: list[str] = []
    if not isinstance(senders, list):
        errors.append("header.senders: must be an array")
    else:
        for index, sender in enumerate(senders):
            where = f"header.senders[{index}]"
            if not isinstance(sender, dict):
                errors.append(f"{where}: must be an object")
                continue
            reject_explicit_nulls(sender, ("aliases", "identity_stability", "extensions"), where, errors)
            sid = sender.get("id")
            if not isinstance(sid, str) or not SENDER_ID_RE.match(sid):
                errors.append(f"{where}.id: must be a namespaced id such as demo:user:1")
            elif sid in sender_ids:
                errors.append(f"{where}.id: duplicate sender id {sid!r}")
            else:
                sender_ids.append(sid)
            if "display_name" not in sender:
                errors.append(f"{where}: missing required field 'display_name'")
            check_string_or_null(sender.get("display_name"), f"{where}.display_name", errors)
            aliases = sender.get("aliases")
            if aliases is not None and (not isinstance(aliases, list) or any(not isinstance(a, str) for a in aliases)):
                errors.append(f"{where}.aliases: must be an array of strings")
            if sender.get("is_bot") is not None and not isinstance(sender.get("is_bot"), bool):
                errors.append(f"{where}.is_bot: must be boolean or null")
            if sender.get("identity_stability") is not None and not is_member(sender.get("identity_stability"), STABILITY):
                errors.append(f"{where}.identity_stability: must be one of {sorted(STABILITY)}")
            check_extensions(sender.get("extensions"), f"{where}.extensions", errors)

    counts = header.get("counts")
    if not isinstance(counts, dict):
        errors.append("header.counts: must be an object")
    else:
        for key in ("messages_total", "messages_with_valid_time", "duplicates_removed", "messages_excluded"):
            if key not in counts:
                errors.append(f"header.counts: missing required field {key!r}")
            elif not is_int(counts[key]) or counts[key] < 0:
                errors.append(f"header.counts.{key}: must be an integer >= 0")
        if is_int(counts.get("messages_total")) and is_int(counts.get("messages_with_valid_time")):
            if counts["messages_with_valid_time"] > counts["messages_total"]:
                errors.append("header.counts: messages_with_valid_time cannot exceed messages_total")

    sources = header.get("sources")
    if not isinstance(sources, list) or not sources:
        errors.append("header.sources: must be a non-empty array")
    else:
        for index, source in enumerate(sources):
            where = f"header.sources[{index}]"
            if not isinstance(source, dict):
                errors.append(f"{where}: must be an object")
                continue
            reject_explicit_nulls(source, ("extensions",), where, errors)
            path = source.get("path")
            if not isinstance(path, str) or not is_safe_relative_path(path):
                errors.append(f"{where}.path: must be a safe relative path using forward slashes")
            adapter = source.get("adapter")
            if not isinstance(adapter, str) or not SLUG_RE.match(adapter):
                errors.append(f"{where}.adapter: must be a lowercase slug")
            check_string_or_null(source.get("adapter_version"), f"{where}.adapter_version", errors)
            sha = source.get("sha256")
            if sha is not None and (not isinstance(sha, str) or not HEX64_RE.match(sha)):
                errors.append(f"{where}.sha256: must be 64 lowercase hex characters or null")
            for key in ("bytes", "record_count", "used_count"):
                check_int_or_null(source.get(key), f"{where}.{key}", errors, minimum=0)
            check_extensions(source.get("extensions"), f"{where}.extensions", errors)

    completeness = header.get("completeness")
    if not isinstance(completeness, dict):
        errors.append("header.completeness: must be an object")
    else:
        reject_explicit_nulls(completeness, ("notes",), "header.completeness", errors)
        if not is_member(completeness.get("status"), COMPLETENESS):
            errors.append(f"header.completeness.status: must be one of {sorted(COMPLETENESS)}")
        notes = completeness.get("notes")
        if notes is not None and (not isinstance(notes, list) or any(not isinstance(n, str) for n in notes)):
            errors.append("header.completeness.notes: must be an array of strings")

    check_extensions(header.get("extensions"), "header.extensions", errors)
    return {"sender_ids": set(sender_ids), "counts": counts if isinstance(counts, dict) else {}}


def validate_media(media: object, where: str, errors: list[str]) -> None:
    if not isinstance(media, dict):
        errors.append(f"{where}: must be an object")
        return
    reject_explicit_nulls(media, ("availability", "extensions"), where, errors)
    if not is_member(media.get("kind"), MEDIA_KINDS):
        errors.append(f"{where}.kind: must be one of {sorted(MEDIA_KINDS)}")
    path = media.get("path")
    if path is not None and (not isinstance(path, str) or not is_safe_relative_path(path)):
        errors.append(f"{where}.path: must be a safe relative path using forward slashes or null")
    url = media.get("url")
    if url is not None and (not isinstance(url, str) or not url.startswith(("http://", "https://"))):
        errors.append(f"{where}.url: must start with http:// or https://")
    for key in ("filename", "mime"):
        check_string_or_null(media.get(key), f"{where}.{key}", errors)
    for key, minimum in (("bytes", 0), ("width", 1), ("height", 1), ("duration_ms", 0)):
        check_int_or_null(media.get(key), f"{where}.{key}", errors, minimum=minimum)
    sha = media.get("sha256")
    if sha is not None and (not isinstance(sha, str) or not HEX64_RE.match(sha)):
        errors.append(f"{where}.sha256: must be 64 lowercase hex characters or null")
    availability = media.get("availability")
    if availability is not None and not is_member(availability, AVAILABILITY):
        errors.append(f"{where}.availability: must be one of {sorted(AVAILABILITY)}")
    if availability == "present" and path is None:
        errors.append(f"{where}: availability 'present' requires a non-null path")
    if availability == "external" and url is None:
        errors.append(f"{where}: availability 'external' requires a non-null url")
    check_extensions(media.get("extensions"), f"{where}.extensions", errors)


def parse_utc_ms(value: object) -> int | None:
    if not isinstance(value, str) or not UTC_RE.match(value):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.microsecond % 1000:
        return None
    epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
    delta = parsed.astimezone(timezone.utc) - epoch
    return (delta.days * 86400 + delta.seconds) * 1000 + delta.microseconds // 1000


def validate_message(message: dict, where: str, sender_ids: set[str], errors: list[str]) -> dict:
    for key in MESSAGE_REQUIRED:
        if key not in message:
            errors.append(f"{where}: missing required field {key!r}")
    reject_explicit_nulls(message, ("timestamp_precision", "media", "mentions", "rich_text", "reactions", "deleted", "quality_flags", "extensions"), where, errors)
    if message.get("record_type") != "message":
        errors.append(f"{where}: record_type must be 'message'")
    message_id = message.get("message_id")
    if not isinstance(message_id, str) or not MESSAGE_ID_RE.match(message_id) or len(message_id) > 512:
        errors.append(f"{where}.message_id: must be a non-empty string without whitespace")
    id_origin = message.get("id_origin")
    if not is_member(id_origin, {"source", "derived"}):
        errors.append(f"{where}.id_origin: must be 'source' or 'derived'")
    source_id = message.get("source_message_id")
    if source_id is not None and not isinstance(source_id, str):
        errors.append(f"{where}.source_message_id: must be string or null")
    if id_origin == "source" and not source_id:
        errors.append(f"{where}: id_origin 'source' requires non-empty source_message_id")
    if id_origin == "derived" and source_id is not None:
        errors.append(f"{where}: id_origin 'derived' requires source_message_id null")

    sender_id = message.get("sender_id")
    if sender_id is not None and (not isinstance(sender_id, str) or sender_id not in sender_ids):
        errors.append(f"{where}.sender_id: must reference header senders[].id or be null")

    ts_ms = message.get("timestamp_ms")
    ts_utc = message.get("timestamp_utc")
    if ts_ms is not None and not is_int(ts_ms):
        errors.append(f"{where}.timestamp_ms: must be integer or null")
    if ts_utc is not None and not isinstance(ts_utc, str):
        errors.append(f"{where}.timestamp_utc: must be string or null")
    if (ts_ms is None) != (ts_utc is None):
        errors.append(f"{where}: timestamp_ms and timestamp_utc must both be null or both be set")
    elif ts_ms is not None:
        parsed = parse_utc_ms(ts_utc)
        if parsed is None:
            errors.append(f"{where}.timestamp_utc: must be UTC RFC 3339 with Z and millisecond precision")
        elif parsed != ts_ms:
            errors.append(f"{where}: timestamp_utc does not equal timestamp_ms")
    raw_ts = message.get("timestamp_raw")
    if raw_ts is not None and not isinstance(raw_ts, str):
        errors.append(f"{where}.timestamp_raw: must be string or null")
    flags = message.get("quality_flags", [])
    if flags is None:
        flags = []
    if not isinstance(flags, list):
        errors.append(f"{where}.quality_flags: must be an array of known flag names")
        flags = []
    elif any(not isinstance(f, str) or f not in FLAGS for f in flags):
        errors.append(f"{where}.quality_flags: must be an array of known flag names")
        flags = []
    elif len(set(flags)) != len(flags):
        errors.append(f"{where}.quality_flags: duplicate flags")
    if ts_ms is None:
        if "timestamp_missing" not in flags and "timestamp_invalid" not in flags:
            errors.append(f"{where}: null timestamp requires timestamp_missing or timestamp_invalid flag")
        if "timestamp_missing" in flags and raw_ts is not None:
            errors.append(f"{where}: timestamp_missing requires timestamp_raw null")
        if "timestamp_invalid" in flags and raw_ts is None:
            errors.append(f"{where}: timestamp_invalid requires timestamp_raw non-null")
    else:
        if "timestamp_missing" in flags or "timestamp_invalid" in flags:
            errors.append(f"{where}: valid timestamp conflicts with timestamp_* quality flag")

    precision = message.get("timestamp_precision")
    if precision is not None and not is_member(precision, PRECISION):
        errors.append(f"{where}.timestamp_precision: must be one of {sorted(PRECISION)}")
    check_int_or_null(message.get("source_offset_minutes"), f"{where}.source_offset_minutes", errors, minimum=-840, maximum=840)

    kind = message.get("kind")
    if not is_member(kind, KINDS):
        errors.append(f"{where}.kind: must be one of {sorted(KINDS)}")
    text = message.get("text")
    if not isinstance(text, str):
        errors.append(f"{where}.text: must be a string")
    else:
        if "\r" in text or "\x00" in text:
            errors.append(f"{where}.text: must not contain CR or NUL")
        if kind == "text" and not text.strip():
            errors.append(f"{where}: kind 'text' requires non-empty text")
    if sender_id is None and not is_member(kind, {"system", "recall", "unknown"}) and "sender_missing" not in flags:
        errors.append(f"{where}: null sender_id requires sender_missing flag for kind {kind!r}")
    source_seq = message.get("source_seq")
    if not is_int(source_seq) or source_seq < 0:
        errors.append(f"{where}.source_seq: must be an integer >= 0")

    for key in ("reply_to_id", "reply_to_raw"):
        check_string_or_null(message.get(key), f"{where}.{key}", errors)
    if message.get("reply_to_raw") is not None and message.get("reply_to_id") is None and "reply_target_missing" not in flags:
        errors.append(f"{where}: unresolved reply_to_raw requires reply_target_missing flag")

    forwarded = message.get("forwarded_from")
    if forwarded is not None:
        if not isinstance(forwarded, dict):
            errors.append(f"{where}.forwarded_from: must be an object or null")
        else:
            values = []
            for key in ("display_name", "sender_id", "conversation_id", "message_id"):
                value = forwarded.get(key)
                check_string_or_null(value, f"{where}.forwarded_from.{key}", errors)
                values.append(value)
            if all(v is None for v in values) and "forward_origin_unknown" not in flags:
                errors.append(f"{where}: all-null forwarded_from requires forward_origin_unknown flag")

    action = message.get("system_action")
    if action is not None and (not isinstance(action, str) or not ACTION_RE.match(action)):
        errors.append(f"{where}.system_action: must match ^[a-z][a-z0-9_]*$ or be null")

    media = message.get("media", [])
    if media is None:
        media = []
    if not isinstance(media, list):
        errors.append(f"{where}.media: must be an array")
    else:
        for index, item in enumerate(media):
            validate_media(item, f"{where}.media[{index}]", errors)

    mentions = message.get("mentions", [])
    if mentions is None:
        mentions = []
    if not isinstance(mentions, list) or any(not isinstance(m, str) or m not in sender_ids for m in mentions):
        errors.append(f"{where}.mentions: must be an array of header sender ids")

    rich = message.get("rich_text")
    if rich is not None:
        if not isinstance(rich, list):
            errors.append(f"{where}.rich_text: must be an array")
        else:
            pieces = []
            for index, span in enumerate(rich):
                sw = f"{where}.rich_text[{index}]"
                if not isinstance(span, dict):
                    errors.append(f"{sw}: must be an object")
                    continue
                if not is_member(span.get("type"), SPAN_TYPES):
                    errors.append(f"{sw}.type: must be one of {sorted(SPAN_TYPES)}")
                piece = span.get("text")
                if not isinstance(piece, str):
                    errors.append(f"{sw}.text: must be a string")
                else:
                    pieces.append(piece)
                check_string_or_null(span.get("href"), f"{sw}.href", errors)
                span_sender = span.get("sender_id")
                if span_sender is not None and (not isinstance(span_sender, str) or span_sender not in sender_ids):
                    errors.append(f"{sw}.sender_id: must be a header sender id or null")
            if isinstance(text, str) and "".join(pieces) != text:
                errors.append(f"{where}: rich_text text concatenation does not equal text")

    reactions = message.get("reactions", [])
    if reactions is None:
        reactions = []
    if not isinstance(reactions, list):
        errors.append(f"{where}.reactions: must be an array")
    else:
        for index, reaction in enumerate(reactions):
            rw = f"{where}.reactions[{index}]"
            if not isinstance(reaction, dict):
                errors.append(f"{rw}: must be an object")
                continue
            reject_explicit_nulls(reaction, ("senders",), rw, errors)
            if not isinstance(reaction.get("emoji"), str) or not reaction.get("emoji"):
                errors.append(f"{rw}.emoji: must be a non-empty string")
            if not is_int(reaction.get("count")) or reaction.get("count", 0) < 1:
                errors.append(f"{rw}.count: must be an integer >= 1")
            rs = reaction.get("senders")
            if rs is not None and (not isinstance(rs, list) or any(not isinstance(s, str) or s not in sender_ids for s in rs)):
                errors.append(f"{rw}.senders: must be an array of header sender ids")

    check_int_or_null(message.get("edited_at_ms"), f"{where}.edited_at_ms", errors)
    if message.get("deleted") is not None and not isinstance(message.get("deleted"), bool):
        errors.append(f"{where}.deleted: must be boolean")
    ref = message.get("source_ref")
    if ref is not None:
        if not isinstance(ref, dict):
            errors.append(f"{where}.source_ref: must be an object or null")
        else:
            ref_path = ref.get("path")
            if not isinstance(ref_path, str) or not is_safe_relative_path(ref_path):
                errors.append(f"{where}.source_ref.path: must be a safe relative path")
            if ref.get("locator") is not None and not isinstance(ref.get("locator"), str):
                errors.append(f"{where}.source_ref.locator: must be a string")
    check_extensions(message.get("extensions"), f"{where}.extensions", errors)
    return {"message_id": message_id, "kind": kind, "flags": flags, "source_seq": source_seq,
            "timestamp_ms": ts_ms, "reply_to_id": message.get("reply_to_id")}


def validate(path: Path) -> tuple[list[str], dict]:
    errors: list[str] = []
    try:
        raw = path.read_bytes()
    except OSError as exc:
        return [f"cannot read {path}: {exc}"], {}
    if raw.startswith(b"\xef\xbb\xbf"):
        errors.append("file: UTF-8 BOM is not allowed")
    if b"\r" in raw:
        errors.append("file: CR bytes found; use LF line endings")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return errors + [f"file: not valid UTF-8: {exc}"], {}
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines:
        return errors + ["file: empty"], {}
    if any(line == "" for line in lines):
        errors.append("file: blank lines are not allowed")

    records: list[tuple[int, object]] = []
    for number, line in enumerate(lines, 1):
        if not line:
            continue
        try:
            records.append((number, json.loads(line)))
        except json.JSONDecodeError as exc:
            errors.append(f"line {number}: invalid JSON: {exc}")
    if not records:
        return errors + ["file: no JSON records"], {}

    first = records[0][1]
    if not isinstance(first, dict) or first.get("record_type") != "header":
        errors.append("line 1: first record must be the header object")
        return errors, {}
    header_info = validate_header(first, errors)
    sender_ids = header_info["sender_ids"]

    messages: list[dict] = []
    seen_ids: set[str] = set()
    for number, record in records[1:]:
        if not isinstance(record, dict):
            errors.append(f"line {number}: record must be a JSON object")
            continue
        if record.get("record_type") != "message":
            errors.append(f"line {number}: only one header is allowed; every other line must be record_type 'message'")
            continue
        info = validate_message(record, f"line {number}", sender_ids, errors)
        mid = info.get("message_id")
        if isinstance(mid, str):
            if mid in seen_ids:
                errors.append(f"line {number}: duplicate message_id {mid!r}")
            seen_ids.add(mid)
        messages.append({**info, "line": number})

    for item in messages:
        reply = item.get("reply_to_id")
        if isinstance(reply, str) and reply not in seen_ids:
            errors.append(f"line {item['line']}: reply_to_id {reply!r} not found in this file")

    seqs = [m["source_seq"] for m in messages if is_int(m.get("source_seq"))]
    if len(seqs) != len(set(seqs)):
        errors.append("messages: source_seq values must be unique")

    def order_key(item: dict) -> tuple:
        ts = item.get("timestamp_ms")
        seq = item.get("source_seq")
        mid = item.get("message_id")
        return (not is_int(ts), ts if is_int(ts) else 0, seq if is_int(seq) else 0, mid if isinstance(mid, str) else "")

    keys = [order_key(m) for m in messages]
    for index in range(1, len(keys)):
        if keys[index] < keys[index - 1]:
            errors.append(f"line {messages[index]['line']}: message order violates (timestamp_ms, source_seq, message_id)")
            break

    counts = header_info.get("counts", {})
    if is_int(counts.get("messages_total")) and counts["messages_total"] != len(messages):
        errors.append(f"header.counts.messages_total is {counts['messages_total']} but {len(messages)} message records were found")
    valid_time = sum(1 for m in messages if m.get("timestamp_ms") is not None)
    if is_int(counts.get("messages_with_valid_time")) and counts["messages_with_valid_time"] != valid_time:
        errors.append(f"header.counts.messages_with_valid_time is {counts['messages_with_valid_time']} but {valid_time} messages have valid timestamps")

    flag_counts = Counter(f for m in messages for f in (m.get("flags") or []))
    summary = {
        "path": str(path),
        "schema_version": first.get("schema_version"),
        "messages": len(messages),
        "messages_with_valid_time": valid_time,
        "senders": len(sender_ids),
        "kinds": dict(Counter(m.get("kind") if isinstance(m.get("kind"), str) else "<invalid>" for m in messages)),
        "quality_flags": dict(flag_counts),
        "completeness": (first.get("completeness") or {}).get("status") if isinstance(first.get("completeness"), dict) else None,
    }
    return errors, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="normalized.jsonl to validate")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args()
    errors, summary = validate(args.path)
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors, "summary": summary}, ensure_ascii=False, indent=2))
    else:
        for item in errors:
            print(f"ERROR: {item}")
        if errors:
            print(f"FAIL: {len(errors)} error(s)")
        else:
            print(f"OK: {summary['messages']} messages, {summary['senders']} senders, completeness={summary['completeness']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
