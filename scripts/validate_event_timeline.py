"""Validate a chat-analysis.event-timeline.v1 dataset against a normalized chat-analysis.input.v1 JSONL file.

This validator is read-only and uses only the Python standard library.
Exit code 0 means no errors. Warnings never change the exit code.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SCHEMA_VERSION = "chat-analysis.event-timeline.v1"
EVENT_ID_RE = re.compile(r"^ev-[a-z0-9][a-z0-9_-]{2,31}$")
EVIDENCE_ROLES = {"anchor", "supporting", "context", "counter"}
PARTICIPANT_ROLES = {"actor", "participant", "mentioned", "observer"}
STATUSES = {"confirmed", "candidate"}
CONFIDENCES = {"high", "medium", "low"}
SENSITIVITIES = {"normal", "sensitive", "high"}
PRECISIONS = {"second", "minute", "hour", "day", "month", "year", "unknown"}
OMISSION_KINDS = {"unreviewed", "low_evidence", "sensitive", "timestamp_missing", "non_event", "other"}


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: dict[str, object] = {}

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_member(value: object, allowed: set[str]) -> bool:
    return isinstance(value, str) and value in allowed


def load_json(path: Path) -> object:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_normalized(path: Path, report: Report) -> tuple[dict | None, list[dict]]:
    header = None
    messages: list[dict] = []
    try:
        with path.open("r", encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                if not line.strip():
                    continue
                record = json.loads(line)
                if not isinstance(record, dict):
                    report.error(f"normalized line {number}: record must be a JSON object")
                    continue
                if number == 1:
                    header = record
                elif record.get("record_type") == "message":
                    messages.append(record)
    except (OSError, json.JSONDecodeError) as exc:
        report.error(f"normalized input is not readable JSONL: {exc}")
        return None, []
    if not isinstance(header, dict) or header.get("schema_version") != "chat-analysis.input.v1":
        report.error("normalized input must start with a chat-analysis.input.v1 header")
        return None, []
    return header, messages


def message_index(messages: list[dict], report: Report) -> tuple[dict[str, dict], dict[str, int]]:
    by_id: dict[str, dict] = {}
    position: dict[str, int] = {}
    for index, message in enumerate(messages):
        mid = message.get("message_id")
        if not isinstance(mid, str):
            continue
        by_id[mid] = message
        position[mid] = index
    return by_id, position


def check_views(data: dict, events: list[dict], report: Report) -> None:
    confirmed = [e for e in events if e.get("status") == "confirmed"]
    confirmed = sorted(confirmed, key=lambda e: (e["start_ms"], e["end_ms"], e["event_id"]))
    views = data.get("views")
    if not isinstance(views, dict):
        report.error("views must be an object")
        return
    time_axis = views.get("time_axis")
    event_axis = views.get("event_axis")
    if not isinstance(time_axis, dict) or not isinstance(event_axis, dict):
        report.error("views.time_axis and views.event_axis must be objects")
        return
    for key in ("basis", "events", "overlaps", "gaps"):
        if key not in time_axis:
            report.error(f"views.time_axis.{key} is required")
    if time_axis.get("basis") != "evidence_span":
        report.error("views.time_axis.basis must be evidence_span")

    expected_events = []
    overlaps = []
    for index, event in enumerate(confirmed):
        active = sum(int(i["end_ms"]) - int(i["start_ms"]) for i in event["intervals"])
        duration = int(event["end_ms"]) - int(event["start_ms"])
        expected_events.append(
            {
                "event_id": event["event_id"],
                "start_ms": event["start_ms"],
                "end_ms": event["end_ms"],
                "duration_ms": duration,
                "active_ms": active,
                "internal_gap_ms": duration - active,
                "gap_before_ms": None if index == 0 else event["start_ms"] - confirmed[index - 1]["end_ms"],
            }
        )
    for i, left in enumerate(confirmed):
        for right in confirmed[i + 1 :]:
            overlap = min(left["end_ms"], right["end_ms"]) - max(left["start_ms"], right["start_ms"])
            if overlap > 0:
                overlaps.append(
                    {
                        "a": left["event_id"],
                        "b": right["event_id"],
                        "start_ms": max(left["start_ms"], right["start_ms"]),
                        "end_ms": min(left["end_ms"], right["end_ms"]),
                        "overlap_ms": overlap,
                    }
                )
    gaps = []
    if confirmed:
        current_end = confirmed[0]["end_ms"]
        current_id = confirmed[0]["event_id"]
        for event in confirmed[1:]:
            if event["start_ms"] > current_end:
                gaps.append(
                    {
                        "after_event_id": current_id,
                        "before_event_id": event["event_id"],
                        "start_ms": current_end,
                        "end_ms": event["start_ms"],
                        "gap_ms": event["start_ms"] - current_end,
                    }
                )
                current_end = event["end_ms"]
                current_id = event["event_id"]
            elif event["end_ms"] > current_end:
                current_end = event["end_ms"]
                current_id = event["event_id"]

    actual_events = time_axis.get("events")
    if not isinstance(actual_events, list) or len(actual_events) != len(expected_events):
        report.error("views.time_axis.events must list exactly the confirmed events in chronological order")
    else:
        for expected, actual in zip(expected_events, actual_events):
            if not isinstance(actual, dict):
                report.error("views.time_axis.events entries must be objects")
                continue
            for key, value in expected.items():
                if actual.get(key) != value:
                    report.error(
                        f"views.time_axis event {expected['event_id']} field {key} is {actual.get(key)!r}, expected {value!r}"
                    )
            if not isinstance(actual.get("overlaps"), list):
                report.error(f"views.time_axis event {expected['event_id']} overlaps must be a list")
    actual_overlaps = time_axis.get("overlaps")
    if not isinstance(actual_overlaps, list):
        report.error("views.time_axis.overlaps must be a list")
    else:
        actual_tuples = {
            (o.get("a"), o.get("b"), o.get("start_ms"), o.get("end_ms"), o.get("overlap_ms"))
            for o in actual_overlaps
            if isinstance(o, dict) and all(isinstance(o.get(key), (str, int, float, bool, type(None))) for key in ("a", "b", "start_ms", "end_ms", "overlap_ms"))
        }
        expected_tuples = {(o["a"], o["b"], o["start_ms"], o["end_ms"], o["overlap_ms"]) for o in overlaps}
        if actual_tuples != expected_tuples:
            report.error("views.time_axis.overlaps does not match the derived overlaps")
    actual_gaps = time_axis.get("gaps")
    if not isinstance(actual_gaps, list):
        report.error("views.time_axis.gaps must be a list")
    else:
        actual_tuples = {
            (g.get("after_event_id"), g.get("before_event_id"), g.get("start_ms"), g.get("end_ms"), g.get("gap_ms"))
            for g in actual_gaps
            if isinstance(g, dict) and all(isinstance(g.get(key), (str, int, float, bool, type(None))) for key in ("after_event_id", "before_event_id", "start_ms", "end_ms", "gap_ms"))
        }
        expected_tuples = {
            (g["after_event_id"], g["before_event_id"], g["start_ms"], g["end_ms"], g["gap_ms"]) for g in gaps
        }
        if actual_tuples != expected_tuples:
            report.error("views.time_axis.gaps does not match the derived uncovered gaps")

    expected_axis = []
    for event in confirmed:
        expected_axis.append(
            {
                "event_id": event["event_id"],
                "interval_count": len(event["intervals"]),
                "active_ms": sum(int(i["end_ms"]) - int(i["start_ms"]) for i in event["intervals"]),
                "intervals": [
                    {
                        "interval_id": interval["interval_id"],
                        "start_ms": interval["start_ms"],
                        "end_ms": interval["end_ms"],
                        "duration_ms": int(interval["end_ms"]) - int(interval["start_ms"]),
                        "gap_before_ms": interval["gap_before_ms"],
                        "message_count": len(interval["message_ids"]),
                    }
                    for interval in event["intervals"]
                ],
            }
        )
    actual_axis = event_axis.get("events")
    if actual_axis != expected_axis:
        report.error("views.event_axis.events does not match the derived per-event intervals")


def validate(events_path: Path, normalized_path: Path | None, alias_map_path: Path | None) -> Report:
    report = Report()
    try:
        data = load_json(events_path)
    except (OSError, json.JSONDecodeError) as exc:
        report.error(f"events file is not readable JSON: {exc}")
        return report
    if not isinstance(data, dict):
        report.error("events file root must be a JSON object")
        return report
    if data.get("schema_version") != SCHEMA_VERSION:
        report.error(f"schema_version must be {SCHEMA_VERSION}")
    if not isinstance(data.get("conversation_id"), str) or not data.get("conversation_id"):
        report.error("conversation_id is required")
    if not isinstance(data.get("timezone"), str) or not data.get("timezone"):
        report.error("timezone is required")
    source = data.get("source")
    if not isinstance(source, dict):
        report.error("source must be an object")
    method = data.get("method")
    if not isinstance(method, dict):
        report.error("method must be an object")
    else:
        gap = method.get("interval_gap_minutes")
        if not is_int(gap) or gap <= 0:
            report.error("method.interval_gap_minutes must be a positive integer")
        if not isinstance(method.get("protocol"), str):
            report.error("method.protocol is required")
        for key in ("codebook_version", "interval_gap_sensitivity_minutes", "sampling", "llm", "reviewer"):
            if key not in method:
                report.error(f"method.{key} is required")
    events = data.get("events")
    if not isinstance(events, list):
        report.error("events must be a list")
        return report
    non_events = data.get("non_events")
    if not isinstance(non_events, list):
        report.error("non_events must be a list")
        non_events = []
    coverage = data.get("coverage")
    if not isinstance(coverage, dict):
        report.error("coverage must be an object")
        coverage = {}
    else:
        for key in ("review_scope", "sampling"):
            if key not in coverage:
                report.error(f"coverage.{key} is required")
        if not is_member(coverage.get("review_scope"), {"full_scan", "sample"}):
            report.error("coverage.review_scope must be full_scan or sample")
    omissions = data.get("omissions")
    if not isinstance(omissions, list):
        report.error("omissions must be a list")
        omissions = []

    alias_map: dict[str, str] = {}
    if alias_map_path is not None:
        try:
            loaded = load_json(alias_map_path)
            if isinstance(loaded, dict):
                alias_map = {str(k): str(v) for k, v in loaded.items()}
        except (OSError, json.JSONDecodeError) as exc:
            report.error(f"alias map is not readable JSON: {exc}")

    header: dict | None = None
    messages: list[dict] = []
    by_id: dict[str, dict] = {}
    position: dict[str, int] = {}
    if normalized_path is not None:
        header, messages = load_normalized(normalized_path, report)
        by_id, position = message_index(messages, report)
        if header is not None:
            if data.get("conversation_id") != header.get("conversation", {}).get("id"):
                report.error("conversation_id does not match the normalized header")
            if data.get("timezone") != header.get("report_timezone"):
                report.error("timezone does not match normalized report_timezone")
            if isinstance(source, dict) and source.get("messages_total") != header.get("counts", {}).get("messages_total"):
                report.error("source.messages_total does not match the normalized header counts")

    gap_ms = 30 * 60000
    if isinstance(method, dict) and is_int(method.get("interval_gap_minutes")):
        gap_ms = int(method["interval_gap_minutes"]) * 60000

    event_ids: set[str] = set()
    fragment_ids: set[str] = set()
    fragment_messages: set[str] = set()
    sender_alias_seen: dict[str, str] = {}
    counts = {"confirmed": 0, "candidate": 0}

    for event in events:
        if not isinstance(event, dict):
            report.error("events entries must be objects")
            continue
        event_id = event.get("event_id")
        label = event_id if isinstance(event_id, str) else "(missing event_id)"
        if not isinstance(event_id, str) or not EVENT_ID_RE.match(event_id):
            report.error(f"{label}: event_id must match {EVENT_ID_RE.pattern}")
        elif event_id in event_ids:
            report.error(f"{label}: duplicate event_id")
        else:
            event_ids.add(event_id)
        for key in ("title", "summary"):
            value = event.get(key)
            if not isinstance(value, str) or not value.strip():
                report.error(f"{label}: {key} must be a non-empty string")
        if isinstance(event.get("title"), str) and ("\n" in event["title"] or len(event["title"]) > 80):
            report.error(f"{label}: title must be one line of at most 80 characters")
        status = event.get("status")
        confidence = event.get("confidence")
        if not is_member(status, STATUSES):
            report.error(f"{label}: invalid status {status!r}")
        if not is_member(confidence, CONFIDENCES):
            report.error(f"{label}: invalid confidence {confidence!r}")
        if status == "confirmed" and confidence == "low":
            report.error(f"{label}: confirmed events require medium or high confidence")
        if status == "candidate" and confidence != "low":
            report.error(f"{label}: candidate events must use low confidence")
        if isinstance(status, str) and status in counts:
            counts[status] += 1
        if not isinstance(event.get("confidence_basis"), list) or not event["confidence_basis"]:
            report.error(f"{label}: confidence_basis must be a non-empty list")
        uncertainties = event.get("uncertainties")
        if not isinstance(uncertainties, list):
            report.error(f"{label}: uncertainties must be a list")
            uncertainties = []
        if confidence != "high" and not uncertainties:
            report.error(f"{label}: medium/low confidence events must list at least one uncertainty")
        if not is_member(event.get("sensitivity"), SENSITIVITIES):
            report.error(f"{label}: invalid sensitivity {event.get('sensitivity')!r}")
        for key in ("start_ms", "end_ms"):
            if not is_int(event.get(key)):
                report.error(f"{label}: {key} must be an integer")
        if not (is_int(event.get("start_ms")) and is_int(event.get("end_ms"))):
            continue
        if event["start_ms"] > event["end_ms"]:
            report.error(f"{label}: start_ms is after end_ms")

        evidence = event.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            report.error(f"{label}: evidence must be a non-empty list")
            evidence = []
        evidence_map: dict[str, str] = {}
        for item in evidence:
            if not isinstance(item, dict) or not isinstance(item.get("message_id"), str) or not is_member(item.get("role"), EVIDENCE_ROLES):
                report.error(f"{label}: evidence entries need message_id and a valid role")
                continue
            evidence_map[item["message_id"]] = item["role"]
        span_evidence = [mid for mid, role in evidence_map.items() if role in {"anchor", "supporting"}]
        if "anchor" not in evidence_map.values():
            report.error(f"{label}: confirmed events need at least one anchor evidence message")
        if len(set(span_evidence)) < 2 and status == "confirmed":
            system_anchor = any(
                by_id.get(mid, {}).get("kind") == "system" for mid, role in evidence_map.items() if role == "anchor"
            )
            if normalized_path is None or not system_anchor:
                report.error(f"{label}: confirmed events need at least two distinct evidence messages or one system anchor")
        if any(role == "counter" for role in evidence_map.values()) and not uncertainties:
            report.error(f"{label}: counter evidence requires at least one recorded uncertainty")
        span_times = []
        for mid in span_evidence:
            if by_id:
                if mid not in by_id:
                    report.error(f"{label}: evidence message_id not found in normalized input: {mid}")
                    continue
                if by_id[mid].get("timestamp_ms") is None:
                    report.error(f"{label}: evidence message has no timestamp: {mid}")
                    continue
                span_times.append(by_id[mid]["timestamp_ms"])
        if span_times:
            if event["start_ms"] != min(span_times) or event["end_ms"] != max(span_times):
                report.error(f"{label}: start_ms/end_ms must equal the earliest/latest anchor or supporting evidence timestamp")
        if normalized_path is not None:
            for mid in evidence_map:
                if mid not in by_id:
                    report.error(f"{label}: evidence message_id not found: {mid}")

        stated = event.get("stated_times")
        if stated is not None:
            if not isinstance(stated, list):
                report.error(f"{label}: stated_times must be a list when present")
            else:
                for entry in stated:
                    if not isinstance(entry, dict) or not isinstance(entry.get("text"), str):
                        report.error(f"{label}: stated_times entries need a text string")
                    elif not is_member(entry.get("precision"), PRECISIONS):
                        report.error(f"{label}: stated_times precision is invalid")

        intervals = event.get("intervals")
        if not isinstance(intervals, list) or not intervals:
            report.error(f"{label}: intervals must be a non-empty list")
            intervals = []
        interval_ids: set[str] = set()
        assigned: list[str] = []
        interval_map: dict[str, dict] = {}
        previous_end = None
        for index, interval in enumerate(intervals):
            if not isinstance(interval, dict):
                report.error(f"{label}: interval entries must be objects")
                continue
            iid = interval.get("interval_id")
            if not isinstance(iid, str) or not iid:
                report.error(f"{label}: interval_id is required")
                continue
            if iid in interval_ids:
                report.error(f"{label}: duplicate interval_id {iid}")
            interval_ids.add(iid)
            interval_map[iid] = interval
            mids = interval.get("message_ids")
            if not isinstance(mids, list) or not mids or any(not isinstance(mid, str) for mid in mids):
                report.error(f"{label}/{iid}: message_ids must be a non-empty list of message_id strings")
                continue
            assigned.extend(mids)
            bounds_ok = is_int(interval.get("start_ms")) and is_int(interval.get("end_ms"))
            if not bounds_ok:
                report.error(f"{label}/{iid}: start_ms and end_ms must be integers")
            if "gap_before_ms" not in interval:
                report.error(f"{label}/{iid}: gap_before_ms is required")
            if normalized_path is not None:
                times = []
                for mid in mids:
                    if mid not in by_id:
                        report.error(f"{label}/{iid}: message_id not found: {mid}")
                    elif by_id[mid].get("timestamp_ms") is None:
                        report.error(f"{label}/{iid}: interval message has no timestamp: {mid}")
                    else:
                        times.append(by_id[mid]["timestamp_ms"])
                if times and bounds_ok:
                    if interval.get("start_ms") != min(times) or interval.get("end_ms") != max(times):
                        report.error(f"{label}/{iid}: interval start_ms/end_ms must equal its message timestamp range")
                    if interval.get("start_ms", 0) > interval.get("end_ms", 0):
                        report.error(f"{label}/{iid}: interval start_ms is after end_ms")
                for mid in mids:
                    if evidence_map.get(mid) not in {"anchor", "supporting"}:
                        report.error(f"{label}/{iid}: interval message is not anchor/supporting evidence: {mid}")
            if index == 0:
                if interval.get("gap_before_ms") is not None:
                    report.error(f"{label}/{iid}: first interval gap_before_ms must be null")
            else:
                gap = interval.get("gap_before_ms")
                if not is_int(gap) or previous_end is None or not bounds_ok:
                    report.error(f"{label}/{iid}: gap_before_ms must be an integer for later intervals")
                else:
                    expected_gap = interval.get("start_ms", 0) - previous_end
                    if gap != expected_gap:
                        report.error(f"{label}/{iid}: gap_before_ms is {gap}, expected {expected_gap}")
                    basis = interval.get("basis", "gap_threshold")
                    if basis == "gap_threshold" and gap <= gap_ms:
                        report.error(f"{label}/{iid}: gap_threshold interval gap must exceed {gap_ms} ms")
                    elif basis == "semantic" and gap <= 0:
                        report.error(f"{label}/{iid}: semantic interval gap must be positive")
                    elif not is_member(basis, {"gap_threshold", "semantic"}):
                        report.error(f"{label}/{iid}: interval basis must be gap_threshold or semantic")
            previous_end = interval.get("end_ms") if bounds_ok else None
        if set(assigned) != set(span_evidence) or len(assigned) != len(set(assigned)):
            report.error(f"{label}: intervals must partition the anchor and supporting evidence exactly once")
        if normalized_path is not None and intervals and all(isinstance(item, dict) and is_int(item.get("start_ms")) and is_int(item.get("end_ms")) for item in intervals):
            if intervals[0].get("start_ms") != event["start_ms"] or intervals[-1].get("end_ms") != event["end_ms"]:
                report.error(f"{label}: event start_ms/end_ms must equal the first interval start and last interval end")

        fragments = event.get("fragments")
        if not isinstance(fragments, list) or not fragments:
            report.error(f"{label}: fragments must be a non-empty list")
            fragments = []
        by_interval: dict[str, set[str]] = {}
        for fragment in fragments:
            if not isinstance(fragment, dict):
                report.error(f"{label}: fragment entries must be objects")
                continue
            fid = fragment.get("fragment_id")
            if not isinstance(fid, str) or not fid:
                report.error(f"{label}: fragment_id is required")
                continue
            if fid in fragment_ids:
                report.error(f"{label}: duplicate fragment_id {fid}")
            fragment_ids.add(fid)
            iid = fragment.get("interval_id")
            if not isinstance(iid, str) or iid not in interval_map:
                report.error(f"{label}/{fid}: interval_id does not reference an interval of this event")
            mids = fragment.get("message_ids")
            if not isinstance(mids, list) or not mids or any(not isinstance(mid, str) for mid in mids):
                report.error(f"{label}/{fid}: message_ids must be a non-empty list of message_id strings")
                continue
            by_interval.setdefault(str(iid), set()).update(mids)
            for mid in mids:
                fragment_messages.add(mid)
            if normalized_path is not None:
                positions = [position.get(mid) for mid in mids]
                if any(p is None for p in positions):
                    report.error(f"{label}/{fid}: fragment message_id not found in normalized input")
                elif any(b - a != 1 for a, b in zip(positions, positions[1:])):
                    report.error(f"{label}/{fid}: fragment message_ids must be a contiguous slice of the normalized order")
            rendered = fragment.get("messages")
            if not isinstance(rendered, list) or len(rendered) != len(mids):
                report.error(f"{label}/{fid}: messages must have one entry per message_id")
            else:
                for mid, item in zip(mids, rendered):
                    if not isinstance(item, dict) or item.get("message_id") != mid:
                        report.error(f"{label}/{fid}: messages must follow message_ids order")
                        continue
                    for field in ("message_id", "timestamp_ms", "timestamp_utc", "timestamp_local", "sender_alias", "kind", "text"):
                        if field not in item:
                            report.error(f"{label}/{fid}: messages entry missing {field} for {mid}")
                    if not isinstance(item.get("sender_alias"), str) or not item["sender_alias"]:
                        report.error(f"{label}/{fid}: sender_alias is required for {mid}")
                    if not is_member(item.get("kind"), {"text", "image", "video", "audio", "file", "sticker", "location", "card", "system", "recall", "other", "unknown"}):
                        report.error(f"{label}/{fid}: invalid kind for {mid}")
                    if normalized_path is not None and mid in by_id:
                        source_message = by_id[mid]
                        for field in ("timestamp_ms", "timestamp_utc", "kind"):
                            if item.get(field) != source_message.get(field):
                                report.error(f"{label}/{fid}: {field} differs from normalized message {mid}")
                        if not fragment.get("redacted") and item.get("text") != source_message.get("text"):
                            report.error(f"{label}/{fid}: text differs from normalized message {mid} without redacted=true")
                        sid = source_message.get("sender_id")
                        alias_value = item.get("sender_alias")
                        if isinstance(alias_value, str):
                            if sid is not None:
                                previous = sender_alias_seen.get(sid)
                                if previous is not None and previous != alias_value:
                                    report.error(f"{label}/{fid}: sender {sid} uses inconsistent aliases")
                                sender_alias_seen.setdefault(sid, alias_value)
                                if sid in alias_map and alias_map[sid] != alias_value:
                                    report.error(f"{label}/{fid}: sender_alias differs from alias map for {mid}")
                        if isinstance(alias_value, str) and sid is not None:
                            display = source_message.get("sender_id")
                            del display
            if fragment.get("redacted") and not fragment.get("redaction_notes"):
                report.error(f"{label}/{fid}: redacted fragments must record redaction_notes")
        for iid, interval in interval_map.items():
            fids = interval.get("fragment_ids")
            if not isinstance(fids, list) or not fids:
                report.error(f"{label}/{iid}: fragment_ids must be a non-empty list")
                continue
            for fid in fids:
                if not isinstance(fid, str) or fid not in fragment_ids:
                    report.error(f"{label}/{iid}: fragment_id not found: {fid}")
            covered = by_interval.get(iid, set())
            interval_mids = interval.get("message_ids")
            if not isinstance(interval_mids, list) or any(not isinstance(mid, str) for mid in interval_mids):
                continue
            missing = set(interval_mids) - covered
            if missing:
                report.error(f"{label}/{iid}: fragment coverage misses interval messages: {sorted(missing)}")

        participants = event.get("participants")
        if not isinstance(participants, list):
            report.error(f"{label}: participants must be a list")
            participants = []
        seen_aliases = set()
        for participant in participants:
            if not isinstance(participant, dict) or not isinstance(participant.get("alias"), str):
                report.error(f"{label}: participant entries need alias and role")
                continue
            if not is_member(participant.get("role"), PARTICIPANT_ROLES):
                report.error(f"{label}: invalid participant role for {participant.get('alias')}")
            if participant["alias"] in seen_aliases:
                report.error(f"{label}: duplicate participant alias {participant['alias']}")
            seen_aliases.add(participant["alias"])
        related = event.get("related_event_ids", [])
        if not isinstance(related, list):
            report.error(f"{label}: related_event_ids must be a list")
        for rid in related if isinstance(related, list) else []:
            if not isinstance(rid, str) or (rid not in event_ids and not any(isinstance(e, dict) and e.get("event_id") == rid for e in events)):
                report.error(f"{label}: related_event_ids references unknown event {rid}")

    # participant checks that need all fragment senders
    aliases_in_fragments: set[str] = set()
    for event in events:
        if not isinstance(event, dict):
            continue
        for fragment in event.get("fragments", []) if isinstance(event.get("fragments"), list) else []:
            for item in fragment.get("messages", []) if isinstance(fragment, dict) and isinstance(fragment.get("messages"), list) else []:
                if isinstance(item, dict) and isinstance(item.get("sender_alias"), str):
                    aliases_in_fragments.add(item["sender_alias"])
    for event in events:
        if not isinstance(event, dict):
            continue
        for participant in event.get("participants", []) if isinstance(event.get("participants"), list) else []:
            if isinstance(participant, dict) and isinstance(participant.get("alias"), str):
                if participant["alias"] not in aliases_in_fragments:
                    report.warn(f"{event.get('event_id')}: participant alias not found in any fragment: {participant['alias']}")

    for item in non_events:
        if not isinstance(item, dict) or not isinstance(item.get("reason"), str) or not isinstance(item.get("description"), str):
            report.error("non_events entries need description and reason strings")
            continue
        for mid in item.get("message_ids", []) if isinstance(item.get("message_ids"), list) else []:
            if normalized_path is not None and mid not in by_id:
                report.error(f"non_events references unknown message_id {mid}")
    for item in omissions:
        if not isinstance(item, dict) or not is_member(item.get("kind"), OMISSION_KINDS) or not isinstance(item.get("note"), str):
            report.error("omissions entries need a valid kind and a note string")

    if isinstance(coverage, dict):
        for key in ("messages_total", "messages_reviewed", "eligible_messages", "confirmed_event_count", "candidate_event_count"):
            if not is_int(coverage.get(key)):
                report.error(f"coverage.{key} must be an integer")
        if coverage.get("confirmed_event_count") != counts["confirmed"]:
            report.error("coverage.confirmed_event_count does not match the confirmed events")
        if coverage.get("candidate_event_count") != counts["candidate"]:
            report.error("coverage.candidate_event_count does not match the candidate events")
        rejected = coverage.get("rejected_candidate_count", 0)
        if not is_int(rejected):
            report.error("coverage.rejected_candidate_count must be an integer")
        elif coverage.get("candidate_count") != counts["confirmed"] + counts["candidate"] + rejected:
            report.error("coverage.candidate_count must equal confirmed + candidate + rejected candidates")
        if coverage.get("messages_in_event_fragments") != len(fragment_messages):
            report.error("coverage.messages_in_event_fragments does not match the unique fragment message_ids")
        if not isinstance(coverage.get("notes"), list) or not coverage["notes"]:
            report.error("coverage.notes must be a non-empty list")
        if normalized_path is not None and header is not None:
            total = header.get("counts", {}).get("messages_total")
            if coverage.get("messages_total") != total:
                report.error("coverage.messages_total does not match normalized counts.messages_total")
            if is_int(coverage.get("messages_reviewed")) and coverage["messages_reviewed"] > total:
                report.error("coverage.messages_reviewed exceeds messages_total")

    view_events = []
    for event in events:
        if not isinstance(event, dict) or not isinstance(event.get("event_id"), str):
            continue
        if not all(is_int(event.get(k)) for k in ("start_ms", "end_ms")) or not isinstance(event.get("intervals"), list):
            continue
        if any(
            not isinstance(interval, dict)
            or not isinstance(interval.get("interval_id"), str)
            or not is_int(interval.get("start_ms"))
            or not is_int(interval.get("end_ms"))
            or not isinstance(interval.get("message_ids"), list)
            or "gap_before_ms" not in interval
            for interval in event["intervals"]
        ):
            continue
        view_events.append(event)
    check_views(data, view_events, report)

    report.info = {
        "events": len(events),
        "confirmed": counts["confirmed"],
        "candidate": counts["candidate"],
        "fragments": len(fragment_ids),
        "fragment_messages": len(fragment_messages),
        "normalized_checked": normalized_path is not None,
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events", type=Path, help="path to the event timeline events.json file")
    parser.add_argument("--normalized", type=Path, default=None, help="path to normalized.jsonl for cross-checks")
    parser.add_argument("--alias-map", type=Path, default=None, help="local-only JSON map of sender_id to alias")
    parser.add_argument("--json", action="store_true", help="print a machine-readable report")
    args = parser.parse_args()
    report = validate(args.events, args.normalized, args.alias_map)
    if args.json:
        print(json.dumps({"ok": not report.errors, "errors": report.errors, "warnings": report.warnings, "info": report.info}, ensure_ascii=False, indent=2))
    else:
        print(f"errors: {len(report.errors)}; warnings: {len(report.warnings)}")
        for item in report.errors:
            print(f"ERROR: {item}")
        for item in report.warnings:
            print(f"WARN: {item}")
        if not report.errors:
            print("OK: event timeline dataset is valid")
        print("info: " + json.dumps(report.info, ensure_ascii=False))
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
