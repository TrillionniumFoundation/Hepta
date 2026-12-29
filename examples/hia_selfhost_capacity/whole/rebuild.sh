#!/bin/bash
# Emit the full verified aggregate directly. No external machine bodies are supplied to the emitter.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh MULTI_BUILD COMBINED_CHECK FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
base=$(realpath -e -- "$3/examples/hia_bootstrap")
mkdir -m 700 -- "$4"
cp -- "$here"/{input.sha256,edits.hia.inc,extent.len,providers.list,rename.hepta,wrap.hepta,diagnose.hia.inc} "$4/"
cp -- "$here/../advance/resize.hepta" "$here/../borrowed/author.hepta" "$here/../multi"/{imports.hia.inc,output.sha256} "$4/"
cp -- "$base"/{selfhost.hepta,native_filter_packer.hepta} "$4/"
cp -- "$1"/{tuples,borrowed,flow} "$1"/borrowed.out/driver "$4/"
cp -- "$2"/{controller.hepta,aggregate.json,candidate,parse,hia-verify-core} "$4/"
cd -- "$4"
pin() {
    local digest
    digest=$(sha256sum < "$1")
    [[ "$2" == "${digest%% *}" ]] || { echo "Unexpected $1 $digest" >&2; exit 1; }
}
emit() {
    local code=0
    timeout -k 2 180 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic || code=$?
    if [[ $code != 0 || ! -s $3 || -s diagnostic ]]; then
        echo "Emission failed for $1 $2 to $3, status $code" >&2
        return 1
    fi
    if [[ $# == 4 ]]; then pin "$3" "$4"; fi
}
check() {
    local code=0
    timeout -k 2 180 env -i PATH= "$1" < "$2" > response 2> diagnostic || code=$?
    [[ $code == "$3" && ! -s response && ! -s diagnostic ]] || { echo "Unexpected $1 $2 status $code" >&2; exit 1; }
}
pair() {
    local cc
    for cc in tuples borrowed; do
        emit "./$cc" "$1" "$cc.out/$2"
    done
    cmp "tuples.out/$2" "borrowed.out/$2"
    cp -- "borrowed.out/$2" "$2"
    chmod 500 "$2"
}
pin input.sha256 01af3725b64649e7d2d42f33225486c4579f39d75ba9eb9fc5f2ac09a417e086
sha256sum --strict --check --status input.sha256
pin output.sha256 d8cd4008f20ae3e473ea0b78aa576273a5b26604671ab0416ff21b64cffeb5a4
pin driver "$(awk '$2=="driver"{print $1}' output.sha256)"
pin tuples f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece
pin borrowed a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
pin parse ccffbb8013a829b0bfe30b1e4f93c63460248fcc89f6ab228a05b5504b49ae9c
pin candidate a3d4dcfcb67b22d43cfa59fe2c2ce41d37487dc1f6d00d4e677642d57554e84c
pin hia-verify-core 1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b
pin aggregate.json 8cfbc99bd11104d563abaf834baca8069bbac137dcc34da472cdf4f0ff67258f
pin flow f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8
cat controller.hepta imports.hia.inc | cmp - driver
chmod 500 tuples borrowed parse hia-verify-core candidate
mkdir tuples.out borrowed.out
pair resize.hepta resize
pin resize f133726552683599a2753c2b37a6d2ce19db5f3146e7d017bdbc1563ab678d3e
pair rename.hepta rename
pair wrap.hepta wrap
cat extent.len author.hepta > request
emit ./resize request author.fixed.hepta
pair author.fixed.hepta edit
cat selfhost.hepta edits.hia.inc > request
emit ./edit request backend.hepta a8f034d5cf9e8045f647d12560eace9abf0582524c72f3b3f7894c435810c9d6
emit ./wrap native_filter_packer.hepta packer.hepta 325257b818ed07388b10ce6c8832f3c4df4caa22df8f95778ccab83e4500a3c7
for file in backend packer wrap rename; do
    emit ./parse "$file.hepta" "$file.json"
    check ./hia-verify-core "$file.json" 0
done
pair backend.hepta kernel
pair packer.hepta packer
emit ./wrap kernel frame
emit ./packer frame emitter
chmod 500 emitter
last=emitter
for stage in first second; do
    emit "./$last" backend.hepta "$stage.kernel"
    cmp kernel "$stage.kernel"
    emit "./$last" wrap.hepta "$stage.wrap"
    emit "./$last" packer.hepta "$stage.packer"
    cmp wrap "$stage.wrap"
    cmp packer "$stage.packer"
    chmod 500 "$stage.wrap" "$stage.packer"
    emit "./$stage.wrap" "$stage.kernel" "$stage.frame"
    cmp frame "$stage.frame"
    emit "./$stage.packer" "$stage.frame" "$stage"
    cmp emitter "$stage"
    chmod 500 "$stage"
    last=$stage
done
emit ./second selfhost.hepta recovered.flat b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
sha256sum emitter first second recovered.flat
emit ./parse controller.hepta controller.json
head -c -2 controller.json > checked.json
cp -- controller.hepta whole.hepta
header='{"schema":"hepta.hia.program.v9","module":"selfhost_exec","functions":['
while read -r alias module source body fragment; do
    cp -- "$base/$module.hepta" "$alias.hepta"
    pin "$alias.hepta" "$source"
    { printf '%s' "$alias"; cat "$alias.hepta"; } > request
    emit ./rename request "$alias.inc" "$body"
    cat "$alias.inc" >> whole.hepta
    { printf 'hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n'; cat "$alias.inc"; } > current.hepta
    emit ./parse current.hepta "$alias.json"
    check ./hia-verify-core "$alias.json" 0
    head -c "${#header}" "$alias.json" | cmp - <(printf '%s' "$header")
    {
        printf ','
        if [[ $alias == z0 ]]; then
            tail -c +"$((${#header}+1))" "$alias.json"
        else
            tail -c +"$((${#header}+1))" "$alias.json" | head -c -2
        fi
    } > "$alias.fragment"
    pin "$alias.fragment" "$fragment"
    cat "$alias.fragment" >> checked.json
done < providers.list
cmp aggregate.json checked.json
[[ $(wc -c < whole.hepta) == 2038791 ]]
check ./candidate checked.json 0
check ./hia-verify-core checked.json 3
check ./borrowed whole.hepta 3
sha256sum checked.json whole.hepta
if ! emit ./emitter whole.hepta direct; then
    # This diagnostic entry returns fixed compiler counters only. No candidate is released.
    { cat diagnose.hia.inc; tail -n +2 backend.hepta; } > explain.hepta
    pair explain.hepta explain.kernel
    emit ./wrap explain.kernel explain.frame
    emit ./packer explain.frame diagnose
    chmod 500 diagnose
    emit ./diagnose whole.hepta counters
    od -An -v -tu8 counters >&2
    exit 1
fi
cmp flow direct
emit ./second whole.hepta replay
cmp direct replay
sha256sum direct replay flow
sha256sum --check --strict --status input.sha256
