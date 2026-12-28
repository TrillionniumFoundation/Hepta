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
prior=$root/experiments/hia_worker_public_f0/byte_guardian
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hia-syntax.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 2' HUP INT TERM
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c --status
}
# Retain the fixed 255 slots. Bind the exact manifest, plan size and expected refusals.
check 36e955265a97b5edeaf7d2682535c4acaacd22b51b573053e6cd2d9f4cfd330a "$prior/transport.c"
check 3185a5e8a8e93295a4a0561635ef4ed9628300ae075c420982fa547079859883 "$prior/guardian.hepta"
sed 's/31242/30715/g;s/31248/30721/g;s/47433/47706/g;s/":321}/":360}/g;s/":50}/":87}/g' "$prior/guardian.hepta" > "$scratch/guardian.hepta"
sed -e 's/2233/2506/g;s/ 321 / 360 /g;s/== 50 /== 87 /g' -e 's/e593e7e373217df25f8e1fbd9ab5f8cf75dd6e93bb5fc1873bcca0247bfb375d/4baa4baff78291df3b5ea1ee94797ad4ca3c9491b1706cb54efbf35d833faded/' \
    -e 's/5074b9f9b603b37375673f0f305d22577a6dc52862dae29124e01864d4cabf8a/f735be1bdb3efd73af8a803d3ba9ea1a497d57f85b236db27eac801283df9027/' \
    "$prior/transport.c" > "$scratch/transport.c"
cp "$here/bootstrap.hepta" "$scratch/"
check 085d2d6d118442a101c6b497660e57cc778989d716351649750f63c302b2cd63 "$scratch/transport.c"
check 523f9729a7c913f26909764ef4c72174931f5cb30f83ca7f7305c41eb19fca19 "$scratch/guardian.hepta"
check 4baa4baff78291df3b5ea1ee94797ad4ca3c9491b1706cb54efbf35d833faded "$scratch/bootstrap.hepta"
env -i PATH=/usr/bin:/bin LC_ALL=C TMPDIR="$scratch" cc -std=c11 -O2 -Wall -Wextra -Werror \
    -fstack-protector-strong -fPIE -pie -Wl,-z,noexecstack,-z,relro,-z,now "$scratch/transport.c" \
    -o "$scratch/io"

refuse() {
    rc=0
    env -i PATH=/nonexistent "$scratch/io" "$@" > "$scratch/unwanted" 2> "$scratch/error" || rc=$?
    test "$rc" = 2
    test ! -s "$scratch/unwanted"
    grep -q 'refused at step 0' "$scratch/error"
}
alter() {
    printf '!' | dd of="$1" bs=1 count=1 conv=notrunc 2>/dev/null
}
refuse --invalid "$root" "$seed" "$scratch" "$here" forward
refuse "$1" "$root" "$seed" "$scratch" "$here" invalid
refuse "$1" "$root" "$here/jobs.hepta" "$scratch" "$here" forward
grep -q 'bootstrap identity' "$scratch/error"
bad=$scratch/negative
mkdir "$bad" "$bad/invalid"
cp "$scratch/bootstrap.hepta" "$scratch/guardian.hepta" "$bad/"
alter "$bad/bootstrap.hepta"
refuse "$1" "$root" "$seed" "$bad" "$here" forward
grep -q 'bootstrap identity' "$scratch/error"
cp "$scratch/bootstrap.hepta" "$bad/"
alter "$bad/guardian.hepta"
refuse "$1" "$root" "$seed" "$bad" "$here" forward
grep -q 'unexpected child status' "$scratch/error"
cp "$here/evolve.inc" "$bad/"
alter "$bad/evolve.inc"
refuse "$1" "$root" "$seed" "$scratch" "$bad" forward
grep -q 'unexpected child status' "$scratch/error"
cp "$here/evolve.inc" "$here"/*.hepta "$here"/*.hepta.inc "$bad/"
mkdir "$bad/drafts" "$bad/requests"
cp "$here"/drafts/*.txt "$bad/drafts/"
cp "$here"/requests/*.bin "$bad/requests/"
cp "$here"/invalid/*.txt "$bad/invalid/"
for name in literal.hepta.inc memory.hepta.inc pack5.hepta drafts/arm.txt; do
    alter "$bad/$name"
    refuse "$1" "$root" "$seed" "$scratch" "$bad" forward
    grep -q 'unexpected child status' "$scratch/error"
    cp "$here/$name" "$bad/$name"
done

env -i PATH=/nonexistent "$scratch/io" "$1" "$root" "$seed" "$scratch" "$here" forward > "$scratch/forward" &
first=$!
env -i PATH=/nonexistent "$scratch/io" "$1" "$root" "$seed" "$scratch" "$here" reverse > "$scratch/reverse" &
second=$!
status=0
wait "$first" || status=$?
wait "$second" || status=$?
test "$status" = 0
check 8a179398ca02bc750bdaa3d3f06d14719a1b2a1b1b9488fa6c2427070ef24a81 "$scratch/forward"
check 74b64e06aa0f8b6cdbcfcc4e58c0e612be645279f5e90b0815bbf97524242a33 "$scratch/reverse"
cmp "$scratch/forward" "$here/trace.txt"
for order in forward reverse; do
    cut -d' ' -f1-6 "$scratch/$order" > "$scratch/$order.results"
done
cmp "$scratch/forward.results" "$scratch/reverse.results"
cat "$scratch/forward"
