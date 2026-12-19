from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path, PurePosixPath

SKILL_DIRECTORY = "chat-analysis"
REQUIRED_ENTRY = f"{SKILL_DIRECTORY}/SKILL.md"
MAX_ASSET_NAME_BYTES = 255


def build_asset_name(tag_name: str) -> str:
    if not tag_name or tag_name in {".", ".."}:
        raise ValueError("release tag_name is empty or not a valid file name")
    if any(char in "/\\" or ord(char) < 32 or ord(char) == 127 for char in tag_name):
        raise ValueError("release tag_name contains characters that cannot be used in an asset file name")
    asset_name = f"{SKILL_DIRECTORY}-{tag_name}.zip"
    if len(asset_name.encode("utf-8")) > MAX_ASSET_NAME_BYTES:
        raise ValueError(f"asset file name exceeds {MAX_ASSET_NAME_BYTES} bytes")
    return asset_name


def collect_skill_files(source: Path) -> list[tuple[Path, str]]:
    if source.name != SKILL_DIRECTORY or not source.is_dir():
        raise ValueError(f"source must be the {SKILL_DIRECTORY}/ directory")
    if not (source / "SKILL.md").is_file():
        raise ValueError(f"missing required entry: {REQUIRED_ENTRY}")
    files: list[tuple[Path, str]] = []
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"symbolic links are not supported: {path.as_posix()}")
        if path.is_file():
            relative = path.relative_to(source).as_posix()
            files.append((path, f"{SKILL_DIRECTORY}/{relative}"))
    if not files:
        raise ValueError(f"no files found in {source.as_posix()}")
    return files


def verify_archive(output_path: Path, expected_names: set[str]) -> None:
    with zipfile.ZipFile(output_path) as archive:
        corrupt_member = archive.testzip()
        if corrupt_member is not None:
            raise ValueError(f"CRC check failed for archive member: {corrupt_member}")
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("archive contains duplicate entries")
        if set(names) != expected_names:
            raise ValueError("archive entries do not match the skill source files")
        for name in names:
            path = PurePosixPath(name)
            if "\\" in name or path.is_absolute() or ".." in path.parts:
                raise ValueError(f"unsafe archive entry: {name}")
            if not name.startswith(f"{SKILL_DIRECTORY}/"):
                raise ValueError(f"archive entry is outside the skill directory: {name}")
        if REQUIRED_ENTRY not in names:
            raise ValueError(f"archive is missing {REQUIRED_ENTRY}")


def package_skill(source: Path, output_dir: Path, tag_name: str, license_path: Path | None = None) -> Path:
    """Build the release archive; copy a repository license into the archive when given."""
    source = source.resolve()
    output_dir = output_dir.resolve()
    if output_dir == source or output_dir.is_relative_to(source):
        raise ValueError("output directory must be outside the skill directory")
    asset_name = build_asset_name(tag_name)
    files = collect_skill_files(source)
    if license_path is not None:
        license_path = license_path.resolve()
        if not license_path.is_file():
            raise ValueError(f"missing license file: {license_path.as_posix()}")
        license_arcname = f"{SKILL_DIRECTORY}/LICENSE"
        if any(arcname == license_arcname for _, arcname in files):
            raise ValueError(f"archive already contains {license_arcname}; do not add a second copy")
        files.append((license_path, license_arcname))
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / asset_name
    if output_path.exists() and output_path.is_dir():
        raise ValueError(f"output path is a directory: {output_path}")
    output_path.unlink(missing_ok=True)
    try:
        with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path, arcname in files:
                archive.write(path, arcname)
        verify_archive(output_path, {arcname for _, arcname in files})
    except Exception:
        output_path.unlink(missing_ok=True)
        raise
    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Package the chat-analysis skill directory for a GitHub release.")
    parser.add_argument("--tag-name", required=True, help="GitHub release tag_name used verbatim in the asset filename")
    parser.add_argument("--source", type=Path, default=Path(SKILL_DIRECTORY))
    parser.add_argument("--output-dir", type=Path, default=Path("release"))
    parser.add_argument("--license", type=Path, default=None, help="license file to copy into the archive as chat-analysis/LICENSE (release CI passes LICENSE)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        output_path = package_skill(args.source, args.output_dir, args.tag_name, args.license)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"created {output_path.as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
