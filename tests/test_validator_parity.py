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

VP_CSS = """
:focus-visible { outline: 2px solid #0065d3; outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) {
    * { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
}
"""

def make_stats() -> dict:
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

def write_common(root: Path, manifest: dict) -> None:
    write_text(root / "chat_stats.json", json.dumps(make_stats(), ensure_ascii=False, indent=2))
    write_text(root / "md" / "report.md", "# 测试报告\n\n正文。\n")
    write_text(root / "README.ai.md", "# 测试输出\n")
    write_text(root / "validation.json", "{}\n")
    write_text(root / "output_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

def static_page() -> str:
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>测试报告</title>\n"
        '<link rel="stylesheet" href=".assets/style.css">\n'
        '<script src=".assets/theme.js"></script>\n'
        "</head>\n<body>\n"
        '<a class="skip-link" href="#main-content">跳到正文</a>\n'
        '<main id="main-content" tabindex="-1">\n'
        "<h1>统计</h1><p>正文。</p>\n"
        "</main>\n"
        "</body>\n</html>\n"
    )

def static_manifest(design: dict, output_mode: str = "html") -> dict:
    return {
        "schema_version": 1,
        "skill": "chat-analysis",
        "output_mode": output_mode,
        "html_route": "static",
        "md_layout": "grouped",
        "forms": [".full"],
        "entry": "html/.full/index.html",
        "vitepress": None,
        "fallback": None,
        "validation": "validation.json",
        "design": design,
    }

def write_static_output(root: Path, design: dict, output_mode: str = "html") -> None:
    write_text(root / "html" / ".full" / ".assets" / "style.css", STATIC_CSS)
    write_text(root / "html" / ".full" / ".assets" / "theme.js", STATIC_JS)
    write_text(root / "html" / ".full" / "index.html", static_page())
    write_common(root, static_manifest(design, output_mode=output_mode))

def vp_page() -> str:
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="generator" content="VitePress v2.0.0-alpha.21">\n'
        '<link rel="stylesheet" href="./assets/style.css">\n'
        "</head>\n<body>\n"
        '<a class="VPSkipLink" href="#VPContent">Skip to content</a>\n'
        '<div id="VPContent" class="VPContent"><main id="main-content" tabindex="-1">'
        '<div class="vp-doc"><h1>测试</h1><p>正文。</p></div></main></div>\n'
        "</body>\n</html>\n"
    )

def vp_manifest(design: dict) -> dict:
    return {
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
        "design": design,
    }

def write_vitepress_output(root: Path, design: dict, theme_files: dict[str, str]) -> None:
    source = root / "vitepress" / "sites" / "full"
    write_text(source / ".vitepress" / "config.mts", "export default {}\n")
    write_text(source / "index.md", "# 测试\n\n正文。\n")
    for name, text in theme_files.items():
        write_text(source / ".vitepress" / "theme" / name, text)
    files = {"index.html": vp_page(), "assets/style.css": VP_CSS}
    for name, text in files.items():
        write_text(root / "vitepress" / "dist" / "full" / name, text)
        write_text(root / "html" / ".full" / name, text)
    write_common(root, vp_manifest(design))

def custom_theme_files(layout: str = "Magazine", palette: tuple[str, ...] = ("--apple-accent: #0065d3", "--apple-text: #1d1d1f")) -> dict[str, str]:
    slug = layout.lower()
    tokens = "; ".join(palette)
    return {
        "index.ts": "import DefaultTheme from 'vitepress/theme'\nimport Layout from './Layout.vue'\nexport default { extends: DefaultTheme, Layout }\n",
        "custom.css": f".{slug}-layout {{ display: block; }}\n:root {{ {tokens} }}\n",
        "Layout.vue": f'<template><div data-layout="{slug}" class="{slug}-layout"><slot /></div></template>\n',
    }

def equal_design(layout: str = "Magazine", theme: str = "Apple", custom: bool | None = True) -> dict:
    design = {
        "requested": {"layout": layout, "theme": theme},
        "effective": {"layout": layout, "theme": theme},
    }
    if custom is not None:
        design["custom_theme"] = custom
    return design

class ValidatorParityTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="parity-")
        self.addCleanup(self._tmp.cleanup)
        self.out = Path(self._tmp.name)

    def validate(self, output: Path | None = None):
        return validate_run.validate_output(output or self.out, "all")

    def test_vitepress_default_effective_is_rejected_even_with_custom_theme_claim(self) -> None:
        design = equal_design("vitepress-default-docs", "vitepress-default", custom=True)
        write_vitepress_output(self.out, design=design, theme_files=custom_theme_files("Standard"))
        errors = "\n".join(self.validate().errors)
        self.assertIn("design.effective.layout 'vitepress-default-docs' is a VitePress default docs marker", errors)
        self.assertIn("design.effective.theme 'vitepress-default' is a VitePress default docs marker", errors)
        self.assertIn("not the default theme", errors)

    def test_default_docs_marker_helper_variants(self) -> None:
        for value in ("vitepress-default-docs", "vitepress-default", "Default Docs Site", "VitePress Default Theme", "默认文档站", "默认主题"):
            with self.subTest(value=value):
                self.assertTrue(validate_run.is_vitepress_default_marker(value))
        for value in ("Magazine", "Standard", "Apple", "Solarized"):
            with self.subTest(value=value):
                self.assertFalse(validate_run.is_vitepress_default_marker(value))

    def test_vitepress_missing_custom_theme_is_error(self) -> None:
        for label, custom in (("missing", None), ("false", False)):
            with self.subTest(case=label):
                out = self.out / label
                design = equal_design("Magazine", "Apple", custom=custom)
                if custom is None:
                    design.pop("custom_theme", None)
                write_vitepress_output(out, design=design, theme_files=custom_theme_files("Magazine"))
                errors = "\n".join(self.validate(out).errors)
                self.assertIn("VitePress route requires design.custom_theme=true", errors)
                self.assertIn("default VitePress theme is only a build skeleton", errors)

    def test_vitepress_real_custom_theme_with_requested_equal_effective_passes(self) -> None:
        design = equal_design("Magazine", "Apple", custom=True)
        write_vitepress_output(self.out, design=design, theme_files=custom_theme_files("Magazine"))
        report = self.validate()
        self.assertEqual([], report.errors)
        evidence = str(report.info.get("design_theme_evidence", ""))
        self.assertIn("palette colors", evidence)
        self.assertIn("#0065d3", evidence)

    def test_vitepress_requested_effective_mismatch_is_error(self) -> None:
        cases = (
            ("layout", equal_design("Magazine", "Apple", custom=True), {"layout": "Standard", "theme": "Apple"}, "Standard", "does not equal design.requested.layout"),
            ("theme", equal_design("Magazine", "Apple", custom=True), {"layout": "Magazine", "theme": "Nord"}, "Magazine", "does not equal design.requested.theme"),
        )
        for label, design, effective, layout, expected in cases:
            with self.subTest(case=label):
                out = self.out / label
                design["effective"] = effective
                write_vitepress_output(out, design=design, theme_files=custom_theme_files(layout))
                errors = "\n".join(self.validate(out).errors)
                self.assertIn(expected, errors)
                self.assertIn("design.differences cannot exempt", errors)

    def test_vitepress_differences_do_not_exempt_requested_effective_mismatch(self) -> None:
        design = equal_design("Magazine", "Apple", custom=True)
        design["effective"] = {"layout": "Standard", "theme": "Apple"}
        design["differences"] = ["用户已明确同意改用 Standard"]
        write_vitepress_output(self.out, design=design, theme_files=custom_theme_files("Standard"))
        errors = "\n".join(self.validate().errors)
        self.assertIn("does not equal design.requested.layout", errors)
        self.assertIn("design.differences cannot exempt", errors)
        self.assertNotIn("design.differences must be non-empty", errors)

    def test_vitepress_variable_only_css_does_not_count_as_custom_theme(self) -> None:
        css = ":root { --vp-c-brand-1: #0065d3; --vp-c-brand-2: #1d1d1f; }\n" + ".vp-doc h1 { color: #0065d3; }\n" * 20
        theme_files = {
            "index.ts": "import DefaultTheme from 'vitepress/theme'\nexport default { extends: DefaultTheme }\n",
            "custom.css": css,
        }
        write_vitepress_output(self.out, design=equal_design("Magazine", "Apple", custom=True), theme_files=theme_files)
        errors = "\n".join(self.validate().errors)
        self.assertIn("no custom VitePress theme implementation was found", errors)
        self.assertIn("variable-only CSS is not a custom theme", errors)

    def test_vitepress_missing_layout_evidence_is_error(self) -> None:
        write_vitepress_output(self.out, design=equal_design("Magazine", "Apple", custom=True), theme_files=custom_theme_files("Standard"))
        errors = "\n".join(self.validate().errors)
        self.assertIn("design.effective.layout 'Magazine' has no matching custom theme layout evidence", errors)

    def test_vitepress_theme_palette_missing_warns(self) -> None:
        write_vitepress_output(self.out, design=equal_design("Magazine", "Apple", custom=True), theme_files=custom_theme_files("Magazine", palette=()))
        report = self.validate()
        self.assertEqual([], report.errors)
        warnings = "\n".join(report.warnings)
        self.assertIn("design.effective.theme 'Apple' has no palette or theme-variable evidence", warnings)
        self.assertIn("expected at least two palette colors from frontend_spec 2.3", warnings)

    def test_vitepress_theme_variable_evidence_is_accepted(self) -> None:
        palette = ("--apple-accent: #ff1100", "--apple-text: #221100")
        write_vitepress_output(self.out, design=equal_design("Magazine", "Apple", custom=True), theme_files=custom_theme_files("Magazine", palette=palette))
        report = self.validate()
        self.assertEqual([], report.errors)
        self.assertIn("theme token", str(report.info.get("design_theme_evidence", "")))
        self.assertNotIn("no palette or theme-variable evidence", "\n".join(report.warnings))

    def test_static_equal_design_without_custom_theme_passes(self) -> None:
        design = equal_design("Standard", "Apple", custom=None)
        self.assertNotIn("custom_theme", design)
        write_static_output(self.out, design=design)
        self.assertEqual([], self.validate().errors)

    def test_static_requested_effective_mismatch_is_error(self) -> None:
        design = equal_design("Standard", "Apple", custom=None)
        design["effective"] = {"layout": "Wide", "theme": "Apple"}
        design["differences"] = ["用户已同意改用 Wide"]
        write_static_output(self.out, design=design)
        errors = "\n".join(self.validate().errors)
        self.assertIn("does not equal design.requested.layout", errors)
        self.assertIn("design.differences cannot exempt", errors)

    def test_html_all_requested_missing_or_empty_is_error(self) -> None:
        variants = {
            "null": {"layout": None, "theme": None},
            "missing": {},
            "empty": {"layout": " ", "theme": ""},
        }
        for route in ("static", "vitepress"):
            for label, requested in variants.items():
                with self.subTest(route=route, variant=label):
                    out = self.out / f"{route}-{label}"
                    design = {"requested": requested, "effective": {"layout": "Magazine", "theme": "Apple"}}
                    if route == "vitepress":
                        design["custom_theme"] = True
                        write_vitepress_output(out, design=design, theme_files=custom_theme_files("Magazine"))
                    else:
                        write_static_output(out, design=design)
                    errors = "\n".join(self.validate(out).errors)
                    self.assertIn("design.requested.layout", errors)
                    self.assertIn("design.requested.theme", errors)

    def test_all_mode_without_design_is_error(self) -> None:
        write_static_output(self.out, design=equal_design("Standard", "Apple", custom=None), output_mode="all")
        manifest_path = self.out / "output_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest.pop("design")
        write_text(manifest_path, json.dumps(manifest, ensure_ascii=False, indent=2))
        errors = "\n".join(self.validate().errors)
        self.assertIn("design is required for html/all", errors)

if __name__ == "__main__":
    unittest.main(verbosity=2)
