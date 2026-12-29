#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Share shape thresholds with the Core input path and rebuild both FRAMES compilers twice.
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
cp "$here/count.hia.inc" .
sha256sum --check --strict <<'EARLIER'
81cb530eac095680d25598f1bd1e0d49373a8c460d24b915534bc0db51a37280  compiler.hepta
ea6dd0142965e21411ad630c6dc6a9ef392f228f8c421e6ddb131e72c645a78d  wide.hepta
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
c209c03e534402216d572b287cb8f00fd285540660ceb5cc173dfc5b7bdcd88f  prior
EARLIER
chmod 500 prior reader
for n in compiler wide; do
    mv "$n.hepta" "$n.parent"
    sed '
/^fn choose_size(/,/^end$/{
 /^  first:u64 = /d
 /^  plain:bool = /d
 /^  maxfn:u64 = /i\  choice:u64 = call(w,encoded,fns,blocks,ops) {"function":"choose_counted"}\n  ret(choice)\nend\nfn choose_counted(w:mutbuf,encoded:u64,fns:u64,blocks:u64,ops:u64) -> (u64) effects(read,write,trap) entry(start)\nblock start(w:mutbuf,encoded:u64,fns:u64,blocks:u64,ops:u64)\n  saved:usize = const() {"value":15728640}\n  first:u64 = const() {"value":1}\n  plain:bool = compare.eq(encoded,first)
 /^end$/r count.hia.inc
}
/^fn pipeline(/,/^end$/{
 /^block render(/a\  selected:u64 = call(w1,d1,bounded1) {"function":"choose_core_size"}
}' "$n.parent" >"$n.hepta"
done
sha256sum --check --strict <<'SOURCES'
ed5c08dc016fbe607b03c8bf8a6078d526c07df4e3872869d687ca3aec8c0cdf  compiler.hepta
a4e73905540c39921a8be9395dc44427bda006df6bf67a03ce6b528b64a6ac83  wide.hepta
SOURCES
for n in compiler wide; do
    env -i PATH= ./reader <"$n.hepta" >"$n.json"
    env -i PATH= ./prior <"$n.hepta" >"seed/$n"
done
sha256sum --check --strict <<'PRODUCTS'
9e6c78e85059ed5fc09ee5f2b5df79e30c29e76152dca2aca2114149bc0d8d5a  seed/compiler
ba2900ee4175a89d0856d7c446e0d8f1dec08a07dae1012b4ff3b42f5ccbdcd2  seed/wide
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
sha256sum count.hia.inc {compiler,wide}.{hepta,json} second/{compiler,wide}
