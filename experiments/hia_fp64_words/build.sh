#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Build the isolated assembler and the pinned research object. Never execute the object.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
D=$(dirname "$(realpath -e "$0")")
ROOT=$(realpath -e "$1")
SEED=$(realpath -e "$2")
SOURCE=$(realpath -e "$3")
mkdir -m700 "$4"
cd "$4"
check_file() {
    local hash
    hash=$(sha256sum < "$1")
    [[ "${hash%% *}" == "$2" ]] || { printf 'different %s\n' "$1" >&2; exit 1; }
}
check_file "$ROOT/examples/hia_bootstrap/selfhost.hepta" 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35
check_file "$D/research.patch" fba40711279c0d1747bfbd95edbd5d74e56a82086bbef300d2a9358327023e5b
check_file "$SEED" 5bc24e4c9d15015e0d18a2395b8eb04381cc5c096b205a9cee50da2e3166c8fe
check_file "$SOURCE" fb1ebf6b20c72edef76240dd5058cc603719b0d653cb19fff1688af1e0e720aa
cp "$ROOT/examples/hia_bootstrap/selfhost.hepta" stock.hepta
patch --batch --quiet --fuzz=0 -o research.hepta stock.hepta < "$D/research.patch"
check_file research.hepta cad66a3b44d4d3c527201ca23e9c6afecd8f0f1d3efe046ddb38cdba0dac6918
timeout 60 "$SEED" < research.hepta > hia-fp64-words
check_file hia-fp64-words 045dbcb4a3bef1a4e85367004ae15fdf6afcc3400b91387847b849109c761e20
chmod 500 hia-fp64-words
timeout 15 ./hia-fp64-words < "$SOURCE" > residual85.o
check_file residual85.o 22dde01c209fd59a41ec9eca5b2686caba75d10935fcb3dee03ae21177fccedd
sha256sum research.hepta hia-fp64-words residual85.o
