from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_run

THEME_CSS = """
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

THEME_JS = """
(function () {
    var root = document.documentElement;
    try { localStorage.getItem('theme'); } catch (e) {}
    var dark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
    root.setAttribute('data-theme', dark ? 'dark' : 'light');
    window.addEventListener('beforeprint', function () {});
    window.addEventListener('afterprint', function () {});
})();
"""

def make_stats() -> dict:
    return {
        "meta": {},
        "basic": {
            "total_messages": 1,
            "valid_messages": 1,
            "senders": {"用户A": 1},
            "message_types": {"text": 1},
            "dates": ["2026-01-01"],
            "active_days": 1,
            "date_range": {"start": "2026-01-01", "end": "2026-01-01"},
        },
        "time": {},
        "content": {},
        "interaction": {},
        "media": {"total_images": 0},
        "keywords": {},
        "keywords_by_sender": {},
        "user_stats": {"用户A": {"total_messages": 1}},
        "top_users": [{"alias": "用户A", "messages": 1, "share_pct": 100.0}],
    }

def make_manifest() -> dict:
    return {
        "schema_version": 1,
        "skill": "chat-analysis",
        "output_mode": "html",
        "html_route": "static",
        "md_layout": "grouped",
        "forms": [".full"],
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
        "</main>\n<footer><p>测试页脚</p></footer>\n</body>\n</html>\n"
    )

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def write_output(root: Path, pages: dict[str, str] | None = None, *, css: str = THEME_CSS, js: str = THEME_JS, extra_assets: dict[str, str] | None = None, form: str = ".full", manifest_overrides: dict | None = None) -> None:
    if pages is None:
        pages = {"index.html": "<h1>统计</h1><p>正文。</p>"}
    write_text(root / "chat_stats.json", json.dumps(make_stats(), ensure_ascii=False))
    write_text(root / "md" / "report.md", "# 测试报告\n\n正文。\n")
    write_text(root / "README.ai.md", "# 测试输出\n")
    write_text(root / "validation.json", "{}\n")
    manifest = make_manifest()
    if form != ".full":
        manifest["forms"] = [form]
        manifest["entry"] = f"html/{form}/index.html"
    if manifest_overrides:
        manifest.update(manifest_overrides)
    write_text(root / "output_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
    form_root = root / "html" / form
    write_text(form_root / ".assets" / "style.css", css)
    write_text(form_root / ".assets" / "theme.js", js)
    for relative, text in (extra_assets or {}).items():
        write_text(form_root / relative, text)
    for relative, body in pages.items():
        if body.lstrip().lower().startswith("<!doctype"):
            html = body
        else:
            html = make_page(len(Path(relative).parts) - 1, body)
        write_text(form_root / relative, html)

class HumanPresentationValidatorTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="human-")
        self.addCleanup(self._tmp.cleanup)
        self.out = Path(self._tmp.name)

    def validate(self):
        return validate_run.validate_output(self.out, "all")

    def test_table_header_message_id_is_error(self) -> None:
        body = (
            '<div class="table-scroll" role="region" aria-label="消息表" tabindex="0">'
            "<table><caption>消息表</caption><thead><tr>"
            '<th scope="col">message_id</th><th scope="col">消息</th>'
            "</tr></thead><tbody><tr><td>m-1</td><td>正文</td></tr></tbody></table></div>"
        )
        write_output(self.out, {"index.html": body})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("html/.full/index.html: html table header exposes internal field 'message_id'", errors)
        summary = report.info["human_presentation"]
        self.assertFalse(summary["ok"])
        self.assertTrue(any(item["field"] == "message_id" for item in summary["table_header_issues"]))

    def test_table_header_message_id_inside_quote_is_still_error(self) -> None:
        body = (
            "<blockquote><table><caption>消息表</caption><thead><tr>"
            '<th scope="col">message_id</th>'
            "</tr></thead><tbody><tr><td>m-1</td></tr></tbody></table></blockquote>"
        )
        write_output(self.out, {"index.html": body})
        errors = "\n".join(self.validate().errors)
        self.assertIn("html table header exposes internal field 'message_id'", errors)

    def test_visible_pipeline_fields_are_errors(self) -> None:
        cases = (
            ("message_id: m-1", "message_id"),
            ("derived:0a1b2c", "derived ID"),
            ("stats_path", "stats_path"),
            ("N_all=12", "N_* field"),
            ("N_V=3", "N_* field"),
            ("N_H=1", "N_* field"),
            ("N_T=2", "N_* field"),
            ("N_E=2", "N_* field"),
            ("N_all", "N_* field"),
            ("review_method=exhaustive", "review_method"),
            ("review_method", "review_method"),
            ("stratum=core", "stratum assignment"),
            ("candidate_shortlist=a,b", "candidate_shortlist"),
            ("coverage: 90%", "coverage assignment"),
            ("event_id: e-1", "event_id"),
            ("interval_id", "interval_id"),
            ("fragment_id", "fragment_id"),
            ("quote_id", "quote_id"),
            ("timestamp_ms", "timestamp_ms"),
            ("timestamp_utc", "timestamp_utc"),
            ("seed=42", "seed assignment"),
        )
        for text, field in cases:
            with self.subTest(text=text):
                write_output(self.out, {"index.html": f"<h1>统计</h1><p>{text}</p>"})
                report = self.validate()
                errors = "\n".join(report.errors)
                self.assertIn(f"visible text exposes internal field '{field}'", errors)
                self.assertTrue(any(item["field"] == field for item in report.info["human_presentation"]["visible_text_issues"]))

    def test_quoted_chat_text_with_pipeline_words_is_not_flagged(self) -> None:
        body = (
            "<h1>统计</h1>"
            "<blockquote><p>用户原话: message_id=abc; stats_path=raw.csv; N_all=5; coverage: 完整</p></blockquote>"
            "<pre>derived:deadbeef review_method=auto</pre>"
            '<p class="chat-message">原文里出现 message_id 与 stratum=test。</p>'
            '<p class="chat-message" title="message_id stats_path">原文属性。</p>'
            '<p><code>message_id N_V=1 candidate_shortlist=x</code></p>'
            '<p hidden>message_id stats_path</p>'
        )
        write_output(self.out, {"index.html": body})
        report = self.validate()
        self.assertEqual([], report.errors)
        summary = report.info["human_presentation"]
        self.assertTrue(summary["ok"])
        self.assertEqual([], summary["visible_text_issues"])
        self.assertEqual([], summary["table_header_issues"])
        self.assertEqual([], summary["attribute_issues"])

    def test_accessible_name_attributes_are_scanned(self) -> None:
        body = (
            "<h1>统计</h1>"
            '<p aria-label="message_id 列">正文。</p>'
            '<p title="N_all=12">正文。</p>'
            '<img alt="stats_path">'
        )
        write_output(self.out, {"index.html": body})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("visible aria-label attribute exposes internal field 'message_id'", errors)
        self.assertIn("visible title attribute exposes internal field 'N_* field'", errors)
        self.assertIn("visible alt attribute exposes internal field 'stats_path'", errors)
        self.assertEqual(3, len(report.info["human_presentation"]["attribute_issues"]))

    def test_time_group_with_one_group_time_passes(self) -> None:
        body = (
            '<div class="time-group">'
            '<time class="time-header" datetime="2026-01-01T10:00:00+08:00">2026-01-01 10:00</time>'
            '<div class="msg">甲</div><div class="msg">乙</div></div>'
        )
        write_output(self.out, {"index.html": f"<h1>聊天</h1>{body}"})
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertFalse(any("time-group" in warning for warning in report.warnings))
        self.assertEqual([], report.info["human_presentation"]["time_group_warnings"])

    def test_time_group_with_time_per_message_warns(self) -> None:
        body = (
            '<div class="time-group">'
            '<div class="msg"><time datetime="2026-01-01T10:01:00+08:00">10:01</time>甲</div>'
            '<div class="msg"><time datetime="2026-01-01T10:02:00+08:00">10:02</time>乙</div>'
            "</div>"
        )
        write_output(self.out, {"index.html": f"<h1>聊天</h1>{body}"})
        report = self.validate()
        self.assertEqual([], report.errors)
        warnings = [warning for warning in report.warnings if "time-group" in warning]
        self.assertEqual(1, len(warnings))
        self.assertIn("2 .msg elements and 2 <time> elements", warnings[0])
        self.assertEqual(1, len(report.info["human_presentation"]["time_group_warnings"]))

    def test_nonstandard_time_classes_do_not_warn(self) -> None:
        body = (
            '<div class="time-slot"><span class="stamp">10:00</span>'
            '<div class="message-item"><time>10:01</time>甲</div>'
            '<div class="message-item"><time>10:02</time>乙</div></div>'
        )
        write_output(self.out, {"index.html": f"<h1>聊天</h1>{body}"})
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertFalse(any("time-group" in warning for warning in report.warnings))

    def test_multiple_pages_with_same_css_and_theme_pass(self) -> None:
        write_output(self.out, {"index.html": "<h1>首页</h1><p>正文。</p>", "topic/index.html": "<h1>子页</h1><p>正文。</p>"})
        report = self.validate()
        self.assertEqual([], report.errors)
        theme = report.info["theme_consistency"]
        self.assertTrue(theme["ok"])
        form = theme["forms"][".full"]
        self.assertEqual(["html/.full/.assets/style.css"], form["stylesheets"])
        self.assertEqual(["html/.full/.assets/theme.js"], form["theme_scripts"])
        self.assertEqual({"light": True, "dark": True}, form["theme_definitions"])

    def test_different_stylesheet_paths_are_errors(self) -> None:
        other_page = make_page(0, "<h1>另一页</h1><p>正文。</p>").replace(".assets/style.css", ".assets/alt.css")
        write_output(
            self.out,
            {"index.html": "<h1>首页</h1><p>正文。</p>", "other.html": other_page},
            extra_assets={".assets/alt.css": THEME_CSS},
        )
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("pages reference 2 different stylesheet paths", errors)
        self.assertEqual(2, len(report.info["theme_consistency"]["forms"][".full"]["stylesheets"]))
        self.assertFalse(report.info["theme_consistency"]["ok"])

    def test_private_style_color_override_is_error(self) -> None:
        body = "<h1>统计</h1><style>.card { color: #ff0000; }</style><p>正文。</p>"
        write_output(self.out, {"index.html": body})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("page-private <style> overrides theme colors", errors)
        self.assertEqual(1, report.info["theme_consistency"]["forms"][".full"]["page_private_style_overrides"])

    def test_secondary_page_with_unadjusted_asset_paths_is_error(self) -> None:
        nested = make_page(1, "<h1>二级</h1><p>正文。</p>")
        nested = nested.replace("../.assets/style.css", "assets/style.css")
        nested = nested.replace("../.assets/theme.js", "assets/theme.js")
        write_output(self.out, {"index.html": "<h1>首页</h1><p>正文。</p>", "more/topic/index.html": nested})
        report = self.validate()
        errors = "\n".join(report.errors)
        label = "html/.full/more/topic/index.html"
        self.assertIn(f"{label}: broken href target assets/style.css", errors)
        self.assertIn(f"{label}: broken src target assets/theme.js", errors)
        self.assertIn(f"{label} does not link the shared stylesheet html/.full/.assets/style.css", errors)
        self.assertIn(f"{label} does not load the shared theme script html/.full/.assets/theme.js", errors)
        form = report.info["theme_consistency"]["forms"][".full"]
        self.assertEqual([label], form["missing_stylesheet_pages"])
        self.assertEqual([label], form["missing_theme_script_pages"])
        self.assertEqual(1, form["pages_missing_shared_stylesheet"])
        self.assertEqual(1, form["pages_missing_shared_theme_script"])

    def test_inline_style_color_literals_are_errors(self) -> None:
        for color in ("#ff0000", "rgb(255, 0, 0)", "hsl(0, 100%, 50%)"):
            with self.subTest(color=color):
                body = f'<h1>统计</h1><p style="color: {color}">正文。</p>'
                write_output(self.out, {"index.html": body})
                report = self.validate()
                errors = "\n".join(report.errors)
                self.assertIn("inline style contains hardcoded color", errors)
                self.assertEqual(1, report.info["theme_consistency"]["forms"][".full"]["inline_style_color_overrides"])

    def test_page_without_hardcoded_colors_passes(self) -> None:
        body = (
            "<h1>统计</h1>"
            '<p style="width: 50%; color: var(--text)">正文。</p>'
            "<style>.wide { max-width: 900px; display: block; color: var(--text); background: var(--bg); }</style>"
        )
        write_output(self.out, {"index.html": body})
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertTrue(report.info["theme_consistency"]["ok"])
        self.assertEqual(0, report.info["theme_consistency"]["forms"][".full"]["page_private_style_overrides"])

    def test_shared_style_must_define_light_and_dark_themes(self) -> None:
        css = (
            ":focus-visible { outline: 2px solid #0065d3; }\n"
            "@media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; } }\n"
        )
        write_output(self.out, {"index.html": "<h1>统计</h1><p>正文。</p>"}, css=css)
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("lacks explicit light and dark theme definition evidence", errors)
        self.assertEqual({"light": False, "dark": False}, report.info["theme_consistency"]["forms"][".full"]["theme_definitions"])

    def test_sensitive_full_details_also_rejects_internal_field_names(self) -> None:
        body = "<h1>敏感内容</h1><p>message_id: m-1</p><p>stats_path</p>"

        def run(name: str, form: str, detail_mode: str | None):
            root = self.out / name
            overrides = None
            if detail_mode is not None:
                overrides = {"sensitive_award": {"enabled": True, "detail_mode": detail_mode}}
            write_output(root, {"index.html": body}, form=form, manifest_overrides=overrides)
            return validate_run.validate_output(root, "all")

        errors = "\n".join(run("sensitive-full", ".sensitive", "full_details").errors)
        self.assertIn("visible text exposes internal field 'message_id'", errors)
        self.assertIn("visible text exposes internal field 'stats_path'", errors)
        self.assertIn("visible text exposes internal field 'message_id'", "\n".join(run("sensitive-categories", ".sensitive", "categories_only").errors))
        self.assertIn("visible text exposes internal field 'message_id'", "\n".join(run("full-page", ".full", None).errors))

    def test_vitepress_does_not_require_theme_js_but_checks_page_colors(self) -> None:
        def collector_for(extra: str) -> validate_run.HtmlCollector:
            collector = validate_run.HtmlCollector()
            collector.feed(
                '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
                '<link rel="stylesheet" href="./assets/style.css"></head>'
                f'<body><main><div class="vp-doc"><h1>测试</h1><p>正文。</p>{extra}</div></main></body></html>'
            )
            return collector

        page = self.out / "html" / ".full" / "index.html"
        report = validate_run.Report()
        summary = validate_run.validate_theme_consistency(
            self.out, report, ".full", self.out / "html" / ".full",
            [(page, "index.html", collector_for(""))], "vitepress", False,
        )
        self.assertEqual([], report.errors)
        self.assertEqual([], report.warnings)
        self.assertTrue(summary["ok"])
        self.assertIsNone(summary["theme_definitions"])

        report = validate_run.Report()
        summary = validate_run.validate_theme_consistency(
            self.out, report, ".full", self.out / "html" / ".full",
            [(page, "index.html", collector_for('<p style="color:#00ff00">正文。</p>'))], "vitepress", False,
        )
        self.assertIn("inline style contains hardcoded color", "\n".join(report.errors))
        self.assertFalse(summary["ok"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
