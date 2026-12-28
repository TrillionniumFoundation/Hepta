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
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hia-address.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 2' HUP INT TERM
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c --status
}
# Only the new manifest length and the two bootstrap identities change.
check 36e955265a97b5edeaf7d2682535c4acaacd22b51b573053e6cd2d9f4cfd330a "$prior/transport.c"
check 3185a5e8a8e93295a4a0561635ef4ed9628300ae075c420982fa547079859883 "$prior/guardian.hepta"
sed 's/31242/31320/g;s/31248/31326/g' "$prior/guardian.hepta" > "$scratch/guardian.hepta"
sed -e 's/e593e7e373217df25f8e1fbd9ab5f8cf75dd6e93bb5fc1873bcca0247bfb375d/d324b5878064062bfc4b4b781bdb0f2bd00897ef8c639e800b9aa7b45d05e1b3/' \
    -e 's/5074b9f9b603b37375673f0f305d22577a6dc52862dae29124e01864d4cabf8a/773d141b67cf3b2862559e854e8c28162c554a4b02fa1d8b4b5d370b3726a8c0/' \
    "$prior/transport.c" > "$scratch/transport.c"
cp "$here/bootstrap.hepta" "$scratch/"
check 112faecce748a8ea102076e12b811376a16c94d9165dfec403a0281b59881224 "$scratch/transport.c"
check 38bba8009fec4eaf8d220abf4f9536441aeb63d82bf81f819a26eb441d892b7e "$scratch/guardian.hepta"
check d324b5878064062bfc4b4b781bdb0f2bd00897ef8c639e800b9aa7b45d05e1b3 "$scratch/bootstrap.hepta"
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
cp "$here/evolve.inc" "$here/address.hepta.inc" "$here"/*.hepta "$bad/"
cp "$here"/invalid/*.txt "$bad/invalid/"
alter "$bad/address.hepta.inc"
refuse "$1" "$root" "$seed" "$scratch" "$bad" forward
grep -q 'unexpected child status' "$scratch/error"

env -i PATH=/nonexistent "$scratch/io" "$1" "$root" "$seed" "$scratch" "$here" forward > "$scratch/forward" &
first=$!
env -i PATH=/nonexistent "$scratch/io" "$1" "$root" "$seed" "$scratch" "$here" reverse > "$scratch/reverse" &
second=$!
status=0
wait "$first" || status=$?
wait "$second" || status=$?
test "$status" = 0
check 51173a4dbb387166d9e6ccd5ffc14f45da99c0e1d171f24b3fcbc736f8099981 "$scratch/forward"
check bbb893d28ae83e65ff1f56fce2fdec7d499e734d6fc1a6cb2ca123f7bf9d4c5b "$scratch/reverse"
cmp "$scratch/forward" "$here/trace.txt"
for order in forward reverse; do
    cut -d' ' -f1-6 "$scratch/$order" > "$scratch/$order.results"
done
cmp "$scratch/forward.results" "$scratch/reverse.results"
cat "$scratch/forward"
