# Arran's Flatpak applications

Flatpak packages for Linux applications developed by Arran Ubels. Find more applications at [arran4.github.io](https://arran4.github.io/).

## Add the repository

Install [Flatpak](https://flatpak.org/setup/) for your distribution. Signed OCI remotes require Flatpak 1.17.1 or later. The commands below install for your user only.

```sh
flatpak remote-add --user --if-not-exists arran4-flatpak https://arran4.github.io/flatpak-repo/arran4-flatpak.flatpakrepo
flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
```

Flathub supplies shared runtimes. If you previously added an unsigned or differently configured Arran4 remote, check its configuration before using it; do not disable signature verification. See [testing and troubleshooting](docs/testing.md).

## Browse and search

Visit the [web catalogue](https://arran4.github.io/flatpak-repo/) or list applications in just this remote:

```sh
flatpak remote-ls --user --app arran4-flatpak
flatpak update --user --appstream arran4-flatpak
flatpak search --user "SEARCH_TERM"
```

Search includes all configured user remotes; use `remote-ls` to restrict the listing to Arran4. If AppStream search metadata is incomplete, install using a ref from `remote-ls`.

## Install applications

Select an application from the [web catalogue](https://arran4.github.io/flatpak-repo/) or list the current refs:

```sh
flatpak remote-ls --user --app --columns=ref,version arran4-flatpak
```

Replace APP_ID and BRANCH with the selected application's ID and branch:

```sh
flatpak install --user arran4-flatpak APP_ID//BRANCH
flatpak run --user --branch=BRANCH APP_ID
```

GUI applications can also be launched from your desktop menu. For application-specific permissions, configuration and usage, consult the application's upstream documentation.

For a verified standalone bundle, use `flatpak install --user ./application.flatpak`. Check the catalogue for supported architectures and the [public verification workflow](https://github.com/arran4/flatpak-repo/actions/workflows/aetherpak.yml) for installation and metadata test status.

## Update and remove

```sh
flatpak update --user
flatpak list --user --app --columns=ref,origin
flatpak uninstall --user APP_ID//BRANCH
```

After removing applications from this remote, unregister it with `flatpak remote-delete --user arran4-flatpak`. Standalone bundles without a remote require a fresh verified bundle.

## Build and maintain the catalogue

The application manifests in `manifests/` pin release archives and SHA-256 checksums. The native `aetherpak.yaml` catalogue selects applications and architectures. The workflow delegates build planning, bundle import, OCI publication and Pages deployment to AetherPak, then verifies signatures, installs every configured x86_64 application in a clean Flatpak client, and checks displayed versions. AetherPak publishes OCI images to GHCR and the small catalogue, installation descriptors and signatures to GitHub Pages. Application binaries are not committed to Git or hosted on Pages.

For public publication, follow the [Getting started guide](docs/getting-started.md) for creating a dedicated signing key, Bitwarden backup, nonempty GitHub Actions secrets, GHCR and Pages deployment, and verification.

For automated updates, allow Actions to create pull requests in repository settings. The receiver downloads the latest stable Pull Packager release without enable or version variables. The daily pull stages package definitions, validates the complete candidate with the native AetherPak builder and fresh bundle installation, then commits successful changes and dispatches signed publication. Failed native validation opens a review PR instead. Unsupported architectures or bundle types require review. No change means no publication; stale candidates must be retrieved again. Only opted-in applications from the trusted source list are considered.

Publishing runs automatically on catalogue changes; disable or edit the workflow to suspend publication.
