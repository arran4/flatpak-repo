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
        for package in index["Results"]:
            for image in package["Images"]:
                ref = image["Labels"].get("org.flatpak.ref", "")
                if not ref.startswith("app/"):
                    continue
                digest = image["Digest"]
                print("Ref:", ref, "Digest:", digest, "Labels:", sorted(image["Labels"]), flush=True)
                try:
                    sig = get("sigs/" + package["Name"] + "@" + digest.replace(":", "=", 1) + "/signature-1")
                    payload = json.loads(gpg(home, "--decrypt", input=sig, capture_output=True).stdout)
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
                    versions = [e.attrib["version"] for e in ET.fromstring(xml).iter("release") if e.attrib.get("version")]
                    assert versions, "No release versions in OCI label"
                    print("Release versions:", versions, flush=True)
                except (Exception, AssertionError) as exc:
                    print("Metadata failure:", repr(exc), flush=True)
                    errors.append(ref + " version")
        if errors:
            raise SystemExit("Failed: " + ", ".join(errors))

if __name__ == "__main__":
    main()
