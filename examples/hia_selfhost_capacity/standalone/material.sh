#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Rebuild seven tools from one seed. All selection and assembly use HIA.
set -euo pipefail
set -C
umask 077
ulimit -c 0
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'Usage: bash material.sh HEPTA_ROOT SEED NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$3"
work=$(cd -P -- "$3" && pwd)
cp -- "$2" "$work/seed"
cd -P -- "$work"
cp "$here"/{bootstrap.hepta,input.sha256,material.hia.inc,canonical.hia.inc,full.hia.inc} .
cp "$root/examples/hia_bootstrap/json_canonical.hepta" .
mkdir src
cp "$here"/src/*.hia.inc src/
sha256sum --check --strict --quiet <<'PINS'
daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d  seed
cf4c5bdabe0ba9b5e4c3b6cfb31897200ab227c5e2063c797d4aed707c80db76  input.sha256
da3d806c6c349c8993d54bac61b5310ef870129f57841a9a6135faf9bab7e2a7  material.hia.inc
8459fcb3ce8788a8bc891ba9c1332cf14438edab0af50b8b53fbf8f1430fb05e  full.hia.inc
2e7fcc63be152bf6ec694f318ab17d36bfa88cbfc3924f765e729269e0974b8b  canonical.hia.inc
a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092  json_canonical.hepta
PINS
sha256sum --check --strict --quiet input.sha256
chmod 500 seed
env -i PATH= ./seed <material.hia.inc >material
sha256sum --check --strict <<'PIN'
cda6ae556bd8c42996221515bb2d8fa00317915201305f8cd4433c2f12f08de2  material
PIN
chmod 500 material
for f in src/{command,core,reader,large,ordinary,wide,exports,assembly,small,calls,composite,frames,types,layout,lower,origin}.hia.inc full.hia.inc canonical.hia.inc json_canonical.hepta bootstrap.hepta; do
    cat "$f"
    printf '\0'
done >bundle
sha256sum --check --strict <<'BUNDLE'
5e454d16ae9da2027352f8a4c233d30c88e92184a015f42f3c76a5fcdcdfecf0  bundle
BUNDLE
names=(compiler wide full both reader canonical bootstrap)
mkdir source first second
for i in "${!names[@]}"; do
    { printf 'HIASET01%b' "\\0$i"; cat bundle; } | env -i PATH= ./material > "source/${names[i]}.hepta"
done
sha256sum --check --strict <<'SOURCES'
cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6  source/compiler.hepta
79220cbdbeaef0bbbbbce91c23ca6b0403d3a4688e93cd4415047a9e1d2eb064  source/wide.hepta
d905493762243253d28c1d6222875a9a3a92cf60bddfbb151b7078f89941e7c2  source/full.hepta
b4631a2ac2be4cdc120090b93235ba2375536d3a90dd36cd1109d976f9cf65db  source/both.hepta
84549adc7bd1c014fa6804c3847b6028707ce31df3ba89f8465588e4111a14e9  source/reader.hepta
a280ff47fd2b4dd3794d84fdf2223eb6f881c2958255d21fcb1b9b3659d30fb7  source/canonical.hepta
9d5a31d5eb35850e6c88e8b4e304a57b0fa7a43d6ebc5b642cd29016b4e609e6  source/bootstrap.hepta
SOURCES
for n in "${names[@]}"; do
    env -i PATH= ./seed <"source/$n.hepta" >"first/$n"
done
sha256sum --check --strict <<'IMAGES'
6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b  first/compiler
b625f2e0a12b7907b1051745951a836f3099fb78624b1aa4a10e45456b9894e9  first/wide
98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905  first/full
986982eda17cef23296746c3d85f0b8a240de74cea97a1e77a9e7c014795270f  first/both
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  first/reader
9e50af221a61f2ba0187e0bdae50b806eaaaf0bf978d6f60e04664e6cd5495ec  first/canonical
daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d  first/bootstrap
IMAGES
chmod 500 first/*
env -i PATH= ./first/both <material.hia.inc >returned
cmp material returned
chmod 500 returned
for i in "${!names[@]}"; do
    n=${names[i]}
    { printf 'HIASET01%b' "\\0$i"; cat bundle; } | env -i PATH= ./returned > "second/$n.hepta"
    cmp "source/$n.hepta" "second/$n.hepta"
    env -i PATH= ./first/both <"second/$n.hepta" >"second/$n"
    cmp "first/$n" "second/$n"
done
chmod 500 second/{compiler,wide,full,both,reader,canonical,bootstrap}
cmp seed second/bootstrap
sha256sum returned second/{compiler,wide,full,both,reader,canonical,bootstrap}
