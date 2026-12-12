#!/usr/bin/env bash
# Same CLI version and builder image as the signed AetherPak workflow.
# This container has no write token or signing credentials.
set -euo pipefail
flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
aetherpak plan --config aetherpak.yaml --force all --output json > plan.json
jq -e --slurpfile catalogue aetherpak.yaml '(."matrix-manifest" | type == "array" and length == ($catalogue[0].apps | length)) and (."matrix-bundle" | length == 0)' plan.json
jq -r '."matrix-manifest"[] | [."app-id", .arch, .branch, .manifest, ((."run-linter" // false)|tostring)] | @tsv' plan.json > builds.tsv
while IFS=$'\t' read -r id arch branch manifest lint; do
  echo "Verifying $id/$arch/$branch (manifest=$manifest, linter=$lint)"
  test "$arch" = x86_64
  test "$manifest" = "manifests/$id.json"
  repo="repo-$id"
  args=(--config aetherpak.yaml --app-id "$id" --manifest "$manifest" --arch "$arch" --branch "$branch" --repo-path "$repo")
  case "$lint" in true) args+=(--run-linter);; false) ;; *) echo "Unexpected linter value: $lint" >&2; exit 1;; esac
  aetherpak build "${args[@]}"
  flatpak build-bundle "$repo" "$id.flatpak" "$id" "$branch"
  flatpak install --system --noninteractive "$PWD/$id.flatpak"
  test "$(flatpak info --system --show-ref "$id//$branch")" = "app/$id/$arch/$branch"
  flatpak uninstall --system --noninteractive "$id//$branch"
done < builds.tsv
