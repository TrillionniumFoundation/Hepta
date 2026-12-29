#!/bin/bash
# Rebuild the opt-in checked Core pipeline using a single pinned x86-64 Linux seed.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash bootstrap.sh STANDALONE_SEED NEW_DIRECTORY' >&2
    exit 64
fi
src=$(dirname "$(realpath -e -- "$0")")
cap=$(dirname "$src")
root=$(realpath -e -- "$cap/../..")
boot="$root/examples/hia_bootstrap"
seed=$(realpath -e -- "$1")
out=$(realpath -m -- "$2")
[[ "$out/" != "$root/"* ]]
mkdir -m 700 -- "$out"
cd -- "$out"
mkdir logs
cp -- "$seed" seed
chmod 500 seed

pin() {
    printf '%s  %s\n' "$2" "$1" | sha256sum -c --status -
    sha256sum "$1"
}
stage() {
    local name=$1 script=$2
    shift 2
    printf 'Building %s\n' "$name" >&2
    if ! bash "$script" "$@" "$out/$name" > "logs/$name" 2>&1; then
        tail -n 12 "logs/$name" >&2
        exit 1
    fi
}

pin seed 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
stage assembler "$root/examples/hia_assembler/rebuild.sh" "$out/seed" "$boot"
stage compact "$cap/rebuild.sh" "$out/seed" "$boot"
stage wide "$cap/wide/replay.sh" "$out/compact" "$boot" "$root/experiments/hia_wide_direct"
previous=wide
for component in shared blocks exports legacy normalize borrowed; do
    stage "$component" "$cap/$component/rebuild.sh" "$out/$previous"
    previous=$component
done
stage primitive "$cap/primitive/rebuild.sh" "$out/borrowed" "$boot/assembly_renderer.hepta"
stage historical "$cap/historical/rebuild.sh" "$out/primitive"
stage composite "$cap/composite/rebuild.sh" "$out/primitive" "$boot"
stage continuation "$cap/continuation/rebuild.sh" "$out/composite"
stage parameters "$cap/parameters/rebuild.sh" "$out/continuation"
stage functions "$cap/functions/rebuild.sh" "$out/parameters" "$boot"
stage calls "$cap/calls/rebuild.sh" "$out/borrowed" "$out/composite" "$out/functions"
stage advance "$cap/advance/rebuild.sh" "$out/composite" "$out/functions" "$out/calls"
stage lower "$cap/lower/rebuild.sh" "$out/composite" "$out/advance"
stage multi "$cap/multi/rebuild.sh" "$out/composite" "$out/lower"
stage verify "$cap/guard/rebuild.sh" "$out/multi" "$root"
stage admitted "$cap/guard/guard.sh" "$out/verify" "$out/primitive" "$out/historical" "$out/multi" "$root"
stage combined "$cap/guard/combine.sh" "$out/verify" "$out/composite" "$out/multi" "$out/assembler/bin/parse"
stage whole "$cap/whole/rebuild.sh" "$out/multi" "$out/combined" "$root"
stage checked "$src/rebuild.sh" "$out/whole" "$out/combined" "$root"

cmp admitted/replay/paths "$cap/multi/paths.txt"
cmp admitted/replay/products.sha256 "$cap/multi/products.sha256"
pin admitted/replay/paths a4ef2a158156939194ebbdebd24058a32e7cc02fb5563fab383295fa42e7f428
pin admitted/replay/products.sha256 ab599d5286a41ca16c902e4724177ba547337b24acf5d74cbd643a8b6dcd4386
pin checked/second/wide 54febb609ebd03efa6bbb5bef8f842a455d0dc79726e5f1f65b9bcbe75a01d0d
pin checked/second/compiler 771a407c6c4a4cf232552c7f98d6d7f07bdee65bbcfb7d8a4560fe8bb2a98fc8
pin checked/second/flow f4fbaf5ecc15e94b1623f00f3a8d6cb829eb37a77e01842bd540d3b9fccbd8e8
cmp whole/direct checked/second/flow
cmp multi/flow checked/second/flow
stage source "$cap/assembler/rebuild.sh" "$out/checked" "$out/whole" "$root"
pin source/second/wide ece206cf786e22138b6fc3684724f8630e1d6cc3fc383a91c0cb1e308fbef6f2
pin source/second/compiler 01d24f08efc0a1f1412f8bb12b343887fe66572e8dc426837cc1aae3e5dfa102
cmp source/second/flow checked/second/flow
timeout -k 2 90 env -i PATH= ./source/second/wide < source/wide.hepta > roundtrip
cmp roundtrip source/second/wide
sha256sum roundtrip
echo CHECKED_SOURCE_REBUILD_PASS
