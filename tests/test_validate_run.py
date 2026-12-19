from __future__ import annotations

import json
import subprocess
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

VP_CSS = """
:focus-visible { outline: 2px solid #0065d3; outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}
"""

def make_stats(top_users=None):
    stats = {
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
    if top_users is not None:
        stats["top_users"] = top_users
    return stats

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def static_manifest(forms, entry="html/.full/index.html"):
    return {
        "schema_version": 1,
        "skill": "chat-analysis",
        "output_mode": "html",
        "html_route": "static",
        "md_layout": "grouped",
        "forms": list(forms),
        "entry": entry,
        "vitepress": None,
        "fallback": None,
        "validation": "validation.json",
        "design": {
            "requested": {"layout": "Standard", "theme": "Apple"},
            "effective": {"layout": "Standard", "theme": "Apple"},
        },
    }

def write_static_assets(root: Path, form: str) -> None:
    write_text(root / "html" / form / ".assets" / "style.css", STATIC_CSS)
    write_text(root / "html" / form / ".assets" / "theme.js", STATIC_JS)

def make_page(depth: int, body: str, extra_head: str = "") -> str:
    prefix = "../" * depth
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>测试报告</title>\n"
        f'<link rel="stylesheet" href="{prefix}.assets/style.css">\n'
        f'<script src="{prefix}.assets/theme.js"></script>\n'
        f"{extra_head}\n"
        "</head>\n<body>\n"
        '<a class="skip-link" href="#main-content">跳到正文</a>\n'
        '<header><button class="theme-toggle" type="button">暗色</button></header>\n'
        '<main id="main-content" tabindex="-1">\n'
        f"{body}\n"
        "</main>\n"
        "<footer><p>测试页脚</p></footer>\n"
        "</body>\n</html>\n"
    )

def write_static_form(root: Path, form: str, pages: dict[str, str]) -> None:
    write_static_assets(root, form)
    for relative, body in pages.items():
        depth = len(Path(relative).parts) - 1
        write_text(root / "html" / form / relative, make_page(depth, body))

def write_common(root: Path, manifest: dict, md_text: str = "# 测试报告\n\n正文。\n") -> None:
    write_text(root / "chat_stats.json", json.dumps(make_stats(), ensure_ascii=False, indent=2))
    write_text(root / "md" / "report.md", md_text)
    write_text(root / "README.ai.md", "# 测试输出\n")
    write_text(root / "validation.json", "{}\n")
    write_text(root / "output_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

def write_static_output(root: Path, pages_by_form: dict[str, dict[str, str]], md_text: str = "# 测试报告\n\n正文。\n", extra_manifest: dict | None = None):
    forms = list(pages_by_form)
    for form, pages in pages_by_form.items():
        write_static_form(root, form, pages)
    entry = "html/.full/index.html"
    full_pages = pages_by_form.get(".full", {})
    if full_pages and "index.html" not in full_pages:
        entry = "html/.full/" + next(iter(full_pages))
    manifest = static_manifest(forms, entry=entry)
    if extra_manifest:
        manifest.update(extra_manifest)
    write_common(root, manifest, md_text)
    return manifest

def vp_page(extra_head: str = "", body_extra: str = "", html_attrs: str = "") -> str:
    return (
        "<!doctype html>\n"
        f'<html lang="zh-CN"{html_attrs}>\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="generator" content="VitePress v2.0.0-alpha.21">\n'
        '<link rel="stylesheet" href="./assets/style.css">\n'
        f"{extra_head}\n"
        "</head>\n<body>\n"
        '<a class="VPSkipLink" href="#VPContent">Skip to content</a>\n'
        '<div id="VPContent" class="VPContent"><main id="main-content" tabindex="-1">'
        '<div class="vp-doc"><h1>测试</h1><p>正文</p>'
        f"{body_extra}"
        "</div></main></div>\n</body>\n</html>\n"
    )

def write_vitepress_output(root: Path, design=..., legacy_top: dict | None = None, theme_files: dict[str, str] | None = None, extra_head: str = "", html_attrs: str = "", extra_files: dict[str, str] | None = None):
    manifest = {
        "schema_version": 1,
        "skill": "chat-analysis",
        "output_mode": "html",
        "html_route": "vitepress",
        "md_layout": "grouped",
        "forms": [".full"],
        "entry": "html/.full/index.html",
        "vitepress": {
            "version": "2.0.0-alpha.21",
            "base": "./",
            "relocatable": True,
            "clean_urls": False,
            "install_authorized": True,
            "sites": [
                {
                    "form": ".full",
                    "source": "vitepress/sites/full",
                    "dist": "vitepress/dist/full",
                    "published": "html/.full",
                    "entry": "index.html",
                }
            ],
        },
        "fallback": None,
        "validation": "validation.json",
    }
    if design is not ...:
        manifest["design"] = design
    if legacy_top:
        manifest.update(legacy_top)
    source = root / "vitepress" / "sites" / "full"
    write_text(source / ".vitepress" / "config.mts", "export default {}\n")
    write_text(source / "index.md", "# 测试\n\n正文。\n")
    theme_dir = source / ".vitepress" / "theme"
    if theme_files is None:
        theme_files = {
            "index.ts": "import DefaultTheme from 'vitepress/theme'\nexport default { extends: DefaultTheme }\n",
            "custom.css": ":root { --vp-c-brand-1: #0065d3; }\n.VPContent { line-height: 1.75; }\n",
        }
    for name, text in theme_files.items():
        write_text(theme_dir / name, text)
    files = {"index.html": vp_page(extra_head=extra_head, html_attrs=html_attrs), "assets/style.css": VP_CSS}
    if extra_files:
        files.update(extra_files)
    dist = root / "vitepress" / "dist" / "full"
    published = root / "html" / ".full"
    for name, text in files.items():
        write_text(dist / name, text)
        write_text(published / name, text)
    write_common(root, manifest)
    return manifest

class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="case-")
        self.addCleanup(self._tmp.cleanup)
        self.out = Path(self._tmp.name)

    def stats_report(self, stats):
        path = self.out / "chat_stats.json"
        write_text(path, json.dumps(stats, ensure_ascii=False))
        report = validate_run.Report()
        validate_run.validate_stats(path, report)
        return report

    def validate(self):
        return validate_run.validate_output(self.out, "all")

    def test_top_users_object_list_is_valid(self):
        report = self.stats_report(make_stats())
        self.assertEqual([], report.errors)

    def test_top_users_object_fields_are_checked(self):
        bad = [
            {"alias": "用户A", "messages": "60", "share_pct": 120},
            {"alias": "不存在", "messages": 1, "share_pct": 1},
            {"alias": "用户A"},
        ]
        report = self.stats_report(make_stats(top_users=bad))
        errors = "\n".join(report.errors)
        self.assertIn("top_users[0].messages must be a non-negative integer", errors)
        self.assertIn("top_users[0].share_pct must be a finite number from 0 to 100", errors)
        self.assertIn("top_users[1].alias references an unknown user_stats key", errors)
        self.assertIn("top_users[2].messages is required", errors)
        self.assertIn("top_users[2].share_pct is required", errors)
        self.assertIn("duplicated", errors)

    def test_top_users_must_be_an_array(self):
        report = self.stats_report(make_stats(top_users={"alias": "用户A"}))
        self.assertIn("top_users must be an array", report.errors)

    def test_legacy_top_users_strings_only_warn(self):
        report = self.stats_report(make_stats(top_users=["用户A"]))
        self.assertEqual([], report.errors)
        self.assertTrue(any("legacy string form" in warning for warning in report.warnings))

    def test_whole_navigation_is_rejected_at_multiple_depths(self):
        pages = {
            ".full": {
                "index.html": '<h1>首页</h1><p><a href="../.whole/chat.html">完整聊天记录</a></p>',
                "analyse/index.html": '<h1>分析</h1><p><a href="../../.whole/chat.html">完整聊天记录</a></p>',
                "analyse/basic/index.html": '<h1>基础分析</h1><p><a href="../../../.whole/chat.html#m-1">完整聊天记录</a></p>',
            },
            ".pure": {
                "index.html": '<h1>纯净首页</h1><p><a href="../.whole/chat.html">完整聊天记录</a></p>',
            },
            ".whole": {"chat.html": "<h1>完整聊天记录</h1><p>合成测试内容。</p>"},
        }
        write_static_output(self.out, pages)
        report = self.validate()
        errors = "\n".join(report.errors)
        for target in (
            "../.whole/chat.html",
            "../../.whole/chat.html",
            "../../../.whole/chat.html#m-1",
        ):
            self.assertIn(f"path escapes its form directory: {target}", errors)
        self.assertEqual(4, errors.count("path escapes its form directory:"))

    def test_whole_navigation_rejects_resource_and_other_cross_form_paths(self):
        pages = {
            ".full": {
                "index.html": '<h1>首页</h1><img src="../.whole/chat.html" alt="资源"><p><a href="../.whole/other.html">其他页面</a></p>',
            },
            ".whole": {
                "chat.html": '<h1>完整聊天记录</h1><p><a href="../.full/index.html">返回</a></p>',
            },
        }
        write_static_output(self.out, pages)
        errors = "\n".join(self.validate().errors)
        self.assertIn("path escapes its form directory: ../.whole/chat.html", errors)
        self.assertIn("path escapes its form directory: ../.whole/other.html", errors)
        self.assertIn("path escapes its form directory: ../.full/index.html", errors)

    def test_whole_navigation_without_target_is_rejected_as_escape(self):
        pages = {
            ".full": {
                "index.html": '<h1>首页</h1><p><a href="../.whole/chat.html">完整聊天记录</a></p>',
            }
        }
        write_static_output(self.out, pages)
        errors = "\n".join(self.validate().errors)
        self.assertIn("path escapes its form directory: ../.whole/chat.html", errors)
        self.assertNotIn("broken href target ../.whole/chat.html", errors)

    def test_pure_preserves_ordinary_blockquotes(self):
        body = "<h1>话题</h1><blockquote><p>范围声明与证据引文。</p></blockquote><p>正文。</p>"
        write_static_output(self.out, {".full": {"topic/index.html": body}, ".pure": {"topic/index.html": body}})
        self.assertEqual([], self.validate().errors)

    def test_pure_removing_all_ordinary_blockquotes_is_error(self):
        full = "<h1>话题</h1><blockquote><p>范围声明与证据引文。</p></blockquote><p>正文。</p>"
        pure = "<h1>话题</h1><p>正文。</p>"
        write_static_output(self.out, {".full": {"topic/index.html": full}, ".pure": {"topic/index.html": pure}})
        errors = "\n".join(self.validate().errors)
        self.assertIn("all 1 ordinary blockquote(s)", errors)
        self.assertIn("evidence quotes or scope statements may have been lost", errors)

    def test_sensitive_markers_must_become_details(self):
        md = "# 报告\n\n正文。\n\n<!-- sensitive-start: 严重违法/色情 -->\n合成敏感文本\n<!-- sensitive-end -->\n"
        page = '<h1>报告</h1><p>正文。</p><!-- sensitive-start: 严重违法/色情 -->'
        write_static_output(self.out, {".full": {"report/index.html": page}}, md_text=md)
        errors = "\n".join(self.validate().errors)
        self.assertIn("controlled sensitive marker remains an HTML comment", errors)
        self.assertIn("found 0 sensitive <details> block(s) for 1 Markdown marker(s)", errors)

    def test_sensitive_details_satisfy_conversion_contract(self):
        md = "# 报告\n\n正文。\n\n<!-- sensitive-start: 严重违法/色情 -->\n合成敏感文本\n<!-- sensitive-end -->\n"
        page = (
            "<h1>报告</h1><p>正文。</p>"
            '<details><summary>敏感内容（严重违法/色情）— 点击展开</summary>'
            '<div class="danger-block">合成敏感文本</div></details>'
        )
        write_static_output(self.out, {".full": {"report/index.html": page}}, md_text=md)
        report = self.validate()
        self.assertEqual([], report.errors)

    def test_static_ui_contract_accepts_valid_markup(self):
        body = (
            "<h1>统计</h1>"
            '<div class="table-scroll" role="region" aria-label="成员消息量统计" tabindex="0">'
            "<table><caption>成员消息量统计</caption><thead><tr>"
            '<th scope="col">成员</th><th scope="col">消息数</th></tr></thead>'
            "<tbody><tr><td>用户A</td><td>1</td></tr></tbody></table></div>"
            '<div class="danger-block" role="note"><strong class="danger-title">高危提醒</strong><p>合成文本。</p></div>'
        )
        write_static_output(self.out, {".full": {"index.html": body}})
        report = self.validate()
        self.assertEqual([], report.errors)

    def test_static_ui_contract_reports_missing_markup(self):
        write_static_assets(self.out, ".full")
        page = (
            "<!doctype html>\n"
            '<html lang="zh-CN"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<link rel="stylesheet" href=".assets/style.css"></head>'
            "<body><h1>统计</h1><p>正文。</p>"
            "<table><tr><th>指标</th><td>1</td></tr></table>"
            '<div class="danger-block">危险文本</div></body></html>'
        )
        write_text(self.out / "html" / ".full" / "index.html", page)
        write_common(self.out, static_manifest([".full"]))
        errors = "\n".join(self.validate().errors)
        self.assertIn("missing <a class=\"skip-link\">", errors)
        self.assertIn("missing <main id=\"main-content\">", errors)
        self.assertIn("expected exactly one theme.js script", errors)
        self.assertIn("table is missing a non-empty <caption>", errors)
        self.assertIn("<th> is missing a valid scope", errors)
        self.assertIn("table is not wrapped in .table-scroll", errors)
        self.assertIn(".danger-block lacks visible .danger-title or summary text", errors)

    def test_vitepress_default_design_is_rejected(self):
        design = {
            "requested": {"layout": "Magazine", "theme": "Apple"},
            "effective": {"layout": "vitepress-default-docs", "theme": "vitepress-default"},
            "custom_theme": False,
            "differences": ["实际为默认文档外观,未实现 Magazine 与完整 Apple 色板"],
        }
        write_vitepress_output(self.out, design=design)
        errors = "\n".join(self.validate().errors)
        self.assertIn("is a VitePress default docs marker", errors)
        self.assertIn("design.custom_theme=true", errors)
        self.assertIn("does not equal design.requested", errors)

    def test_vitepress_default_theme_claimed_as_magazine_apple_is_error(self):
        design = {
            "requested": {"layout": "Magazine", "theme": "Apple"},
            "effective": {"layout": "Magazine", "theme": "Apple"},
            "custom_theme": False,
            "differences": [],
        }
        write_vitepress_output(self.out, design=design)
        errors = "\n".join(self.validate().errors)
        self.assertIn("VitePress route requires design.custom_theme=true", errors)
        self.assertIn("the default VitePress theme is only a build skeleton", errors)

    def test_vitepress_custom_theme_claim_needs_real_implementation(self):
        design = {
            "requested": {"layout": "Magazine", "theme": "Apple"},
            "effective": {"layout": "Magazine", "theme": "Apple"},
            "custom_theme": True,
            "differences": [],
        }
        write_vitepress_output(self.out, design=design)
        errors = "\n".join(self.validate().errors)
        self.assertIn("no custom VitePress theme implementation was found", errors)
        self.assertIn("no matching custom theme layout evidence", errors)

    def test_vitepress_real_custom_theme_can_claim_layout(self):
        design = {
            "requested": {"layout": "Magazine", "theme": "Apple"},
            "effective": {"layout": "Magazine", "theme": "Apple"},
            "custom_theme": True,
            "differences": [],
        }
        theme_files = {
            "index.ts": "import DefaultTheme from 'vitepress/theme'\nimport Layout from './Layout.vue'\nexport default { extends: DefaultTheme, Layout }\n",
            "custom.css": ".magazine-grid { display: grid; }\n:root { --apple-accent: #0065d3; --apple-text: #1d1d1f; }\n",
            "Layout.vue": '<template><div data-layout="magazine">Apple Magazine</div></template>\n',
        }
        write_vitepress_output(self.out, design=design, theme_files=theme_files)
        report = self.validate()
        self.assertEqual([], report.errors)

    def test_vitepress_differences_do_not_exempt_requested_effective_mismatch(self):
        design = {
            "requested": {"layout": "Magazine", "theme": "Apple"},
            "effective": {"layout": "vitepress-default-docs", "theme": "vitepress-default"},
            "custom_theme": False,
            "differences": ["用户已同意改用默认文档外观"],
        }
        write_vitepress_output(self.out, design=design)
        errors = "\n".join(self.validate().errors)
        self.assertIn("does not equal design.requested.layout", errors)
        self.assertIn("does not equal design.requested.theme", errors)
        self.assertIn("design.differences cannot exempt", errors)

    def test_vitepress_requested_null_is_rejected(self):
        design = {
            "requested": {"layout": None, "theme": None},
            "effective": {"layout": "vitepress-default-docs", "theme": "vitepress-default"},
            "custom_theme": False,
        }
        write_vitepress_output(self.out, design=design)
        errors = "\n".join(self.validate().errors)
        self.assertIn("design.requested.layout must be a non-empty string for html/all", errors)
        self.assertIn("design.requested.theme must be a non-empty string or non-empty string array for html/all", errors)

    def test_vitepress_legacy_manifest_without_design_is_error(self):
        write_vitepress_output(self.out, design=None, legacy_top={"layout": "Magazine", "theme": "Apple"})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("design is required for html/all", errors)
        self.assertTrue(any("legacy top-level layout/theme are not effective declarations" in warning for warning in report.warnings))

    def test_vitepress_rejects_static_theme_injection(self):
        design = {
            "requested": {"layout": "Magazine", "theme": "Apple"},
            "effective": {"layout": "Magazine", "theme": "Apple"},
            "custom_theme": True,
        }
        theme_files = {
            "index.ts": "import DefaultTheme from 'vitepress/theme'\nimport Layout from './Layout.vue'\nexport default { extends: DefaultTheme, Layout }\n",
            "custom.css": ".magazine-grid { display: grid; }\n:root { --apple-accent: #0065d3; --apple-text: #1d1d1f; }\n",
            "Layout.vue": '<template><div data-layout="magazine">Apple Magazine</div></template>\n',
        }
        write_vitepress_output(
            self.out,
            design=design,
            theme_files=theme_files,
            extra_head='<script src="./assets/theme.js"></script>',
            html_attrs=' data-theme="dark"',
            extra_files={"assets/theme.js": "window.__theme = true;\n"},
        )
        errors = "\n".join(self.validate().errors)
        self.assertIn("VitePress must not inject a data-theme attribute", errors)
        self.assertIn("VitePress must not load the static theme.js script", errors)

    def test_event_timeline_enabled_page_must_keep_event_structure(self):
        pages = {".full": {"index.html": "<h1>首页</h1><p>正文。</p>", "more/event-timeline/index.html": "<h1>事件时间线</h1><p>只有说明。</p>"}}
        write_static_output(
            self.out,
            pages,
            extra_manifest={
                "event_timeline": {
                    "enabled": True,
                    "schema_version": "chat-analysis.event-timeline.v1",
                    "md": "md/event-timeline.md",
                    "data": "event_timeline/events.json",
                    "pages": {".full": "html/.full/more/event-timeline/index.html"},
                }
            },
        )
        write_text(self.out / "md" / "event-timeline.md", "# 事件时间线\n")
        write_text(self.out / "event_timeline" / "events.json", '{"events": [{"event_id": "ev-test"}]}\n')
        write_text(self.out / "html" / ".full" / "more" / "event-timeline" / "events.json", '{"events": [{"event_id": "ev-test"}]}\n')
        errors = "\n".join(self.validate().errors)
        self.assertIn("event_timeline enabled but event structure is incomplete", errors)
        self.assertIn("per-event <article>", errors)
        self.assertIn("<ol class=\"event-intervals\">", errors)

    def test_event_timeline_enabled_page_with_structure_passes(self):
        event_page = (
            "<h1>事件时间线</h1>"
            '<article class="event-detail"><h3>测试事件</h3>'
            '<time datetime="2026-01-01T00:00:00Z">2026-01-01 08:00</time>'
            '<ol class="event-intervals"><li>单点区间</li></ol>'
            "<details><summary>完整片段(1 条)</summary><pre>测试片段</pre></details></article>"
        )
        pages = {".full": {"index.html": "<h1>首页</h1><p>正文。</p>", "more/event-timeline/index.html": event_page}}
        write_static_output(
            self.out,
            pages,
            extra_manifest={
                "event_timeline": {
                    "enabled": True,
                    "schema_version": "chat-analysis.event-timeline.v1",
                    "md": "md/event-timeline.md",
                    "data": "event_timeline/events.json",
                    "pages": {".full": "html/.full/more/event-timeline/index.html"},
                }
            },
        )
        write_text(self.out / "md" / "event-timeline.md", "# 事件时间线\n")
        write_text(self.out / "event_timeline" / "events.json", '{"events": [{"event_id": "ev-test"}]}\n')
        write_text(self.out / "html" / ".full" / "more" / "event-timeline" / "events.json", '{"events": [{"event_id": "ev-test"}]}\n')
        self.assertEqual([], self.validate().errors)

    def test_maxims_enabled_page_must_keep_quotes_and_fields(self):
        pages = {".full": {"index.html": "<h1>首页</h1><p>正文。</p>", "more/maxims/index.html": "<h1>名言</h1><p>只有释义。</p>"}}
        write_static_output(
            self.out,
            pages,
            extra_manifest={
                "maxims": {
                    "enabled": True,
                    "md": "md/maxims.md",
                    "data": "maxims/maxims.json",
                    "pages": {".full": "html/.full/more/maxims/index.html"},
                }
            },
        )
        write_text(self.out / "md" / "maxims.md", "# 名言\n")
        write_text(self.out / "maxims" / "maxims.json", '{"quotes": [{"id": "q-test"}]}\n')
        write_text(self.out / "html" / ".full" / "more" / "maxims" / "maxims.json", '{"quotes": [{"id": "q-test"}]}\n')
        errors = "\n".join(self.validate().errors)
        self.assertIn("maxims enabled but key content is missing", errors)
        self.assertIn("original quote in <blockquote> or <pre>", errors)
        self.assertIn("per-quote <article>", errors)

    def test_maxims_enabled_page_with_quote_structure_passes(self):
        maxim_page = (
            "<h1>名言摘录</h1>"
            '<article id="q-test"><h3>名言</h3><blockquote><p>合成原话。</p></blockquote>'
            "<p>发言人: 用户A;时间: 2026-01-01;证据编号: m-1</p>"
            "<p>语境: 测试语境。</p><h4>AI 生成释义</h4><p>测试释义。</p>"
            "<p>确定性: high。</p></article>"
        )
        pages = {".full": {"index.html": "<h1>首页</h1><p>正文。</p>", "more/maxims/index.html": maxim_page}}
        write_static_output(
            self.out,
            pages,
            extra_manifest={
                "maxims": {
                    "enabled": True,
                    "md": "md/maxims.md",
                    "data": "maxims/maxims.json",
                    "pages": {".full": "html/.full/more/maxims/index.html"},
                }
            },
        )
        write_text(self.out / "md" / "maxims.md", "# 名言\n")
        write_text(self.out / "maxims" / "maxims.json", '{"quotes": [{"id": "q-test"}]}\n')
        write_text(self.out / "html" / ".full" / "more" / "maxims" / "maxims.json", '{"quotes": [{"id": "q-test"}]}\n')
        self.assertEqual([], self.validate().errors)

    def test_static_css_requires_reduced_motion_focus_and_real_danger_title(self):
        write_static_output(self.out, {".full": {"index.html": "<h1>首页</h1><p>正文。</p>"}})
        write_text(
            self.out / "html" / ".full" / ".assets" / "style.css",
            ".danger-title::before { content: '高危提醒'; }\n",
        )
        errors = "\n".join(self.validate().errors)
        self.assertIn("CSS has no @media (prefers-reduced-motion: reduce) rule", errors)
        self.assertIn("CSS has no visible :focus-visible outline", errors)
        self.assertIn(".danger-title text must be a real text node", errors)

    def test_chat_poster_enabled_page_requires_structured_stats(self):
        pages = {".full": {"index.html": "<h1>首页</h1><p>正文。</p>", "more/chat-poster/index.html": "<h1>海报</h1><p>只有文字。</p>"}}
        write_static_output(
            self.out,
            pages,
            extra_manifest={
                "chat_poster": {
                    "enabled": True,
                    "md": "md/chat-poster.md",
                    "pages": {".full": "html/.full/more/chat-poster/index.html"},
                }
            },
        )
        write_text(self.out / "md" / "chat-poster.md", "# 海报\n")
        errors = "\n".join(self.validate().errors)
        self.assertIn("chat_poster enabled but page has no table, list, SVG, figure, stat card or CSS chart structure", errors)

    def test_chat_poster_enabled_page_with_list_passes(self):
        pages = {".full": {"index.html": "<h1>首页</h1><p>正文。</p>", "more/chat-poster/index.html": "<h1>海报</h1><ul><li>消息数: 1</li></ul>"}}
        write_static_output(
            self.out,
            pages,
            extra_manifest={
                "chat_poster": {
                    "enabled": True,
                    "md": "md/chat-poster.md",
                    "pages": {".full": "html/.full/more/chat-poster/index.html"},
                }
            },
        )
        write_text(self.out / "md" / "chat-poster.md", "# 海报\n")
        self.assertEqual([], self.validate().errors)

    def test_person_cards_enabled_page_requires_article_and_statement(self):
        pages = {".full": {"index.html": "<h1>首页</h1><p>正文。</p>", "more/person-cards/index.html": "<h1>人物名片</h1><p>参与概况: 测试。</p><p>边界与缺口: 测试。</p>"}}
        write_static_output(
            self.out,
            pages,
            extra_manifest={
                "person_cards": {
                    "enabled": True,
                    "md": "md/person-cards.md",
                    "pages": {".full": "html/.full/more/person-cards/index.html"},
                }
            },
        )
        write_text(self.out / "md" / "person-cards.md", "# 人物名片\n")
        errors = "\n".join(self.validate().errors)
        self.assertIn("person_cards enabled but key content is missing", errors)
        self.assertIn("<article class=\"person-card\">", errors)
        self.assertIn("required visible scope statement", errors)

    def test_person_cards_enabled_page_with_card_passes(self):
        card = (
            "<h1>人物名片</h1>"
            '<article class="person-card"><h2>参与概况</h2>'
            "<p>本名片仅基于本次提供的聊天记录文本数据生成,仅反映可观察特征。</p>"
            "<h2>边界与缺口</h2><p>测试。</p></article>"
        )
        pages = {".full": {"index.html": "<h1>首页</h1><p>正文。</p>", "more/person-cards/index.html": card}}
        write_static_output(
            self.out,
            pages,
            extra_manifest={
                "person_cards": {
                    "enabled": True,
                    "md": "md/person-cards.md",
                    "pages": {".full": "html/.full/more/person-cards/index.html"},
                }
            },
        )
        write_text(self.out / "md" / "person-cards.md", "# 人物名片\n")
        self.assertEqual([], self.validate().errors)

    def test_cli_exit_code_for_valid_fixture(self):
        pages = {
            ".full": {
                "index.html": '<h1>首页</h1><p><a href="detail.html">详情</a></p>',
                "detail.html": "<h1>详情</h1><p>测试内容。</p>",
            },
        }
        write_static_output(self.out, pages)
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "validate_run.py"), "--output", str(self.out), "--stage", "all", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        payload = json.loads(result.stdout)
        self.assertEqual(0, result.returncode, payload.get("errors"))
        self.assertTrue(payload["ok"])
    def test_manifest_entry_must_be_html_under_selected_form(self):
        write_static_output(self.out, {".full": {"index.html": "<h1>首页</h1><p>正文。</p>"}})
        manifest = json.loads((self.out / "output_manifest.json").read_text(encoding="utf-8"))
        manifest["entry"] = "README.ai.md"
        write_text(self.out / "output_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        errors = "\n".join(self.validate().errors)
        self.assertIn("entry must be an HTML file under html/<selected form>/", errors)

    def test_custom_output_messages_use_actual_output_path(self):
        report = validate_run.validate_output(self.out, "all")
        text = "\n".join(report.errors)
        self.assertIn(str(self.out / "output_manifest.json"), text)
        self.assertNotIn("missing .output/", text)

    def test_report_merge_preserves_ui_checks_and_unknown_sections(self):
        write_static_output(self.out, {".full": {"index.html": "<h1>首页</h1><p>正文。</p>"}})
        existing = {"ok": False, "ui_checks": [{"id": "home", "status": "unverified"}], "manual_notes": ["保留"]}
        write_text(self.out / "validation.json", json.dumps(existing, ensure_ascii=False))
        report = validate_run.validate_output(self.out, "all")
        self.assertEqual([], report.errors)
        payload = {"ok": True, "stage": "all", "errors": list(report.errors), "warnings": list(report.warnings), "info": dict(report.info)}
        merged = validate_run.merge_validation_record(existing, payload)
        self.assertEqual(existing["ui_checks"], merged["ui_checks"])
        self.assertEqual(["保留"], merged["manual_notes"])
        self.assertFalse(merged["ok"])
        self.assertTrue(any("ui_checks[home]" in item for item in merged["errors"]))

    def test_report_merge_with_passing_ui_checks_can_be_ok(self):
        existing = {"ok": True, "ui_checks": [{"id": "home", "status": "pass"}], "custom": {"keep": 1}}
        payload = {"ok": True, "stage": "all", "errors": [], "warnings": [], "info": {}}
        merged = validate_run.merge_validation_record(existing, payload)
        self.assertTrue(merged["ok"])
        self.assertEqual(existing["ui_checks"], merged["ui_checks"])
        self.assertEqual({"keep": 1}, merged["custom"])

    def test_report_without_ui_checks_cannot_be_ok(self):
        payload = {"ok": True, "stage": "all", "errors": [], "warnings": [], "info": {}}
        merged = validate_run.merge_validation_record({"ok": True, "custom": "kept"}, payload)
        self.assertFalse(merged["ok"])
        self.assertTrue(any("ui_checks" in item for item in merged["errors"]))
        self.assertEqual("kept", merged["custom"])
        fresh = validate_run.merge_validation_record(None, payload)
        self.assertFalse(fresh["ok"])

    def test_report_cli_merges_ui_checks_and_exit_code(self):
        write_static_output(self.out, {".full": {"index.html": "<h1>首页</h1><p>正文。</p>"}})
        existing = {"ok": True, "ui_checks": [{"id": "home", "status": "pass"}], "custom_section": {"x": 1}}
        write_text(self.out / "validation.json", json.dumps(existing, ensure_ascii=False))
        result = subprocess.run([
            sys.executable, "-B", str(ROOT / "scripts" / "validate_run.py"),
            "--output", str(self.out), "--stage", "all", "--report", str(self.out / "validation.json"), "--json",
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["ok"])
        saved = json.loads((self.out / "validation.json").read_text(encoding="utf-8"))
        self.assertTrue(saved["ok"])
        self.assertEqual(existing["ui_checks"], saved["ui_checks"])
        self.assertEqual({"x": 1}, saved["custom_section"])

    def test_report_refuses_invalid_existing_record_without_overwrite(self):
        write_static_output(self.out, {".full": {"index.html": "<h1>首页</h1><p>正文。</p>"}})
        write_text(self.out / "validation.json", "{not json")
        result = subprocess.run([
            sys.executable, "-B", str(ROOT / "scripts" / "validate_run.py"),
            "--output", str(self.out), "--stage", "all", "--report", str(self.out / "validation.json"), "--json",
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(1, result.returncode)
        self.assertIn("cannot read existing validation record", result.stderr)
        self.assertNotIn("Traceback", result.stdout + result.stderr)
        self.assertEqual("{not json", (self.out / "validation.json").read_text(encoding="utf-8"))

    def test_report_write_failure_is_a_structured_error(self):
        write_static_output(self.out, {".full": {"index.html": "<h1>首页</h1><p>正文。</p>"}})
        blocked = self.out / "blocked"
        write_text(blocked, "not a directory")
        result = subprocess.run([
            sys.executable, "-B", str(ROOT / "scripts" / "validate_run.py"),
            "--output", str(self.out), "--stage", "all", "--report", str(blocked / "out.json"), "--json",
        ], capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(1, result.returncode)
        self.assertIn("ERROR: cannot write --report", result.stderr)
        self.assertNotIn("Traceback", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
