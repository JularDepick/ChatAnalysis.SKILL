"""Validate the information architecture registry against built HTML without third-party dependencies."""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

import validate_run

ALLOWED_PAGE_TYPES = {"home", "category", "index", "content", "utility"}
LANGUAGE_RE = re.compile(r"^[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: dict[str, object] = {}

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def _compact(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _hidden(node: validate_run.HtmlNode) -> bool:
    current: validate_run.HtmlNode | None = node
    while current is not None:
        if current.tag in {"script", "style", "template"}:
            return True
        if "hidden" in current.attrs:
            return True
        if str(current.attrs.get("aria-hidden") or "").strip().lower() == "true":
            return True
        current = current.parent
    return False


def _visible_text(node: validate_run.HtmlNode) -> str:
    if node.tag in {"script", "style", "template"}:
        return ""
    if "hidden" in node.attrs or str(node.attrs.get("aria-hidden") or "").strip().lower() == "true":
        return ""
    parts = list(node.text_parts)
    for child in node.children:
        parts.append(_visible_text(child))
    return "".join(parts)


def _headings(collector: validate_run.HtmlCollector) -> list[tuple[int, str]]:
    result: list[tuple[int, str]] = []
    for node in collector.nodes:
        if node.tag not in {"h1", "h2", "h3", "h4"} or _hidden(node):
            continue
        result.append((int(node.tag[1]), _compact(_visible_text(node))))
    return result


def _anchors(collector: validate_run.HtmlCollector) -> list[validate_run.HtmlNode]:
    return [node for node in collector.nodes if node.tag == "a" and node.attrs.get("href") is not None and not _hidden(node)]


def _within(node: validate_run.HtmlNode, ancestor: validate_run.HtmlNode) -> bool:
    current: validate_run.HtmlNode | None = node
    while current is not None:
        if current is ancestor:
            return True
        current = current.parent
    return False


def _resolve_route(base_route: str, href: str) -> str | None:
    parsed = urlsplit(href.strip())
    if parsed.scheme or parsed.netloc:
        return None
    path = unquote(parsed.path)
    if not path:
        return base_route
    if path.startswith("/") or "\\" in path:
        return None
    if path.endswith("/"):
        path += "index.html"
    candidate = posixpath.normpath(posixpath.join(posixpath.dirname(base_route), path))
    if candidate == ".":
        candidate = "index.html"
    if candidate == ".." or candidate.startswith("../"):
        return None
    return candidate


def _safe_route(route: object) -> bool:
    if not isinstance(route, str) or not route.strip() or route != route.strip():
        return False
    if route.startswith("/") or "\\" in route or re.match(r"^[A-Za-z]:", route):
        return False
    if any(part in {"", ".", ".."} for part in route.split("/")):
        return False
    return route.lower().endswith((".html", ".htm"))


def _validate_registry(data: object, report: Report, label: str) -> dict[str, object] | None:
    if not isinstance(data, dict):
        report.error(f"{label}: root must be a JSON object")
        return None
    for key in data:
        if key not in {"schema_version", "forms"}:
            report.error(f"{label}: unknown top-level field {key!r}")
    if data.get("schema_version") != 1:
        report.error(f"{label}: schema_version must be 1")
    forms = data.get("forms")
    if not isinstance(forms, dict) or not forms:
        report.error(f"{label}: forms must be a non-empty object")
        return None
    for form, value in forms.items():
        where = f"{label}: forms[{form!r}]"
        if not isinstance(value, dict):
            report.error(f"{where} must be an object")
            continue
        for key in value:
            if key not in {"language", "confirmed", "confirmation_ref", "exceptions", "pages"}:
                report.error(f"{where}: unknown field {key!r}")
        language = value.get("language")
        if not isinstance(language, str) or not LANGUAGE_RE.match(language):
            report.error(f"{where}.language must be a valid BCP 47 language tag")
        if not isinstance(value.get("confirmed"), bool):
            report.error(f"{where}.confirmed must be a boolean")
        elif value.get("confirmed") is not True:
            report.error(f"{where}: information architecture is not confirmed by the user")
        confirmation = value.get("confirmation_ref")
        if not isinstance(confirmation, str) or not confirmation.strip():
            report.error(f"{where}.confirmation_ref must be a non-empty string")
        exceptions = value.get("exceptions")
        if exceptions is not None and (not isinstance(exceptions, list) or any(not isinstance(item, str) or not item for item in exceptions)):
            report.error(f"{where}.exceptions must be an array of non-empty strings")
        pages = value.get("pages")
        if not isinstance(pages, dict) or not pages:
            report.error(f"{where}.pages must be a non-empty object")
            continue
        for route, page in pages.items():
            page_where = f"{where}.pages[{route!r}]"
            if not _safe_route(route):
                report.error(f"{page_where}: route must be a safe relative .html path")
            if not isinstance(page, dict):
                report.error(f"{page_where} must be an object")
                continue
            for key in page:
                if key not in {"title", "page_type", "parent"}:
                    report.error(f"{page_where}: unknown field {key!r}")
            title = page.get("title")
            if not isinstance(title, str) or not title.strip():
                report.error(f"{page_where}.title must be a non-empty string")
            if page.get("page_type") not in ALLOWED_PAGE_TYPES:
                report.error(f"{page_where}.page_type must be one of {sorted(ALLOWED_PAGE_TYPES)}")
            parent = page.get("parent")
            if parent is not None and not isinstance(parent, str):
                report.error(f"{page_where}.parent must be a string or null")
    return forms


def _read_manifest(output: Path, report: Report) -> tuple[list[str], str | None, dict[str, object] | None] | None:
    path = output / "output_manifest.json"
    if not path.is_file():
        report.error(f"missing {path}; cannot identify selected forms")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report.error(f"{path}: not valid JSON or unreadable: {exc}")
        return None
    if not isinstance(data, dict):
        report.error(f"{path}: root must be a JSON object")
        return None
    raw_forms = data.get("forms")
    forms = [item for item in raw_forms if isinstance(item, str)] if isinstance(raw_forms, list) else []
    if not forms:
        report.error(f"{path}: forms must list at least one selected HTML form")
        return None
    return forms, data.get("entry") if isinstance(data.get("entry"), str) else None, data


def _entry_route(form: str, pages: dict[str, dict[str, object]], manifest_entry: str | None, report: Report) -> str | None:
    home_routes = [route for route, page in pages.items() if page.get("page_type") == "home"]
    if len(home_routes) == 1:
        return home_routes[0]
    if manifest_entry:
        prefix = f"html/{form}/"
        if manifest_entry.startswith(prefix) and manifest_entry[len(prefix):] in pages:
            return manifest_entry[len(prefix):]
    if len(pages) == 1:
        return next(iter(pages))
    if "index.html" in pages:
        return "index.html"
    report.error(f"html/{form}: cannot determine the form entry; add one page_type=home page or point manifest entry here")
    return None


def _validate_form(form: str, pages: dict[str, dict[str, object]], language: str, exceptions: object, form_root: Path, manifest_entry: str | None, report: Report) -> None:
    collectors: dict[str, validate_run.HtmlCollector] = {}
    actual_routes: set[str] = set()
    for html_path in sorted(form_root.rglob("*.html")):
        if not html_path.is_file():
            continue
        route = html_path.relative_to(form_root).as_posix()
        actual_routes.add(route)
        try:
            raw = html_path.read_text(encoding="utf-8", errors="replace")
            collector = validate_run.HtmlCollector()
            collector.feed(raw)
        except Exception as exc:
            report.error(f"html/{form}/{route}: cannot parse HTML: {exc}")
            continue
        collectors[route] = collector
    registered = set(pages)
    for route in sorted(registered - actual_routes):
        report.error(f"html/{form}: registered page is missing from actual HTML: {route}")
    for route in sorted(actual_routes - registered):
        report.error(f"html/{form}/{route}: actual HTML page is not registered in information_architecture.json")
    if not registered:
        return
    for route, page in pages.items():
        parent = page.get("parent")
        if isinstance(parent, str):
            if parent not in pages:
                report.error(f"html/{form}/{route}: parent is not a registered page: {parent}")
            elif parent == route:
                report.error(f"html/{form}/{route}: parent must not be the page itself")
    entry = _entry_route(form, pages, manifest_entry, report)
    edges: dict[str, set[str]] = {route: set() for route in pages}
    for route in sorted(registered & actual_routes):
        collector = collectors[route]
        label = f"html/{form}/{route}"
        headings = _headings(collector)
        h1s = [text for level, text in headings if level == 1]
        expected_title = _compact(str(pages[route].get("title", "")))
        if len(h1s) != 1:
            report.error(f"{label}: visible h1 count is {len(h1s)}, expected exactly 1")
        elif h1s[0] != expected_title:
            report.error(f"{label}: visible h1 text {h1s[0]!r} does not equal registry title {expected_title!r}")
        seen_paths: dict[tuple[str, ...], int] = {}
        stack: list[tuple[int, str]] = []
        for level, text in headings:
            while stack and stack[-1][0] >= level:
                stack.pop()
            qualified = tuple(item[1] for item in stack) + (text,)
            if qualified in seen_paths:
                report.error(f"{label}: duplicate scoped heading {' > '.join(text for text in qualified)!r}")
            else:
                seen_paths[qualified] = level
            stack.append((level, text))
        html_nodes = [node for node in collector.nodes if node.tag == "html"]
        lang = html_nodes[0].attrs.get("lang") if html_nodes else None
        if not isinstance(lang, str) or lang.strip().lower() != language.strip().lower():
            report.error(f"{label}: html lang {lang!r} does not equal registry language {language!r}")
        anchors = _anchors(collector)
        for anchor in anchors:
            href = str(anchor.attrs.get("href") or "")
            target = _resolve_route(route, href)
            if target in pages:
                edges[route].add(target)
        nav_regions = [node for node in collector.nodes if node.tag == "nav" or str(node.attrs.get("role") or "").lower() == "navigation"]
        nav_regions = [node for node in nav_regions if not _hidden(node)]
        checked_anchors: set[validate_run.HtmlNode] = set()
        for region in nav_regions:
            seen_targets: set[str] = set()
            for anchor in anchors:
                if not _within(anchor, region):
                    continue
                href = str(anchor.attrs.get("href") or "").strip()
                if not href or href.startswith("#"):
                    continue
                target = _resolve_route(route, href)
                if target is None:
                    continue
                if target not in pages:
                    if target.lower().endswith((".html", ".htm")):
                        report.error(f"{label}: navigation link points to a page not in the registry: {href!r}")
                    continue
                checked_anchors.add(anchor)
                link_text = _compact(_visible_text(anchor)) or _compact(str(anchor.attrs.get("aria-label") or ""))
                target_title = _compact(str(pages[target].get("title", "")))
                if link_text == "首页":
                    if entry is not None and target != entry:
                        report.error(f"{label}: link labelled 首页 points to {target!r}, not the form entry {entry!r}")
                elif target_title and link_text and link_text != target_title:
                    report.error(f"{label}: navigation label {link_text!r} does not match registry title {target_title!r} of {target!r}")
                if target in seen_targets:
                    report.error(f"{label}: duplicate navigation target in one nav region: {target!r}")
                seen_targets.add(target)
        for anchor in anchors:
            link_text = _compact(_visible_text(anchor))
            if link_text != "首页":
                continue
            href = str(anchor.attrs.get("href") or "").strip()
            target = _resolve_route(route, href)
            if entry is not None and target != entry:
                report.error(f"{label}: link labelled 首页 points to {href!r}, not the form entry {entry!r}")
        if entry is None:
            continue
        breadcrumbs = [node for node in collector.nodes if (validate_run.has_class(node, "breadcrumb") or (node.tag == "nav" and _compact(str(node.attrs.get("aria-label") or "")) == "面包屑")) and not _hidden(node)]
        is_entry = route == entry
        if not breadcrumbs:
            if not is_entry:
                report.error(f"{label}: non-home page has no breadcrumb navigation")
        else:
            breadcrumb = breadcrumbs[0]
            current = next((node for node in collector.nodes if _within(node, breadcrumb) and str(node.attrs.get("aria-current") or "").strip() == "page" and not _hidden(node)), None)
            if current is None:
                report.error(f"{label}: breadcrumb has no aria-current=page current item")
            else:
                current_text = _compact(_visible_text(current))
                if current.tag == "a" and current.attrs.get("href") is not None:
                    report.error(f"{label}: breadcrumb current item must not be a link")
                if current_text != expected_title:
                    report.error(f"{label}: breadcrumb current item {current_text!r} does not equal registry title {expected_title!r}")
            expected_ancestors: list[str] = []
            if not is_entry:
                expected_ancestors.append(entry)
                parent = pages[route].get("parent")
                chain: list[str] = []
                seen_parents: set[str] = set()
                while isinstance(parent, str) and parent in pages and parent not in seen_parents:
                    seen_parents.add(parent)
                    chain.append(parent)
                    parent = pages[parent].get("parent")
                expected_ancestors.extend(reversed(chain))
                deduped: list[str] = []
                for item in expected_ancestors:
                    if not deduped or deduped[-1] != item:
                        deduped.append(item)
                expected_ancestors = deduped
            actual_ancestors: list[str] = []
            for anchor in anchors:
                if not _within(anchor, breadcrumb):
                    continue
                href = str(anchor.attrs.get("href") or "").strip()
                if href.startswith("#"):
                    continue
                target = _resolve_route(route, href)
                actual_ancestors.append(target if target is not None else f"<external:{href}>")
            if actual_ancestors != expected_ancestors:
                report.error(f"{label}: breadcrumb ancestors {actual_ancestors!r} do not match registry parent chain {expected_ancestors!r}")
    if not pages or entry not in pages:
        return
    forward: set[str] = {entry}
    queue = [entry]
    while queue:
        current_route = queue.pop()
        for target in edges.get(current_route, set()):
            if target not in forward:
                forward.add(target)
                queue.append(target)
    reverse_graph: dict[str, set[str]] = {route: set() for route in pages}
    for source, targets in edges.items():
        for target in targets:
            reverse_graph.setdefault(target, set()).add(source)
    backward: set[str] = {entry}
    queue = [entry]
    while queue:
        current_route = queue.pop()
        for source in reverse_graph.get(current_route, set()):
            if source not in backward:
                backward.add(source)
                queue.append(source)
    missing_forward = sorted(set(pages) - forward)
    cannot_return = sorted(set(pages) - backward)
    if missing_forward:
        report.error(f"html/{form}: not forward reachable from entry {entry}: {missing_forward[:10]}")
    if cannot_return:
        report.error(f"html/{form}: pages that cannot reach entry {entry}: {cannot_return[:10]}")
    form_info: dict[str, object] = {
        "pages": len(pages),
        "entry": entry,
        "forward_reachable": not missing_forward,
        "reverse_reachable": not cannot_return,
        "budget_checked": False,
    }
    if not missing_forward and not cannot_return and len(pages) >= 6:
        violations: list[str] = []
        direct = sorted(edges.get(entry, set()) - {entry})
        if not 5 <= len(direct) <= 8:
            violations.append(f"home has {len(direct)} direct page entries, expected 5 to 8")
        parents = {route: pages[route].get("parent") for route in pages}
        for route, parent in parents.items():
            if isinstance(parent, str) and pages[route].get("page_type") in {"category", "index"} and pages.get(parent, {}).get("page_type") in {"category", "index"}:
                violations.append(f"consecutive index-like levels: {parent} -> {route}")
        for route, page in pages.items():
            if page.get("page_type") in {"category", "index"}:
                children = edges.get(route, set()) - {route}
                if len(children) < 3:
                    violations.append(f"index page {route} has {len(children)} distinct child targets, fewer than 3")
        distances: dict[str, int] = {entry: 0}
        queue = [entry]
        while queue:
            current_route = queue.pop(0)
            for target in edges.get(current_route, set()):
                if target not in distances:
                    distances[target] = distances[current_route] + 1
                    queue.append(target)
        if distances and max(distances.values()) > 2:
            violations.append(f"maximum click depth is {max(distances.values())}, over 2")
        form_info["budget_checked"] = True
        form_info["budget_violations"] = violations
        has_exceptions = isinstance(exceptions, list) and any(isinstance(item, str) and item for item in exceptions)
        if violations and not has_exceptions:
            for violation in violations:
                report.error(f"html/{form}: information architecture budget: {violation}; add user-confirmed exceptions")
        elif violations:
            report.warn(f"html/{form}: information architecture budget exceeded with recorded exceptions: {'; '.join(violations)}")
    report.info.setdefault("forms", {})[form] = form_info


def validate(output: Path, allow_legacy: bool = False) -> Report:
    report = Report()
    if not output.is_dir():
        report.error(f"output directory not found: {output}")
        return report
    registry_path = output / "information_architecture.json"
    if not registry_path.is_file():
        if allow_legacy:
            report.warn(f"legacy output has no information_architecture.json; information architecture checks skipped: {registry_path}")
            report.info["legacy_skipped"] = True
            return report
        report.error(f"missing {registry_path}; new tasks require a confirmed information architecture registry")
        return report
    try:
        raw = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report.error(f"{registry_path}: not valid JSON or unreadable: {exc}")
        return report
    forms = _validate_registry(raw, report, registry_path.as_posix())
    if forms is None:
        return report
    manifest = _read_manifest(output, report)
    if manifest is None:
        return report
    selected, manifest_entry, _manifest_data = manifest
    for form in selected:
        if form not in forms:
            report.error(f"selected form {form!r} is missing from {registry_path.as_posix()}")
    for form in forms:
        if form not in selected:
            report.error(f"registry form {form!r} is not selected in output_manifest.json")
    for form in selected:
        value = forms.get(form)
        if not isinstance(value, dict):
            continue
        pages = value.get("pages")
        language = value.get("language")
        if not isinstance(pages, dict) or not isinstance(language, str):
            continue
        valid_pages: dict[str, dict[str, object]] = {}
        for route, page in pages.items():
            if isinstance(page, dict):
                valid_pages[route] = page
        form_root = output / "html" / form
        if not form_root.is_dir():
            report.error(f"missing selected form directory: html/{form}")
            continue
        _validate_form(form, valid_pages, language, value.get("exceptions"), form_root, manifest_entry, report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".output"))
    parser.add_argument("--allow-legacy", action="store_true", help="skip information architecture checks when the registry is absent")
    parser.add_argument("--json", action="store_true", help="print a machine-readable report")
    args = parser.parse_args()
    report = validate(args.output.resolve(), args.allow_legacy)
    payload = {"ok": not report.errors, "errors": report.errors, "warnings": report.warnings, "info": report.info}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"errors: {len(report.errors)}; warnings: {len(report.warnings)}")
        for item in report.errors:
            print(f"ERROR: {item}")
        for item in report.warnings:
            print(f"WARN: {item}")
        if not report.errors:
            print("OK: information architecture checks passed" if not report.info.get("legacy_skipped") else "OK: legacy output; information architecture checks skipped")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
