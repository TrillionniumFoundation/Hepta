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
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hia-pack.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 2' HUP INT TERM
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c --status
}
# Retain the fixed 255 slots. Bind the exact manifest, plan size and expected refusals.
check 36e955265a97b5edeaf7d2682535c4acaacd22b51b573053e6cd2d9f4cfd330a "$prior/transport.c"
check 3185a5e8a8e93295a4a0561635ef4ed9628300ae075c420982fa547079859883 "$prior/guardian.hepta"
sed 's/31242/31746/g;s/31248/31752/g;s/47433/47615/g;s/":321}/":347}/g;s/":50}/":82}/g' "$prior/guardian.hepta" > "$scratch/guardian.hepta"
sed -e 's/2233/2415/g;s/ 321 / 347 /g;s/== 50 /== 82 /g' -e 's/e593e7e373217df25f8e1fbd9ab5f8cf75dd6e93bb5fc1873bcca0247bfb375d/2e723caf6f3cb5d2561ae6969be5ac50dedc429d01b88232056ac017ffd07b08/' \
    -e 's/5074b9f9b603b37375673f0f305d22577a6dc52862dae29124e01864d4cabf8a/fd5aff34ff4b423ddc224779ccbce1f6e303193bfd718649ed7c85e570818211/' \
    "$prior/transport.c" > "$scratch/transport.c"
cp "$here/bootstrap.hepta" "$scratch/"
check bb9942f396ec427cfe8d594ccd9f04dfeb8d4fae47cfd6edf961fce304a2535a "$scratch/transport.c"
check 0ba4860cea47125699509e1f96ae70d6bba71052ab1d536fe522d28f58599efa "$scratch/guardian.hepta"
check 2e723caf6f3cb5d2561ae6969be5ac50dedc429d01b88232056ac017ffd07b08 "$scratch/bootstrap.hepta"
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
mkdir "$bad"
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
for name in finish.hepta pack6.hepta editor.hepta archive.hepta extra.hepta.inc jobs.hepta; do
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
check d6c44ecea1e1481e467a839946b7e561c532752ad9c90d5fb7159de769ab9566 "$scratch/forward"
check 289aaa8735c6de3fcdb8893b17fd47446959351f0d45d99eefd062bdfa65324d "$scratch/reverse"
cmp "$scratch/forward" "$here/trace.txt"
for order in forward reverse; do
    cut -d' ' -f1-6 "$scratch/$order" > "$scratch/$order.results"
done
cmp "$scratch/forward.results" "$scratch/reverse.results"
cat "$scratch/forward"
