#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Compile the large-profile HIA entry and the Core canonicalizer.
set -euo pipefail
set -C
umask 077
ulimit -c 0
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'Usage: bash profile.sh HEPTA_ROOT STANDALONE_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
root=$(cd -P -- "$1" && pwd)
build=$(cd -P -- "$2" && pwd)
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$3"
cd -P -- "$3"
cp "$build"/{seed,bootstrap.hepta,compiler.hepta,wide.hepta} .
cp "$build/second"/{compiler,wide} .
cp "$root/examples/hia_bootstrap/json_canonical.hepta" .
{ head -n 1 wide.hepta; cat "$here/full.hia.inc"; tail -n +2 wide.hepta; } >full.hepta
{ head -n 1 bootstrap.hepta; cat "$build/src/assembly.hia.inc"; } >reader.hepta
{ cat "$here/canonical.hia.inc"; tail -n +2 json_canonical.hepta; } >canonical.hepta
sha256sum --check --strict <<'INPUTS'
9d5a31d5eb35850e6c88e8b4e304a57b0fa7a43d6ebc5b642cd29016b4e609e6  bootstrap.hepta
daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d  seed
a04967ccb25f17dc90c65b14acf7a9a5d4af812c15375404fe5fb761c271b092  json_canonical.hepta
84549adc7bd1c014fa6804c3847b6028707ce31df3ba89f8465588e4111a14e9  reader.hepta
cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6  compiler.hepta
79220cbdbeaef0bbbbbce91c23ca6b0403d3a4688e93cd4415047a9e1d2eb064  wide.hepta
6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b  compiler
b625f2e0a12b7907b1051745951a836f3099fb78624b1aa4a10e45456b9894e9  wide
d905493762243253d28c1d6222875a9a3a92cf60bddfbb151b7078f89941e7c2  full.hepta
a280ff47fd2b4dd3794d84fdf2223eb6f881c2958255d21fcb1b9b3659d30fb7  canonical.hepta
INPUTS
chmod 500 wide seed
env -i PATH= ./wide <full.hepta >full
sha256sum --check --strict <<'PROFILE'
98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905  full
PROFILE
chmod 500 full
env -i PATH= ./full <full.hepta >reproduced
cmp full reproduced
env -i PATH= ./full <bootstrap.hepta >returned
cmp seed returned
for n in reader canonical; do
    env -i PATH= ./full <"$n.hepta" >"$n"
    env -i PATH= ./seed <"$n.hepta" >"$n.direct"
    cmp "$n" "$n.direct"
done
sha256sum --check --strict <<'HELPERS'
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
9e50af221a61f2ba0187e0bdae50b806eaaaf0bf978d6f60e04664e6cd5495ec  canonical
HELPERS
chmod 500 reader canonical
for n in compiler wide; do
    env -i PATH= ./reader <"$n.hepta" >"$n.ordered"
    env -i PATH= ./canonical <"$n.ordered" >"$n.sorted"
    env -i PATH= ./canonical <"$n.sorted" | cmp - "$n.sorted"
done
sha256sum --check --strict <<'WIRES'
8ae091d99c979bd324c2298d30c1c0724ab9de97ffcf484b5a9f1c8c1440ccbe  compiler.ordered
a9cea43fefba1f3e0d0c638946893be21fab94f9d02dc9f6a8810b4f9b472373  wide.ordered
6b3a455c97170406a22f5dd725dae2bad0fb07543a0aa9eb0363b30ccda2f143  compiler.sorted
2bc0619f3318028a3a99db6b3851c0f609d82a9835e6a00df271cc7c25b17e54  wide.sorted
WIRES
for n in compiler wide; do
    env -i PATH= ./full <"$n.sorted" >"$n.from-sorted"
    cmp "$n" "$n.from-sorted"
done
sha256sum full reproduced returned reader canonical {compiler,wide}.{ordered,sorted,from-sorted}
