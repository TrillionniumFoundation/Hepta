#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Source-only Linux x86-64 bootstrap. No earlier Hepta executable is read.
set -euo pipefail
set -C
umask 077
ulimit -c 0
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != "Linux x86_64" ]]; then
    echo "Usage: bash build.sh HEPTA_ROOT NEW_DIRECTORY" >&2
    exit 64
fi
root=$(cd -P -- "$1" && pwd)
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
mkdir -m 700 -- "$2"
cd -P -- "$2"
mkdir src first second
cp -- "$here"/{bootstrap.hepta,input.sha256} .
cp -- "$here"/src/*.hia.inc src/
cp -- "$root"/experiments/hia_a64_awk/{machine,lower}.awk .
sha256sum --check --strict <<'PINS'
cf4c5bdabe0ba9b5e4c3b6cfb31897200ab227c5e2063c797d4aed707c80db76  input.sha256
ecd181601ae90e4338e1ebfdd83bba68fe274eee7e750db06217a5448e587f3e  lower.awk
8767ee9e9b4eeaa8c4b4c0821d23ef052dd0e6a85a5c160d70be19ed7ddfbdda  machine.awk
PINS
sha256sum --check --strict input.sha256
assemble_source() {
    cat src/{command,core,reader,large}.hia.inc "src/$1.hia.inc" \
        src/{exports,assembly,small,calls,composite,frames,types,layout,lower,origin}.hia.inc
}
assemble_source ordinary >compiler.hepta
assemble_source wide >wide.hepta
# The interpreter reads unframed source. Only the third buffer grows.
sed '/^    header = "HIA64CF1"/,/^    n = 40$/c\    n = 0
/^    mem\[8\] = n-40$/d
s/extent\[1\]-40,steps/extent[1],steps/
s/extent\[2\] = extent\[3\] = 1048576/extent[2] = 1048576\n    extent[3] = 16777216/' machine.awk >machine16.awk
mawk -f lower.awk bootstrap.hepta >bootstrap.awk
sha256sum --check --strict <<'INPUTS'
318cb259dccdebb7584fee67383ad531e7c72591d3f4609f2d39d04390846a23  machine16.awk
70027f56e08aa12dff91f31040945a56d4ec2aa93f1fa80fac9b625ddc4a988d  bootstrap.awk
cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6  compiler.hepta
79220cbdbeaef0bbbbbce91c23ca6b0403d3a4688e93cd4415047a9e1d2eb064  wide.hepta
INPUTS
timeout -k 5 1900 mawk -v budget=780000000 -v proof=steps \
    -f machine16.awk -f bootstrap.awk bootstrap.hepta >seed
sha256sum --check --strict <<'SEED'
daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d  seed
SEED
cat steps
chmod 500 seed
env -i PATH= ./seed <bootstrap.hepta >rebuilt
cmp seed rebuilt
for n in compiler wide; do
    env -i PATH= ./seed <"$n.hepta" >"first/$n"
done
sha256sum --check --strict <<'TOOLS'
6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b  first/compiler
b625f2e0a12b7907b1051745951a836f3099fb78624b1aa4a10e45456b9894e9  first/wide
TOOLS
chmod 500 first/{compiler,wide}
for n in compiler wide; do
    env -i PATH= ./first/wide <"$n.hepta" >"second/$n"
    cmp "first/$n" "second/$n"
done
chmod 500 second/{compiler,wide}
# A raw source of 126 functions selects the small startup. Supply the
# bootstrap's 16 MiB scratch explicitly to recover the original seed.
{ cat "$here/driver.hia.inc"; tail -n +2 bootstrap.hepta; } >return.hepta
sha256sum --check --strict <<'ROUNDTRIP'
2bbe613b5bc5368ae7a53d518daefee0848a1581a21e57a8737d98c52863f7d2  return.hepta
ROUNDTRIP
env -i PATH= ./second/wide <return.hepta >driver
sha256sum --check --strict <<'DRIVER'
f4781d1d2e81601ad83b8edee96033900e19bfdba857840b1052b6c7da41a855  driver
DRIVER
chmod 500 driver
env -i PATH= ./driver <bootstrap.hepta >roundtrip
cmp seed roundtrip
sha256sum steps seed rebuilt driver roundtrip {compiler,wide}.hepta {first,second}/{compiler,wide}
