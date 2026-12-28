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
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hia-cycle.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 2' HUP INT TERM
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c --status
}
# Retain the fixed 255 slots. Bind the exact manifest, plan size and expected refusals.
check 36e955265a97b5edeaf7d2682535c4acaacd22b51b573053e6cd2d9f4cfd330a "$prior/transport.c"
check 3185a5e8a8e93295a4a0561635ef4ed9628300ae075c420982fa547079859883 "$prior/guardian.hepta"
# The HIA authority has an additional authenticated data-only command.
cat "$here/commands.hepta.inc" > "$scratch/guardian.hepta"
sed -n '/^fn f1(/,$p' "$prior/guardian.hepta" |
    sed 's/31242/31920/g;s/31248/31926/g;s/47433/48518/g;s/":321}/":476}/g;s/":50}/":158}/g' \
    >> "$scratch/guardian.hepta"
cat "$here/approve.hepta.inc" >> "$scratch/guardian.hepta"
# Slot 254 can only alias the existing verified authority. Keep the 255-slot wire unchanged.
cp "$here/slot.c.inc" "$here/approve.c.inc" "$scratch/"
(
    cd "$scratch"
    sed -e 's/2233/3318/g;s/ 321 / 476 /g;s/== 50 /== 158 /g' \
        -e 's/e593e7e373217df25f8e1fbd9ab5f8cf75dd6e93bb5fc1873bcca0247bfb375d/891de6c68a05ffa77645b0b6bf2a02162937ab5d4ddf133efcbf7bbf3a47655d/' \
        -e 's/5074b9f9b603b37375673f0f305d22577a6dc52862dae29124e01864d4cabf8a/d4a6d161475ff157cbcf0c97ec05ac698290ddc0e716a11f8fb8b4a6e46b82a8/' \
        -e '/^    bootstrap(argv/r slot.c.inc' -e '/^    bootstrap(argv/d' \
        -e '/^    return ask(n);/r approve.c.inc' -e '/^    return ask(n);/d' \
        "$prior/transport.c" > transport.c
)
cp "$here/bootstrap.hepta" "$scratch/"
check db07a479ce2edbd0336f0009e7586c0c9932e380eed724b4200a2e2ba74984c8 "$scratch/transport.c"
check 7b9acbf6ba6796eaa627aa54265996df2d03f01c3d6361fbee9cf07f69325fdb "$scratch/guardian.hepta"
check 891de6c68a05ffa77645b0b6bf2a02162937ab5d4ddf133efcbf7bbf3a47655d "$scratch/bootstrap.hepta"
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
for name in entry.hepta.inc suffix.hepta.inc finish.hepta jobs.hepta; do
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
check 5adc55a6abf02ec2fd07a7476c9a22fb76ae6b90387a50a24561b0c8b80d7a31 "$scratch/forward"
check 589416a71494932fda424c70abaed3f3b1ec5bed5d35590899a9623ac65623e6 "$scratch/reverse"
cmp "$scratch/forward" "$here/trace.txt"
for order in forward reverse; do
    cut -d' ' -f1-6 "$scratch/$order" > "$scratch/$order.results"
done
cmp "$scratch/forward.results" "$scratch/reverse.results"
cat "$scratch/forward"
