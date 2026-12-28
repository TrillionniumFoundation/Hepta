#!/bin/sh
# Only the carrier needs a system compiler. All HIA tools are emitted as
# standalone or self-packed executables inside a PATH-free child process.
set -eu
umask 077
PATH=/usr/bin:/bin
export PATH
if [ "$#" != 3 ] || [ "$1" != --approve-compiler-selftest ]; then
    printf '%s\n' 'Expected --approve-compiler-selftest and absolute checkout and seed paths' >&2
    exit 2
fi
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd -P)
root=$2
seed=$3
prior=$root/experiments/hia_worker_public_f0/byte_launch
previous=$root/experiments/hia_worker_public_f0/byte_evolve
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hia-policy.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 2' HUP INT TERM

check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c --status
}
check a00cb21143e56eabab0c1311e95b32d582e98e17290106cfa89aa3bf1f924448 "$prior/launch.c"
check e9eedde8f48224afe21cc44a34085f7c0d5c44d815be16441eddfb90f36fcf52 "$prior/registry.inc"
check 485ce50b52b01b4219adac3f4d006b42f0b6e7fe1fc6364d4c1abf913cb4ce9d "$previous/carrier.c"
check fbe518bd3d96636ce4a3eba744778c8d13c3d8475cc2dc2d8e0e037e9397a123 "$here/evolve.inc"
# The existing carrier is compiled unchanged except for two test counts.
sed 's/REJECTIONS = 33, STEPS = 155/REJECTIONS = 50, STEPS = 319/' "$previous/carrier.c" > "$scratch/carrier.c"
check 61783b7a2d53e51d33a53e11b6b979892d27a7e64d3a6c457aaa43e3784ae89d "$scratch/carrier.c"
env -i PATH=/usr/bin:/bin LC_ALL=C TMPDIR="$scratch" cc -std=c11 -O2 -Wall -Wextra -Werror \
    -ffunction-sections -fdata-sections -I"$prior" -I"$here" -fstack-protector-strong -fPIE -pie \
    -Wl,--gc-sections,-z,noexecstack,-z,relro,-z,now "$scratch/carrier.c" -lcrypto -o "$scratch/transport"
refuse() {
    rc=0
    env -i PATH=/nonexistent "$scratch/transport" "$@" > "$scratch/unwanted" 2> "$scratch/error" || rc=$?
    test "$rc" = 2
    test ! -s "$scratch/unwanted"
    grep -q 'refused at call 0' "$scratch/error"
}
refuse --invalid "$root" "$seed" "$here" forward
refuse "$1" "$root" "$seed" "$here" invalid
refuse "$1" "$root" "$here/jobs.hepta" "$here" forward
refuse "$1" "$scratch" "$seed" "$here" forward
cp "$here"/*.hepta "$scratch/"
mkdir "$scratch/policies" "$scratch/invalid"
cp "$here"/policies/*.hepta.inc "$scratch/policies/"
cp "$here"/invalid/*.txt "$scratch/invalid/"
printf '!' | dd of="$scratch/policies/filter.hepta.inc" bs=1 count=1 conv=notrunc 2>/dev/null
refuse "$1" "$root" "$seed" "$scratch" forward
grep -q 'unexpected byte identity' "$scratch/error"
for order in forward reverse; do
    env -i PATH=/nonexistent "$scratch/transport" "$1" "$root" "$seed" "$here" "$order" > "$scratch/$order"
    cut -d' ' -f1-6 "$scratch/$order" > "$scratch/$order.results"
done
check dd5a09b981a73c370fb92df47fbb088c91e1d54f44424f6a6bc88edf40959c68 "$scratch/forward"
check 5a50a9b8aea81a83c968b299de5c658480c68a1a8fd5c0810b9b8e9bd01a4e6d "$scratch/reverse"
cmp "$scratch/forward.results" "$scratch/reverse.results"
cat "$scratch/forward"
