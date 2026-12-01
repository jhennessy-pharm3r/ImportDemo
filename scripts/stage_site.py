#!/usr/bin/env python3
"""Stage the explicit static publication allowlist; no repository-root deployment."""
import argparse
import hashlib
import json
import pathlib
import shutil
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]

def build(root, destination):
    root = root.resolve()
    destination = destination.resolve()
    if destination == root or destination in root.parents or destination.exists():
        raise ValueError("Destination must be a new directory, outside source inputs")
    manifest = json.loads((root / "site-assets.json").read_text(encoding="utf-8"))
    paths = manifest["paths"]
    if len(paths) != len(set(paths)):
        raise ValueError("Duplicate publication path")
    required = {"index.html", "stago.html", "regulated-materials.html",
                "regulated-materials.js", "data/stago/historical/coverage.json"}
    if not required <= set(paths):
        raise ValueError("Missing mandatory site assets")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as work:
        staging = pathlib.Path(work) / "site"
        staging.mkdir()
        for name in paths:
            relative = pathlib.PurePosixPath(name)
            if (relative.is_absolute() or ".." in relative.parts or
                    any(part.startswith(".") for part in relative.parts) or
                    relative.parts[0] in {"scripts", "reports", "docs", "qa-regulated-materials"} or
                    (relative.suffix not in {".html", ".js", ".css", ".json", ".geojson"}
                     and name != "vendor/leaflet/LICENSE")):
                raise ValueError(f"Invalid publication path: {name}")
            source = root / relative
            if not source.is_file() or source.is_symlink() or not source.resolve().is_relative_to(root):
                raise ValueError(f"Missing or unsafe publication asset: {name}")
            target = staging / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            with source.open("rb") as a, target.open("rb") as b:
                matches = hashlib.file_digest(a, "sha256").digest() == hashlib.file_digest(b, "sha256").digest()
            if not matches:
                raise ValueError(f"Publication byte mismatch: {name}")
        staging.rename(destination)
    print(f"Staged {len(paths)} reviewed client assets; repository source and raw archives excluded")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=pathlib.Path, required=True)
    args = parser.parse_args()
    build(ROOT, args.output)
