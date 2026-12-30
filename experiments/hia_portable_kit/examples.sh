#!/bin/bash
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 1 ]] || { echo 'usage: examples.sh NEW_DIR' >&2; exit 64; }
here=$(dirname -- "$(realpath -e -- "$0")")
mkdir -m 700 -- "$1"
out=$(realpath -e -- "$1")
for p in scalar flow buffer mutable; do
    "$here/hia-portable" build --profile "$p" --all-targets --out "$out/$p" "$here/examples/$p.hepta"
done
