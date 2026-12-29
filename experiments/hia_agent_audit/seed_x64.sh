#!/bin/bash
# Build the fixed Linux x86-64 HIA seed from three text files.
set -euo pipefail
set -C
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 2 || $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'Usage: bash seed_x64.sh HEPTA_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
root=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$2"
cd -P -- "$2"
mkdir input
cp -- "$root"/experiments/hia_a64_awk/{machine,lower}.awk input/
cp -- "$root/examples/hia_bootstrap/selfhost.hepta" input/
check() {
    local row
    row=$(sha256sum <"$1")
    [[ "${row%% *}" == "$2" ]] || { echo "digest mismatch $1" >&2; exit 65; }
}
check input/lower.awk ecd181601ae90e4338e1ebfdd83bba68fe274eee7e750db06217a5448e587f3e
check input/machine.awk 8767ee9e9b4eeaa8c4b4c0821d23ef052dd0e6a85a5c160d70be19ed7ddfbdda
check input/selfhost.hepta 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35

# Select the process ABI for the input to the interpreted compiler.
sed '1s/ selfhost$/ selfhost_exec/' input/selfhost.hepta > selfhost.hepta
check selfhost.hepta e05dea693c85c7e6f5a9ebbb40019bd908893520e28c1cfddbc299ed87ff153e
# The x86 compiler receives the raw source, without the ARM packet.
sed '/^    header = "HIA64CF1"/,/^    n = 40$/c\    n = 0
/^    mem\[8\] = n-40$/d
s/extent\[1\]-40,steps/extent[1],steps/' input/machine.awk >direct.awk
check direct.awk 35b6318159c7a9c206ee3eb778abbc9f4a503537362e6f589586282336e710a9
mawk -f input/lower.awk input/selfhost.hepta >original.awk
mawk -f input/lower.awk selfhost.hepta >translation.awk
check translation.awk 548177e6cf5d1a13c675561eb41c0256874a4b5e21f5e14c1ebc8e60f915e84b
cmp original.awk translation.awk

timeout -k 5 1600 mawk -v budget=650000000 -v proof=steps \
    -f direct.awk -f translation.awk selfhost.hepta >c0
check steps 3d01d0f28d24404978bf2cb43a5e13d9edc9779d62eecf10673ce6bebe1b7729
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
check c0 "$pin"
for i in 0 1 2; do
    chmod 500 "c$i"
    env -i PATH= "./c$i" <selfhost.hepta >"c$((i+1))"
    cmp c0 "c$((i+1))"
done
check c3 "$pin"
chmod 500 c3
sha256sum input/* direct.awk original.awk translation.awk selfhost.hepta steps c? >products.sha256
sha256sum --check --strict --quiet products.sha256
cat steps
sha256sum c0 c1 c2 c3 products.sha256
