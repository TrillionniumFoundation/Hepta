#!/bin/sh
# Usage: sh replay.sh --approve-compiler-selftest /absolute/Hepta /absolute/standalone.elf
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
scratch=$(mktemp -d "${TMPDIR:-/tmp}/hia-launch.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 2' HUP INT TERM
export TMPDIR="$scratch"
build() {
    env -i PATH=/usr/bin:/bin LC_ALL=C TMPDIR="$scratch" cc -std=c11 -O2 -Wall -Wextra -Werror \
        -fstack-protector-strong -fPIE -pie -Wl,-z,noexecstack,-z,relro,-z,now "$@"
}
# The detached tests intentionally supply unusable paths, never substitute machine code.
refuse() {
    rc=0
    env -i PATH=/nonexistent "$@" > "$scratch/rejected" 2> "$scratch/error" || rc=$?
    test "$rc" = 2
    test ! -s "$scratch/rejected"
}
build -DISSUE "$here/launch.c" -lcrypto -o "$scratch/issue"
refuse "$scratch/issue" "$1" "$here/coordinator.hepta" "$here"
cp "$here/coordinator.hepta" "$scratch/coordinator.hepta"
printf '!' | dd of="$scratch/coordinator.hepta" bs=1 count=1 conv=notrunc 2>/dev/null
refuse "$scratch/issue" "$1" "$seed" "$scratch"
env -i PATH=/nonexistent "$scratch/issue" "$1" "$seed" "$here" > "$scratch/driver.o"
printf '%s  %s\n' d44b1093672712eec331fdc5014218f8bbf6a627a95c9e5d7fb4c9a8803d3bad "$scratch/driver.o" | sha256sum -c --status
build "$here/check.c" "$scratch/driver.o" -o "$scratch/check"
env -i PATH=/nonexistent "$scratch/check"
build "$here/launch.c" "$scratch/driver.o" -lcrypto -o "$scratch/launch"
refuse "$scratch/launch" "$1" "$root" "$here/coordinator.hepta" forward
refuse "$scratch/launch" "$1" "$scratch" "$seed" forward
trace=0a72482aa0647ca66a262ad3f6f4438783028b4d38a4df82b24ee7193a21d167
for order in forward reverse; do
    env -i PATH=/nonexistent "$scratch/launch" "$1" "$root" "$seed" "$order" > "$scratch/$order"
    printf '%s  %s\n' "$trace" "$scratch/$order" | sha256sum -c --status
done
cmp "$scratch/forward" "$scratch/reverse"
cat "$scratch/forward"
