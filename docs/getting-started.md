# Getting started: publish a Flatpak repository

This repository uses AetherPak to publish application images to GHCR and a small signed Flatpak index and installation website to GitHub Pages. Application binaries do not belong in Git or Pages.

## 1. Repository setup

Make the repository public. In Settings → Pages, choose GitHub Actions as the source. Restrict the github-pages deployment environment to the default branch. Install the GitHub CLI and GnuPG on your local machine, and authenticate with `gh auth login`.

## 2. Create a dedicated signing key

Use a new, passphrase-protected key for this repository, not your personal signing key. The commands below work in Bash and Zsh; if using another shell, start Bash first. Generate a strong unique passphrase in Bitwarden and use it when GnuPG prompts.

```bash
export GPG_TTY="$(tty)"
gpg --quick-generate-key "Arran4 Flatpak Repository Signing" rsa3072 sign 2y
gpg --list-secret-keys --keyid-format long --with-fingerprint
```

Copy the full fingerprint of the newly created key (not the literal text KEY_ID). If you already have a dedicated signing key, reuse it instead of creating another.

```bash
printf 'Full signing key fingerprint: '
read -r fingerprint
test -n "$fingerprint" && gpg --list-secret-keys "$fingerprint"
```

The current Arran4 repository key was created on 2026-12-11, expires on 2028-12-10, and has public fingerprint `8DEAA620CE2A35D7A60A97FCA9FACDE4DA975CD0`. When restoring or re-exporting this existing key, you can set `fingerprint=8DEAA620CE2A35D7A60A97FCA9FACDE4DA975CD0` directly instead of using the prompt. Do not reuse this fingerprint for a newly generated key. The key is for signing, not encryption; no encryption subkey is needed.

Keep track of expiration and rotation. A new signing identity requires a migration plan for existing clients.

## 3. Export and back up securely

Use an encrypted local filesystem or a temporary RAM filesystem. Never commit the private key, print it into CI logs, or paste it into an issue or chat. In Bash:

```bash
umask 077
keydir=$(mktemp -d "${XDG_RUNTIME_DIR:-/tmp}/flatpak-signing.XXXXXXXX")
keyfile="$keydir/private.asc"
gpg --armor --export-secret-keys "$fingerprint" > "$keyfile" &&
  test -s "$keyfile" &&
  grep -q '^-----BEGIN PGP PRIVATE KEY BLOCK-----' "$keyfile" &&
  gpg --show-keys --with-fingerprint "$keyfile"
```

Stop if any command fails, if GPG says “nothing exported”, or if the fingerprint is not the intended one. Do not upload an empty file. The displayed key must be a secret key (`sec`). The armored export must begin with `-----BEGIN PGP PRIVATE KEY BLOCK-----` and end with `-----END PGP PRIVATE KEY BLOCK-----`; a public key export is not sufficient.

In Bitwarden create a Secure Note named “arran4/flatpak-repo signing key”. Store the full fingerprint, creation/expiry date, purpose and repository URL. Save the armored private key as a file attachment (if your plan supports attachments), or paste the complete armored block into the encrypted note if it fits. Store the passphrase in a hidden custom field or separate linked vault item. Verify you can retrieve both. Keep an independent encrypted recovery backup, including the revocation certificate GnuPG generated; do not assume every vault export includes attachments. See [Bitwarden attachment instructions](https://bitwarden.com/help/attachments/).

### Bitwarden on a Wayland desktop

Create the Secure Note and save the passphrase before deleting the export. To locate the private key file for the attachment picker:

```sh
printf '%s\n' "$keyfile"
```

The note should contain the full public fingerprint, creation and expiry dates, purpose, repository URL, a hidden passphrase field, and the complete private key attachment. The revocation certificate is at:

```sh
printf '%s\n' "${GNUPGHOME:-$HOME/.gnupg}/openpgp-revocs.d/$fingerprint.rev"
```

Prefer attaching the file directly rather than copying private key material. If attachments are unavailable, and you are using Wayland, disable clipboard history/synchronisation first, then copy the complete armored private key into the encrypted Secure Note:

```sh
wl-copy < "$keyfile"
```

After pasting and saving, clear the clipboard with `wl-copy --clear` and remove any retained entries from the clipboard manager (including KDE Klipper). Clearing the current clipboard does not necessarily clear its history. Confirm the saved note contains the **private** key, not merely the public key or its fingerprint. Never paste the private key into a terminal command line, issue, or chat.

## 4. Configure GitHub Actions secrets

Both secrets are required by this repository's signed publishing workflow. Use a nonempty private key export and the actual passphrase used to protect that key. Do not create an empty secret or use a dummy passphrase.

```bash
test -s "$keyfile" &&
  grep -q '^-----BEGIN PGP PRIVATE KEY BLOCK-----' "$keyfile" &&
  gh secret set AETHERPAK_GPG_PRIVATE_KEY --repo arran4/flatpak-repo < "$keyfile"

gh secret set AETHERPAK_GPG_PRIVATE_KEY_PASSPHRASE --repo arran4/flatpak-repo
```

Paste the actual passphrase at the interactive prompt. Verify the two secret names exist with `gh secret list --repo arran4/flatpak-repo`. GitHub does not expose their values again; the workflow performs a private signing preflight. Remove the temporary export after confirming the Bitwarden backup and upload:

```bash
rm -f -- "$keyfile"
rmdir -- "$keydir"
```

If replacing an invalid or empty secret, run the same commands again to overwrite it.

## 5. Publish and verify

```bash
gh workflow run aetherpak.yml --repo arran4/flatpak-repo --ref main
gh run list --repo arran4/flatpak-repo --workflow aetherpak.yml
```

To monitor the newly dispatched run, use its run ID (shown by the dispatch or run list):

```sh
printf 'Workflow run ID: '
read -r run_id
gh run watch "$run_id" --repo arran4/flatpak-repo --exit-status
```

For failed jobs, inspect `gh run view "$run_id" --repo arran4/flatpak-repo --log-failed`. The `signing-preflight` job imports the key into an isolated temporary GPG home, signs a test file using the configured passphrase and verifies the signature. Its success confirms both secrets work together; it does not by itself establish that the registry or Pages publication succeeded. The earlier error `signing=gpg but gpg-private-key is empty` means a missing or empty secret; re-export and overwrite the secret, then dispatch a fresh run. An incorrect passphrase or expired key also fails the preflight. Confirm that the OCI publication and site deployment jobs both succeed. If GHCR creates a private package, change its visibility to public in package settings and rerun. The [catalogue](https://arran4.github.io/flatpak-repo/) should provide the repository descriptor and install links. Verify anonymous registry access and install and update with a Flatpak client supporting OCI signature verification; never disable verification to work around a signing failure.

For the exact client installation commands, signature configuration checks and two-version upgrade procedure, follow [Testing the published repository](testing.md).

## 6. Add applications

Keep application IDs, runtime, architecture and sandbox permissions explicit in aetherpak.yaml and manifests/. Prefer existing Linux binary releases or prebuilt Flatpak bundles. Do not automatically package every CLI or Flutter library. Pull Packager producers must opt into Flatpak. After a compatible Pull Packager release is available, configure the trusted sources in .pull-packaging.txtar, allow GitHub Actions to create PRs. Retrieval runs daily using the latest published stable Pull Packager release, without enable or version variables. To suspend retrieval, disable the workflow or remove its schedule. Verified candidates are committed automatically and the signed publication workflow is dispatched explicitly. Failed native verification opens a review PR; inspect and correct it before merging. The public verification job must still pass after publication.

### GUI pilot

Flutter Google Datastore is the GUI pilot, using the existing Linux ZIP rather than rebuilding Flutter. The dedicated flutter-pilot workflow checks the release digest and ELF architecture, builds and installs the native Flatpak, launches it in an isolated Xvfb desktop, and adds the tested manifest to the catalogue. The initial pilot covers x86_64, not ARM64 or real Google Cloud authentication. Pull Packager is the intentional CLI exception. The normal AetherPak workflow publishes both catalogue entries; verify both with a native client after deployment.

See [AetherPak documentation](https://aetherpak.org/actions/) and [Pull Packager documentation](https://arran4.github.io/pull-packager/).
