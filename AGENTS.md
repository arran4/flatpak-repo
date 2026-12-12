# Receiver guidance

Keep CI package-independent. Never hardcode application IDs, filenames, executable names or pilot exceptions in receiver workflows. Preserve generic candidate validation, signing, public-index and signature verification; temporary native trials must be removed after verification.

Keep shared receiver documentation package-independent as well. Link to the generated catalogue and use discovered application refs or placeholders in commands; put application-specific installation, configuration and functional tests in the producer repositories. Do not maintain a second static package inventory in prose.
