#!/usr/bin/env python3
"""Prepare a pinned Flatpak manifest from an existing Linux desktop release."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
import tempfile
import urllib.parse
import zipfile
import xml.etree.ElementTree as ET

REPO = "arran4/flutter_google_datastore"
APP = "com.arran4.flutter.googledatastoreui.flutter_google_datastore"
BINARY = "flutter_google_datastore"
RUNTIME = "org.gnome.Platform"
VERSION = "50"

def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)

def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")

def prepare(output):
    release = json.loads(gh("api", f"repos/{REPO}/releases/latest"))
    tag = release["tag_name"]
    candidates = [
        a for a in release["assets"]
        if re.search(r"linux.*\.zip$", a["name"], re.I)
        and not re.search(r"aarch64|arm64|armv7|riscv", a["name"], re.I)
    ]
    if len(candidates) != 1:
        raise SystemExit(f"Expected one x86_64 Linux zip in {tag}; assets: " +
                         ", ".join(a["name"] for a in release["assets"]))
    asset = candidates[0]
    name = asset["name"]
    if not re.fullmatch(r"[A-Za-z0-9_.+-]+", name):
        raise SystemExit("Unexpected asset name")
    with tempfile.TemporaryDirectory() as temp:
        archive = Path(temp) / name
        subprocess.run(["gh", "release", "download", tag, "--repo", REPO,
                        "--pattern", name, "--dir", temp], check=True)
        with archive.open("rb") as stream:
            sha = hashlib.file_digest(stream, "sha256").hexdigest()
        if asset.get("digest") and asset["digest"] != "sha256:" + sha:
            raise SystemExit("GitHub asset digest mismatch")
        with zipfile.ZipFile(archive) as zipped:
            files = {PurePosixPath(n) for n in zipped.namelist()}
            binaries = [p for p in files if p.name == BINARY and
                        p.parent / "lib/libflutter_linux_gtk.so" in files and
                        p.parent / "data/icudtl.dat" in files]
            if len(binaries) != 1:
                raise SystemExit("Could not identify a complete Flutter Linux bundle")
            binary = binaries[0]
            if binary.is_absolute() or ".." in binary.parts:
                raise SystemExit("Unsafe archive path")
            with zipped.open(str(binary)) as stream:
                elf = stream.read(20)
            if elf[:4] != b"\x7fELF" or elf[4:6] != b"\x02\x01" or int.from_bytes(elf[18:20], "little") != 62:
                raise SystemExit("Expected an x86_64 ELF executable")
            icon = binary.parent / "data/flutter_assets/assets/logo.png"
            if icon not in files:
                raise SystemExit("Flutter application logo is missing")
            with zipped.open(str(icon)) as stream:
                png = stream.read(24)
            if png[:8] != b"\x89PNG\r\n\x1a\n":
                raise SystemExit("Unexpected logo format")
            width, height = (int.from_bytes(png[16:20], "big"), int.from_bytes(png[20:24], "big"))
            if width != height or width not in (64, 128, 256, 512, 1024):
                raise SystemExit(f"Unsupported icon size: {width}x{height}")
    url = "https://github.com/" + REPO + "/releases/download/" + urllib.parse.quote(tag, safe="") + "/" + urllib.parse.quote(name, safe="")
    desktop = f"[Desktop Entry]\nType=Application\nName=Flutter Google Datastore\nComment=Browse and edit Google Cloud Datastore\nExec={BINARY}\nIcon={APP}\nTerminal=false\nCategories=Development;Utility;\n"
    component = ET.Element("component", type="desktop-application")
    for key, value in [("id", APP), ("name", "Flutter Google Datastore"), ("summary", "Browse and edit Google Cloud Datastore"), ("metadata_license", "CC0-1.0"), ("project_license", "AGPL-3.0-only")]:
        ET.SubElement(component, key).text = value
    ET.SubElement(ET.SubElement(component, "description"), "p").text = "Explore entities, namespaces and kinds in a Google Cloud Datastore or local emulator."
    ET.SubElement(component, "launchable", type="desktop-id").text = APP + ".desktop"
    ET.SubElement(component, "url", type="homepage").text = "https://github.com/" + REPO
    ET.SubElement(ET.SubElement(component, "releases"), "release", version=tag.lstrip("v"), date=release["published_at"][:10])
    ET.SubElement(component, "content_rating", type="oars-1.1")
    metainfo = ET.tostring(component, encoding="unicode")
    # Keep the engine, resources and plugins adjacent to the executable.
    root = shlex.quote("release/" + str(binary.parent))
    manifest = {
        "app-id": APP, "runtime": RUNTIME, "runtime-version": VERSION,
        "sdk": "org.gnome.Sdk", "command": BINARY,
        "finish-args": ["--share=ipc", "--share=network", "--socket=wayland",
                        "--socket=fallback-x11", "--device=dri"],
        "modules": [{
            "name": BINARY, "buildsystem": "simple",
            "build-commands": [
                "install -d /app/lib/flutter_google_datastore /app/bin",
                f"cp -a {root}/. /app/lib/flutter_google_datastore/",
                f"chmod 755 /app/lib/flutter_google_datastore/{BINARY}",
                f"install -Dm755 launch.sh /app/bin/{BINARY}",
                f"install -Dm644 {APP}.desktop /app/share/applications/{APP}.desktop",
                f"install -Dm644 {APP}.metainfo.xml /app/share/metainfo/{APP}.metainfo.xml",
                f"install -Dm644 {shlex.quote('release/' + str(icon))} /app/share/icons/hicolor/{width}x{height}/apps/{APP}.png",
            ],
            "sources": [
                {"type": "archive", "url": url, "sha256": sha, "strip-components": 0, "dest": "release"},
                {"type": "script", "dest-filename": "launch.sh", "commands": [f'exec /app/lib/flutter_google_datastore/{BINARY} "$@"']},
                {"type": "inline", "dest-filename": APP + ".desktop", "contents": desktop},
                {"type": "inline", "dest-filename": APP + ".metainfo.xml", "contents": metainfo},
            ],
        }],
    }
    manifest_path = f"manifests/{APP}.json"
    config = json.loads(Path("aetherpak.yaml").read_text())
    apps = config.setdefault("apps", [])
    if any(a["id"] == APP for a in apps):
        raise SystemExit("Pilot already exists; do not overwrite it")
    apps.append({"id": APP, "branch": "stable", "manifest": manifest_path,
                 "runtime": RUNTIME + "//" + VERSION, "arches": ["x86_64"]})
    write_json(output / manifest_path, manifest)
    write_json(output / "aetherpak.yaml", config)
    print(f"Prepared {APP} from {tag}, {name}, SHA256 {sha}")

if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
