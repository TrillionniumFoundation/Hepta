#!/bin/bash
# Build the linked lowering driver and stream decoder using the two pinned HIA compilers.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh DIRECT_BUILD LOWER_BUILD NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$3"
cp -- "$1"/{nominal_json,composite_types,composite_constructor_owner,composite_constructor_render,composite_function_admit,composite_function_render,composite_outer_owner,composite_outer_render,composite_function_records,composite_function_advanced,composite_function_terms,task_helpers}.hepta.flat "$3/"
cp -- "$1"/render "$2"/{tuples,borrowed} "$2"/borrowed.out/{table_edit,driver,unpack.hepta} "$3/"
cp -- "$here"/../advance/{resize.hepta,extract.hepta} "$here"/{input.sha256,output.sha256} "$here"/*.len "$here"/*.hia.inc "$3/"
cp -- "$here/../borrowed/author.hepta" "$3/"
cd -- "$3"
pin() {
    local sum
    sum=$(sha256sum < "$1")
    [[ $2 == "${sum%% *}" ]] || { echo "unexpected $1" >&2; exit 1; }
}
pin input.sha256 5681cdb00ec31f498bc32f1f59f638f4b1639ff43af9af5419739f9d6a3ffe8d
pin output.sha256 d8cd4008f20ae3e473ea0b78aa576273a5b26604671ab0416ff21b64cffeb5a4
sha256sum --check --strict --status input.sha256
declare -A expected
while read -r hash key; do expected[$key]=$hash; done < output.sha256
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$cc.out/$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$cc.out/$3" "${expected[$3]}"
}
splice() {
    local section=$1 tag=$3
    cat "$tag.len" author.hepta > request
    emit "./$cc.out/resize" request "$section.author.hepta"
    emit "./$cc" "$cc.out/$section.author.hepta" "$section.author"
    chmod 500 "$cc.out/$section.author"
    cat "$2" "$tag.hia.inc" > request
    emit "./$cc.out/$section.author" request "$section"
}
cat unpack.hepta driver > bundle
chmod 500 tuples borrowed
for cc in tuples borrowed; do
    mkdir "$cc.out"
    emit "./$cc" resize.hepta resize
    emit "./$cc" extract.hepta extract
    chmod 500 "$cc.out/resize" "$cc.out/extract"
    splice table_edit table_edit table
    splice handoff driver driver
    splice decimal bundle decimal
    splice decode bundle decode
    emit "./$cc" "$cc.out/table_edit" link
    chmod 500 "$cc.out/link"
    cat "$cc.out"/{handoff,decimal} {outer,control,schema,wire,lease,imports}.hia.inc > "$cc.out/driver"
    pin "$cc.out/driver" "${expected[driver]}"
    emit "./$cc.out/link" "$cc.out/driver" prefix
    cat unpack.hia.inc "$cc.out/decode" > "$cc.out/unpack.hepta"
    pin "$cc.out/unpack.hepta" "${expected[unpack.hepta]}"
    emit "./$cc" "$cc.out/unpack.hepta" unpack
    emit "./$cc.out/extract" nominal_json.hepta.flat f0
    emit "./$cc.out/extract" composite_constructor_owner.hepta.flat c0
    emit "./$cc.out/extract" composite_constructor_render.hepta.flat r0
    emit "./$cc.out/extract" composite_types.hepta.flat t0
    emit "./$cc.out/extract" composite_function_admit.hepta.flat a0
    emit "./$cc.out/extract" composite_outer_owner.hepta.flat b0
    emit "./$cc.out/extract" composite_outer_render.hepta.flat x0
    emit "./$cc.out/extract" composite_function_render.hepta.flat y0
    emit "./$cc.out/extract" composite_function_records.hepta.flat g0
    emit "./$cc.out/extract" composite_function_advanced.hepta.flat j0
    emit "./$cc.out/extract" composite_function_terms.hepta.flat k0
    emit "./$cc.out/extract" task_helpers.hepta.flat z0
    cat "$cc.out"/{prefix,f0,c0,r0,t0,a0,b0,x0,y0,g0,j0,k0,z0} > "$cc.out/flow"
    (cd "$cc.out"; sha256sum --check --strict --status ../output.sha256)
done
for key in "${!expected[@]}"; do cmp "tuples.out/$key" "borrowed.out/$key"; done
sha256sum --check --strict --status input.sha256
cp -- borrowed.out/{flow,unpack} .
chmod 500 flow unpack render
sha256sum borrowed.out/{table_edit,link,driver,prefix} flow unpack
