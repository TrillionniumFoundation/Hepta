#!/usr/bin/env bash
# One private Linux x86-64 build directory, one explicit target, one HIA text on stdin.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 2 && -d "$1" ]] || exit 2
case "$2" in
    linux64|android|macos13|ios16.0) ;;
    *) exit 3 ;;
esac
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
cd -- "$1"
sha256sum --check --strict --quiet "$here/commands.sha256"
scratch=$(mktemp -d)
trap 'rm -f -- "$scratch/object"; rmdir -- "$scratch"' EXIT
# Preserve the frontend frame byte for byte. Publish only if both HIA commands succeeded.
{ printf '%s\n' "$2"; cat; } |
    timeout 20 env -i PATH='' LC_ALL=C "$PWD/assembly" |
    timeout 20 env -i PATH='' LC_ALL=C "$PWD/command" > "$scratch/object"
[[ -s "$scratch/object" ]]
cat -- "$scratch/object"
