# flatpak-repo

**Candidate verification only; native publication not enabled.**

Flatpak bundle intake for a future signed OSTree remote. Producers may upload native .flatpak bundles directly to their releases; the receiver downloads them into bundles/. Do not commit large bundles or OSTree objects to main. Build/import, sign, publish and retain the OSTree repository separately. GitHub Releases alone are not an update-capable Flatpak remote.

## Synchronisation

The manual Pull workflow uses [Pull Packager](https://github.com/arran4/pull-packager) once public and accessible. Edit `.pull-packaging.txtar` to list trusted producer repositories. The workflow stages files and uploads a candidate artifact, without committing or publishing. Review the candidate before enabling a permanent publishing pipeline. No changes to source repositories are needed until explicitly approved.

## Verification

Manual verification and package changes on main or PRs run the native validation workflow. The pull workflow stages and verifies candidates using a read-only token. Flatpak imports each bundle into a disposable OSTree repository. Signing and hosting a persistent remote are separate. Scheduled jobs are gated while private and until PULL_PACKAGER_ENABLED=true. No publication is enabled.
