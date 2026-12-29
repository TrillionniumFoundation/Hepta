#!/bin/bash
# Build one opt-in checked Core JSON to machine command and reproduce its complete tool set.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh WHOLE_BUILD COMBINED_CHECK FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$4"
cp -- "$1"/{emitter,wrap.hepta,packer.hepta,resize.hepta,author.hepta} "$4/"
cp -- "$1/backend.hepta" "$4/m0.source"
cp -- "$2"/{candidate,hia-verify-core,parse,aggregate.json,missing.json,duplicate.json} "$4/"
cp -- "$2/kernel.hepta" "$4/a0.source"
cp -- "$3"/examples/hia_bootstrap/{assembly_renderer,native_filter_packer}.hepta "$4/"
cp -- "$here"/{entry.hia.inc,rename.hepta,providers.list,input.sha256} "$here"/{renderer,extended}.{len,hia.inc} "$4/"
cd -- "$4"
pin() {
    local digest
    digest=$(sha256sum < "$1")
    [[ "$2" == "${digest%% *}" ]] || { echo "Unexpected $1 $digest" >&2; exit 1; }
}
emit() {
    local code=0
    timeout -k 2 180 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic || code=$?
    [[ $code == 0 && -s $3 && ! -s diagnostic ]] || { echo "Unexpected $1 $2 to $3 status $code" >&2; exit 1; }
    if [[ $# == 4 ]]; then pin "$3" "$4"; fi
}
check() {
    local code=0
    timeout -k 2 180 env -i PATH= "$1" < "$2" > response 2> diagnostic || code=$?
    [[ $code == "$3" && ! -s response && ! -s diagnostic ]] || { echo "Unexpected $1 $2 status $code" >&2; exit 1; }
}
pin input.sha256 dd90caf200d32d73e24825d1fff0844f99620ca5bce1e4785c34730a2c9a6766
sha256sum --check --strict --status input.sha256
pin emitter 4cbe4f9fcad3c9b5156622e170a05a5aae1ab70fb63a2bac77d3d443975590ad
pin parse ccffbb8013a829b0bfe30b1e4f93c63460248fcc89f6ab228a05b5504b49ae9c
pin candidate a3d4dcfcb67b22d43cfa59fe2c2ce41d37487dc1f6d00d4e677642d57554e84c
pin hia-verify-core 1c306778d03dac0e21b5027864b55d908126b7c9dcb152e5be2ac37d7062869b
pin aggregate.json 8cfbc99bd11104d563abaf834baca8069bbac137dcc34da472cdf4f0ff67258f
chmod 500 emitter parse hia-verify-core candidate
emit ./emitter resize.hepta resize
emit ./emitter rename.hepta rename
chmod 500 resize rename
cat assembly_renderer.hepta native_filter_packer.hepta > bundle
for name in renderer extended; do
    cat "$name.len" author.hepta > request
    emit ./resize request "$name.author.hepta"
    emit ./emitter "$name.author.hepta" "$name.author"
    chmod 500 "$name.author"
    if [[ $name == renderer ]]; then
        cat bundle "$name.hia.inc" > request
    else
        cat m0.source "$name.hia.inc" > request
    fi
    emit "./$name.author" request "$name.hepta"
done
pin extended.hepta e1e467a882a06749452a171238d12ab034136882f6e9ea863cf62be1e7976a27
cp renderer.hepta r0.source
for name in extended wrap packer; do
    emit ./parse "$name.hepta" "$name.json"
    check ./hia-verify-core "$name.json" 0
    emit ./emitter "$name.hepta" "$name.flat"
done
chmod 500 wrap.flat packer.flat
emit ./wrap.flat extended.flat boot.frame
emit ./packer.flat boot.frame boot
chmod 500 boot
emit ./boot extended.hepta successor.flat
cmp extended.flat successor.flat
emit ./parse entry.hia.inc entry.json
check ./candidate entry.json 2
header='{"schema":"hepta.hia.program.v9","module":"selfhost","functions":['
part() {
    local file=$1 source=$2 alias=$3 renamed=$4 core=$5
    { printf '%s' "$alias"; cat "$source"; } > request
    emit ./rename request "$file.inc" "$renamed"
    { printf 'hia-asm.v1 hepta.hia.program.v9 selfhost\n'; cat "$file.inc"; } > "$file.hepta"
    emit ./parse "$file.hepta" "$file.json" "$core"
    check ./hia-verify-core "$file.json" 0
    head -c "${#header}" "$file.json" | cmp - <(printf '%s' "$header")
    { printf ','; tail -c +"$((${#header}+1))" "$file.json" | head -c -2; } > "$file.fragment"
}
while read -r alias source renamed core; do
    pin "$alias.source" "$source"
    part "$alias" "$alias.source" "$alias" "$renamed" "$core"
done < providers.list
part larger extended.hepta m0 a92172b14e7a6f1f7770ead36ce26943440e74b424b1e4ce11a4a886c5052f78 4beb40c1d49465d0e251a460cf89bc9d74ae3efe3f5c7e337c3f9eb63fef9dae
cat entry.hia.inc a0.inc r0.inc > common
{ head -c -2 entry.json; cat a0.fragment r0.fragment; } > common.json.inc
cat common m0.inc > compiler.hepta
cat common larger.inc > wide.hepta
{ cat common.json.inc m0.fragment; printf ']}'; } > compiler.json
{ cat common.json.inc larger.fragment; printf ']}'; } > wide.json
pin compiler.hepta cacf6e2788696ae7d2197d32a02befa4d371297d95f0608024fd6a4f8dff5f7b
pin compiler.json bf73bdb0068852592a58d074e60f54609a066b70af0067747d49f57fd62fc4c1
pin wide.hepta b5fa0e0f062f5ab57e4a9c8161c1831874522d8a4ba7a2daf156a2e5637e1af1
pin wide.json 94fa91cdc554a7fe6a5474997090580fcbc0770e3817b3e862c8d2f1e960850e
{ printf 'hia-asm.v1 hepta.hia.program.v9 selfhost\n'; tail -n +2 compiler.hepta; } > flat.hepta
check ./emitter flat.hepta 2
check ./boot flat.hepta 2
mkdir seed
for name in compiler wide; do
    check ./hia-verify-core "$name.json" 3
    check ./candidate "$name.json" 0
    emit ./boot "$name.hepta" "seed/$name"
    chmod 500 "seed/$name"
done
sha256sum seed/{compiler,wide}
last=seed
for stage in first second; do
    mkdir "$stage"
    for name in compiler wide; do
        emit "./$last/wide" "$name.json" "$stage/$name"
        cmp "seed/$name" "$stage/$name"
        chmod 500 "$stage/$name"
    done
    emit "./$stage/compiler" extended.json "$stage/extended.flat"
    cmp extended.flat "$stage/extended.flat"
    emit "./$stage/compiler" aggregate.json "$stage/flow" f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8
    sha256sum "$stage"/{compiler,wide,flow}
    last=$stage
done
for tool in seed/compiler second/compiler second/wide; do
    check "./$tool" entry.json 2
    check "./$tool" missing.json 2
    check "./$tool" duplicate.json 2
done
sha256sum compiler.hepta compiler.json wide.hepta wide.json
sha256sum --check --strict --status input.sha256
