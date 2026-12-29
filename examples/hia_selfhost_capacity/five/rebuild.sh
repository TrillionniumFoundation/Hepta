#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Extend the small v9 executable path and rebuild both FRAMES compilers twice.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 && $(uname -sm) == 'Linux x86_64' ]] || exit 64
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
prev=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$2"
cd -P -- "$2"
mkdir seed first second
cp "$prev"/{compiler.hepta,wide.hepta,reader} .
cp "$prev/second/wide" prior
cp "$here/tuple_mode.hia.inc" .
sha256sum --check --strict <<'EARLIER'
d44a1f671dc90d3659a506e21b6f6b685143eec647d984e11b84a112ddeb6d7e  compiler.hepta
26e54915b4be821b28b19ee23986969b101ed7701ca1c1f4ec27787dadae7125  wide.hepta
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
9ca84379afa785579095ae5f95e83617579596bce66b214d74fb8e8bdee2144b  prior
EARLIER
chmod 500 prior reader
for n in compiler wide; do
    mv "$n.hepta" "$n.parent"
    sed '/^  expanded:bool = bool.and(admitted,restricted)$/{
        r tuple_mode.hia.inc
        d
    }' "$n.parent" >"$n.hepta"
done
sha256sum --check --strict <<'SOURCES'
f645bc39dca95e0196cabbc8693464244aa179c39d4084c92e210823c9aa08b1  compiler.hepta
3671e8a51905de4892bf19bba046d0e6c93c478eabcc480a84a532d41ab9720a  wide.hepta
SOURCES
for n in compiler wide; do
    env -i PATH= ./reader <"$n.hepta" >"$n.json"
    env -i PATH= ./prior <"$n.hepta" >"seed/$n"
done
sha256sum --check --strict <<'PRODUCTS'
bc77b175d36434fd7662cb6e20e3a2136b0ac9c24658d3eb5e57ea397081b4d0  seed/compiler
16817bb9d7e8ce10965b6200ccecb06ca3467dca0bd75b5319bfc532903abbc2  seed/wide
PRODUCTS
chmod 500 seed/{compiler,wide}
last=seed
for stage in first second; do
    for n in compiler wide; do
        for format in hepta json; do
            env -i PATH= "./$last/wide" <"$n.$format" >"$stage/$n.$format"
            cmp "$stage/$n.$format" "seed/$n"
            sha256sum "$stage/$n.$format"
        done
        cp "$stage/$n.hepta" "$stage/$n"
        chmod 500 "$stage/$n"
    done
    last=$stage
done
sha256sum tuple_mode.hia.inc {compiler,wide}.{hepta,json} second/{compiler,wide}
