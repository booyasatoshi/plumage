#!/usr/bin/env python3
"""Package the integration, complete artwork download and exact file inventory."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components/plumage"


def files(directory: Path):
    for path in sorted(directory.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            if path.is_symlink():
                raise ValueError(f"Archive input must not be a symlink: {path}")
            yield path


def add(package: zipfile.ZipFile, path: Path, name: str) -> None:
    # Stable timestamps and permissions make identical sources reproducible.
    info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16
    package.writestr(info, path.read_bytes(), compresslevel=9)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="Require the release tag to match the integration manifest")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    version = json.loads((COMPONENT / "manifest.json").read_text())["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?", version):
        raise ValueError("Manifest version must use semantic versioning")
    if args.tag and args.tag != f"v{version}":
        raise ValueError("Release tag does not match the integration manifest")
    args.output.mkdir(parents=True, exist_ok=True)
    component_files = list(files(COMPONENT))
    with zipfile.ZipFile(args.output / "plumage.zip", "w") as package:
        for path in component_files:
            add(package, path, path.relative_to(COMPONENT).as_posix())
    inventory = "".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(COMPONENT).as_posix()}\n"
        for path in component_files
    )
    (args.output / "component-files.sha256").write_text(inventory)
    art_files = [*files(ROOT / "assets"), *files(ROOT / "docs"), ROOT / "README.md", ROOT / "LICENSE"]
    art_files += [path for path in component_files if ("frontend" in path.relative_to(COMPONENT).parts
                  and path.suffix != ".js") or "brand" in path.relative_to(COMPONENT).parts]
    with zipfile.ZipFile(args.output / "plumage-artwork.zip", "w") as package:
        for path in sorted(set(art_files)):
            add(package, path, path.relative_to(ROOT).as_posix())
    names = ["plumage.zip", "plumage-artwork.zip", "component-files.sha256"]
    (args.output / "SHA256SUMS").write_text("".join(
        f"{hashlib.sha256((args.output / name).read_bytes()).hexdigest()}  {name}\n" for name in names
    ))
    print(json.dumps({"version": version, "component_files": len(component_files), "assets": names}))


if __name__ == "__main__":
    main()
