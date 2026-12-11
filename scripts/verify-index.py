#!/usr/bin/env python3
"""Inspect the deployed public index and OpenPGP signature payloads."""
import base64
import configparser
import json
import pathlib
import subprocess
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = "https://arran4.github.io/flatpak-repo"
FINGERPRINT = "8DEAA620CE2A35D7A60A97FCA9FACDE4DA975CD0"

def get(path):
    with urllib.request.urlopen(BASE + "/" + path, timeout=30) as response:
        print(response.status, path, flush=True)
        return response.read()

def gpg(home, *args, **kwargs):
    return subprocess.run(["gpg", "--homedir", home, "--batch", *args], check=True, **kwargs)

def main():
    with tempfile.TemporaryDirectory() as home:
        config = configparser.ConfigParser(interpolation=None)
        config.read_string(get("arran4-flatpak.flatpakrepo").decode())
        repo = config["Flatpak Repo"]
        assert repo["SignatureLookaside"].rstrip("/") == BASE + "/sigs"
        key = base64.b64decode(repo["GPGKey"], validate=True)
        gpg(home, "--import", input=key)
        keys = gpg(home, "--with-colons", "--list-keys", capture_output=True).stdout.decode()
        assert FINGERPRINT in keys, "Wrong descriptor key"
        index = json.loads(get("index/static"))
        errors = []
        expected = {f"app/{a['id']}/x86_64/{a['branch']}": a for a in json.loads(Path("aetherpak.yaml").read_text())["apps"] if "x86_64" in a["arches"]}
        seen = set()
        for package in index["Results"]:
            for image in package["Images"]:
                ref = image["Labels"].get("org.flatpak.ref", "")
                if not ref.startswith("app/"):
                    continue
                seen.add(ref)
                digest = image["Digest"]
                print("Ref:", ref, "Digest:", digest, "Labels:", sorted(image["Labels"]), flush=True)
                try:
                    sig = get("sigs/" + package["Name"] + "@" + digest.replace(":", "=", 1) + "/signature-1")
                    verified = gpg(home, "--status-fd", "2", "--decrypt", input=sig, capture_output=True)
                    assert any(line.startswith(b"[GNUPG:] VALIDSIG " + FINGERPRINT.encode("ascii") + b" ") for line in verified.stderr.splitlines()), "Missing valid signature from pinned key"
                    payload = json.loads(verified.stdout)
                    print("Verified signature payload:", json.dumps(payload), flush=True)
                    critical = payload["critical"]
                    assert critical["type"] == "atomic container signature"
                    assert critical["image"]["docker-manifest-digest"] == digest
                    identity = critical["identity"]["docker-reference"]
                    assert identity.split(":")[0] == "ghcr.io/" + package["Name"], "Wrong identity"
                except (Exception, AssertionError) as exc:
                    print("Signature failure:", repr(exc), flush=True)
                    if isinstance(exc, subprocess.CalledProcessError):
                        print(exc.stderr.decode(errors="replace"), flush=True)
                    errors.append(ref + " signature")
                try:
                    xml = image["Labels"].get("org.freedesktop.appstream.appdata", "")
                    print("AppStream XML:", xml[:5000], flush=True)
                    assert xml, "Missing OCI AppStream label"
                    releases = [e for e in ET.fromstring(xml).iter("release") if e.attrib.get("version")]
                    assert releases, "No release versions in OCI label"
                    assert all(e.attrib.get("timestamp") or e.attrib.get("date") for e in releases), "AppStream release is missing date or timestamp"
                    versions = [e.attrib["version"] for e in releases]
                    print("Release versions:", versions, flush=True)
                    if ref in expected and expected[ref].get("manifest"):
                        manifest = json.loads(Path(expected[ref]["manifest"]).read_text())
                        declared = [rel.attrib["version"] for module in manifest.get("modules", []) for source in module.get("sources", []) if source.get("type") == "inline" and source.get("dest-filename", "").endswith(".metainfo.xml") for rel in ET.fromstring(source["contents"]).iter("release") if rel.attrib.get("version")]
                        if declared:
                            assert versions[0] == declared[0], f"Expected version {declared[0]}, got {versions[0]}"
                except (Exception, AssertionError) as exc:
                    print("Metadata failure:", repr(exc), flush=True)
                    errors.append(ref + " version")
        errors.extend("Missing ref: " + ref for ref in sorted(expected.keys() - seen))
        if errors:
            raise SystemExit("Failed: " + ", ".join(errors))

if __name__ == "__main__":
    main()
