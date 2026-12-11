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
flatpak search --user "Pull Packager"
flatpak search --user "Google Datastore"
```

Search includes all configured user remotes; use `remote-ls` to restrict the listing to Arran4. If AppStream search metadata is incomplete, install using the explicit application IDs below.

## Install applications

```sh
flatpak install --user arran4-flatpak io.github.arran4.PullPackager//master
flatpak install --user arran4-flatpak com.arran4.flutter.googledatastoreui.flutter_google_datastore//stable
```

Run the GUI with:

```sh
flatpak run --user --branch=stable com.arran4.flutter.googledatastoreui.flutter_google_datastore
```

For a verified standalone bundle instead, use `flatpak install --user ./application.flatpak`. The current catalogue targets x86_64. See the [public verification workflow](https://github.com/arran4/flatpak-repo/actions/workflows/aetherpak.yml) for the current installation and metadata test status.

### Pull Packager

The CLI includes GitHub CLI (`gh`) for release access. Run:

```sh
flatpak run --user --branch=master io.github.arran4.PullPackager help
```

To access a project directory, grant access explicitly (for example, from its root):

```sh
flatpak run --user --branch=master --filesystem="$PWD" io.github.arran4.PullPackager help
```

To authenticate independently inside the sandbox, use `flatpak run --user --branch=master --command=gh io.github.arran4.PullPackager auth login`. Network access is enabled; full host filesystem access is not granted by default. Prefer the native package for host automation.

## Update and remove

Update installed user applications with `flatpak update --user`. To remove either application, use its ID:

```sh
flatpak uninstall --user io.github.arran4.PullPackager//master
flatpak uninstall --user com.arran4.flutter.googledatastoreui.flutter_google_datastore//stable
```

After removing applications from this remote, you can unregister it with `flatpak remote-delete --user arran4-flatpak`. Standalone bundles without a remote require a fresh verified bundle.

## Build and maintain the catalogue

The application manifests in `manifests/` pin release archives and SHA-256 checksums. The native `aetherpak.yaml` catalogue selects applications and architectures. The workflow runs the Pull Packager installation smoke test and delegates build planning, bundle import, OCI publication and Pages deployment to AetherPak. AetherPak publishes OCI images to GHCR and the small catalogue, installation descriptors and signatures to GitHub Pages. Application binaries are not committed to Git or hosted on Pages.

For public publication, follow the [Getting started guide](docs/getting-started.md) for creating a dedicated signing key, Bitwarden backup, nonempty GitHub Actions secrets, GHCR and Pages deployment, and verification.

For automated updates, wait for a released Pull Packager version supporting AetherPak metadata. Set `PULL_PACKAGER_VERSION` to that exact release and `PULL_PACKAGER_ENABLED=true`; allow Actions to create pull requests in repository settings. The daily pull opens a PR for review, and the AetherPak workflow validates the proposed configuration before publishing a merged change. Only opted-in applications from the trusted source list are considered.

Publication is gated by `AETHERPAK_ENABLED` and the default branch. Pull request validation uses AetherPak dry-run mode without registry or Pages writes. The reusable workflow builds again after smoke verification; it does not promote the smoke test's exact bundle. Use [AetherPak documentation](https://aetherpak.org/actions/) for registry and catalogue management. Report application bugs in the corresponding upstream project.
