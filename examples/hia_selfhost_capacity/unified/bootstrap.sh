#!/bin/bash
# Start at the pinned standalone seed and finish with one self-assembling HIA tool.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 2 ]]; then
    echo 'Usage: bash bootstrap.sh STANDALONE_SEED NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
cap=$(dirname "$here")
root=$(realpath -e -- "$cap/../..")
seed=$(realpath -e -- "$1")
out=$(realpath -m -- "$2")
[[ "$out/" != "$root/"* ]]
mkdir -m 700 -- "$out"
cd -- "$out"
mkdir logs
bash "$cap/checked/bootstrap.sh" "$seed" "$out/prior" > prior.log
cmp "$cap/checked/bootstrap.log" prior.log
cat prior.log
stage() {
    local name=$1
    shift
    printf 'Building %s\n' "$name" >&2
    if ! bash "$cap/$name/rebuild.sh" "$@" "$root" "$out/$name" > "logs/$name" 2>&1; then
        tail -n 15 "logs/$name" >&2
        exit 1
    fi
}
stage requests "$out/prior/source" "$cap"
stage inputs "$out/requests" "$out/prior/source"
stage versions "$out/inputs" "$cap"
stage fold "$out/inputs" "$cap"
stage composite_cli "$out/inputs" "$out/fold" "$out/prior/multi"
stage unified "$out/versions" "$out/composite_cli" "$cap"

printf '%s  %s\n' \
    2ce8afa4b6c2d7373f527e3efb11d146a4e143c19df57008854a095571849625 unified/second/compiler \
    d2e9ed34fd1474c82c1043619f39aaf3cf9e9f0b1462a579ea6b3e39697e69a8 unified/second/wide > expected
sha256sum --check --strict --status expected
for target in compiler wide; do
    for input in hepta json; do
        name="third-$target-$input"
        timeout -k 2 180 env -i PATH= ./unified/second/wide < "unified/$target.$input" > "$name"
        cmp "$name" "unified/second/$target"
        sha256sum "$name"
    done
done
sha256sum unified/second/compiler unified/second/wide unified/products.sha256 unified/history.sha256
echo UNIFIED_SOURCE_REBUILD_PASS
