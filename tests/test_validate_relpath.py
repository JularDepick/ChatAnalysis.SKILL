from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_run

CSS = """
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

:focus-visible { outline: 2px solid #0065d3; }
@media (prefers-reduced-motion: reduce) { * { animation-duration: 0.01ms !important; } }
"""

JS = """
(function () { var root = document.documentElement; try { localStorage.getItem('theme'); } catch (e) {} var dark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches; root.setAttribute('data-theme', dark ? 'dark' : 'light'); window.addEventListener('beforeprint', function () {}); window.addEventListener('afterprint', function () {}); })();
"""

def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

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

def static_manifest() -> dict:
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
        "design": {"requested": {"layout": "Standard", "theme": "Apple"}, "effective": {"layout": "Standard", "theme": "Apple"}},
    }

def write_common(root: Path, manifest: dict) -> None:
    write_text(root / "chat_stats.json", json.dumps(make_stats(), ensure_ascii=False))
    write_text(root / "md" / "report.md", "# 测试报告\n\n正文。\n")
    write_text(root / "README.ai.md", "# 测试输出\n")
    write_text(root / "validation.json", "{}\n")
    write_text(root / "output_manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))

def static_page(asset_prefix: str, extra_head: str, body_extra: str) -> str:
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<link rel="stylesheet" href="{asset_prefix}.assets/style.css">\n'
        f'<script src="{asset_prefix}.assets/theme.js"></script>\n'
        f"{extra_head}\n"
        "</head>\n<body>\n"
        '<a class="skip-link" href="#main-content">跳到正文</a>\n'
        '<main id="main-content" tabindex="-1">\n'
        f"<h1>测试</h1><p>正文。</p>{body_extra}\n"
        "</main>\n</body>\n</html>\n"
    )

def write_static_output(root: Path, *, extra_head: str = "", body_extra: str = '<a href="topic/index.html">子页</a>') -> None:
    assets = root / "html" / ".full" / ".assets"
    write_text(assets / "style.css", CSS)
    write_text(assets / "theme.js", JS)
    write_text(root / "html" / ".full" / "index.html", static_page("", extra_head, body_extra))
    write_text(root / "html" / ".full" / "topic" / "index.html", static_page("../", "", '<a href="../index.html">首页</a>'))
    write_common(root, static_manifest())

def vitepress_page(*, root_asset: bool = False, hashed: bool = False) -> str:
    src = "/assets/style.css" if root_asset else "./assets/style.css"
    if hashed:
        src = "./assets/style.8f3c2a.css"
    return (
        "<!doctype html>\n"
        '<html lang="zh-CN">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="generator" content="VitePress v2.0.0-alpha.21">\n'
        f'<link rel="stylesheet" href="{src}">\n'
        "</head>\n<body>\n"
        '<a class="VPSkipLink" href="#VPContent">Skip to content</a>\n'
        '<div id="VPContent"><main><div class="vp-doc"><h1>测试</h1><p>正文。</p></div></main></div>\n'
        "</body>\n</html>\n"
    )

def write_vitepress_output(root: Path, base: str, *, root_asset: bool = False, hashed: bool = False, keep_hashed_asset: bool = True, design: dict | None = None) -> dict:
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
            "base": base,
            "relocatable": base == "./",
            "clean_urls": False,
            "install_authorized": True,
            "sites": [{
                "form": ".full",
                "source": "vitepress/sites/full",
                "dist": "vitepress/dist/full",
                "published": "html/.full",
                "entry": "index.html",
            }],
        },
        "fallback": None,
        "validation": "validation.json",
    }
    if design is not None:
        manifest["design"] = design
    source = root / "vitepress" / "sites" / "full"
    write_text(source / ".vitepress" / "config.mts", "export default {}\n")
    write_text(source / "index.md", "# 测试\n\n正文。\n")
    write_text(source / ".vitepress" / "theme" / "index.ts", "import DefaultTheme from 'vitepress/theme'\nimport Layout from './Layout.vue'\nexport default { extends: DefaultTheme, Layout }\n")
    write_text(source / ".vitepress" / "theme" / "Layout.vue", '<template><div data-layout="standard" class="standard-layout"><slot /></div></template>\n')
    write_text(source / ".vitepress" / "theme" / "custom.css", ":root { --apple-accent: #0065d3; --apple-text: #1d1d1f; }\n.standard-layout { max-width: 880px; }\n")
    assets = ["style.css"]
    if keep_hashed_asset:
        assets.append("style.8f3c2a.css")
    for name in assets:
        write_text(root / "vitepress" / "dist" / "full" / "assets" / name, CSS)
        write_text(root / "html" / ".full" / "assets" / name, CSS)
    for directory in (root / "vitepress" / "dist" / "full", root / "html" / ".full"):
        write_text(directory / "index.html", vitepress_page(root_asset=root_asset, hashed=hashed))
    write_common(root, manifest)
    return manifest

DEFAULT_DESIGN = {
    "requested": {"layout": "Standard", "theme": "Apple"},
    "effective": {"layout": "Standard", "theme": "Apple"},
    "custom_theme": True,
}

class RelpathValidatorTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="relpath-")
        self.addCleanup(self._tmp.cleanup)
        self.out = Path(self._tmp.name)

    def validate(self):
        return validate_run.validate_output(self.out, "all")

    def test_static_root_absolute_links_are_rejected(self):
        write_static_output(self.out, extra_head='<link rel="canonical" href="/shared/canonical.html">')
        errors = "\n".join(self.validate().errors)
        self.assertIn("root-absolute path /shared/canonical.html is not allowed", errors)
        self.assertIn("nginx subpath deployment requires relative href/src", errors)

    def test_vitepress_root_absolute_asset_is_rejected_without_base_mapping(self):
        write_vitepress_output(self.out, "./", root_asset=True, design=DEFAULT_DESIGN)
        errors = "\n".join(self.validate().errors)
        self.assertIn("root-absolute path /assets/style.css is not allowed", errors)
        self.assertNotIn("outside VitePress base", errors)

    def test_vitepress_legacy_absolute_base_is_rejected(self):
        for label, base in (("root", "/"), ("docs", "/docs/")):
            with self.subTest(base=base):
                child = self.out / label
                write_vitepress_output(child, base, root_asset=True, design=DEFAULT_DESIGN)
                errors = "\n".join(validate_run.validate_output(child, "all").errors)
                self.assertIn("vitepress.base", errors)
                self.assertIn("root-absolute output fails the relative-path gate", errors)
                self.assertIn("use base './' or disable build-time hash/post-processing", errors)
                self.assertIn("root-absolute path /assets/style.css is not allowed", errors)

    def test_vitepress_relative_base_passes(self):
        write_vitepress_output(self.out, "./", design=DEFAULT_DESIGN)
        report = self.validate()
        self.assertEqual([], report.errors)

    def test_hashed_relative_asset_passes_when_product_exists(self):
        write_vitepress_output(self.out, "./", hashed=True, design=DEFAULT_DESIGN)
        self.assertEqual([], self.validate().errors)

    def test_hashed_relative_asset_missing_product_is_broken(self):
        write_vitepress_output(self.out, "./", hashed=True, keep_hashed_asset=False, design=DEFAULT_DESIGN)
        errors = "\n".join(self.validate().errors)
        self.assertIn("broken href target ./assets/style.8f3c2a.css", errors)

    def test_relative_links_resolve_after_copying_to_nginx_subpath(self):
        write_static_output(self.out)
        self.assertEqual([], self.validate().errors)
        deployed = self.out / "nested" / "chat" / "analysis"
        shutil.copytree(self.out / "html", deployed / "html")
        source = (deployed / "html" / ".full" / "index.html").read_text(encoding="utf-8")
        self.assertIn('href=".assets/style.css"', source)
        self.assertIn('src=".assets/theme.js"', source)
        self.assertTrue((deployed / "html" / ".full" / ".assets" / "style.css").is_file())
        self.assertTrue((deployed / "html" / ".full" / ".assets" / "theme.js").is_file())
        self.assertTrue((deployed / "html" / ".full" / "topic" / "index.html").is_file())
        self.assertNotIn('href="/', source)

    def test_dangerous_and_external_url_rules_are_strict(self):
        write_static_output(
            self.out,
            extra_head='<a href="javascript:alert(1)">危险</a><a href="https://example.com">外链</a><img src="data:image/svg+xml,bad" alt="危险资源">',
        )
        report = self.validate()
        errors = "\n".join(report.errors)
        warnings = "\n".join(report.warnings)
        self.assertIn("unsafe URL scheme javascript", errors)
        self.assertIn("unsafe URL scheme data", errors)
        self.assertIn("external link https://example.com", errors)
        self.assertNotIn("external link https://example.com", warnings)
        self.assertIn("delivered forms may not reference external URLs", errors)

if __name__ == "__main__":
    unittest.main(verbosity=2)
