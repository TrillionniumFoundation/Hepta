#!/bin/bash
# Offline Linux x86-64 replay. Bash handles files, deadlines and comparisons.
# All compilation, record construction, framing and packing run in HIA.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$1
mkdir -m 700 -- "$3"
cd -- "$3"
mkdir source
cp -- "$2" seed
check() {
    printf '%s  %s\n' "$2" "$1" | sha256sum --check --strict --quiet -
}
check seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
chmod 500 seed
# Work from private copies, including the two profile selectors.
while read -r digest path; do
    name=source/${path##*/}
    cp -- "$root/$path" "$name"
    check "$name" "$digest"
done <<'INPUTS'
bc4534f729a2d001e7c0a52d7e818570264e68c93042718e2675960cbd0ccbab  examples/hia_bootstrap/core_workspace_json.hepta
24feca81c641dadd527b09826e89d9f906386cadfdfe24d72ea5d4ccf5b5aab3  examples/hia_bootstrap/core_admission.hepta
10c996531630399d1c635c83bdbcd2fe684c68b23c62d5acd5ab60bb28d1fd65  examples/hia_bootstrap/core_json_frontend.hepta
7fc8a52b1ad856871306fb393587552fcd6768e1506029426604237995e006b2  examples/hia_bootstrap/core_workspace_pipeline_packer.hepta
30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35  examples/hia_bootstrap/selfhost.hepta
0c9391853667c87ff0052ea28c520bf4e2783d897bf236ec4471d717874aa3e5  examples/hia_bootstrap/workspace_build.hepta
f9ada3d7729ba164512e56c991b2635542e55a3095e93c7857765e67da857b4d  examples/hia_bootstrap/workspace_bridge.hepta
63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d  examples/hia_bootstrap/native_filter_packer.hepta
b7528ad3cc768fdf6489a177f5c5a8c01b9bc96e80bce39610958e44aa4801c0  experiments/hia_agent_rebuild/agent_rebuild.hepta
39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f  examples/hia_bootstrap/elf_static_linker.hepta
2898c8cc5b0a9ff354675ea9bd71db3b0d5e9fa56b483010e02d9616ac15fbc4  examples/hia_bootstrap/filter_build.hepta
4a7f798fbdfee5f3c74442222cf3ade5b98a39759ba3857955607ad7445829cb  experiments/hia_native_workspace_build/link_start.hepta
INPUTS

run() {
    timeout 20 "./$1"
}
run seed < source/agent_rebuild.hepta > record
check record 285d3740d8593cfd7f3ceb967d266bb48dbb902d09d6ae2a67f7d9ef43d251ea
chmod 500 record
{ printf S; cat source/selfhost.hepta; } | run record | run seed > compiler
cmp seed compiler
chmod 500 compiler
run compiler < source/workspace_bridge.hepta > bridge
check bridge 0ccc9940193db3ff8f2d6ba62cf00202fc0b059f40e065dad31803ec64bc2728
chmod 500 bridge
{ printf PM; cat source/native_filter_packer.hepta; } | run bridge | run compiler > transport
check transport 058b877342228bed3e83196e96d1929f0b04ef5df61a477b25cf923a6eef4763
chmod 500 transport

component() {
    run compiler < "source/$1.hepta" > "$2.flat"
    check "$2.flat" "$3"
    { printf L; cat "$2.flat"; } | run record > "$2.record"
}
component workspace_build frame 3e13fcbf4db607d808138f785e92a413299f5950b2900cec12970f7d898897ed
component core_workspace_pipeline_packer pack e8e39dc211425182a13dd82ee27055721ae1fb518c79ca1a70de386de8eb7899
{ printf FM; cat frame.record; } | run bridge | run transport > frame
{ printf FB; cat pack.record; } | run bridge | run transport > pack
check frame 36e16cf8b5a8242eb0a294c15e0c534b9e8fb5fbd01dffe0749f3ea6ec603770
check pack 5a8759f5894ed381b2bd1a68890f31f91b8aff2625c42fb095136726ea3d8501
chmod 500 frame pack
component core_workspace_json workspace b1e1660c8ef9095d6e3797f43fffc8af14d19d354bb24bf8b7ffe1c4bd465dcc
component core_admission admission f4141e33a2d7016cbe839b712999924b01b4784e8701b716592a5ff0e6a780ea
component core_json_frontend frontend d4aadf3c6639cdf9b1d77a314c70b15deb9073b9da3692b2d332157a769792ef
component selfhost selfhost b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
refuse() {
    local rc=0
    run "$1" > "$2.out" 2> "$2.err" || rc=$?
    [[ $rc == 2 && ! -s "$2.out" && ! -s "$2.err" ]]
}
cat admission.record workspace.record frontend.record selfhost.record | refuse frame swapped
{ printf L; cat compiler; } | run record > executable.record
cat workspace.record admission.record frontend.record executable.record | refuse frame executable
cat workspace.record admission.record frontend.record selfhost.record | run frame > bundle
{ cat bundle; printf '!'; } | refuse pack trailing
run pack < bundle > candidate
check candidate fdfcbd238cb05abef48ae7c0caf184c27c15ce1b0af230fe2d71cacf327d7046
chmod 500 candidate
printf '{}' | refuse candidate invalid
run compiler < source/filter_build.hepta > filter
check filter 50024c054c1ff46a0b95efa7fcf3bd8303b1a1df4946b094362bc29bafbece47
chmod 500 filter
component elf_static_linker linker 86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca
{ printf FL; cat linker.record; } | run filter | run transport > linker
check linker 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4
chmod 500 linker
printf HIALNK01 | refuse linker incomplete
run compiler < source/link_start.hepta > link-start
check link-start 7b534b3ddf1901f8f82523450f45094b94c95c9667e6c394c9df9d4b8f68ebbf
chmod 500 link-start
refuse link-start empty < /dev/null
mv linker hia-elf-link
mv candidate hia-workspace-compile
sha256sum seed compiler *.flat bundle hia-workspace-compile hia-elf-link link-start
