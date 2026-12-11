# flatpak-repo

**Bootstrap only — unverified; no scheduled CI or publication enabled.**

Flatpak bundle intake for a future signed OSTree remote. Producers may upload native .flatpak bundles directly to their releases; the receiver downloads them into bundles/. Do not commit large bundles or OSTree objects to main. Build/import, sign, publish and retain the OSTree repository separately. GitHub Releases alone are not an update-capable Flatpak remote.

## Synchronisation

The manual Pull workflow uses [Pull Packager](https://github.com/arran4/pull-packager) once public and accessible. Edit `.pull-packaging.txtar` to list trusted producer repositories. The workflow stages files and uploads a candidate artifact, without committing or publishing. Review the candidate before enabling a permanent publishing pipeline. No changes to source repositories are needed until explicitly approved.

## Verification

Manual Verify workflow is a starter; native end-to-end verification and publication are tracked in Issues. No automatic jobs while private.
