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

Stop if any command fails, if GPG says “nothing exported”, or if the fingerprint is not the intended one. Do not upload an empty file.

In Bitwarden create a Secure Note named “arran4/flatpak-repo signing key”. Store the full fingerprint, creation/expiry date, purpose and repository URL. Save the armored private key as a file attachment (if your plan supports attachments), or paste the complete armored block into the encrypted note if it fits. Store the passphrase in a hidden custom field or separate linked vault item. Verify you can retrieve both. Keep an independent encrypted recovery backup, including the revocation certificate GnuPG generated; do not assume every vault export includes attachments. See [Bitwarden attachment instructions](https://bitwarden.com/help/attachments/).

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
gh variable set AETHERPAK_ENABLED --body true --repo arran4/flatpak-repo
gh workflow run aetherpak.yml --repo arran4/flatpak-repo --ref main
gh run list --repo arran4/flatpak-repo --workflow aetherpak.yml
```

Check the run with `gh run watch` using its run ID. The workflow checks that the signing key and passphrase actually work before building/publishing. If GHCR creates a private package, change its visibility to public in package settings and rerun. The [catalogue](https://arran4.github.io/flatpak-repo/) should provide the repository descriptor and install links. Verify anonymous registry access and install and update with a Flatpak client supporting OCI signature verification; never disable verification to work around a signing failure.

## 6. Add applications

Keep application IDs, runtime, architecture and sandbox permissions explicit in aetherpak.yaml and manifests/. Prefer existing Linux binary releases or prebuilt Flatpak bundles. Do not automatically package every CLI or Flutter library. Pull Packager producers must opt into Flatpak. After a compatible Pull Packager release is available, configure the trusted sources in .pull-packaging.txtar, set PULL_PACKAGER_VERSION to the tested release, set PULL_PACKAGER_ENABLED=true, and allow GitHub Actions to create PRs. Review the resulting metadata PR before merging.

See [AetherPak documentation](https://aetherpak.org/actions/) and [Pull Packager documentation](https://arran4.github.io/pull-packager/).
