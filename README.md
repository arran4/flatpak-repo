# Arran's Flatpak applications

Flatpak distribution for desktop applications developed by Arran Ubels. Intended for general use on Linux and personal development environments.

## Availability

A public, signed Flatpak remote is not yet available. No application bundles have been published through this repository. Check the individual [application repositories](https://arran4.github.io/) for alternative installation methods.

## Install a standalone bundle

Install [Flatpak](https://flatpak.org/setup/) for your distribution. When an upstream application provides a .flatpak bundle, download it from its release page, verify its authenticity and checksum, then install:

```sh
flatpak install --user ./application.flatpak
```

Required runtimes may need to be available from a trusted configured remote. Find installed application IDs with `flatpak list --app` and launch with `flatpak run <application-id>`.

## Updates and removal

Standalone bundles must be updated from a new verified bundle unless the application provides a configured update remote. With an established remote, `flatpak update` checks for updates. Remove a user-installed application with `flatpak uninstall --user <application-id>`.

A future signed remote will provide a .flatpakrepo file and installation instructions; there is no remote URL to register yet.

## Support

See [Flatpak documentation](https://docs.flatpak.org/en/latest/using-flatpak.html) for installation and remote management. Report application issues upstream.

## Maintainers

[Pull Packager](https://arran4.github.io/pull-packager/) can retrieve existing upstream bundles and verify imports into a disposable OSTree repository. Persistent signed OSTree hosting is separate; large bundles and repository objects should not be committed to the Git branch.

### Optional AetherPak catalogue

[AetherPak](https://github.com/aetherpak/actions) can import prebuilt Flatpak
bundles, publish OCI layers to GitHub Container Registry (GHCR), and generate
a repository catalogue, index, installation references and signatures.
GitHub Pages hosts metadata only, not application binaries. R2 is not used.
Standalone release bundles and Pull Packager remain unchanged.

The workflow is disabled by default, including on private repositories.
There are currently no bundles in the catalogue.

Before enabling:

1. Approve public distribution and make the repository public. Configure
   GitHub Pages to use GitHub Actions only when ready to publish the site.
2. Create a dedicated GPG signing key and configure repository secret
   `AETHERPAK_GPG_PRIVATE_KEY` (ASCII-armored secret key), and optionally
   `AETHERPAK_GPG_PRIVATE_KEY_PASSPHRASE`. Never commit private keys.
3. Publish verified standalone .flatpak bundles as GitHub Release assets
   in this repository. Populate `aetherpak-bundles.json` with one object
   per desired bundle, with keys `tag`, `asset` and `sha256` (the
   exact release tag, asset filename and independently verified 64-character
   lowercase SHA-256). Include only one desired release per app/channel/arch.
   The workflow rejects draft and prerelease assets.
4. Set repository variable `AETHERPAK_ENABLED=true` and dispatch the
   workflow. This **writes OCI images to GHCR**, even with Pages disabled.
   An empty list safely skips publishing; this is not a dry run when
   bundles are present.
5. Review the generated `aetherpak-site` artifact. Make the GHCR package
   public explicitly and confirm anonymous downloads work.
6. Set `AETHERPAK_PAGES_ENABLED=true` and dispatch again to deploy the
   index and catalogue at https://arran4.github.io/flatpak-repo/.
   Verify an actual signed installation, launch, and update on a supported
   Flatpak client before advertising the remote. OCI signature verification
   requires a sufficiently recent Flatpak client (see upstream documentation).

Updates are triggered by changes to the selected bundle list or workflow on
main, or by manual dispatch. The list is deliberately explicit; automation
from Pull Packager can follow after the first successful end-to-end test.
Removing an entry from the list does not delete the published OCI image;
follow AetherPak's documented removal and reconciliation procedure.

See [upstream usage and limitations](https://github.com/aetherpak/actions)
and [GitHub Container Registry billing](https://docs.github.com/en/billing/concepts/product-billing/github-packages).
