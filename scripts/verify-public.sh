#!/usr/bin/env bash
set -euo pipefail
base=https://arran4.github.io/flatpak-repo
remote=arran4-test
export HOME="$(mktemp -d)"
export XDG_DATA_HOME="$HOME/.local/share"
export XDG_CACHE_HOME="$HOME/.cache"
export XDG_CONFIG_HOME="$HOME/.config"
trap 'rm -rf "$HOME"' EXIT
flatpak --version
flatpak remote-add --help | grep -- --signature-lookaside
curl --retry 5 --retry-all-errors -fsSL "$base/arran4-flatpak.flatpakrepo" -o "$HOME/remote.flatpakrepo"
curl --retry 5 --retry-all-errors -fsSL "$base/sigs/key.asc" -o "$HOME/key.asc"
gpg --batch --with-colons --show-keys "$HOME/key.asc" | grep -F 'fpr:::::::::8DEAA620CE2A35D7A60A97FCA9FACDE4DA975CD0:'
flatpak remote-add --user "$remote" "$HOME/remote.flatpakrepo"
python3 - <<'PY'
import configparser, os
from pathlib import Path
c = configparser.ConfigParser(interpolation=None)
assert c.read(Path(os.environ["XDG_DATA_HOME"]) / "flatpak/repo/config")
r = c['remote "arran4-test"']
keyring = Path(os.environ["XDG_DATA_HOME"]) / "flatpak/repo/arran4-test.trustedkeys.gpg"
assert keyring.is_file() and keyring.stat().st_size, "missing OCI trusted keyring"
assert r["xa.signature-lookaside"].rstrip("/") == "https://arran4.github.io/flatpak-repo/sigs"
PY
gpg --batch --with-colons --show-keys "$XDG_DATA_HOME/flatpak/repo/$remote.trustedkeys.gpg" | grep -F 'fpr:::::::::8DEAA620CE2A35D7A60A97FCA9FACDE4DA975CD0:'
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak update --user --appstream "$remote"
flatpak remote-ls --user --app --columns=application,version,branch "$remote"
# Run both installs even if metadata is missing; report both classes of failure.
failed=0
while read -r id branch; do
  if ! flatpak install -v --user --noninteractive "$remote" "$id//$branch"; then
    failed=1
    continue
  fi
  flatpak info --user "$id//$branch"
done < <(python3 -c 'import json; print("\n".join(a["id"]+" "+a["branch"] for a in json.load(open("/src/aetherpak.yaml"))["apps"] if "x86_64" in a["arches"]))')
flatpak remote-ls --user --app --columns=application,version,branch "$remote" > "$HOME/versions"
python3 - "$HOME/versions" <<'PY' || failed=1
import json, sys
from pathlib import Path
rows = Path(sys.argv[1]).read_text().splitlines()
for app in json.load(open("/src/aetherpak.yaml"))["apps"]:
    if "x86_64" not in app["arches"]:
        continue
    match = [row.split("\t") for row in rows if row.split("\t")[0] == app["id"]]
    assert any(len(row) == 3 and row[1].strip() and row[2] == app["branch"] for row in match), f"Missing version: {app['id']}"
PY
exit "$failed"
