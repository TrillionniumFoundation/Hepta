#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Extend large scalar parameters and rebuild both FRAMES compilers twice.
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
cp "$here/wparams.hia.inc" .
sha256sum --check --strict <<'EARLIER'
e3364ea1cad5ef8c3c895bf406bba9a0191a762295ca70731e46631846bb5e75  compiler.hepta
0f6caa95814cbef281243f9289142c68cf997c7d3ad0ab931fd9b7c968431da2  wide.hepta
47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425  reader
ecf5b6e1a9529725ed3edb12801c9db224f10c7f215103a54de83edeaaf429d0  prior
EARLIER
chmod 500 prior reader
for n in compiler wide; do
    mv "$n.hepta" "$n.parent"
    sed '
/^fn modulem0_f2(/,/^end$/{
 s/v64:u64 = const() {"value":16}/admit:bool = const() {"value":true}/
 s/v65:bool = compare.ge(v48,v64)/v65:bool = call(v46,v48,v63,admit) {"function":"large_reject"}/
 /^  v12[1-4]:u64 = /d
 s/v125:u64 = int.add.wrap(v122,v124)/v125:u64 = call(v113,v110) {"function":"large_param_type_at"}/
 /^  v18[0-3]:u64 = /d
 s/v184:u64 = int.add.wrap(v181,v183)/v184:u64 = call(v179,v163) {"function":"large_slot_address"}/
 /^  v1\(8[6-9]\|90\):u64 = /d
 s/v191:u64 = int.add.wrap(v190,v183)/fieldshift:u64 = const() {"value":8}\n  v191:u64 = int.add.wrap(v184,fieldshift)/
 /^  v2\(3[7-9]\|40\):u64 = /d
 s/v241:u64 = int.add.wrap(v238,v240)/v241:u64 = call(v227,v224) {"function":"large_param_type_at"}/
}
/^fn modulem0_f3(/,/^end$/{
 s/v246:u64 = call(v240,v243,v244,v242)/resources:u64 = call(v244) {"function":"graph_count"}\n  v246:u64 = call(v240,v243,resources,v242)/
}
/^fn modulem0_f4(/,/^end$/{
 s/v54:u64 = const() {"value":16}/one:u64 = const() {"value":1}\n  two:u64 = const() {"value":2}\n  edge:bool = compare.eq(v39,one)\n  invoke:bool = compare.eq(v39,two)\n  allowed:bool = bool.or(edge,invoke)/
 s/v55:bool = compare.ge(v40,v54)/v55:bool = call(v38,v40,v53,allowed) {"function":"large_reject"}/
}
/^fn modulem0_f5(/,/^end$/{
 s/v82:u64 = call(v69,v73,v81)/resources:u64 = call(v81) {"function":"graph_count"}\n  v82:u64 = call(v69,v73,resources)/
 /^  v21[4-7]:u64 = /d
 s/v218:u64 = int.add.wrap(v215,v217)/expected:u64 = call(v191,v193) {"function":"large_slot_address"}\n  field:u64 = const() {"value":8}\n  v218:u64 = int.add.wrap(expected,field)/
 /^  v26[45]:u64 = /d
 s/v268:u64 = int.add.wrap(v265,v267)/v268:u64 = call(v247,v249) {"function":"large_slot_address"}/
 /^  v27[01]:u64 = /d
 s/v272:u64 = int.add.wrap(v271,v267)/delta:u64 = const() {"value":8}\n  v272:u64 = int.add.wrap(v268,delta)/
}
/^fn modulem0_f6(/,/^end$/{
 s/v87:u64 = call(v53,v55,v86)/two:u64 = const() {"value":2}\n  argmode:u64 = select(v74,v86,two)\n  v87:u64 = call(v53,v55,argmode)/
 /^  v69[12]:u64 = /d
 s/v693:u64 = int.add.wrap(v692,v687)/v693:u64 = call(v665,v666) {"function":"large_param_type_at"}/
 /^  v\(79[89]\|80[01]\):u64 = /d
 s/v802:u64 = int.add.wrap(v799,v801)/v802:u64 = call(v768,v769) {"function":"large_param_type_at"}/
}
/^fn modulem0_f14(/,/^end$/{
 /^  v\(8[89]\|9[01]\):u64 = /d
 s/v92:u64 = int.add.wrap(v89,v91)/v92:u64 = call(v76,v79) {"function":"large_param_type_at"}/
}
/^fn modulem0_f103(/,/^end$/{
 /^  v18[3-6]:u64 = /d
 s/v187:u64 = int.add.wrap(v184,v186)/v187:u64 = call(v172,v177) {"function":"large_param_type_at"}/
}
/^fn large_limit(/,/^end$/{
 /^end$/r wparams.hia.inc
}' "$n.parent" >"$n.hepta"
done
sha256sum --check --strict <<'SOURCES'
cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6  compiler.hepta
79220cbdbeaef0bbbbbce91c23ca6b0403d3a4688e93cd4415047a9e1d2eb064  wide.hepta
SOURCES
for n in compiler wide; do
    env -i PATH= ./reader <"$n.hepta" >"$n.json"
    env -i PATH= ./prior <"$n.hepta" >"seed/$n"
done
sha256sum --check --strict <<'PRODUCTS'
6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b  seed/compiler
b625f2e0a12b7907b1051745951a836f3099fb78624b1aa4a10e45456b9894e9  seed/wide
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
sha256sum wparams.hia.inc {compiler,wide}.{hepta,json} second/{compiler,wide}
