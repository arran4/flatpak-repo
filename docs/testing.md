# Testing the published Flatpak repository

Test on a clean x86_64 Linux user account or disposable VM, preferably without registry credentials. All installation commands below use the per-user installation. If any of the applications is already installed, use a separate test account rather than replacing it or changing its origin. Signed OCI remote verification requires Flatpak 1.17.1 or later; do not disable signature checks.

## 1. Check the client and deployed metadata

```sh
flatpak --version
flatpak remote-add --help | grep -- --signature-lookaside
uname -m

base=https://arran4.github.io/flatpak-repo
remote=arran4-test
cli=io.github.arran4.PullPackager
gui=com.arran4.flutter.googledatastoreui.flutter_google_datastore
mlocate=com.arran4.mlocate_explorer.mlocate_explorer
lemmy=com.arran4.lemmy.notification.lemmy_notify
curl -fsSL "$base/arran4-flatpak.flatpakrepo" | grep -E '^(Title|Url|SignatureLookaside)='
curl -fsSL "$base/sigs/key.asc" | gpg --show-keys --with-fingerprint
curl -fsSL "$base/index/static" | python3 -m json.tool >/dev/null
```

Compare the public key fingerprint with the [getting started guide](getting-started.md). The descriptor must have a GPGKey and SignatureLookaside; its URL must be the OCI Pages endpoint. If signature-lookaside is unavailable, upgrade the client before continuing.

## 2. Add the remote and list refs

```sh
flatpak remotes --user --show-details
flatpak list --app
flatpak remote-add --user "$remote" "$base/arran4-flatpak.flatpakrepo"
flatpak remotes --user --show-details
flatpak remote-ls --user --app --columns=ref "$remote"
```

Use a fresh remote name; do not use --if-not-exists to conceal an old unsigned configuration. Check that the remote is OCI and not marked no-gpg-verify. Check the signature settings without changing them:

```sh
python3 - <<'PY'
import configparser, os
from pathlib import Path
p = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))) / "flatpak/repo/config"
c = configparser.ConfigParser(interpolation=None)
assert c.read(p), "Flatpak repo config not found"
r = c['remote "arran4-test"']
keyring = p.parent / "arran4-test.trustedkeys.gpg"
assert keyring.is_file() and keyring.stat().st_size, "Missing OCI trusted keyring"
assert r["xa.signature-lookaside"].rstrip("/") == "https://arran4.github.io/flatpak-repo/sigs"
print("OCI signature configuration verified")
PY
```

The current x86_64 catalogue contains Pull Packager/master, Flutter Google Datastore/stable, mlocate Explorer/stable and Lemmy Notify/stable. Check `aetherpak.yaml` for the current configured application refs. Debug extensions are not separate applications.

## 3. Install and run

```sh
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user "$remote" "$cli//master"
flatpak info --user "$cli//master"
flatpak run --user --branch=master "$cli" help
flatpak run --user --branch=master --command=gh "$cli" --version
flatpak run --user --branch=master "$cli" hydrate config --kind producer

flatpak install --user "$remote" "$gui//stable"
flatpak info --user "$gui//stable"
flatpak run --user --branch=stable "$gui"

flatpak install --user "$remote" "$mlocate//stable"
flatpak info --user "$mlocate//stable"
flatpak run --user --branch=stable "$mlocate"

flatpak install --user "$remote" "$lemmy//stable"
flatpak info --user "$lemmy//stable"
flatpak run --user --branch=stable "$lemmy"
```

Expect all installations to succeed without GHCR credentials, the CLI help and configuration to print, and each GUI to open. Inspect menus, desktop launchers/icons and restart persistence. For mlocate Explorer, select an accessible test database and run a search. For Lemmy Notify, test tray and notification behavior with a disposable account or instance if available. For Datastore, inspect the file picker. Test an emulator or a disposable Cloud project only; real Google Cloud authentication is not covered by the initial GUI smoke test. Verify that the app does not need unrestricted filesystem access.

## 4. Update baseline

```sh
flatpak info --user --show-commit "$cli//master"
flatpak info --user --show-commit "$gui//stable"
flatpak info --user --show-commit "$mlocate//stable"
flatpak info --user --show-commit "$lemmy//stable"
flatpak update --user "$cli//master" "$gui//stable" "$mlocate//stable" "$lemmy//stable"
```

Record the initial commits. A no-op update only checks the current remote; a real upgrade requires another published version with the same app ID, architecture, branch and trust identity. After a newer version is published, repeat the update, compare commits, rerun the CLI and GUI checks and confirm existing settings persist.

## 5. Optional removal

Only remove installations created for this test. Do not use --delete-data or --force.

```sh
flatpak uninstall --user "$cli//master" "$gui//stable" "$mlocate//stable" "$lemmy//stable"
flatpak remote-delete --user "$remote"
```

For an actual upgrade test, retain the installations until the next version is published. Do not remove shared Flathub runtimes.

## Post-deployment CI

The publication workflow runs `scripts/verify-index.py` against the public Pages descriptor, pinned public key, index, lookaside signature payloads, and release metadata. It then uses a clean Fedora Flatpak client with no registry credentials to install all configured x86_64 applications and check their displayed versions. Both checks must pass. The `check-public.yml` workflow can repeat metadata diagnostics without publishing. A successful preflight or registry upload alone does not establish client verification.

## Troubleshooting

### No valid signatures

Do not disable verification. Compare the failed manifest digest with the current public index. If a new publication replaced the old digest, refresh the remote with `flatpak update --user --appstream arran4-flatpak` and retry. If none of the applications is installed and the remote still points to stale data, delete and recreate that user remote from the signed descriptor. If the failure persists, use `flatpak -v install --user arran4-flatpak APP_ID` and check the signature diagnostics. A signature file must be accessible and signed by the pinned key, and bind the exact OCI manifest digest and registry identity.


### Gentoo: OCI import requires OSTree archive support

If the image downloads but installation fails with `This version of ostree is not compiled with libarchive support`, enable `dev-util/ostree[archive]`. Having app-arch/libarchive installed is insufficient. On Gentoo with gentoolkit installed:

```sh
emerge -pv dev-util/ostree
sudo euse -E -p dev-util/ostree archive
sudo emerge -av --oneshot dev-util/ostree
```

Retry the installation commands after the rebuild. No remote reconfiguration or signature bypass is needed.

### Missing versions

Refresh the remote AppStream cache with `flatpak update --user --appstream arran4-flatpak`, then rerun `flatpak remote-ls --user --columns=application,version,branch arran4-flatpak`. Version display comes from AppStream release metadata, not the ref branch. If still empty, check whether the OCI index preserves the `org.freedesktop.appstream.appdata` label and whether it contains a release version. All published apps must have nonempty versions before catalogue acceptance.


- A 401/403 during actual installation may mean that GHCR package visibility is private. Check the package's public visibility and Flatpak OCI authenticator availability. A successful website deployment alone does not prove public registry access.
- A missing runtime should be resolved through Flathub. Do not bypass signature checks to install.
- If the descriptor does not set signature verification or the key fingerprint differs, stop and investigate rather than importing another key blindly.
- Capture `flatpak --version`, `flatpak remotes --user --show-details`, the app ref and `flatpak install -v --user "$remote" "$cli//master"` output when reporting a failure. Redact credentials and personal paths as appropriate.

Publication workflow: [GitHub Actions](https://github.com/arran4/flatpak-repo/actions/workflows/aetherpak.yml).
