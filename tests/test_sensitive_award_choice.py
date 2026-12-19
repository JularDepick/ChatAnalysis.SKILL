from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_run

STATIC_CSS = """
:root {
    --bg: #ffffff;
    --text: #111111;
    --focus-ring: #0065d3;
    color-scheme: light;
}
[data-theme="dark"] {
    --bg: #111111;
    --text: #eeeeee;
    color-scheme: dark;
}

:where(a, button, summary, [tabindex]):focus-visible {
    outline: 2px solid var(--focus-ring);
    outline-offset: 2px;
}
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        animation-duration: 0.01ms !important;
        transition-duration: 0.01ms !important;
    }
}
"""

STATIC_JS = """
(function () {
    var root = document.documentElement;
    try { localStorage.getItem('theme'); } catch (e) {}
    var dark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    root.setAttribute('data-theme', dark ? 'dark' : 'light');
    window.addEventListener('beforeprint', function () {});
    window.addEventListener('afterprint', function () {});
})();
"""

DETAIL_BODY = (
    "<h1>敏感内容大赏</h1>"
    "<p>本页按类别收录受控敏感片段,并展示完整摘录。</p>"
    "<details open><summary>敏感内容(严重违法) — 点击展开</summary>"
    '<div class="danger-block"><strong class="danger-title">高危内容</strong>'
    "<p>合成敏感原文摘录甲,用于验证完整展示。</p>"
    "<p>合成敏感原文摘录乙,补充足够长度的可见文本。</p></div></details>"
)

CATEGORY_BODY = (
    "<h1>敏感内容大赏</h1>"
    '<div class="table-scroll" role="region" aria-label="敏感类别统计" tabindex="0">'
    '<table><caption>敏感类别统计</caption><thead><tr><th scope="col">类别</th><th scope="col">数量</th></tr></thead>'
    "<tbody><tr><td>严重违法</td><td>2</td></tr></tbody></table></div>"
    "<p>仅显示类别与数量,未展示原文。</p>"
)

def make_stats():
    return {
        "meta": {},
        "basic": {
            "total_messages": 100,
            "valid_messages": 90,
            "senders": {"用户A": 60, "用户B": 40},
            "message_types": {"text": 90},
            "dates": ["2026-01-01", "2026-01-02"],
            "active_days": 2,
            "date_range": {"start": "2026-01-01", "end": "2026-01-02"},
        },
        "time": {},
        "content": {},
        "interaction": {},
        "media": {"total_images": 0},
        "keywords": {},
        "keywords_by_sender": {},
        "user_stats": {"用户A": {"total_messages": 60}, "用户B": {"total_messages": 40}},
        "top_users": [
            {"alias": "用户A", "messages": 60, "share_pct": 60.0},
            {"alias": "用户B", "messages": 40, "share_pct": 40.0},
        ],
    }

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def static_manifest(forms):
    return {
        "schema_version": 1,
        "skill": "chat-analysis",
        "output_mode": "html",
        "html_route": "static",
        "md_layout": "grouped",
        "forms": list(forms),
        "entry": "html/.full/index.html",
        "vitepress": None,
        "fallback": None,
        "validation": "validation.json",
        "design": {
            "requested": {"layout": "Standard", "theme": "Apple"},
            "effective": {"layout": "Standard", "theme": "Apple"},
        },
    }

def make_page(depth: int, body: str) -> str:
    prefix = "../" * depth
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>测试报告</title>\n"
        f'<link rel="stylesheet" href="{prefix}.assets/style.css">\n'
        f'<script src="{prefix}.assets/theme.js"></script>\n'
        "</head>\n<body>\n"
        '<a class="skip-link" href="#main-content">跳到正文</a>\n'
        '<header><button class="theme-toggle" type="button">暗色</button></header>\n'
        '<main id="main-content" tabindex="-1">\n'
        f"{body}\n"
        "</main>\n"
        "<footer><p>测试页脚</p></footer>\n"
        "</body>\n</html>\n"
    )

class SensitiveAwardChoiceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="case-")
        self.addCleanup(self._tmp.cleanup)
        self.out = Path(self._tmp.name)

    def new_output_dir(self):
        temporary = tempfile.TemporaryDirectory(prefix="case-")
        self.addCleanup(temporary.cleanup)
        self.out = Path(temporary.name)

    def default_block(self, forms):
        return {
            "enabled": True,
            "detail_mode": "full_details",
            "pages": {form: f"html/{form}/index.html" for form in forms if form in (".sensitive", ".parts")},
        }

    def write_output(self, forms=(".full", ".sensitive"), block=None, set_block=True, sensitive_body=DETAIL_BODY):
        forms = tuple(forms)
        pages_by_form = {".full": {"index.html": "<h1>完整版</h1><p>正文。</p>"}}
        if ".sensitive" in forms:
            pages_by_form[".sensitive"] = {"index.html": sensitive_body}
        if ".parts" in forms:
            pages_by_form[".parts"] = {"index.html": "<h1>分块</h1><p>纯净分块与敏感分块。</p>"}
        for form, pages in pages_by_form.items():
            write_text(self.out / "html" / form / ".assets" / "style.css", STATIC_CSS)
            write_text(self.out / "html" / form / ".assets" / "theme.js", STATIC_JS)
            for relative, body in pages.items():
                depth = len(Path(relative).parts) - 1
                write_text(self.out / "html" / form / relative, make_page(depth, body))
        manifest = static_manifest(forms)
        if set_block:
            manifest["sensitive_award"] = block if block is not None else self.default_block(forms)
        write_text(self.out / "chat_stats.json", json.dumps(make_stats(), ensure_ascii=False, indent=2))
        write_text(self.out / "md" / "report.md", "# 测试报告\n\n正文。\n")
        write_text(self.out / "README.ai.md", "# 测试输出\n")
        write_text(self.out / "validation.json", "{}\n")
        write_text(self.out / "output_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        return manifest

    def validate(self, allow_legacy=False):
        return validate_run.validate_output(self.out, "all", allow_legacy)

    def test_full_details_passes_and_records_detail_mode(self):
        self.write_output(forms=(".full", ".sensitive", ".parts"))
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertEqual("full_details", report.info["sensitive_award"]["detail_mode"])
        self.assertEqual("full_details", report.info["sensitive_award_detail_mode"])
        self.assertFalse(any("category summary" in warning for warning in report.warnings))

    def test_categories_only_passes_with_manual_warning(self):
        block = {
            "enabled": True,
            "detail_mode": "categories_only",
            "pages": {".sensitive": "html/.sensitive/index.html"},
        }
        self.write_output(block=block, sensitive_body=CATEGORY_BODY)
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertEqual("categories_only", report.info["sensitive_award"]["detail_mode"])
        warnings = "\n".join(report.warnings)
        self.assertIn("categories_only", warnings)
        self.assertIn("manually confirm", warnings)

    def test_sensitive_or_parts_form_without_block_is_error(self):
        for form in (".sensitive", ".parts"):
            with self.subTest(form=form):
                self.new_output_dir()
                self.write_output(forms=(".full", form), set_block=False)
                report = self.validate()
                errors = "\n".join(report.errors)
                self.assertIn("sensitive_award is missing", errors)
                self.assertIn(form, errors)
                self.assertIn("sensitive_award_detail", errors)
                self.assertIn("explicit", errors)

    def test_missing_detail_mode_is_error(self):
        block = {"enabled": True, "pages": {".sensitive": "html/.sensitive/index.html"}}
        self.write_output(block=block)
        errors = "\n".join(self.validate().errors)
        self.assertIn("sensitive_award.detail_mode is required", errors)
        self.assertIn("sensitive_award_detail", errors)

    def test_invalid_detail_mode_is_error(self):
        for value in ("summary", "", None, 1):
            with self.subTest(value=value):
                self.new_output_dir()
                block = {
                    "enabled": True,
                    "detail_mode": value,
                    "pages": {".sensitive": "html/.sensitive/index.html"},
                }
                self.write_output(block=block)
                errors = "\n".join(self.validate().errors)
                self.assertIn("sensitive_award.detail_mode is invalid", errors)
                self.assertIn("full_details or categories_only", errors)

    def test_enabled_false_with_sensitive_forms_is_error(self):
        block = {
            "enabled": False,
            "detail_mode": "full_details",
            "pages": {".sensitive": "html/.sensitive/index.html"},
        }
        self.write_output(forms=(".full", ".sensitive", ".parts"), block=block)
        errors = "\n".join(self.validate().errors)
        self.assertIn("sensitive_award.enabled is false but forms include .sensitive, .parts", errors)

    def test_pages_missing_target_is_error(self):
        block = {
            "enabled": True,
            "detail_mode": "full_details",
            "pages": {".sensitive": "html/.sensitive/missing.html"},
        }
        self.write_output(block=block)
        errors = "\n".join(self.validate().errors)
        self.assertIn("sensitive_award.pages[.sensitive] does not exist: html/.sensitive/missing.html", errors)

    def test_pages_form_must_be_sensitive_award_form(self):
        block = {
            "enabled": True,
            "detail_mode": "full_details",
            "pages": {".full": "html/.full/index.html"},
        }
        self.write_output(block=block)
        errors = "\n".join(self.validate().errors)
        self.assertIn("sensitive_award.pages['.full'] is not allowed", errors)

    def test_pages_relative_path_must_be_safe(self):
        block = {
            "enabled": True,
            "detail_mode": "full_details",
            "pages": {".sensitive": "../outside.html"},
        }
        self.write_output(block=block)
        errors = "\n".join(self.validate().errors)
        self.assertIn("sensitive_award.pages[.sensitive] must be a safe relative path", errors)

    def test_non_award_task_needs_no_block(self):
        self.write_output(forms=(".full",), set_block=False)
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertNotIn("sensitive_award", report.info)

    def test_legacy_missing_block_only_warns(self):
        self.write_output(forms=(".full", ".sensitive"), set_block=False)
        legacy_report = self.validate(allow_legacy=True)
        self.assertEqual([], legacy_report.errors)
        warnings = "\n".join(legacy_report.warnings)
        self.assertIn("legacy output:", warnings)
        self.assertIn("sensitive_award is missing", warnings)
        new_report = self.validate()
        self.assertTrue(any("sensitive_award is missing" in error for error in new_report.errors))

    def test_full_details_category_summary_page_warns_only(self):
        self.write_output(sensitive_body=CATEGORY_BODY)
        report = self.validate()
        self.assertEqual([], report.errors)
        warnings = "\n".join(report.warnings)
        self.assertIn("full_details", warnings)
        self.assertIn("category summary", warnings)
        self.assertIn("html/.sensitive/index.html", warnings)

    def test_full_details_long_visible_text_is_not_flagged(self):
        long_body = "<h1>敏感内容大赏</h1><p>" + "合成敏感原文摘录。" * 60 + "</p>"
        self.write_output(sensitive_body=long_body)
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertFalse(any("category summary" in warning for warning in report.warnings))

    def test_block_must_be_an_object(self):
        self.write_output(block="full_details")
        errors = "\n".join(self.validate().errors)
        self.assertIn("sensitive_award must be an object", errors)

if __name__ == "__main__":
    unittest.main()
