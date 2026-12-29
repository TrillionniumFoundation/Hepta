#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Extend the extended v9 executable path and rebuild both FRAMES compilers twice.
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
cp "$here/large.hia.inc" .
sha256sum --check --strict <<'EARLIER'
05bb05c46ad313318cc187c9c7a789598ed6d5e3ee6411976761dafc8f535d34  compiler.hepta
a582da9410e3e56371eb36eccfed15662d0681a12941a79218e2c54a5cc02605  wide.hepta
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
2e7f0b78633f88cc14c554435ab4e4d1d885c98de55bd98cf959b0eb360c4588  prior
EARLIER
chmod 500 prior reader
for n in compiler wide; do
    mv "$n.hepta" "$n.parent"
    sed '
/^fn modulem0_f6(/,/^end$/s/v891:u64 = const() {"value":512}/v891:u64 = call(v724) {"function":"result_stack"}/
/^fn modulem0_f68(/,/^end$/{
 s/v65:u64 = const() {"value":3}/v65:u64 = call(v56) {"function":"large_limit"}/
 s/v84:u64 = const() {"value":296}/v84:u64 = call(v74) {"function":"result_prefix"}/
 s/v89:u64 = const() {"value":304}/width:u64 = const() {"value":8}\n  v89:u64 = int.add.wrap(v84,width)/
}
/^fn modulem0_f69(/,/^end$/{
 s/v29:u64 = const() {"value":296}/v29:u64 = call(v22) {"function":"result_prefix"}/
 s/v34:u64 = const() {"value":304}/width:u64 = const() {"value":8}\n  v34:u64 = int.add.wrap(v29,width)/
}
/^fn modulem0_f93(/,/^end$/{
 s/v51:u64 = const() {"value":3}/v51:u64 = call(v40) {"function":"large_limit"}/
 /^  v184:u64 = const() {"value":184}$/i\  guard:u64 = call(v173,v174,v175) {"function":"large_results"}
 /^end$/r large.hia.inc
}
/^fn modulem0_f94(/,/^end$/{
 s/"value":216}/"value":272}/
 s/"value":400}/"value":1216}/
 s/v186:u64 = const() {"value":296}/v186:u64 = call(v176) {"function":"result_prefix"}/
}
/^fn modulem0_f95(/,/^end$/{
 s/v97:u64 = const() {"value":296}/v97:u64 = call(v86) {"function":"result_prefix"}/
 s/v102:u64 = const() {"value":304}/width:u64 = const() {"value":8}\n  v102:u64 = int.add.wrap(v97,width)/
 s/v289:u64 = const() {"value":512}/v289:u64 = call(v269) {"function":"result_stack"}/
 s/v320:u64 = const() {"value":512}/v320:u64 = call(v300) {"function":"result_stack"}/
}
/^fn modulem0_f103(/,/^end$/s/"value":216}/"value":272}/
/^fn modulem0_f106(/,/^end$/s/"value":216}/"value":272}/' "$n.parent" >"$n.hepta"
done
sha256sum --check --strict <<'SOURCES'
81cb530eac095680d25598f1bd1e0d49373a8c460d24b915534bc0db51a37280  compiler.hepta
ea6dd0142965e21411ad630c6dc6a9ef392f228f8c421e6ddb131e72c645a78d  wide.hepta
SOURCES
for n in compiler wide; do
    env -i PATH= ./reader <"$n.hepta" >"$n.json"
    env -i PATH= ./prior <"$n.hepta" >"seed/$n"
done
sha256sum --check --strict <<'PRODUCTS'
3f63a46e36a07b046df9ec0711aca8f5dc89cb74bd77e43abcd4d9fba3c1b011  seed/compiler
c209c03e534402216d572b287cb8f00fd285540660ceb5cc173dfc5b7bdcd88f  seed/wide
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
sha256sum large.hia.inc {compiler,wide}.{hepta,json} second/{compiler,wide}
