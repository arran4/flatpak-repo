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
