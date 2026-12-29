#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Direct text/set entry from the HIA bootstrap. No intermediate text per request.
set -euo pipefail
set -C
umask 077
ulimit -c 0
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'Usage: bash set.sh MATERIAL_DIRECTORY NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
m=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$2"
cd -P -- "$2"
cp "$m"/{seed,bundle,material.hia.inc} .
cp "$m/source/full.hepta" .
cp "$here/set.hia.inc" .
sha256sum --check --strict <<'INPUTS'
daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d  seed
5e454d16ae9da2027352f8a4c233d30c88e92184a015f42f3c76a5fcdcdfecf0  bundle
da3d806c6c349c8993d54bac61b5310ef870129f57841a9a6135faf9bab7e2a7  material.hia.inc
d905493762243253d28c1d6222875a9a3a92cf60bddfbb151b7078f89941e7c2  full.hepta
355d6af7f37678721117cf4e5bec8bf5b7aa56b404d6c2f4beb73f7200b8327e  set.hia.inc
INPUTS
{
    head -n 1 material.hia.inc
    cat set.hia.inc
    tail -n +2 material.hia.inc
    tail -n +2 full.hepta
} >set.hepta
sha256sum --check --strict <<'SOURCE'
a087721f9d4fa7311e45b9c9e6b1fc9dd41a676d4186c5948105975a3c5897bf  set.hepta
SOURCE
chmod 500 seed
env -i PATH= ./seed <set.hepta >set
sha256sum --check --strict <<'PROGRAM'
665aae51c272d88747c495147cddd456c3b0d4d3a0ce724d35e3663f8d5bda71  set
PROGRAM
chmod 500 set
env -i PATH= ./set <set.hepta >again
cmp set again
names=(compiler wide full both reader canonical bootstrap)
for i in "${!names[@]}"; do
    n=${names[i]}
    { printf 'HIASET01%b' "\\0$i"; cat bundle; } | env -i PATH= ./set > "$n"
    cmp "$m/first/$n" "$n"
done
sha256sum set again "${names[@]}"
