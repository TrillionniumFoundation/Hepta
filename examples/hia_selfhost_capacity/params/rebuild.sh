#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Extend v9 scalar parameters and rebuild both FRAMES compilers twice.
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
cp "$here/params.hia.inc" .
sha256sum --check --strict <<'EARLIER'
ed5c08dc016fbe607b03c8bf8a6078d526c07df4e3872869d687ca3aec8c0cdf  compiler.hepta
a4e73905540c39921a8be9395dc44427bda006df6bf67a03ce6b528b64a6ac83  wide.hepta
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
ba2900ee4175a89d0856d7c446e0d8f1dec08a07dae1012b4ff3b42f5ccbdcd2  prior
EARLIER
chmod 500 prior reader
for n in compiler wide; do
    mv "$n.hepta" "$n.parent"
    sed '
/^fn f2(/,/^end$/{
 /^  v12[1-4]:u64 = /d
 /^  v2\(3[7-9]\|40\):u64 = /d
}
/^fn f6(/,/^end$/{
 /^  v72[12]:u64 = /d
 /^  v86[6-9]:u64 = /d
}
/^fn f14(/,/^end$/{
 /^  v1\(39\|4[0-2]\):u64 = /d
}
/^fn f103(/,/^end$/{
 /^  v18[3-6]:u64 = /d
}
/^fn f2(/,/^end$/{
 s/v125:u64 = int.add.wrap(v122,v124)/v125:u64 = call(v113,v110) {"function":"param_type_at"}/
 s/v241:u64 = int.add.wrap(v238,v240)/v241:u64 = call(v227,v224) {"function":"param_type_at"}/
}
/^fn f6(/,/^end$/{
 s/v723:u64 = int.add.wrap(v722,v717)/v723:u64 = call(v695,v696) {"function":"param_type_at"}/
 s/v870:u64 = int.add.wrap(v867,v869)/v870:u64 = call(v836,v837) {"function":"param_type_at"}/
}
/^fn f14(/,/^end$/s/v143:u64 = int.add.wrap(v140,v142)/v143:u64 = call(v127,v130) {"function":"param_type_at"}/
/^fn f103(/,/^end$/s/v187:u64 = int.add.wrap(v184,v186)/v187:u64 = call(v172,v177) {"function":"param_type_at"}/
/^fn argument_limit(/,/^end$/{
 s/  reject:bool = bool.not(fits)/  two:u64 = const() {"value":2}\n  invoke:bool = compare.eq(selector,two)\n  use:bool = bool.or(edge,invoke)\n  candidate:bool = call(data,index,kind) {"function":"extra_param"}\n  extended:bool = bool.and(use,candidate)\n  accept:bool = bool.or(fits,extended)\n  reject:bool = bool.not(accept)/
}
/^fn parameter_limit(/,/^end$/{
 s/  reject:bool = bool.not(fits)/  one:u64 = const() {"value":1}\n  header:bool = compare.eq(mode,one)\n  use:bool = bool.or(header,blockmode)\n  candidate:bool = call(data,index,kind) {"function":"extra_param"}\n  extended:bool = bool.and(use,candidate)\n  accept:bool = bool.or(fits,extended)\n  reject:bool = bool.not(accept)/
 /^end$/r params.hia.inc
}' "$n.parent" >"$n.hepta"
done
sha256sum --check --strict <<'SOURCES'
e3364ea1cad5ef8c3c895bf406bba9a0191a762295ca70731e46631846bb5e75  compiler.hepta
0f6caa95814cbef281243f9289142c68cf997c7d3ad0ab931fd9b7c968431da2  wide.hepta
SOURCES
for n in compiler wide; do
    env -i PATH= ./reader <"$n.hepta" >"$n.json"
    env -i PATH= ./prior <"$n.hepta" >"seed/$n"
done
sha256sum --check --strict <<'PRODUCTS'
ac23c200a63897fc6704446d7807ce421219e6014cfd30e096f9f4edd5217362  seed/compiler
ecf5b6e1a9529725ed3edb12801c9db224f10c7f215103a54de83edeaaf429d0  seed/wide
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
sha256sum params.hia.inc {compiler,wide}.{hepta,json} second/{compiler,wide}
