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
cp "$here/six_scalar.hia.inc" .
sha256sum --check --strict <<'EARLIER'
f645bc39dca95e0196cabbc8693464244aa179c39d4084c92e210823c9aa08b1  compiler.hepta
3671e8a51905de4892bf19bba046d0e6c93c478eabcc480a84a532d41ab9720a  wide.hepta
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
16817bb9d7e8ce10965b6200ccecb06ca3467dca0bd75b5319bfc532903abbc2  prior
EARLIER
chmod 500 prior reader
for n in compiler wide; do
    mv "$n.hepta" "$n.parent"
    sed '/^fn f93(/,/^end$/{
    /^  v184:u64 = const() {"value":184}$/i\  scalar_guard:u64 = call(v173,v174,v175) {"function":"six_scalar"}
}
/^fn f94(/,/^end$/s/"value":1160}/"value":1216}/
/^fn tuple_limit(/,/^end$/{
    s/  ret(limit)/  size:u64 = select(local,six,limit)\n  ret(size)/
    /^end$/r six_scalar.hia.inc
}
/^fn result_stack(/,/^end$/s/  ret(at)/  six:u64 = const() {"value":6}\n  larger:bool = compare.eq(count,six)\n  begin:u64 = const() {"value":480}\n  offset:u64 = select(larger,begin,at)\n  ret(offset)/' "$n.parent" >"$n.hepta"
done
sha256sum --check --strict <<'SOURCES'
05bb05c46ad313318cc187c9c7a789598ed6d5e3ee6411976761dafc8f535d34  compiler.hepta
a582da9410e3e56371eb36eccfed15662d0681a12941a79218e2c54a5cc02605  wide.hepta
SOURCES
for n in compiler wide; do
    env -i PATH= ./reader <"$n.hepta" >"$n.json"
    env -i PATH= ./prior <"$n.hepta" >"seed/$n"
done
sha256sum --check --strict <<'PRODUCTS'
d144296f68de746707b51db655ee7c9dbcfe3fac8f44abcebd0b3d19bb01d69c  seed/compiler
2e7f0b78633f88cc14c554435ab4e4d1d885c98de55bd98cf959b0eb360c4588  seed/wide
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
sha256sum six_scalar.hia.inc {compiler,wide}.{hepta,json} second/{compiler,wide}
