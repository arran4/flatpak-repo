# Arran's Flatpak applications

Flatpak packages for Linux applications developed by Arran Ubels. Find more applications at [arran4.github.io](https://arran4.github.io/).

## Install

Install [Flatpak](https://flatpak.org/setup/) for your distribution. When the signed catalogue is available, visit [the catalogue](https://arran4.github.io/flatpak-repo/) to obtain the repository descriptor and application installation links. Add the remote using the generated .flatpakrepo file; do not disable signature verification.

For a verified standalone bundle, use:

```sh
flatpak install --user ./application.flatpak
flatpak list --app
```

### Pull Packager

The CLI includes GitHub CLI (`gh`) for release access. Run:

```sh
flatpak run io.github.arran4.PullPackager help
```

To access a project directory, grant access explicitly (for example, from its root):

```sh
flatpak run --filesystem="$PWD" io.github.arran4.PullPackager help
```

To authenticate independently inside the sandbox, use `flatpak run --command=gh io.github.arran4.PullPackager auth login`. Network access is enabled; full host filesystem access is not granted by default. Prefer the native package for host automation.

## Update and remove

Use `flatpak update` for packages installed from a configured remote. Remove with `flatpak uninstall --user <application-id>`. Standalone bundles without a remote require a fresh verified bundle.

## Build and maintain the catalogue

The application manifests in `manifests/` pin release archives and SHA-256 checksums. Build and verify with the supplied workflow or script. AetherPak publishes verified OCI images to GHCR and the small catalogue, installation descriptors and signatures to GitHub Pages. Application binaries are not committed to Git or hosted on Pages.

For public publication:

1. Make the repository public and select GitHub Actions as the Pages source.
2. Create a dedicated OpenPGP signing key; configure `AETHERPAK_GPG_PRIVATE_KEY` and (if applicable) `AETHERPAK_GPG_PRIVATE_KEY_PASSPHRASE` as secrets in the protected `flatpak-publish` environment.
3. Set `AETHERPAK_ENABLED=true` to allow publishing verified bundles to GHCR. Make the resulting GHCR package public in its package settings. Verify anonymous access.
4. Set `AETHERPAK_PAGES_ENABLED=true` and dispatch the workflow to deploy the signed catalogue. Verify installation and updates using a client that supports OCI signatures.

Both publishing options default to disabled. The build job has read-only permissions; the separate publication job does not execute application code. Use [AetherPak documentation](https://aetherpak.org/actions/) for registry and catalogue management. Report application bugs in the corresponding upstream project.
