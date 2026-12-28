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
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hia-evolve.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 2' HUP INT TERM

check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c --status
}
check a00cb21143e56eabab0c1311e95b32d582e98e17290106cfa89aa3bf1f924448 "$prior/launch.c"
check e9eedde8f48224afe21cc44a34085f7c0d5c44d815be16441eddfb90f36fcf52 "$prior/registry.inc"
check 485ce50b52b01b4219adac3f4d006b42f0b6e7fe1fc6364d4c1abf913cb4ce9d "$here/carrier.c"
check b6fb5d083edfe39af6977e86b925613a59879d18e541077b9cf52a1957e83169 "$here/evolve.inc"
env -i PATH=/usr/bin:/bin LC_ALL=C TMPDIR="$scratch" cc -std=c11 -O2 -Wall -Wextra -Werror \
    -ffunction-sections -fdata-sections -I"$prior" -fstack-protector-strong -fPIE -pie \
    -Wl,--gc-sections,-z,noexecstack,-z,relro,-z,now "$here/carrier.c" -lcrypto -o "$scratch/transport"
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
cp "$here"/*.hepta "$here"/*.hepta.inc "$scratch/"
printf '!' | dd of="$scratch/load.hepta.inc" bs=1 count=1 conv=notrunc 2>/dev/null
refuse "$1" "$root" "$seed" "$scratch" forward
grep -q 'unexpected byte identity' "$scratch/error"
for order in forward reverse; do
    env -i PATH=/nonexistent "$scratch/transport" "$1" "$root" "$seed" "$here" "$order" > "$scratch/$order"
    cut -d' ' -f1-6 "$scratch/$order" > "$scratch/$order.results"
done
check 1f6bada788714435b34afb717bf31a85bf1488910472ca83e5341822658b0cbf "$scratch/forward"
check 1544ba6c40e841467fd75c558464719d53c35119ebbcd9f5cea014d2c39a085c "$scratch/reverse"
cmp "$scratch/forward.results" "$scratch/reverse.results"
cat "$scratch/forward"
