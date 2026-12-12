#!/usr/bin/env python3
"""Check generated candidate paths and prepare only data for a read-only native build."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--prepare", type=Path)
    args = parser.parse_args()
    candidate = args.candidate
    if not candidate.is_dir() or candidate.is_symlink():
        raise SystemExit("Candidate must be a directory")
    paths = {}
    for p in candidate.rglob("*"):
        if p.is_symlink():
            raise SystemExit(f"Candidate symlink: {p}")
        if p.is_dir():
            continue
        rel = p.relative_to(candidate).as_posix()
        if not p.is_file() or not re.fullmatch(r"(aetherpak\.yaml|flatpak/apps/[A-Za-z0-9_.+-]+\.json|manifests/[A-Za-z0-9_.+-]+\.json)", rel):
            raise SystemExit(f"Disallowed candidate path: {rel}")
        dest = Path(rel)
        if any(q.is_symlink() for q in (dest, *dest.parents)):
            raise SystemExit(f"Destination symlink: {rel}")
        paths[rel] = p

    changed = any(not Path(rel).is_file() or p.read_bytes() != Path(rel).read_bytes()
                  for rel, p in paths.items())
    if args.check:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(f"changed={str(changed).lower()}\n")
        return

    # Prepare only the catalogue and manifests, not the source checkout or
    # credentials. Validate all apps, including unchanged ones, before commit.
    def source(rel):
        return paths.get(rel, Path(rel))

    config = json.loads(source("aetherpak.yaml").read_text())
    if not isinstance(config.get("apps"), list) or not config["apps"]:
        raise SystemExit("Empty or invalid catalogue")
    work = args.prepare
    work.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(source("aetherpak.yaml"), work / "aetherpak.yaml")
    (work / "manifests").mkdir()
    ids = set()
    for app in config["apps"]:
        app_id = app["id"]
        branch = app["branch"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+", app_id) or not re.fullmatch(r"[A-Za-z0-9_.-]+", branch) or branch in (".", ".."):
            raise SystemExit("Invalid application identity")
        if app_id in ids:
            raise SystemExit("Duplicate app ID")
        ids.add(app_id)
        rel = f"manifests/{app_id}.json"
        # The automatic gate is intentionally restricted to the current native
        # x86_64 manifest-based catalogue. Other types fall back to review.
        if app.get("manifest") != rel or app.get("arches") != ["x86_64"] or app.get("bundles"):
            raise SystemExit(f"Manual validation required for {app_id}")
        manifest = json.loads(source(rel).read_text())
        if manifest.get("app-id") != app_id:
            raise SystemExit(f"Manifest identity mismatch for {app_id}")
        if app.get("runtime") != f"{manifest.get('runtime')}//{manifest.get('runtime-version')}":
            raise SystemExit(f"Runtime mismatch for {app_id}")
        shutil.copyfile(source(rel), work / rel)


if __name__ == "__main__":
    main()
