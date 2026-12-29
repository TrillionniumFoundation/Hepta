#!/bin/bash
# Candidate experiment only. Verify the combined Core body with explicit larger scratch.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 5 ]]; then
    echo 'Usage: bash combine.sh VERIFY_BUILD DIRECT_BUILD MULTI_BUILD PARSER NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$5"
cp -- "$1"/{core_admission.hepta,core_admission_cli_packer.hepta,hia-verify-core,tuples,borrowed} "$5/"
cp -- "$here/author.hepta" "$5/frame_builder.hepta"
cp -- "$here"/{kernel,command}.{len,hia.inc} "$here"/{join.hepta,bindings.list,combine.sha256} "$5/"
cp -- "$here"/../borrowed/author.hepta "$here"/../advance/resize.hepta "$5/"
cp -- "$here"/../multi/output.sha256 "$3"/borrowed.out/driver "$5/"
cp -- "$4" "$5/parse"
direct=$(realpath -e -- "$2")
cd -- "$5"
pin() {
    local digest
    digest=$(sha256sum < "$1")
    [[ "$2" == "${digest%% *}" ]] || { echo "Unexpected $1" >&2; exit 1; }
}
emit() {
    timeout -k 2 60 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic
    [[ -s $3 && ! -s diagnostic ]]
    if [[ $# == 4 ]]; then pin "$3" "$4"; fi
}
check() {
    local code=0
    timeout -k 2 90 env -i PATH= "$1" < "$2" > response 2> diagnostic || code=$?
    [[ $3 == "$code" && ! -s response && ! -s diagnostic ]] || { echo "$1 $2 returned $code" >&2; exit 1; }
}
pin combine.sha256 f2058376814fa8bc69b4d308945efd11babf04037039d8515d9d63f74fc28def
sha256sum --check --strict --status combine.sha256
pin output.sha256 d8cd4008f20ae3e473ea0b78aa576273a5b26604671ab0416ff21b64cffeb5a4
pin driver "$(awk '$2=="driver"{print $1}' output.sha256)"
pin hia-verify-core 1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b
pin parse ccffbb8013a829b0bfe30b1e4f93c63460248fcc89f6ab228a05b5504b49ae9c
pin tuples f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece
pin borrowed a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
chmod 500 parse tuples borrowed hia-verify-core
cat core_admission.hepta core_admission_cli_packer.hepta > bundle
pair() {
    local cc
    for cc in tuples borrowed; do
        emit "./$cc" "$1" "$cc.out/$2"
    done
    cmp "tuples.out/$2" "borrowed.out/$2"
    cp -- "borrowed.out/$2" "$2"
    chmod 500 "$2"
}
mkdir tuples.out borrowed.out
pair resize.hepta resize
pin resize f133726552683599a2753c2b37a6d2ce19db5f3146e7d017bdbc1563ab678d3e
pair frame_builder.hepta frame_builder
pair join.hepta join
for section in kernel command; do
    cat "$section.len" author.hepta > input
    emit ./resize input "$section.author.hepta"
    pair "$section.author.hepta" "$section.author"
    cat bundle "$section.hia.inc" > request
    emit "./$section.author" request "$section.hepta"
    if [[ $section == kernel ]]; then
        pin kernel.hepta 452cab2e4fa3b5e897feb88b202fe230cb63d62b5ccb0a2dd650a95bef8696c8
    else
        pin command.hepta 0ec30c0a355e244c92f83d9239d2ab5b4edfd174826b8b1a06fe1add0a9f8c1f
    fi
    pair "$section.hepta" "$section"
done
emit ./frame_builder kernel frame
{ printf 'HIACV001\134\341\007\0\0\0\0\0'; cat kernel; } | cmp - frame
emit ./command frame candidate
chmod 500 candidate
{ printf C0; cat driver; } > request
emit ./join request controller.hepta
cat controller.hepta "$here/../multi/imports.hia.inc" | cmp - driver
emit ./parse controller.hepta controller.json
check ./hia-verify-core controller.json 2
check ./candidate controller.json 2
{ printf A0; cat controller.json; } > request
emit ./join request prefix
fragments=(prefix)
while read -r alias module source raw fragment; do
    cp -- "$direct/$module.hepta" "$alias.hepta"
    pin "$alias.hepta" "$source"
    emit ./parse "$alias.hepta" "$alias.json" "$raw"
    check ./hia-verify-core "$alias.json" 0
    check ./candidate "$alias.json" 0
    { printf '%s' "$alias"; cat "$alias.json"; } > request
    emit ./join request "$alias.fragment" "$fragment"
    fragments+=("$alias.fragment")
done < bindings.list
[[ ${#fragments[@]} == 13 ]]
cat "${fragments[@]}" > aggregate.json
[[ $(wc -c < aggregate.json) -le 8388608 ]]
check ./hia-verify-core aggregate.json 3
check ./candidate aggregate.json 0
{ cat "${fragments[@]:0:12}"; printf ']}'; } > missing.json
check ./candidate missing.json 2
cat prefix f0.fragment "${fragments[@]:1}" > duplicate.json
check ./candidate duplicate.json 2
sha256sum kernel command candidate join controller.json aggregate.json missing.json duplicate.json
