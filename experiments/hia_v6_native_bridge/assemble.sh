#!/bin/bash
# Private installed command. stdin is assembly, stdout is a relocatable object.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 0 ]] || exit 64
cd -- "$(dirname -- "$(realpath -e -- "$0")")"
sha256sum --check --strict --quiet commands.sha256 >&2
work=$(mktemp -d)
trap 'rm -f -- "$work/core" "$work/check" "$work/out"; rmdir -- "$work"' EXIT
run_hia() { timeout 20 env -i PATH='' LC_ALL=C "$@"; }
run_hia ./frontend | run_hia ./gate > "$work/core"
run_hia ./admit < "$work/core" > "$work/check"
[[ ! -s "$work/check" && -s "$work/core" ]]
run_hia ./elf compile < "$work/core" > "$work/out"
[[ -s "$work/out" ]]
cat -- "$work/out"
