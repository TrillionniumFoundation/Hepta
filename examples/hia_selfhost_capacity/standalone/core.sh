#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Rebuild both products from ordered Core JSON with the source-only build.
set -euo pipefail
set -C
umask 077
ulimit -c 0
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 2 && $(uname -sm) == "Linux x86_64" ]] || exit 64
build=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$2"
cd -P -- "$2"
cp "$build"/{seed,compiler.hepta,wide.hepta} .
cp "$build"/second/{compiler,wide} .
{ head -n 1 "$build/bootstrap.hepta"; cat "$build/src/assembly.hia.inc"; } >reader.hepta
sha256sum --check --strict <<'INPUTS'
daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d  seed
84549adc7bd1c014fa6804c3847b6028707ce31df3ba89f8465588e4111a14e9  reader.hepta
cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6  compiler.hepta
79220cbdbeaef0bbbbbce91c23ca6b0403d3a4688e93cd4415047a9e1d2eb064  wide.hepta
6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b  compiler
b625f2e0a12b7907b1051745951a836f3099fb78624b1aa4a10e45456b9894e9  wide
INPUTS
chmod 500 seed wide
env -i PATH= ./seed <reader.hepta >reader
sha256sum --check --strict <<'READER'
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
READER
chmod 500 reader
for n in compiler wide; do
    env -i PATH= ./reader <"$n.hepta" >"$n.json"
done
sha256sum --check --strict <<'CORE'
8ae091d99c979bd324c2298d30c1c0724ab9de97ffcf484b5a9f1c8c1440ccbe  compiler.json
a9cea43fefba1f3e0d0c638946893be21fab94f9d02dc9f6a8810b4f9b472373  wide.json
CORE
previous=wide
for pass in once twice; do
    for n in compiler wide; do
        env -i PATH= "./$previous" <"$n.json" >"$pass-$n"
        cmp "$n" "$pass-$n"
    done
    chmod 500 "$pass-wide"
    previous="$pass-wide"
done
sha256sum reader {compiler,wide}.json {once,twice}-{compiler,wide}
