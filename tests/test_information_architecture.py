from __future__ import annotations

import html
import json
import posixpath
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_information_architecture as ia


def rel_link(route: str, target: str) -> str:
    return posixpath.relpath(target, posixpath.dirname(route) or ".")


def page_html(title: str, language: str, body: str) -> str:
    return (
        "<!doctype html>\n"
        f'<html lang="{html.escape(language, quote=True)}">\n'
        f'<head><meta charset="utf-8"><title>{html.escape(title)}</title></head>\n'
        f"<body>\n{body}\n</body>\n</html>\n"
    )


def breadcrumb_html(route: str, title: str, pages: dict[str, dict], entry: str, language: str) -> str:
    chain: list[str] = []
    parent = pages[route].get("parent")
    while isinstance(parent, str) and parent in pages and parent not in chain:
        chain.append(parent)
        parent = pages[parent].get("parent")
    ancestors: list[str] = []
    for candidate in [entry, *reversed(chain)]:
        if not ancestors or ancestors[-1] != candidate:
            ancestors.append(candidate)
    links = []
    for target in ancestors:
        label = "首页" if target == entry else pages[target]["title"]
        links.append(f'<a href="{rel_link(route, target)}">{html.escape(str(label))}</a>')
    links.append(f'<span aria-current="page">{html.escape(title)}</span>')
    return '<nav class="breadcrumb" aria-label="面包屑">' + " ".join(links) + "</nav>"


def create_output(
    root: Path,
    pages: dict[str, dict],
    entry: str = "index.html",
    form: str = ".full",
    language: str = "zh-CN",
    confirmed: bool = True,
    confirmation_ref: str | None = "html_information_architecture: user confirmed",
    exceptions: list[str] | None = None,
    overrides: dict[str, str] | None = None,
    extras: dict[str, str] | None = None,
    entry_links: bool = True,
    registry_confirmed: bool | None = None,
) -> None:
    overrides = overrides or {}
    extras = extras or {}
    form_root = root / "html" / form
    for route, page in pages.items():
        if route in overrides:
            raw = overrides[route]
        else:
            body = []
            if route != entry:
                body.append(breadcrumb_html(route, page["title"], pages, entry, language))
            if route == entry and entry_links:
                links = [
                    f'<a href="{rel_link(route, target)}">{html.escape(str(pages[target]["title"]))}</a>'
                    for target in pages if target != entry
                ]
                body.append('<nav aria-label="全站导航">' + " ".join(links) + "</nav>")
            body.append(f'<main><h1>{html.escape(str(page["title"]))}</h1>{extras.get(route, "")}</main>')
            raw = page_html(str(page["title"]), language, "\n".join(body))
        path = form_root / route
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(raw, encoding="utf-8", newline="\n")
    manifest = {
        "schema_version": 1,
        "skill": "chat-analysis",
        "output_mode": "html",
        "forms": [form],
        "entry": f"html/{form}/{entry}",
    }
    (root / "output_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8", newline="\n")
    form_data: dict[str, object] = {
        "language": language,
        "confirmed": confirmed if registry_confirmed is None else registry_confirmed,
        "confirmation_ref": confirmation_ref,
        "pages": pages,
    }
    if exceptions is not None:
        form_data["exceptions"] = exceptions
    registry = {"schema_version": 1, "forms": {form: form_data}}
    (root / "information_architecture.json").write_text(json.dumps(registry, ensure_ascii=False), encoding="utf-8", newline="\n")


def simple_pages(extra_count: int = 0) -> dict[str, dict]:
    pages: dict[str, dict] = {"index.html": {"title": "首页", "page_type": "home", "parent": None}}
    for i in range(extra_count):
        pages[f"p{i}.html"] = {"title": f"内容{i}", "page_type": "content", "parent": "index.html"}
    return pages


class InformationArchitectureTests(unittest.TestCase):
    def test_single_page_whole_passes_without_home_link(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            pages = {"chat.html": {"title": "完整聊天记录", "page_type": "home", "parent": None}}
            create_output(root, pages, entry="chat.html", form=".whole")
            report = ia.validate(root)
        self.assertEqual([], report.errors, report.errors)

    def test_double_h1_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(1), extras={"index.html": "<h1>重复标题</h1>"})
            report = ia.validate(root)
        self.assertTrue(any("visible h1 count is 2" in error for error in report.errors), report.errors)

    def test_orphan_page_fails_forward_reachability(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(1), entry_links=False)
            report = ia.validate(root)
        self.assertTrue(any("not forward reachable" in error for error in report.errors), report.errors)

    def test_page_without_path_back_to_entry_fails_reverse_reachability(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            pages = simple_pages(1)
            orphan = page_html("内容0", "zh-CN", "<main><h1>内容0</h1><p>没有返回入口的链接。</p></main>")
            create_output(root, pages, overrides={"p0.html": orphan})
            report = ia.validate(root)
        self.assertTrue(any("cannot reach entry" in error for error in report.errors), report.errors)

    def test_wrong_home_link_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(2), extras={"p0.html": '<p><a href="p1.html">首页</a></p>'})
            report = ia.validate(root)
        self.assertTrue(any("link labelled 首页 points to 'p1.html'" in error for error in report.errors), report.errors)

    def test_navigation_label_must_match_target_title(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(1), extras={"index.html": '<nav aria-label="补充导航"><a href="p0.html">错误标签</a></nav>'})
            report = ia.validate(root)
        self.assertTrue(any("navigation label '错误标签' does not match" in error for error in report.errors), report.errors)

    def test_breadcrumb_missing_parent_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            pages = {
                "index.html": {"title": "首页", "page_type": "home", "parent": None},
                "cat.html": {"title": "分类", "page_type": "category", "parent": "index.html"},
                "child.html": {"title": "正文", "page_type": "content", "parent": "cat.html"},
            }
            body = (
                '<nav class="breadcrumb" aria-label="面包屑">'
                '<a href="index.html">首页</a> <span aria-current="page">正文</span></nav>'
                '<main><h1>正文</h1></main>'
            )
            create_output(root, pages, overrides={"child.html": page_html("正文", "zh-CN", body)})
            report = ia.validate(root)
        self.assertTrue(any("breadcrumb ancestors" in error for error in report.errors), report.errors)

    def test_missing_registry_fails_but_allow_legacy_skips(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(1))
            (root / "information_architecture.json").unlink()
            report = ia.validate(root)
            legacy = ia.validate(root, allow_legacy=True)
        self.assertTrue(any("missing" in error and "information_architecture.json" in error for error in report.errors))
        self.assertEqual([], legacy.errors)
        self.assertTrue(legacy.info.get("legacy_skipped"))

    def test_unconfirmed_or_missing_confirmation_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(1), confirmed=False)
            report = ia.validate(root)
        self.assertTrue(any("not confirmed" in error for error in report.errors), report.errors)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(1))
            registry = json.loads((root / "information_architecture.json").read_text(encoding="utf-8"))
            del registry["forms"][".full"]["confirmation_ref"]
            (root / "information_architecture.json").write_text(json.dumps(registry, ensure_ascii=False), encoding="utf-8")
            report = ia.validate(root)
        self.assertTrue(any("confirmation_ref" in error for error in report.errors), report.errors)

    def test_wrong_html_lang_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            pages = simple_pages(1)
            wrong = page_html("内容0", "en", "<main><h1>内容0</h1></main>")
            create_output(root, pages, overrides={"p0.html": wrong})
            report = ia.validate(root)
        self.assertTrue(any("html lang" in error for error in report.errors), report.errors)

    def test_duplicate_scoped_heading_fails_and_different_parents_pass(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(1), extras={"p0.html": "<h2>小节</h2><h2>小节</h2>"})
            report = ia.validate(root)
        self.assertTrue(any("duplicate scoped heading" in error for error in report.errors), report.errors)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            extras = {"p0.html": "<h2>父A</h2><h3>同名</h3><h2>父B</h2><h3>同名</h3>"}
            create_output(root, simple_pages(1), extras=extras)
            report = ia.validate(root)
        self.assertEqual([], report.errors, report.errors)

    def test_unregistered_html_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(1))
            (root / "html" / ".full" / "extra.html").write_text("<html><body><h1>多余</h1></body></html>", encoding="utf-8")
            report = ia.validate(root)
        self.assertTrue(any("not registered" in error for error in report.errors), report.errors)

    def test_budget_requires_exceptions_when_data_is_large_enough(self) -> None:
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(9))
            report = ia.validate(root)
        self.assertTrue(any("budget" in error and "direct page entries" in error for error in report.errors), report.errors)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            create_output(root, simple_pages(9), exceptions=["用户确认: 首页列出全部 9 个直达入口"])
            report = ia.validate(root)
        self.assertEqual([], report.errors, report.errors)


if __name__ == "__main__":
    unittest.main(verbosity=2)
