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

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def static_manifest(forms: list[str]) -> dict:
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

def md_manifest() -> dict:
    return {
        "schema_version": 1,
        "skill": "chat-analysis",
        "output_mode": "md",
        "html_route": None,
        "md_layout": "flat",
        "forms": [],
        "entry": None,
        "vitepress": None,
        "fallback": None,
        "validation": "validation.json",
    }

def make_page(depth: int, body: str, extra_head: str = "") -> str:
    prefix = "../" * depth
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<link rel="stylesheet" href="' + prefix + '.assets/style.css">\n'
        '<script src="' + prefix + '.assets/theme.js"></script>\n'
        + extra_head + "\n"
        "</head>\n<body>\n"
        '<a class="skip-link" href="#main-content">跳到正文</a>\n'
        '<main id="main-content" tabindex="-1">\n'
        + body + "\n"
        "</main>\n"
        "</body>\n</html>\n"
    )

def write_common(root: Path, manifest: dict, md_files: dict[str, str] | None = None) -> None:
    write_text(root / "chat_stats.json", json.dumps(make_stats(), ensure_ascii=False))
    files = md_files if md_files is not None else {"report.md": "# 测试报告\n\n正文。\n"}
    for relative, content in files.items():
        write_text(root / "md" / relative, content)
    write_text(root / "README.ai.md", "# 测试输出\n")
    write_text(root / "validation.json", "{}\n")
    write_text(root / "output_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

def write_md_output(root: Path, md_files: dict[str, str]) -> dict:
    manifest = md_manifest()
    write_common(root, manifest, md_files)
    return manifest

def write_static_output(root: Path, pages_by_form: dict[str, dict[str, str]], md_files: dict[str, str] | None = None) -> dict:
    manifest = static_manifest(list(pages_by_form))
    for form, pages in pages_by_form.items():
        write_text(root / "html" / form / ".assets" / "style.css", STATIC_CSS)
        write_text(root / "html" / form / ".assets" / "theme.js", STATIC_JS)
        for relative, body in pages.items():
            depth = len(Path(relative).parts) - 1
            write_text(root / "html" / form / relative, make_page(depth, body))
    write_common(root, manifest, md_files)
    return manifest

class DeliveryIsolationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="isolation-")
        self.addCleanup(self._tmp.cleanup)
        self.out = Path(self._tmp.name)

    def validate(self, output: Path | None = None):
        return validate_run.validate_output(output or self.out, "all")

    def test_markdown_relative_links_anchors_and_quoted_examples_pass(self):
        md_files = {
            "report.md": (
                "# 报告\n\n"
                "[详细](guide/details.md#section) 与 ![图](assets/chart.svg) 与 [本节](#报告)。\n\n"
                "> 引用原话: 详见 chat_stats.json，不要外链。\n\n"
                "```text\n[外链](https://example.com)\n数据来源: chat_stats.json\n```\n\n"
                "行内 `[不是链接](https://example.com)` 与 `../chat_stats.json`。\n"
            ),
            "guide/details.md": "# 详情\n\n[返回](../report.md)\n\n## section\n\n正文。\n",
            "assets/chart.svg": '<svg xmlns="http://www.w3.org/2000/svg"></svg>\n',
        }
        write_md_output(self.out, md_files)
        report = self.validate()
        self.assertEqual([], report.errors)
        isolation = report.info.get("delivery_isolation", {})
        self.assertTrue(isolation.get("isolated_copy_ok"))
        self.assertIn("md", isolation.get("systems_checked", []))

    def test_markdown_link_escaping_root_absolute_drive_and_file_are_errors(self):
        text = "\n".join([
            "[越界](../chat_stats.json)",
            "[绝对](/etc/passwd)",
            "[盘符](C:/Windows/win.ini)",
            "[本地文件](file:///C:/secret.md)",
        ])
        write_md_output(self.out, {"report.md": text + "\n"})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("link target escapes md/ root: ../chat_stats.json", errors)
        self.assertIn("absolute path /etc/passwd is not allowed in delivered Markdown", errors)
        self.assertIn("absolute path C:/Windows/win.ini is not allowed in delivered Markdown", errors)
        self.assertIn("unsafe URL scheme file in delivered Markdown", errors)
        isolation = report.info.get("delivery_isolation", {})
        self.assertFalse(isolation.get("isolated_copy_ok"))
        self.assertIn("md", isolation.get("failed_systems", []))

    def test_markdown_external_links_are_errors(self):
        text = "\n".join([
            "[外链](https://example.com/page)",
            "![图片](http://cdn.example.com/a.png)",
            "<https://example.com/auto>",
            '<a href="https://example.com/html">x</a>',
        ])
        write_md_output(self.out, {"report.md": text + "\n"})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("external URL https://example.com/page", errors)
        self.assertIn("external URL http://cdn.example.com/a.png", errors)
        self.assertIn("external URL https://example.com/auto", errors)
        self.assertIn("external URL https://example.com/html", errors)
        self.assertTrue(all("not allowed; delivered Markdown must stay inside md/" in error for error in report.errors if "external URL" in error))
        self.assertFalse(report.info.get("delivery_isolation", {}).get("isolated_copy_ok", True))

    def test_markdown_data_source_annotation_with_internal_artifact_is_error(self):
        write_md_output(self.out, {"report.md": "# 报告\n\n数据来源: chat_stats.json\n"})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("visible text cites internal artifact chat_stats.json beside a data-source marker", errors)
        self.assertIn("chat_stats.json", errors)

    def test_markdown_standalone_internal_artifact_is_warning(self):
        write_md_output(self.out, {"report.md": "# 报告\n\n本文件由 chat_stats.json 计算。\n"})
        report = self.validate()
        self.assertEqual([], report.errors)
        warnings = "\n".join(report.warnings)
        self.assertIn("visible text mentions internal artifact chat_stats.json", warnings)
        self.assertNotIn("beside a data-source marker", warnings)

    def test_markdown_internal_output_path_is_error(self):
        write_md_output(self.out, {"report.md": "# 报告\n\n原文保存在 .output/chat_stats.json。\n"})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("visible text references internal output path '.output/'", errors)

    def test_markdown_quoted_chat_and_code_do_not_trigger_provenance_checks(self):
        text = "\n".join([
            "# 报告",
            "",
            "> 用户原话: 数据来源: chat_stats.json，详见 ../normalized.jsonl",
            "",
            "```text",
            "数据来源: chat_stats.json",
            "```",
            "",
            "行内 `数据来源: output_manifest.json`。",
        ])
        write_md_output(self.out, {"report.md": text + "\n"})
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertNotIn("internal artifact", "\n".join(report.warnings))
        self.assertNotIn("data-source", "\n".join(report.warnings))

    def test_markdown_html_href_and_src_are_checked(self):
        text = "\n".join([
            '<img src="assets/pic.png" alt="ok">',
            '<a href="../chat_stats.json">越界</a>',
            '<a href="https://example.com">外部</a>',
            '<img src="file:///etc/passwd">',
        ])
        write_md_output(self.out, {"report.md": text + "\n", "assets/pic.png": "x"})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("link target escapes md/ root: ../chat_stats.json", errors)
        self.assertIn("external URL https://example.com", errors)
        self.assertIn("unsafe URL scheme file in delivered Markdown", errors)
        self.assertFalse(any("assets/pic.png" in error for error in report.errors))

    def test_full_page_link_to_whole_is_an_error(self):
        pages = {
            ".full": {"index.html": '<h1>首页</h1><p><a href="../.whole/chat.html">完整聊天记录</a></p>'},
            ".whole": {"chat.html": "<h1>完整聊天记录</h1><p>合成内容。</p>"},
        }
        write_static_output(self.out, pages)
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("html/.full/index.html: path escapes its form directory: ../.whole/chat.html", errors)
        self.assertFalse(report.info.get("delivery_isolation", {}).get("isolated_copy_ok", True))

    def test_html_visible_text_provenance_is_checked(self):
        body = (
            "<h1>统计</h1>"
            "<p>数据来源: chat_stats.json</p>"
            "<p>详见 ../md/report.md</p>"
            "<p>原文保存在 .output/chat_stats.json。</p>"
        )
        write_static_output(self.out, {".full": {"index.html": body}})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("visible text cites internal artifact chat_stats.json beside a data-source marker", errors)
        self.assertIn("visible text contains a parent-directory path", errors)
        self.assertIn("visible text references internal output path '.output/'", errors)

    def test_html_standalone_internal_artifact_mention_is_warning(self):
        body = "<h1>统计</h1><p>本页只说明方法，没有引用 chat_stats.json 之外的资料。</p>"
        write_static_output(self.out, {".full": {"index.html": body}})
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertIn("visible text mentions internal artifact chat_stats.json", "\n".join(report.warnings))

    def test_html_quoted_chat_and_pre_text_do_not_trigger_provenance_checks(self):
        body = (
            "<h1>统计</h1>"
            "<blockquote><p>用户原话: 数据来源: chat_stats.json，详见 ../normalized.jsonl</p></blockquote>"
            "<pre>数据来源: output_manifest.json</pre>"
            "<p class=\"chat-message\">数据来源: validation.json</p>"
        )
        write_static_output(self.out, {".full": {"index.html": body}})
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertNotIn("internal artifact", "\n".join(report.warnings))

    def test_html_url_bearing_attributes_are_checked(self):
        body = (
            "<h1>资源</h1>"
            "<picture><source srcset=\"../.pure/banner.webp 1x, assets/ok.webp 2x\">"
            "<img src=\"assets/ok.png\" alt=\"ok\"></picture>"
            "<video poster=\"../.pure/poster.jpg\"></video>"
            "<object data=\"../.whole/chat.html\"></object>"
            "<form action=\"../.pure/index.html\">"
            "<button formaction=\"../.pure/go.html\">提交</button></form>"
        )
        write_static_output(self.out, {".full": {"index.html": body}})
        write_text(self.out / "html" / ".full" / "assets" / "ok.webp", "x")
        write_text(self.out / "html" / ".full" / "assets" / "ok.png", "x")
        head = '<meta http-equiv="refresh" content="0; url=../.pure/index.html">'
        write_text(self.out / "html" / ".full" / "index.html", make_page(0, body, extra_head=head))
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("path escapes its form directory: ../.pure/banner.webp", errors)
        self.assertIn("path escapes its form directory: ../.pure/poster.jpg", errors)
        self.assertIn("path escapes its form directory: ../.whole/chat.html", errors)
        self.assertIn("path escapes its form directory: ../.pure/go.html", errors)
        self.assertEqual(2, errors.count("path escapes its form directory: ../.pure/index.html"))
        self.assertNotIn("broken", errors)
        self.assertFalse(report.info.get("delivery_isolation", {}).get("isolated_copy_ok", True))

    def test_html_external_links_and_resources_are_errors_not_warnings(self):
        body = '<h1>外部</h1><p><a href="https://example.com">外部</a><img src="https://cdn.example.com/a.png" alt="external"></p>'
        write_static_output(self.out, {".full": {"index.html": body}})
        report = self.validate()
        errors = "\n".join(report.errors)
        warnings = "\n".join(report.warnings)
        self.assertIn("external link https://example.com in <a href>", errors)
        self.assertIn("external resource https://cdn.example.com/a.png in <img src>", errors)
        self.assertNotIn("https://example.com", warnings)
        self.assertNotIn("https://cdn.example.com/a.png", warnings)

    def test_html_css_url_and_import_are_checked(self):
        write_static_output(self.out, {".full": {"index.html": "<h1>样式</h1><p>正文。</p>"}})
        css_path = self.out / "html" / ".full" / ".assets" / "style.css"
        css = css_path.read_text(encoding="utf-8")
        css += "\nbody { background: url(\"../../.pure/bg.png\"); }\n.ok { background: url(\"./ok.png\"); }\n@import \"https://cdn.example.com/theme.css\";\n"
        css_path.write_text(css, encoding="utf-8")
        write_text(self.out / "html" / ".full" / ".assets" / "ok.png", "x")
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("html/.full/.assets/style.css: path escapes its form directory: ../../.pure/bg.png", errors)
        self.assertIn("external link https://cdn.example.com/theme.css", errors)
        self.assertNotIn("broken url() target ./ok.png", errors)

    def test_html_form_links_to_internal_md_and_stats_are_rejected(self):
        body = '<h1>统计</h1><p><a href="md/report.md">报告</a><a href="chat_stats.json">统计</a></p>'
        write_static_output(self.out, {".full": {"index.html": body}})
        write_text(self.out / "html" / ".full" / "md" / "report.md", "# 内部\n")
        write_text(self.out / "html" / ".full" / "chat_stats.json", "{}\n")
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("references an internal artifact path: md/report.md", errors)
        self.assertIn("references an internal artifact path: chat_stats.json", errors)

    def test_html_external_data_source_annotation_in_text_is_error(self):
        body = "<h1>统计</h1><p>数据来源: https://example.com/stats</p>"
        write_static_output(self.out, {".full": {"index.html": body}})
        report = self.validate()
        self.assertIn("external data-source annotation", "\n".join(report.errors))

    def test_self_contained_systems_pass_and_report_isolation_summary(self):
        md_files = {"report.md": "# 报告\n\n[详情](detail.md)。\n", "detail.md": "# 详情\n\n[返回](report.md)。\n"}
        pages = {
            ".full": {
                "index.html": '<h1>首页</h1><p><a href="detail.html">详情</a></p>',
                "detail.html": "<h1>详情</h1><p><a href=\"index.html\">返回</a></p>",
            }
        }
        write_static_output(self.out, pages, md_files=md_files)
        report = self.validate()
        self.assertEqual([], report.errors)
        isolation = report.info.get("delivery_isolation", {})
        self.assertTrue(isolation.get("isolated_copy_ok"))
        self.assertIn("md", isolation.get("systems_checked", []))
        self.assertIn("html/.full", isolation.get("systems_checked", []))
        self.assertEqual([], isolation.get("failed_systems", []))

    def test_markdown_bare_external_url_outside_code_or_quotes_is_error(self):
        text = "\n".join([
            "# 报告",
            "",
            "参考 https://example.com/stats 的说法。",
            "",
            "> 原话: https://quoted.example.com/x",
            "",
            "`https://code.example.com/y`",
        ])
        write_md_output(self.out, {"report.md": text + "\n"})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("external URL https://example.com/stats appears in delivered Markdown text", errors)
        self.assertNotIn("quoted.example.com", errors)
        self.assertNotIn("code.example.com", errors)

    def test_markdown_data_source_marker_with_arbitrary_json_path_is_error(self):
        write_md_output(self.out, {"report.md": "# 报告\n\n数据来源: ../raw/input.json\n"})
        report = self.validate()
        errors = "\n".join(report.errors)
        self.assertIn("data-source marker '数据来源' points to a file path '../raw/input.json'", errors)

    def test_stdout_cli_reports_isolation_info(self):
        write_md_output(self.out, {"report.md": "# 报告\n\n正文。\n"})
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertTrue(report.info.get("delivery_isolation", {}).get("isolated_copy_ok"))

if __name__ == "__main__":
    unittest.main(verbosity=2)
