"""Validate the chat-analysis skill package without third-party dependencies."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ALLOWED_FIELDS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)\n]+)\)")
REFERENCE_DEF_RE = re.compile(r"^ {0,3}\[([^\]]+)\]:[ \t]*(?:<([^>\n]+)>|(\S+))", re.MULTILINE)
REFERENCE_USE_RE = re.compile(r"!?\[([^\]\n]+)\](?:\[([^\]\n]*)\])?")
FENCE_RE = re.compile(r"^\s*(```|~~~)")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def split_frontmatter(text: str) -> tuple[list[str], str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("SKILL.md must start with YAML frontmatter")
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        raise ValueError("frontmatter closing delimiter not found")
    return lines[1:end], "\n".join(lines[end + 1 :])


def parse_scalar(raw: str) -> str:
    value = raw.strip()
    if value.startswith('"') and value.endswith('"'):
        parsed = json.loads(value)
        if not isinstance(parsed, str):
            raise ValueError("expected string scalar")
        return parsed
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def parse_frontmatter(lines: list[str]) -> tuple[dict[str, object], dict[str, str]]:
    top: dict[str, object] = {}
    metadata: dict[str, str] = {}
    in_metadata = False
    for raw_line in lines:
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        if raw_line.startswith((" ", "\t")):
            if not in_metadata:
                raise ValueError("indented field outside metadata")
            key, sep, value = raw_line.strip().partition(":")
            if not sep or not key.strip():
                raise ValueError("invalid metadata entry")
            metadata[key.strip()] = parse_scalar(value)
            continue
        key, sep, value = raw_line.partition(":")
        if not sep or not key.strip():
            raise ValueError("invalid frontmatter entry")
        key = key.strip()
        if key in top:
            raise ValueError(f"duplicate frontmatter field: {key}")
        if key == "metadata":
            if value.strip():
                raise ValueError("metadata must be a nested mapping")
            top[key] = metadata
            in_metadata = True
        else:
            top[key] = parse_scalar(value)
            in_metadata = False
    return top, metadata


def strip_fences(text: str) -> str:
    kept: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if FENCE_RE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            kept.append(line)
    return "\n".join(kept)


def _normalize_label(label: str) -> str:
    return re.sub(r"\s+", " ", label.strip()).lower()


def _inline_destination(raw: str) -> str:
    target = raw.strip()
    if target.startswith("<"):
        end = target.find(">")
        return target[1:end].strip() if end != -1 else target[1:].strip()
    return target.split(None, 1)[0] if target else ""


def _slugify_heading(text: str) -> str:
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    return re.sub(r"\s+", "-", text.strip())


def markdown_anchors(text: str) -> set[str]:
    cleaned = strip_fences(text)
    cleaned = re.sub(r"<!--.*?-->", "", cleaned, flags=re.DOTALL)
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    for line in cleaned.splitlines():
        match = re.match(r"^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$", line)
        if not match:
            continue
        heading = match.group(1).strip()
        explicit = re.search(r"\s*\{#([A-Za-z0-9_.:-]+)\}\s*$", heading)
        if explicit:
            anchors.add(explicit.group(1))
            heading = heading[:explicit.start()]
        slug = _slugify_heading(heading)
        if not slug:
            continue
        occurrence = counts.get(slug, 0)
        anchors.add(slug if occurrence == 0 else f"{slug}-{occurrence}")
        counts[slug] = occurrence + 1
    for match in re.finditer(r"<[A-Za-z][^>]*?\b(?:id|name)\s*=\s*([\"'])(.*?)\1", cleaned, re.IGNORECASE | re.DOTALL):
        anchors.add(match.group(2))
    return anchors


def _path_has_symlink(root: Path, candidate: Path) -> bool:
    try:
        relative = Path(os.path.normpath(str(candidate))).relative_to(root)
    except ValueError:
        return False
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            return True
    return False


def _anchor_error(target: Path, fragment: str, root: Path, cache: dict[Path, set[str]]) -> str | None:
    if not fragment:
        return None
    if target not in cache:
        cache[target] = markdown_anchors(read_text(target))
    if fragment in cache[target]:
        return None
    try:
        display = target.relative_to(root).as_posix()
    except ValueError:
        display = str(target)
    return f"missing link anchor #{fragment} in {display}"


def _link_target_error(target: str, md: Path, root: Path, cache: dict[Path, set[str]]) -> str | None:
    raw = target.strip()
    if raw.startswith("<") and raw.endswith(">"):
        raw = raw[1:-1].strip()
    if not raw:
        return None
    if raw.startswith("#"):
        return _anchor_error(md, unquote(raw[1:]), root, cache)
    if raw.startswith(("/", "\\")):
        return f"absolute path is not allowed: {target!r}"
    if re.match(r"^[A-Za-z]:", raw):
        return f"drive-qualified path is not allowed: {target!r}"
    parsed = urlparse(raw)
    scheme = parsed.scheme.lower()
    if scheme in {"http", "https", "mailto"}:
        return None
    if scheme:
        return f"unsupported link scheme {scheme}"
    raw_path = parsed.path
    if "\\" in raw_path:
        return f"backslash path segments are not allowed: {target!r}"
    decoded_path = unquote(raw_path)
    if "\\" in decoded_path or "\x00" in decoded_path:
        return f"unsafe path characters in link: {target!r}"
    if decoded_path.startswith("/") or re.match(r"^[A-Za-z]:", decoded_path):
        return f"absolute path is not allowed: {target!r}"
    fragment = unquote(parsed.fragment)
    if not decoded_path:
        return _anchor_error(md, fragment, root, cache)
    candidate_raw = md.parent / decoded_path
    if _path_has_symlink(root, candidate_raw):
        return f"link target uses a symbolic link: {target!r}"
    candidate = candidate_raw.resolve()
    if not candidate.is_relative_to(root):
        return f"link target escapes the skill directory: {target!r}"
    if not candidate.exists():
        return f"missing link target {target!r}"
    if fragment and candidate.suffix.lower() == ".md":
        return _anchor_error(candidate, fragment, root, cache)
    return None


def local_link_errors(skill_dir: Path) -> list[str]:
    errors: list[str] = []
    root = skill_dir.resolve()
    anchors: dict[Path, set[str]] = {}
    for md in sorted(root.rglob("*.md")):
        label = md.relative_to(root).as_posix()
        text = strip_fences(read_text(md))
        text = re.sub(r"`[^`\n]*`", "", text)
        definitions: dict[str, str] = {}

        def collect_definition(match: re.Match[str]) -> str:
            name = _normalize_label(match.group(1))
            destination = (match.group(2) or match.group(3) or "").strip()
            if name in definitions and definitions[name] != destination:
                errors.append(f"{label}: duplicate reference definition [{match.group(1)}] with different target")
            definitions[name] = destination
            return " " * len(match.group(0))

        without_definitions = REFERENCE_DEF_RE.sub(collect_definition, text)
        for match in LINK_RE.finditer(without_definitions):
            destination = _inline_destination(match.group(1))
            issue = _link_target_error(destination, md, root, anchors) if destination else None
            if issue:
                errors.append(f"{label}: {issue}")
        for name, destination in definitions.items():
            if destination:
                issue = _link_target_error(destination, md, root, anchors)
                if issue:
                    errors.append(f"{label}: reference definition [{name}]: {issue}")
        without_inline = LINK_RE.sub(lambda match: " " * len(match.group(0)), without_definitions)
        for match in REFERENCE_USE_RE.finditer(without_inline):
            text_label = match.group(1)
            bracket = match.group(2)
            if bracket is None:
                name = _normalize_label(text_label)
                if name not in definitions:
                    continue
            else:
                name = _normalize_label(bracket if bracket.strip() else text_label)
                if name not in definitions:
                    continue
    return errors


def emoji_count(text: str) -> int:
    return sum(1 for ch in text if ord(ch) >= 0x1F000 or ch in "\u2600\u2601\u2602\u2603\u2604\u2605\u2606\u260E\u2610\u2611\u2612\u2615\u2618\u261D\u2620\u2622\u2623\u2626\u262A\u262E\u262F\u2638\u2639\u263A\u2640\u2642\u2648\u2653\u2660\u2663\u2665\u2666\u2668\u267B\u267F\u2692\u2693\u2694\u2695\u2696\u2697\u2699\u269B\u269C\u26A0\u26A1\u26AA\u26AB\u26BD\u26BE\u26C4\u26C5\u26CE\u26D4\u26EA\u26F2\u26F3\u26F5\u26FA\u26FD\u2702\u2705\u2708\u2709\u270A\u270B\u270C\u270D\u270F\u2712\u2714\u2716\u271D\u2721\u2728\u2733\u2734\u2744\u2747\u274C\u274E\u2753\u2754\u2755\u2757\u2763\u2764\u2795\u2796\u2797\u27A1\u27B0\u27BF\u2934\u2935\u2B05\u2B06\u2B07\u2B1B\u2B1C\u2B50\u2B55\u3030\u303D\u3297\u3299")


def validate(skill_dir: Path) -> tuple[list[str], list[str], dict[str, object]]:
    errors: list[str] = []
    warnings: list[str] = []
    info: dict[str, object] = {}
    skill_dir = skill_dir.resolve()
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return ["SKILL.md not found"], warnings, info
    text = read_text(skill_md)
    try:
        fm_lines, body = split_frontmatter(text)
        top, metadata = parse_frontmatter(fm_lines)
    except (ValueError, json.JSONDecodeError) as exc:
        return [f"frontmatter: {exc}"], warnings, info
    for key in top:
        if key not in ALLOWED_FIELDS:
            errors.append(f"frontmatter: unsupported field {key!r} for the open Agent Skills format")
    name = top.get("name")
    description = top.get("description")
    if not isinstance(name, str) or not name:
        errors.append("frontmatter: name is required")
    else:
        if not NAME_RE.match(name) or len(name) > 64:
            errors.append("frontmatter: name must use lowercase letters, digits and single hyphens; max 64 chars")
        if name != skill_dir.name:
            errors.append(f"frontmatter: name {name!r} must match directory {skill_dir.name!r}")
    if not isinstance(description, str) or not description.strip():
        errors.append("frontmatter: description is required")
    elif len(description) > 1024:
        errors.append(f"frontmatter: description is {len(description)} chars; limit is 1024")
    compatibility = top.get("compatibility")
    if compatibility is not None and (not isinstance(compatibility, str) or len(compatibility) > 500):
        errors.append("frontmatter: compatibility must be a string of at most 500 chars")
    for key, value in metadata.items():
        if not isinstance(value, str):
            errors.append(f"metadata.{key}: value must be a string")
    body_lines = len(body.splitlines())
    info.update({"name": name, "skill_dir": skill_dir.name, "body_lines": body_lines, "body_chars": len(body)})
    if body_lines > 500:
        warnings.append(f"SKILL.md body has {body_lines} lines; recommended under 500")
    if len(body) > 16000:
        warnings.append(f"SKILL.md body has {len(body)} chars; keep progressive disclosure in mind")
    errors.extend(local_link_errors(skill_dir))
    emoji_total = 0
    for md in sorted(skill_dir.rglob("*.md")):
        count = emoji_count(read_text(md))
        if count:
            emoji_total += count
            warnings.append(f"{md.relative_to(skill_dir)}: {count} emoji-like characters")
    info["emoji_like_chars"] = emoji_total
    for required in ("references", "examples"):
        if not (skill_dir / required).exists():
            warnings.append(f"optional directory missing: {required}")
    return errors, warnings, info


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill-dir", type=Path, default=Path(__file__).resolve().parents[1] / "chat-analysis")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args()
    errors, warnings, info = validate(args.skill_dir.resolve())
    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings, "info": info}, ensure_ascii=False, indent=2))
    else:
        print(f"skill: {args.skill_dir.resolve().name}")
        print(f"errors: {len(errors)}; warnings: {len(warnings)}")
        for item in errors:
            print(f"ERROR: {item}")
        for item in warnings:
            print(f"WARN: {item}")
        if not errors:
            print("OK: package structure and portable frontmatter are valid")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
