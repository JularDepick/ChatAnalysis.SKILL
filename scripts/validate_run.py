"""Validate a ChatAnalysis output directory using only the Python standard library.

Checks chat_stats invariants, Markdown sensitive markers, output_manifest.json,
static HTML forms, and VitePress dist/published trees when the manifest records them.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

REQUIRED_TOP = ("meta", "basic", "time", "content", "interaction", "media", "keywords", "keywords_by_sender", "user_stats", "top_users")
ALLOWED_MODES = {"md", "html", "all"}
ALLOWED_ROUTES = {"static", "vitepress"}
ALLOWED_FORMS = (".full", ".pure", ".parts", ".whole", ".sensitive")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: dict[str, object] = {}

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def sum_values(mapping: object, label: str, report: Report) -> float | None:
    if not isinstance(mapping, dict):
        report.error(f"{label}: expected object")
        return None
    total = 0.0
    for key, value in mapping.items():
        if not is_number(value) or value < 0:
            report.error(f"{label}.{key}: expected non-negative number")
            return None
        total += float(value)
    return total


def parse_date(value: object) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def validate_stats(stats_path: Path, report: Report) -> None:
    if not stats_path.is_file():
        report.error(f"missing {stats_path}")
        return
    try:
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        report.error(f"chat_stats.json is not valid JSON: {exc}")
        return
    if not isinstance(stats, dict):
        report.error("chat_stats.json root must be an object")
        return
    for key in REQUIRED_TOP:
        if key not in stats:
            report.error(f"chat_stats.json missing top-level key: {key}")
    basic = stats.get("basic", {})
    time = stats.get("time", {})
    media = stats.get("media", {})
    user_stats = stats.get("user_stats", {})
    if not all(isinstance(item, dict) for item in (basic, time, media, user_stats)):
        report.error("basic/time/media/user_stats must be objects")
        return
    total = basic.get("total_messages")
    valid = basic.get("valid_messages")
    if not isinstance(total, int) or total < 0:
        report.error("basic.total_messages must be a non-negative integer")
        total = None
    if not isinstance(valid, int) or valid < 0:
        report.error("basic.valid_messages must be a non-negative integer")
        valid = None
    if total is not None and valid is not None and valid > total:
        report.error("basic.valid_messages must not exceed basic.total_messages")
    senders = basic.get("senders")
    sender_total = sum_values(senders, "basic.senders", report)
    if total is not None and sender_total is not None and int(sender_total) != total:
        report.error(f"basic.senders sum {int(sender_total)} does not equal basic.total_messages {total}")
    message_types = basic.get("message_types")
    type_total = sum_values(message_types, "basic.message_types", report)
    if valid is not None and type_total is not None and int(type_total) != valid:
        report.error(f"basic.message_types sum {int(type_total)} does not equal basic.valid_messages {valid}")
    dates = basic.get("dates")
    if isinstance(dates, list):
        if basic.get("active_days") != len(dates):
            report.error(f"basic.active_days {basic.get('active_days')} does not equal len(basic.dates) {len(dates)}")
    else:
        report.warn("basic.dates is not a list; active_days consistency was not checked")
    date_range = basic.get("date_range")
    if isinstance(date_range, dict):
        start = parse_date(date_range.get("start"))
        end = parse_date(date_range.get("end"))
        if start is None or end is None:
            report.error("basic.date_range.start/end must be ISO dates")
        elif start > end:
            report.error("basic.date_range.start is after end")
        elif isinstance(dates, list) and dates:
            parsed_dates = [parse_date(item) for item in dates]
            if all(item is not None for item in parsed_dates):
                if min(parsed_dates) != start or max(parsed_dates) != end:
                    report.error("basic.date_range does not match basic.dates")
    else:
        report.error("basic.date_range must be an object")
    sums: dict[str, int] = {}
    for key in ("hourly", "weekday", "monthly", "daily"):
        if key not in time:
            continue
        subtotal = sum_values(time[key], f"time.{key}", report)
        if subtotal is not None:
            if valid is not None and int(subtotal) > valid:
                report.error(f"time.{key} sum {int(subtotal)} exceeds valid_messages {valid}")
            sums[key] = int(subtotal)
    if len(set(sums.values())) > 1:
        report.error(f"time aggregates have different totals: {sums}")
    for child, parent in (("daily_per_sender", "daily"), ("hourly_per_sender", "hourly")):
        if child in time and isinstance(time[child], dict) and parent in sums:
            child_total = 0
            for owner, mapping in time[child].items():
                subtotal = sum_values(mapping, f"time.{child}.{owner}", report)
                if subtotal is not None:
                    child_total += int(subtotal)
            if child_total != sums[parent]:
                report.error(f"time.{child} sum {child_total} does not equal time.{parent} {sums[parent]}")
    images = media.get("total_images")
    if isinstance(images, int) and images >= 0:
        for key in ("images_by_sender", "images_by_date"):
            if key in media:
                subtotal = sum_values(media[key], f"media.{key}", report)
                if subtotal is not None and int(subtotal) != images:
                    report.error(f"media.{key} sum {int(subtotal)} does not equal media.total_images {images}")
        total_text = media.get("total_text")
        ratio = media.get("image_text_ratio")
        if isinstance(total_text, (int, float)) and total_text > 0 and is_number(ratio):
            expected = images / total_text
            if abs(float(ratio) - expected) > 0.01:
                report.error(f"media.image_text_ratio {ratio} is inconsistent with total_images / total_text ({expected:.4f})")
    else:
        report.error("media.total_images must be a non-negative integer")
    user_total = 0
    for owner, entry in user_stats.items():
        if not isinstance(entry, dict):
            report.error(f"user_stats.{owner} must be an object")
            continue
        count = entry.get("total_messages")
        if isinstance(count, int) and count >= 0:
            user_total += count
        else:
            report.error(f"user_stats.{owner}.total_messages must be a non-negative integer")
    if user_stats and total is not None and user_total != total:
        report.error(f"user_stats total {user_total} does not equal basic.total_messages {total}")
    if isinstance(senders, dict) and user_stats and set(senders) != set(user_stats):
        report.warn("basic.senders and user_stats have different user keys")
    top_users = stats.get("top_users")
    if isinstance(top_users, list) and isinstance(user_stats, dict):
        unknown = [item for item in top_users if item not in user_stats]
        if unknown:
            report.error(f"top_users contains unknown user keys: {unknown}")
    report.info["stats"] = {"total_messages": total, "valid_messages": valid, "users": len(user_stats)}


class HtmlCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str | None]]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))


def validate_markdown(output: Path, report: Report) -> None:
    md_dir = output / "md"
    if not md_dir.is_dir():
        report.error(f"missing {md_dir}")
        return
    files = sorted(md_dir.rglob("*.md"))
    if not files:
        report.error("no Markdown reports found under .output/md")
        return
    for md in files:
        text = md.read_text(encoding="utf-8", errors="replace")
        starts = len(re.findall(r"<!--\s*sensitive-start\b", text))
        ends = len(re.findall(r"<!--\s*sensitive-end\b", text))
        if starts != ends:
            report.error(f"{md.relative_to(output)}: sensitive markers are not balanced ({starts} start, {ends} end)")
    report.info["markdown_files"] = len(files)


def is_safe_relative(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    text = value.strip()
    if text.startswith("/") or text.startswith(chr(92)) or re.match(r"^[A-Za-z]:", text):
        return False
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", text):
        return False
    return ".." not in Path(text).parts


def validate_vitepress_manifest(output: Path, report: Report, forms: list[str], vp: object) -> list[dict[str, object]]:
    if not isinstance(vp, dict):
        report.error("output_manifest.json: vitepress must be an object for the vitepress route")
        return []
    version = vp.get("version")
    if not isinstance(version, str) or not version.strip():
        report.error("output_manifest.json: vitepress.version is required")
    base = vp.get("base")
    if not isinstance(base, str) or not base:
        report.error("output_manifest.json: vitepress.base must be a string")
        base = "/"
    elif base != "./" and not (base.startswith("/") and base.endswith("/")):
        report.error("output_manifest.json: vitepress.base must start and end with / or be ./")
    relocatable = vp.get("relocatable")
    if not isinstance(relocatable, bool):
        report.error("output_manifest.json: vitepress.relocatable must be a boolean")
    elif relocatable != (base == "./"):
        report.error("output_manifest.json: vitepress.relocatable must be true exactly when base is ./")
    if vp.get("clean_urls") is True:
        report.warn("output_manifest.json: VitePress clean_urls is true; server rewrite support is required and link checks may be incomplete")
    if not isinstance(vp.get("install_authorized"), bool):
        report.warn("output_manifest.json: vitepress.install_authorized should be a boolean")
    sites = vp.get("sites")
    if not isinstance(sites, list) or not sites:
        report.error("output_manifest.json: vitepress.sites must be a non-empty array")
        return []
    valid_sites: list[dict[str, object]] = []
    seen: set[str] = set()
    for index, site in enumerate(sites):
        if not isinstance(site, dict):
            report.error(f"output_manifest.json: vitepress.sites[{index}] must be an object")
            continue
        form = site.get("form")
        if form not in ALLOWED_FORMS:
            report.error(f"output_manifest.json: vitepress.sites[{index}].form is invalid: {form!r}")
            continue
        if form not in forms:
            report.error(f"output_manifest.json: vitepress.sites[{index}].form {form} is not listed in forms")
        if form in seen:
            report.error(f"output_manifest.json: duplicate VitePress site for {form}")
        seen.add(form)
        entry = site.get("entry")
        if not is_safe_relative(entry):
            report.error(f"output_manifest.json: vitepress.sites[{index}].entry must be a safe relative path")
        for key in ("source", "dist", "published"):
            value = site.get(key)
            if not is_safe_relative(value):
                report.error(f"output_manifest.json: vitepress.sites[{index}].{key} must be a safe relative path")
                continue
            directory = output / str(value)
            if not directory.is_dir():
                report.error(f"missing VitePress {key} directory: {value}")
            if key in {"dist", "published"} and is_safe_relative(entry):
                if not (directory / str(entry)).is_file():
                    report.error(f"missing VitePress {key} entry: {value}/{entry}")
        source = site.get("source")
        if is_safe_relative(source):
            source_dir = output / str(source)
            if source_dir.is_dir():
                if not (source_dir / ".vitepress").is_dir():
                    report.error(f"VitePress source missing .vitepress directory: {source}")
                if not any(source_dir.rglob("*.md")):
                    report.error(f"VitePress source has no Markdown pages: {source}")
        valid_sites.append(site)
    for form in forms:
        if form not in seen:
            report.error(f"output_manifest.json: selected form {form} has no VitePress site mapping")
    return valid_sites


def validate_manifest(output: Path, report: Report, allow_legacy: bool = False) -> dict[str, object] | None:
    path = output / "output_manifest.json"
    if not path.is_file():
        if allow_legacy:
            report.warn("missing .output/output_manifest.json; using legacy layout checks")
        else:
            report.error("missing .output/output_manifest.json (new tasks require it; pass --allow-legacy only for legacy outputs)")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        report.error(f"output_manifest.json is not valid JSON: {exc}")
        return None
    if not isinstance(data, dict):
        report.error("output_manifest.json root must be an object")
        return None
    if data.get("schema_version") != 1:
        report.error("output_manifest.json: schema_version must be 1")
    if data.get("skill") != "chat-analysis":
        report.error("output_manifest.json: skill must be chat-analysis")
    mode = data.get("output_mode")
    if not isinstance(mode, str) or mode not in ALLOWED_MODES:
        report.error(f"output_manifest.json: output_mode is invalid: {mode!r}")
    forms = data.get("forms")
    forms_list: list[str] = []
    if not isinstance(forms, list):
        report.error("output_manifest.json: forms must be an array")
    else:
        for form in forms:
            if form not in ALLOWED_FORMS:
                report.error(f"output_manifest.json: unknown form directory: {form!r}")
            elif form in forms_list:
                report.error(f"output_manifest.json: duplicate form directory: {form}")
            else:
                forms_list.append(form)
    entry = data.get("entry")
    route = data.get("html_route")
    if isinstance(mode, str) and mode in {"html", "all"}:
        if not isinstance(route, str) or route not in ALLOWED_ROUTES:
            report.error(f"output_manifest.json: html_route is invalid: {route!r}")
        if not forms_list:
            report.error("output_manifest.json: forms must list at least one form for html/all")
        if not is_safe_relative(entry):
            report.error("output_manifest.json: entry must be a safe relative path")
        else:
            entry_path = output / str(entry)
            if not entry_path.is_file():
                report.error(f"output_manifest.json: entry does not exist: {entry}")
            parts = Path(str(entry)).parts
            if len(parts) >= 2 and parts[0] == "html" and parts[1] not in forms_list:
                report.error(f"output_manifest.json: entry form {parts[1]} is not listed in forms")
        for form in forms_list:
            if not (output / "html" / form).is_dir():
                report.error(f"missing selected form directory: html/{form}")
        if route == "vitepress":
            validate_vitepress_manifest(output, report, forms_list, data.get("vitepress"))
        elif data.get("vitepress") is not None:
            report.warn("output_manifest.json: vitepress should be null for the static route")
    elif mode == "md":
        if route not in (None, ""):
            report.error("output_manifest.json: html_route must be null for md mode")
        if forms_list:
            report.error("output_manifest.json: forms must be empty for md mode")
        if entry not in (None, ""):
            report.error("output_manifest.json: entry must be null for md mode")
        if data.get("vitepress") is not None:
            report.error("output_manifest.json: vitepress must be null for md mode")
    validation = data.get("validation")
    if "validation" not in data:
        report.error("output_manifest.json: validation is required (use null only before the record exists)")
    elif validation is None:
        report.warn("output_manifest.json: validation is null; record the final validation before delivery")
    elif not is_safe_relative(validation):
        report.error("output_manifest.json: validation must be a safe relative path or null")
    elif not (output / str(validation)).is_file():
        report.error(f"output_manifest.json: referenced validation record is missing: {validation}")
    md_layout = data.get("md_layout")
    if md_layout not in (None, "flat", "grouped"):
        report.warn(f"output_manifest.json: unknown md_layout: {md_layout!r}")
    report.info["manifest"] = {"output_mode": mode, "html_route": route, "forms": forms_list}
    return data


def directory_listing(root: Path) -> dict[str, int]:
    listing: dict[str, int] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            listing[path.relative_to(root).as_posix()] = path.stat().st_size
    return listing


def validate_vitepress_trees(output: Path, report: Report, sites: list[dict[str, object]]) -> None:
    for site in sites:
        if not isinstance(site, dict):
            continue
        dist = site.get("dist")
        published = site.get("published")
        form = site.get("form")
        if not is_safe_relative(dist) or not is_safe_relative(published):
            continue
        dist_dir = output / str(dist)
        published_dir = output / str(published)
        if not dist_dir.is_dir() or not published_dir.is_dir():
            continue
        dist_files = directory_listing(dist_dir)
        published_files = directory_listing(published_dir)
        missing = sorted(set(dist_files) - set(published_files))
        extra = sorted(set(published_files) - set(dist_files))
        if missing:
            report.error(f"{form}: published form is missing {len(missing)} file(s) from dist, e.g. {missing[0]}")
        if extra:
            report.error(f"{form}: published form has {len(extra)} file(s) not in dist, e.g. {extra[0]}")
        changed = sorted(name for name in set(dist_files) & set(published_files) if dist_files[name] != published_files[name])
        if changed:
            report.error(f"{form}: {len(changed)} published file(s) differ in size from dist, e.g. {changed[0]}")
        report.info.setdefault("vitepress_sites", []).append({"form": form, "dist_files": len(dist_files), "published_files": len(published_files)})


def map_base_path(path_part: str, base: str) -> str | None:
    if base == "./":
        return None
    if not base.startswith("/"):
        return None
    trimmed = base.rstrip("/")
    if trimmed == "":
        return path_part[1:] if path_part.startswith("/") else None
    if path_part == trimmed or path_part == trimmed + "/":
        return ""
    if path_part.startswith(trimmed + "/"):
        return path_part[len(trimmed) + 1:]
    return None


def has_vitepress_generator(raw: str) -> bool:
    for match in re.finditer(r"<meta[^>]*>", raw, re.IGNORECASE):
        tag = match.group(0)
        if re.search(r"name=[\"']generator[\"']", tag, re.IGNORECASE) and "VitePress" in tag:
            return True
    return False


def validate_html(output: Path, report: Report, manifest: dict[str, object] | None) -> None:
    html_dir = output / "html"
    mode = manifest.get("output_mode") if manifest else None
    if mode == "md":
        if html_dir.exists():
            report.warn("html directory exists although output_mode is md")
        report.info["html_route"] = "none"
        return
    if not html_dir.is_dir():
        if manifest is not None:
            report.error("missing .output/html for html/all mode")
        else:
            report.warn("no html directory found; HTML checks skipped")
        return
    raw_route = manifest.get("html_route") if manifest else None
    route = raw_route if isinstance(raw_route, str) and raw_route in ALLOWED_ROUTES else "static"
    vp = manifest.get("vitepress") if manifest else None
    vp = vp if isinstance(vp, dict) else {}
    base = vp.get("base") if isinstance(vp.get("base"), str) else "/"
    clean_urls = bool(vp.get("clean_urls"))
    sites = vp.get("sites") if isinstance(vp.get("sites"), list) else []
    if manifest is None:
        for candidate in (html_dir / ".full" / "index.html", html_dir / ".pure" / "index.html"):
            if candidate.is_file() and has_vitepress_generator(candidate.read_text(encoding="utf-8", errors="replace")):
                route = "vitepress"
                report.warn("VitePress HTML detected without output_manifest.json; assuming base /")
                break
    if manifest is None and route == "static":
        full_index = html_dir / ".full" / "index.html"
        if not full_index.is_file():
            report.error(f"missing {full_index}")
    raw_forms = manifest.get("forms") if manifest and isinstance(manifest.get("forms"), list) else []
    forms = [form for form in raw_forms if isinstance(form, str)]
    if forms:
        actual_forms = {path.name for path in html_dir.iterdir() if path.is_dir() and path.name in ALLOWED_FORMS}
        for form in sorted(actual_forms - set(forms)):
            report.warn(f"form directory not listed in output_manifest.json: html/{form}")
    html_files = sorted(html_dir.rglob("*.html"))
    if not html_files:
        report.error("no HTML files found under .output/html")
        return
    vitepress_generator_found = False
    for page in html_files:
        rel_page = page.relative_to(html_dir)
        form_root = None
        if len(rel_page.parts) >= 2 and rel_page.parts[0] in ALLOWED_FORMS:
            form_root = html_dir / rel_page.parts[0]
        if form_root is None:
            report.error(f"{page.relative_to(output)}: HTML page is outside a .xxx form directory")
            continue
        raw = page.read_text(encoding="utf-8", errors="replace")
        if has_vitepress_generator(raw):
            vitepress_generator_found = True
        if "<meta charset" not in raw.lower():
            report.error(f"{page.relative_to(output)}: missing meta charset")
        collector = HtmlCollector()
        try:
            collector.feed(raw)
        except Exception as exc:
            report.error(f"{page.relative_to(output)}: HTML parse error: {exc}")
            continue
        html_tags = [attrs for tag, attrs in collector.tags if tag == "html"]
        if not html_tags or not html_tags[0].get("lang"):
            report.error(f"{page.relative_to(output)}: html lang attribute missing")
        for tag, attrs in collector.tags:
            for name, value in attrs.items():
                if name.lower().startswith("on"):
                    report.error(f"{page.relative_to(output)}: event handler attribute {name} on <{tag}>")
                if name.lower() not in {"href", "src"} or not value:
                    continue
                target = value.strip()
                if target.startswith("#"):
                    continue
                parsed = urlparse(target)
                scheme = parsed.scheme.lower()
                if scheme in {"javascript", "data", "vbscript", "file", "blob"}:
                    report.error(f"{page.relative_to(output)}: unsafe URL scheme {scheme} in <{tag} {name}>")
                    continue
                if scheme in {"http", "https"}:
                    if name.lower() == "src":
                        report.error(f"{page.relative_to(output)}: external resource {target} in <{tag} src>")
                    else:
                        report.warn(f"{page.relative_to(output)}: external link {target}")
                    continue
                if scheme:
                    continue
                path_part = unquote(parsed.path)
                if not path_part:
                    continue
                if path_part.startswith("/"):
                    if route != "vitepress":
                        report.error(f"{page.relative_to(output)}: absolute path {target}")
                        continue
                    mapped = map_base_path(path_part, base)
                    if mapped is None:
                        report.error(f"{page.relative_to(output)}: root-absolute path outside VitePress base {base}: {target}")
                        continue
                    candidate = (form_root / mapped).resolve()
                else:
                    if path_part.startswith(chr(92)) or re.match(r"^[A-Za-z]:", path_part):
                        report.error(f"{page.relative_to(output)}: absolute path {target}")
                        continue
                    candidate = (page.parent / path_part).resolve()
                try:
                    candidate.relative_to(form_root.resolve())
                except ValueError:
                    report.error(f"{page.relative_to(output)}: path escapes its form directory: {target}")
                    continue
                if candidate.is_dir():
                    candidate = candidate / "index.html"
                if not candidate.exists():
                    if route == "vitepress" and clean_urls and candidate.suffix == "":
                        alt = candidate.with_suffix(".html")
                        if alt.exists():
                            candidate = alt
                if not candidate.exists():
                    report.error(f"{page.relative_to(output)}: broken {name} target {target}")
    if route == "vitepress":
        if not vitepress_generator_found:
            report.warn("manifest says vitepress but no VitePress generator meta tag was found")
        if not sites:
            report.warn("VitePress route has no site mappings in the manifest")
    elif vitepress_generator_found:
        report.warn("VitePress generator meta tag found in static route output")
    report.info["html_route"] = route
    report.info["html_files"] = len(html_files)
    report.info["forms"] = forms


def validate_optional_blocks(output: Path, report: Report, manifest: dict[str, object] | None) -> None:
    if not manifest:
        return
    mode = manifest.get("output_mode")
    raw_forms = manifest.get("forms")
    forms = raw_forms if isinstance(raw_forms, list) else []
    for key in ("event_timeline", "person_cards", "chat_poster", "maxims"):
        block = manifest.get(key)
        if block is None:
            continue
        if not isinstance(block, dict):
            report.error(f"output_manifest.json: {key} must be an object")
            continue
        enabled = block.get("enabled")
        if enabled is False:
            continue
        if enabled is not True:
            report.error(f"output_manifest.json: {key}.enabled must be true or false")
            continue
        for field in ("md", "data"):
            if field not in block:
                continue
            value = block.get(field)
            if not is_safe_relative(value):
                report.error(f"output_manifest.json: {key}.{field} must be a safe relative path")
            elif not (output / str(value)).is_file():
                report.error(f"output_manifest.json: {key}.{field} does not exist: {value}")
        if key == "event_timeline":
            if block.get("schema_version") != "chat-analysis.event-timeline.v1":
                report.error("output_manifest.json: event_timeline.schema_version must be chat-analysis.event-timeline.v1")
        elif "md" not in block:
            report.warn(f"output_manifest.json: {key}.md is missing; checking by default paths only")
        if key == "maxims" and "data" not in block:
            report.warn("output_manifest.json: maxims.data is missing; checking by default paths only")
        pages = block.get("pages")
        if isinstance(pages, dict):
            for form, relative in pages.items():
                if form not in forms:
                    report.warn(f"output_manifest.json: {key}.pages[{form}] is not listed in forms")
                if not is_safe_relative(relative):
                    report.error(f"output_manifest.json: {key}.pages[{form}] must be a safe relative path")
                elif not (output / str(relative)).is_file():
                    report.error(f"output_manifest.json: {key}.pages[{form}] does not exist: {relative}")
        elif isinstance(mode, str) and mode in {"html", "all"}:
            report.warn(f"output_manifest.json: {key}.pages is missing; page checks skipped")
        if key == "event_timeline" and isinstance(mode, str) and mode in {"html", "all"}:
            for form in forms:
                copy_rel = f"html/{form}/more/event-timeline/events.json"
                if not (output / copy_rel).is_file():
                    report.error(f"output_manifest.json: event_timeline missing self-contained data copy: {copy_rel}")
    report.info["optional_blocks"] = [key for key in ("event_timeline", "person_cards", "chat_poster", "maxims") if isinstance(manifest.get(key), dict)]


def validate_output(output: Path, stage: str, allow_legacy: bool = False) -> Report:
    report = Report()
    if not output.is_dir():
        report.error(f"output directory not found: {output}")
        return report
    if stage in {"stats", "all"}:
        validate_stats(output / "chat_stats.json", report)
    if stage in {"reports", "all"}:
        validate_markdown(output, report)
    if stage == "all":
        manifest = validate_manifest(output, report, allow_legacy)
        validate_optional_blocks(output, report, manifest)
        validate_html(output, report, manifest)
        if manifest and manifest.get("html_route") == "vitepress":
            vp = manifest.get("vitepress")
            if isinstance(vp, dict) and isinstance(vp.get("sites"), list):
                validate_vitepress_trees(output, report, vp["sites"])
        if not (output / "README.ai.md").is_file():
            report.error("missing .output/README.ai.md")
        cache = output / ".cache"
        if cache.exists() and any(cache.iterdir()):
            report.warn(".output/.cache still contains files after cleanup")
        vite_cache = output / "vitepress" / "cache"
        if vite_cache.exists() and any(vite_cache.iterdir()):
            report.warn(".output/vitepress/cache still contains files after cleanup")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".output"))
    parser.add_argument("--stage", choices=("stats", "reports", "all"), default="all")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    parser.add_argument("--report", type=Path, help="write the result JSON to this path")
    parser.add_argument("--allow-legacy", action="store_true", help="allow outputs without output_manifest.json (legacy layout only)")
    args = parser.parse_args()
    report = validate_output(args.output.resolve(), args.stage, args.allow_legacy)
    payload = {"ok": not report.errors, "stage": args.stage, "errors": report.errors, "warnings": report.warnings, "info": report.info}
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"stage: {args.stage}; errors: {len(report.errors)}; warnings: {len(report.warnings)}")
        for item in report.errors:
            print(f"ERROR: {item}")
        for item in report.warnings:
            print(f"WARN: {item}")
        if not report.errors:
            print("OK: output checks passed")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
