from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import validate_event_timeline
import validate_input
import validate_skill
import validate_text_plays

EXAMPLE_NORMALIZED = ROOT / "chat-analysis/examples/event_timeline.normalized.jsonl"
EXAMPLE_TIMELINE = ROOT / "chat-analysis/examples/event_timeline.example.json"


def write_jsonl(path: Path, records: list[object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in records) + "\n", encoding="utf-8", newline="\n")


def run_script(name: str, *args: object) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / name), *[str(item) for item in args]],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def input_records() -> tuple[dict, list[dict]]:
    records = [json.loads(line) for line in EXAMPLE_NORMALIZED.read_text(encoding="utf-8").splitlines()]
    header = copy.deepcopy(records[0])
    messages = copy.deepcopy(records[1:3])
    header["counts"]["messages_total"] = len(messages)
    header["counts"]["messages_with_valid_time"] = 2
    return header, messages


def run_input(tmp: Path, header: dict, messages: list[dict]):
    path = tmp / "normalized.jsonl"
    write_jsonl(path, [header, *messages])
    return path, validate_input.validate(path)


def skill_package(tmp: Path, body: str) -> Path:
    skill = tmp / "chat-analysis"
    skill.mkdir(parents=True, exist_ok=True)
    (skill / "SKILL.md").write_text("---\nname: chat-analysis\ndescription: regression fixture\n---\n" + body, encoding="utf-8", newline="\n")
    return skill


class InputRobustnessTests(unittest.TestCase):
    def test_bad_types_are_reported_without_traceback(self) -> None:
        mutations = {
            "bad_timestamp": lambda h, m: m[0].update({"timestamp_ms": "bad", "timestamp_utc": None}),
            "dict_kind": lambda h, m: m[0].update({"kind": {}}),
            "dict_flag": lambda h, m: m[0].update({"quality_flags": [{}]}),
        }
        for label, mutate in mutations.items():
            with self.subTest(label=label), tempfile.TemporaryDirectory() as raw:
                header, messages = input_records()
                mutate(header, messages)
                path, (errors, _summary) = run_input(Path(raw), header, messages)
                self.assertTrue(errors)
                result = run_script("validate_input.py", path)
                self.assertEqual(1, result.returncode)
                self.assertIn("ERROR:", result.stdout)
                self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_explicit_null_is_not_the_same_as_missing(self) -> None:
        mutations = {
            "deleted": lambda h, m: m[0].update({"deleted": None}),
            "timestamp_precision": lambda h, m: m[0].update({"timestamp_precision": None}),
            "quality_flags": lambda h, m: m[0].update({"quality_flags": None}),
            "aliases": lambda h, m: h["senders"][0].update({"aliases": None}),
            "availability": lambda h, m: m[0].update({"media": [{"kind": "image", "availability": None}]}),
        }
        for field, mutate in mutations.items():
            with self.subTest(field=field), tempfile.TemporaryDirectory() as raw:
                header, messages = input_records()
                mutate(header, messages)
                _path, (errors, _summary) = run_input(Path(raw), header, messages)
                self.assertTrue(any(field in error and "explicit null" in error for error in errors), errors)

    def test_timezone_check_fails_when_database_is_unavailable(self) -> None:
        with mock.patch.object(validate_input, "available_timezones", return_value=set()):
            errors: list[str] = []
            validate_input.check_timezone("Asia/Shanghai", "header.report_timezone", errors)
        self.assertTrue(errors)
        self.assertIn("timezone database", errors[0])

    def test_valid_input_still_passes(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            header, messages = input_records()
            _path, (errors, _summary) = run_input(Path(raw), header, messages)
        self.assertEqual([], errors)


class TimelineRobustnessTests(unittest.TestCase):
    def test_valid_example_passes(self) -> None:
        report = validate_event_timeline.validate(EXAMPLE_TIMELINE, EXAMPLE_NORMALIZED, None)
        self.assertEqual([], report.errors)

    def test_null_interval_is_an_error_not_a_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            data = json.loads(EXAMPLE_TIMELINE.read_text(encoding="utf-8"))
            event = next(item for item in data["events"] if item.get("status") == "confirmed")
            event["intervals"][0] = None
            path = Path(raw) / "events.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            report = validate_event_timeline.validate(path, EXAMPLE_NORMALIZED, None)
        self.assertTrue(any("interval entries must be objects" in error for error in report.errors))

    def test_missing_interval_end_ms_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            data = json.loads(EXAMPLE_TIMELINE.read_text(encoding="utf-8"))
            event = next(item for item in data["events"] if item.get("status") == "confirmed")
            event["intervals"][0].pop("end_ms")
            path = Path(raw) / "events.json"
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            report = validate_event_timeline.validate(path, EXAMPLE_NORMALIZED, None)
        self.assertTrue(any("start_ms and end_ms must be integers" in error for error in report.errors))

    def test_non_object_normalized_record_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            normalized = Path(raw) / "normalized.jsonl"
            normalized.write_text(EXAMPLE_NORMALIZED.read_text(encoding="utf-8") + "[]\n", encoding="utf-8", newline="\n")
            report = validate_event_timeline.validate(EXAMPLE_TIMELINE, normalized, None)
        self.assertTrue(any("record must be a JSON object" in error for error in report.errors))


class TextPlayRobustnessTests(unittest.TestCase):
    def test_empty_output_fails_instead_of_ok(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            output = Path(raw)
            report = validate_text_plays.validate_text_plays(output, output / "normalized" / "normalized.jsonl")
            self.assertTrue(report.errors)
            self.assertTrue(any("output_manifest.json" in error for error in report.errors))
            self.assertTrue(any("normalized input" in error for error in report.errors))
            result = run_script("validate_text_plays.py", "--output", output)
            self.assertEqual(1, result.returncode)
            self.assertNotIn("OK: text-only play checks passed", result.stdout)

    def test_non_object_normalized_record_is_reported(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            output = Path(raw)
            (output / "normalized").mkdir()
            (output / "normalized" / "normalized.jsonl").write_text(EXAMPLE_NORMALIZED.read_text(encoding="utf-8") + "[]\n", encoding="utf-8", newline="\n")
            (output / "output_manifest.json").write_text('{"output_mode": "md", "forms": []}', encoding="utf-8")
            report = validate_text_plays.validate_text_plays(output, output / "normalized" / "normalized.jsonl")
        self.assertTrue(any("record" in error and "JSON object" in error for error in report.errors))

    def test_manifest_and_normalized_present_without_optional_plays_passes(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            output = Path(raw)
            (output / "normalized").mkdir()
            (output / "normalized" / "normalized.jsonl").write_text(EXAMPLE_NORMALIZED.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
            (output / "output_manifest.json").write_text('{"output_mode": "md", "forms": []}', encoding="utf-8")
            report = validate_text_plays.validate_text_plays(output, output / "normalized" / "normalized.jsonl")
        self.assertEqual([], report.errors, report.errors)


class SkillLinkTests(unittest.TestCase):
    def test_current_skill_package_passes(self) -> None:
        errors, _warnings, _info = validate_skill.validate(ROOT / "chat-analysis")
        self.assertEqual([], errors)

    def test_parent_links_inside_skill_root_are_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            skill = skill_package(Path(raw), "[guide](references/a.md)\n")
            (skill / "references").mkdir()
            (skill / "references" / "a.md").write_text("# A\n\n[back](../SKILL.md)\n\n[inside](sub/../a.md)\n", encoding="utf-8")
            (skill / "references" / "sub").mkdir()
            errors, _warnings, _info = validate_skill.validate(skill)
        self.assertEqual([], errors, errors)

    def test_escaping_absolute_backslash_and_encoded_links_fail(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            outside = tmp / "outside.md"
            outside.write_text("outside\n", encoding="utf-8")
            body = "\n".join([
                "[escape](../outside.md)",
                f"[abs]({outside.resolve().as_posix()})",
                "[win](references\\a.md)",
                "[encoded](%2e%2e/outside.md)",
                "[ref][bad-ref]",
                "[bad-ref]: missing-target.md",
            ])
            skill = skill_package(tmp, body + "\n")
            (skill / "references").mkdir()
            (skill / "references" / "a.md").write_text("# A\n", encoding="utf-8")
            errors, _warnings, _info = validate_skill.validate(skill)
        joined = "\n".join(errors)
        self.assertIn("escapes the skill directory", joined)
        self.assertTrue("absolute" in joined or "drive-qualified" in joined, joined)
        self.assertIn("backslash", joined)
        self.assertIn("missing link target", joined)

    def test_reference_links_and_anchors_are_checked(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            body = "\n".join([
                "[good](references/a.md#section-one)",
                "[zh](references/a.md#安全隐私)",
                "[ref][def-ok]",
                "[bad][def-bad]",
                "[inline](references/a.md#missing)",
                "[def-ok]: references/a.md#section-one",
                "[def-bad]: references/a.md#not-there",
                "format ^ev-[a-z0-9][a-z0-9_-]{2,31}$",
            ])
            skill = skill_package(Path(raw), body + "\n")
            (skill / "references").mkdir()
            (skill / "references" / "a.md").write_text("# A\n\n## Section One\n\n## 安全、隐私\n", encoding="utf-8")
            errors, _warnings, _info = validate_skill.validate(skill)
        joined = "\n".join(errors)
        self.assertIn("missing link anchor #not-there", joined)
        self.assertIn("missing link anchor #missing", joined)
        self.assertNotIn("#section-one", joined)
        self.assertNotIn("#安全隐私", joined)
        self.assertNotIn("undefined reference", joined)

    def test_symlink_target_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            tmp = Path(raw)
            outside = tmp / "outside.md"
            outside.write_text("outside\n", encoding="utf-8")
            skill = skill_package(tmp, "[sym](references/link.md)\n")
            references = skill / "references"
            references.mkdir()
            try:
                (references / "link.md").symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation is not available")
            errors, _warnings, _info = validate_skill.validate(skill)
        self.assertTrue(any("symbolic link" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main(verbosity=2)
