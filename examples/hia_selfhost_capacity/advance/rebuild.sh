#!/bin/bash
# Build the linked first-pass driver using the two pinned HIA compilers.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh DIRECT_BUILD FUNCTIONS_BUILD CALLS_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$4"
cp -- "$1"/{nominal_json,composite_types,composite_constructor_owner,composite_constructor_render,composite_function_admit,composite_function_render,composite_outer_owner,composite_outer_render}.hepta.flat "$4/"
cp -- "$2"/borrowed.{envelope,admission}.hepta "$4/"
cp -- "$3"/{tuples,borrowed,borrowed.link.hepta} "$4/"
cp -- "$here"/{resize.hepta,extract.hepta,input.sha256,output.sha256} "$here"/*.len "$here"/*.hia.inc "$4/"
cp -- "$here/../borrowed/author.hepta" "$4/"
cd -- "$4"
pin() {
    local sum
    sum=$(sha256sum < "$1")
    [[ $2 == "${sum%% *}" ]] || { echo "unexpected $1" >&2; exit 1; }
}
pin input.sha256 ecb5edd9da16223a58664361722100103117ff4e7370889038626d5991843cd5
pin output.sha256 c4a8d339056569235a6a91d7590d929e204e23659b134143aefe6a8b787c63c4
sha256sum --check --strict --status input.sha256
declare -A expected
while read -r hash key; do expected[$key]=$hash; done < output.sha256
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$cc.out/$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$cc.out/$3" "${expected[$3]}"
}
splice() {
    local section=$1
    cat "$section.len" author.hepta > request
    emit "./$cc.out/resize" request "$section.author.hepta"
    emit "./$cc" "$cc.out/$section.author.hepta" "$section.author"
    chmod 500 "$cc.out/$section.author"
    cat "$2" "$section.hia.inc" > request
    emit "./$cc.out/$section.author" request "$section"
}
chmod 500 tuples borrowed
for cc in tuples borrowed; do
    mkdir "$cc.out"
    emit "./$cc" resize.hepta resize
    emit "./$cc" extract.hepta extract
    chmod 500 "$cc.out/resize" "$cc.out/extract"
    splice table borrowed.link.hepta
    splice constructor borrowed.envelope.hepta
    splice registry borrowed.admission.hepta
    emit "./$cc" "$cc.out/table" link
    chmod 500 "$cc.out/link"
    cat "$cc.out"/{constructor,registry} {forward,messages,dispatch,loop,imports}.hia.inc > "$cc.out/main"
    pin "$cc.out/main" "${expected[main]}"
    emit "./$cc.out/link" "$cc.out/main" prefix
    emit "./$cc.out/extract" nominal_json.hepta.flat f0
    emit "./$cc.out/extract" composite_constructor_owner.hepta.flat c0
    emit "./$cc.out/extract" composite_constructor_render.hepta.flat r0
    emit "./$cc.out/extract" composite_types.hepta.flat t0
    emit "./$cc.out/extract" composite_function_admit.hepta.flat a0
    emit "./$cc.out/extract" composite_outer_owner.hepta.flat b0
    emit "./$cc.out/extract" composite_outer_render.hepta.flat x0
    emit "./$cc.out/extract" composite_function_render.hepta.flat y0
    cat "$cc.out"/{prefix,f0,c0,r0,t0,a0,b0,x0,y0} > "$cc.out/flow"
    (cd "$cc.out"; sha256sum --check --strict --status ../output.sha256)
done
for key in "${!expected[@]}"; do cmp "tuples.out/$key" "borrowed.out/$key"; done
sha256sum --check --strict --status input.sha256
cp -- borrowed.out/flow flow
chmod 500 flow
sha256sum borrowed.out/{table,link,main,prefix} flow
