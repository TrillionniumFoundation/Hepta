#!/bin/bash
# Replay a reviewed Linux x86-64 Agent fixed point with only HIA producers.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
if [[ $# != 3 || $1 != /* || $2 != /* || $3 != /* ]]; then
    echo 'usage: bash rebuild.sh /checkout /reviewed/exec/hia-native /new-directory' >&2
    exit 2
fi
src=$1/examples/hia_bootstrap
seed=$2
work=$3
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
mkdir -m 700 -- "$work"
cd -- "$work"
check_bytes() {
    local hash
    hash=$(sha256sum < "$1")
    [[ ${hash%% *} == "$2" ]] || { echo "Unexpected bytes in $1" >&2; exit 1; }
}
exec_pin=66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2
cp -- "$seed" seed
check_bytes seed "$exec_pin"
chmod 700 seed
previous=$work/seed
for round in 1 2 3; do
    mkdir "g$round"
    cd "g$round"
    timeout 20 "$previous" assemble < "$here/agent_rebuild.hepta" > frame
    check_bytes frame 285d3740d8593cfd7f3ceb967d266bb48dbb902d09d6ae2a67f7d9ef43d251ea
    chmod 700 frame
    { printf S; cat -- "$src/selfhost.hepta"; } | timeout 20 ./frame | timeout 20 "$previous" assemble > compiler
    { printf P; cat -- "$src/agent_stdio_packer.hepta"; } | timeout 20 ./frame | timeout 20 "$previous" assemble > packer
    check_bytes compiler 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
    check_bytes packer 7c5d38d0292a5d0cd40e00512b7043379a5f6f756d257f9c2a8e261aa9a99288
    chmod 700 compiler packer
    for component in agent_stdio_dispatch core_json_frontend assembly_v2_frontend selfhost; do
        { printf L; timeout 20 ./compiler < "$src/$component.hepta"; } | timeout 20 ./frame > "$component.record"
    done
    number=0
    for profile in flat elf exec; do
        { printf '%d' "$number"; cat agent_stdio_dispatch.record core_json_frontend.record assembly_v2_frontend.record selfhost.record; } |
            timeout 20 ./frame | timeout 20 ./packer > "$profile"
        number=$((number+1))
    done
    check_bytes flat c0741c1214d58e4af2bcb2dbb51027585c329ae61f0689162f8a89982cca20f0
    check_bytes elf 856609eaee76c54f2e11013c2853db5398c25b3525ae1d5f90a3d8e0fcef71ec
    check_bytes exec "$exec_pin"
    cmp "$previous" exec
    chmod 700 flat elf exec
    ./exec capabilities > capabilities.json
    previous=$work/g$round/exec
    sha256sum flat elf exec
    cd ..
done
printf '%s\n' NATIVE_AGENT_STDIO_REPLAY_PASS
