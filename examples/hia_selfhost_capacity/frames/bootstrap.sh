#!/bin/bash
# Start at the pinned standalone seed and finish with the segmented function CLI.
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
bash "$cap/unified/bootstrap.sh" "$seed" "$out/base" > unified.log
cmp "$cap/unified/bootstrap.log" unified.log
cat unified.log
stage() {
    local name=$1
    shift
    printf 'Building %s\n' "$name" >&2
    if ! bash "$cap/$name/rebuild.sh" "$@" "$root" "$out/$name" > "logs/$name" 2>&1; then
        tail -n 15 "logs/$name" >&2
        exit 1
    fi
}
stage elaborate "$out/base/unified"
stage origins "$out/elaborate"
stage declarations "$out/origins"

printf '%s  %s\n' \
    67658659e04e696bc7de1c2b28e76eb7e0a06185eccb5945cf5fc551029c8f43 elaborate/second/compiler \
    a65737305209059cdac6bf5a6d4cb92f6ef55c89c191fbb3b65d605a195f1d08 origins/second/compiler \
    1c92bc0efa3059bbecb4a8ccbb64eab6ae655d2ae38bf1aa5b65f453d5a50367 declarations/second/compiler \
    33758efb2748dce71af98d70e57d60f18e45e80951e2ef4898c49d166e5e3315 declarations/second/wide > expected
sha256sum --check --strict expected
for target in compiler wide; do
    for input in hepta json; do
        name="third-$target-$input"
        timeout -k 2 180 env -i PATH= ./declarations/second/wide < "declarations/$target.$input" > "$name"
        cmp "$name" "declarations/second/$target"
        sha256sum "$name"
    done
done
sha256sum declarations/definition.o declarations/caller.o declarations/view.json
echo DECLARATIONS_SOURCE_REBUILD_PASS
stage frames "$out/declarations"
printf '%s  %s\n' \
    358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db frames/second/compiler \
    9ca84379afa785579095ae5f95e83617579596bce66b214d74fb8e8bdee2144b frames/second/wide > expected-frames
sha256sum --check --strict expected-frames
for target in compiler wide; do
    for input in hepta json; do
        name="frames-third-$target-$input"
        timeout -k 2 180 env -i PATH= ./frames/second/wide < "frames/$target.$input" > "$name"
        cmp "$name" "frames/second/$target"
        sha256sum "$name"
    done
done
sha256sum frames/products.sha256
echo FRAMES_SOURCE_REBUILD_PASS
