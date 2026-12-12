# Testing the published Flatpak repository

Test on a clean x86_64 Linux user account or disposable VM, preferably without registry credentials. All installation commands below use the per-user installation. If any of the applications is already installed, use a separate test account rather than replacing it or changing its origin. Signed OCI remote verification requires Flatpak 1.17.1 or later; do not disable signature checks.

## 1. Check the client and deployed metadata

```sh
flatpak --version
flatpak remote-add --help | grep -- --signature-lookaside
uname -m

base=https://arran4.github.io/flatpak-repo
remote=arran4-test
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

Compare the returned application refs against the published catalogue and `aetherpak.yaml` for the corresponding publication commit. Debug extensions are not separate applications.

## 3. Install and run

Choose an application from `flatpak remote-ls --user --app --columns=application,branch,version "$remote"`. Enter its ID and branch when prompted. Repeat for other applications as required.

```sh
printf 'Application ID: '
read -r app_id
printf 'Branch: '
read -r branch
ref="$app_id//$branch"

flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
flatpak install --user "$remote" "$ref"
flatpak info --user "$ref"
flatpak run --user --branch="$branch" "$app_id"
```

Installation must succeed without GHCR credentials. Use the application's upstream documentation for CLI arguments and interactive functionality. For GUI applications, check the desktop launcher, icon, permissions and persistence using disposable test data where applicable. Installation alone does not establish that interactive functionality works.

## 4. Update baseline

```sh
flatpak info --user --show-commit "$ref"
flatpak update --user "$ref"
flatpak info --user --show-commit "$ref"
```

Record the initial commit. A no-op update only checks the current remote; a real upgrade requires another published version with the same app ID, architecture, branch and trust identity. After a newer version is published, repeat the update, compare commits, and rerun upstream functionality checks with existing test settings.

## 5. Optional removal

Only remove installations created for this test. Do not use --delete-data or --force.

```sh
flatpak uninstall --user "$ref"
```

After removing all applications installed from the test remote:

```sh
flatpak remote-delete --user "$remote"
```

For an actual upgrade test, retain the installation until the next version is published. Do not remove shared Flathub runtimes.

## Post-deployment CI

The publication workflow runs `scripts/verify-index.py` against the public Pages descriptor, pinned public key, index, lookaside signature payloads, and release metadata. It then uses a clean Fedora Flatpak client with no registry credentials to install all configured x86_64 applications and check their displayed versions. Both checks must pass. The `check-public.yml` workflow can repeat metadata diagnostics without publishing. A successful preflight or registry upload alone does not establish client verification.

## Troubleshooting

### No valid signatures

Do not disable verification. Compare the failed manifest digest with the current public index. If a new publication replaced the old digest, refresh the remote with `flatpak update --user --appstream arran4-flatpak` and retry. If none of the applications is installed and the remote still points to stale data, delete and recreate that user remote from the signed descriptor. If the failure persists, use `flatpak -v install --user arran4-flatpak APP_ID//BRANCH` and check the signature diagnostics. A signature file must be accessible and signed by the pinned key, and bind the exact OCI manifest digest and registry identity.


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
- Capture `flatpak --version`, `flatpak remotes --user --show-details`, the app ref and `flatpak install -v --user "$remote" "$ref"` output when reporting a failure. Redact credentials and personal paths as appropriate.

Publication workflow: [GitHub Actions](https://github.com/arran4/flatpak-repo/actions/workflows/aetherpak.yml).
