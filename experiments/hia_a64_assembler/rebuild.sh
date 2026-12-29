#!/bin/bash
# Use the existing static Linux assembler and the two pinned HIA sources only.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo "Usage: rebuild.sh HIA_AS_NATIVE QEMU_AARCH64 NEW_DIRECTORY" >&2
    exit 64
fi
[[ $(uname -s) == Linux && $(uname -m) == x86_64 ]]
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
qemu=$(realpath -e -- "$2")
[[ -f $qemu && -x $qemu ]]
root=$(cd -P -- "$here/../.." && pwd)
dest=$(realpath -m -- "$3")
[[ $dest != "$root" && $dest != "$root/"* ]]
mkdir -m 700 -- "$dest"
cp -- "$1" "$dest/seed"
cp -- "$here"/{assembler,toggle}.hepta "$dest/"
cd "$dest"
check_file() {
    local digest
    digest=$(sha256sum < "$1")
    [[ ${digest%% *} == "$2" ]]
}
run_arm() {
    timeout -k 2 60 env -i PATH= "$qemu" "$1" < "$2" > "$3"
}
arm=8356f88cd3de729e090564c24e406d8831cd4f73a46eeb3451258f606a8a1376
check_file seed 6fad199ad6e0f7b7c0e1bc3cc893d4c6b04146bf83995b8cea0f0fa2feec9cd4
check_file assembler.hepta 5220c261f45463e78d2a96dfbffd39fe9fc8da5c139ee077efb0bf679b3991b4
check_file toggle.hepta a66f142b730da5782579d886aa26b3fdce46d5c77beff4bf18c0b117fd080198
chmod 500 seed
timeout -k 2 60 env -i PATH= ./seed < assembler.hepta > x86-to-arm
check_file x86-to-arm 6b0621d599d2afb6d949976ed8859983db7d43544a4637c5fd204a155bc37275
chmod 500 x86-to-arm
timeout -k 2 60 env -i PATH= ./x86-to-arm < assembler.hepta > stage0
check_file stage0 "$arm"
previous=stage0
for stage in stage1 stage2 stage3; do
    chmod 500 "$previous"
    run_arm "./$previous" assembler.hepta "$stage"
    check_file "$stage" "$arm"
    cmp stage0 "$stage"
    previous=$stage
done
chmod 500 stage3
run_arm ./stage3 toggle.hepta toggle-arm
check_file toggle-arm 36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb
chmod 500 toggle-arm
printf 'HeptaHIA' > input
printf 'hEPTAhia' > expected
run_arm ./toggle-arm input result
cmp expected result
run_arm ./toggle-arm result restored
cmp input restored
sha256sum x86-to-arm stage0 stage1 stage2 stage3 toggle-arm
