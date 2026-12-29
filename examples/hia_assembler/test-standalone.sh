#!/bin/bash
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || exit 64
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
source=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$2"
cd "$2"
cp -- "$source/hia-as-native" .
for round in first second third; do
    cmp "$here/standalone-products.sha256" "$source/$round/products.sha256"
    (cd "$source/$round" && sha256sum --check --strict --status products.sha256)
    cmp ./hia-as-native "$source/$round/hia-as-native"
done
# Verify static executable type, no interpreter and no dynamic segment.
readelf -hW ./hia-as-native > header
readelf -lW ./hia-as-native > segments
grep -q 'Type:.*EXEC' header
grep -q 'Machine:.*X86-64' header
grep -q 'GNU_STACK.* RW ' segments
grep -q 'LOAD.* R E ' segments
if grep -Eq 'INTERP|DYNAMIC|RWE' segments; then exit 1; fi
env -i PATH= ./hia-as-native < "$here/adjust.hepta" > adjust.o
cmp adjust.o "$source/third/adjust.o"
gcc -std=c11 -Wall -Wextra -Werror -O2 -Wl,-z,noexecstack "$here/probe.c" adjust.o -o probe
timeout 5 ./probe
env -i PATH= ./hia-as-native < "$source/inputs/selfhost.hepta" > b3
cmp b3 "$source/third/core"
env -i PATH= ./hia-as-native < "$here/cli_frame.hepta" > frame
cmp frame "$source/third/frame"
reject() {
    local expected=$1
    shift
    local status=0
    timeout -k 2 30 env -i PATH= ./hia-as-native "$@" >failed 2>err || status=$?
    if [[ $status != "$expected" || -s failed || -s err ]]; then
        echo "Unexpected status $status (expected $expected)" >&2
        exit 1
    fi
}
reject 64 extra < "$here/adjust.hepta"
reject 2 < /dev/null
printf 'hia-asm.v2\n' | reject 2
sed 's/ret(y)/ret(absent)/' "$here/adjust.hepta" | reject 2
sed 's/const 255/const 256/' "$here/adjust.hepta" | reject 2
sed 's/exports(adjust)/exports(missing)/' "$here/adjust.hepta" | reject 2
sed 's/const 255/const 0255/' "$here/adjust.hepta" | reject 2
head -c 1048577 /dev/zero | reject 3
echo "Three delivery formats and eight rejection checks passed"
