#!/bin/sh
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
prior=$root/experiments/hia_worker_public_f0/byte_policy
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hia-guardian.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 2' HUP INT TERM
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c --status
}
check 36e955265a97b5edeaf7d2682535c4acaacd22b51b573053e6cd2d9f4cfd330a "$here/transport.c"
check dd5a09b981a73c370fb92df47fbb088c91e1d54f44424f6a6bc88edf40959c68 "$prior/trace.txt"
env -i PATH=/usr/bin:/bin LC_ALL=C TMPDIR="$scratch" cc -std=c11 -O2 -Wall -Wextra -Werror \
    -fstack-protector-strong -fPIE -pie -Wl,-z,noexecstack,-z,relro,-z,now "$here/transport.c" \
    -o "$scratch/io"

refuse() {
    rc=0
    env -i PATH=/nonexistent "$scratch/io" "$@" > "$scratch/unwanted" 2> "$scratch/error" || rc=$?
    test "$rc" = 2
    test ! -s "$scratch/unwanted"
    grep -q 'refused at step 0' "$scratch/error"
}
alter_copy() {
    cp "$1/$2" "$scratch/$2"
    printf '!' | dd of="$scratch/$2" bs=1 count=1 conv=notrunc 2>/dev/null
}
refuse --invalid "$root" "$seed" "$here" "$prior" forward
refuse "$1" "$root" "$seed" "$here" "$prior" invalid
refuse "$1" "$root" "$here/guardian.hepta" "$here" "$prior" forward
grep -q 'bootstrap identity' "$scratch/error"
alter_copy "$here" bootstrap.hepta
refuse "$1" "$root" "$seed" "$scratch" "$prior" forward
grep -q 'bootstrap identity' "$scratch/error"
cp "$here/bootstrap.hepta" "$scratch/"
alter_copy "$here" guardian.hepta
refuse "$1" "$root" "$seed" "$scratch" "$prior" forward
grep -q 'unexpected child status' "$scratch/error"
alter_copy "$prior" evolve.inc
refuse "$1" "$root" "$seed" "$here" "$scratch" forward
grep -q 'unexpected child status' "$scratch/error"
cp "$prior/evolve.inc" "$scratch/"
alter_copy "$prior" jobs.hepta
refuse "$1" "$root" "$seed" "$here" "$scratch" forward
grep -q 'unexpected child status' "$scratch/error"

env -i PATH=/nonexistent "$scratch/io" "$1" "$root" "$seed" "$here" "$prior" forward > "$scratch/forward" &
first=$!
env -i PATH=/nonexistent "$scratch/io" "$1" "$root" "$seed" "$here" "$prior" reverse > "$scratch/reverse" &
second=$!
status=0
wait "$first" || status=$?
wait "$second" || status=$?
test "$status" = 0
check dd5a09b981a73c370fb92df47fbb088c91e1d54f44424f6a6bc88edf40959c68 "$scratch/forward"
check 5a50a9b8aea81a83c968b299de5c658480c68a1a8fd5c0810b9b8e9bd01a4e6d "$scratch/reverse"
cmp "$scratch/forward" "$prior/trace.txt"
for order in forward reverse; do
    cut -d' ' -f1-6 "$scratch/$order" > "$scratch/$order.results"
done
cmp "$scratch/forward.results" "$scratch/reverse.results"
cat "$scratch/forward"
