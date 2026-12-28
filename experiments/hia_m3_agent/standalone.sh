#!/bin/bash
# HIA producers only. A reviewed compiler, no pre-existing Agent.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$1
src=$root/examples/hia_bootstrap
agent=$root/experiments/hia_agent_rebuild
work=$3
mkdir -m 700 -- "$work"
cd -- "$work"
check() {
    local hash
    hash=$(sha256sum < "$1")
    [[ ${hash%% *} == "$2" ]] || { echo "unexpected $1" >&2; exit 1; }
}
pin=763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
classic=b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96
cp -- "$2" seed
check seed "$pin"
chmod 500 seed
prev=./seed
for n in 1 2 3; do
    timeout 20 "$prev" < "$agent/agent_rebuild.hepta" > "frame-$n"
    check "frame-$n" 285d3740d8593cfd7f3ceb967d266bb48dbb902d09d6ae2a67f7d9ef43d251ea
    chmod 500 "frame-$n"
    { printf S; cat "$src/selfhost.hepta"; } | timeout 20 "./frame-$n" > "compiler-$n.hepta"
    timeout 20 "$prev" < "compiler-$n.hepta" > "compiler-$n"
    check "compiler-$n" "$pin"
    cmp "$prev" "compiler-$n"
    chmod 500 "compiler-$n"
    prev=./compiler-$n
    timeout 20 "$prev" < "$src/selfhost.hepta" > "flat-$n"
    check "flat-$n" "$classic"
    printf 'bad\n' > "invalid-$n"
    code=0
    timeout 20 "$prev" < "invalid-$n" > "refusal-$n" || code=$?
    [[ $code == 2 && ! -s refusal-$n ]] || { echo "invalid input rc $code" >&2; exit 1; }
done
{ printf P; cat "$src/agent_stdio_packer.hepta"; } | timeout 20 ./frame-3 | timeout 20 ./compiler-3 > packer
check packer 7c5d38d0292a5d0cd40e00512b7043379a5f6f756d257f9c2a8e261aa9a99288
chmod 500 packer
for part in agent_stdio_dispatch core_json_frontend assembly_v2_frontend selfhost; do
    { printf L; timeout 20 ./compiler-3 < "$src/$part.hepta"; } | timeout 20 ./frame-3 > "$part.record"
done
{ printf 2; cat agent_stdio_dispatch.record core_json_frontend.record assembly_v2_frontend.record selfhost.record; } |
    timeout 20 ./frame-3 | timeout 20 ./packer > hia-native
check hia-native 66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2
chmod 500 hia-native
bash "$agent/release.sh" "$root" "$work/hia-native" "$work/private"
for n in 1 2 3; do
    cmp "compiler-$n" "private/g$n/compiler"
    cmp "frame-$n" "private/g$n/frame"
    cmp hia-native "private/g$n/exec"
    for part in agent_stdio_dispatch core_json_frontend assembly_v2_frontend selfhost; do
        cmp "$part.record" "private/g$n/$part.record"
    done
done
cmp packer private/g3/packer
echo M3_NATIVE_COMPILER_TO_AGENT_RELEASE_PASS
