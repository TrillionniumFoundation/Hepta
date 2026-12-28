#!/bin/bash
# Rebuild the reader and record writer, then stream each assembly file through HIA.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
umask 077
if [[ $# != 3 || $1 != /* || $2 != /* || $3 != /* ]]; then
    echo 'usage: bash stream.sh /checkout /installed-B /new-output' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
src=$1/examples/hia_bootstrap
tools=$2
work=$3
mkdir -m 700 -- "$work"
cd -- "$work"

check() {
    local h
    h=$(sha256sum < "$1")
    [[ ${h%% *} == "$2" ]] || { echo "Digest mismatch $1" >&2; exit 1; }
}
check "$here/domain.txt" 05e7a98b73f4147240ceb180f58cade083d523444a442edd0ac3aae29aea2961
check "$here/frame.hepta" cd21b553c8b040438846f720f122663036994c3f9e972857b28747978bc78d2c
check "$here/../hia_workspace_frontend/batch.hepta" bea68b98eca276771d245dd48a216ed0b7155da6e7b1c0d1c9d8d72540692585
check "$src/assembly_core_frontend.hepta" 645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e
check "$tools/hia-compiler" 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
check "$tools/hia-native" 66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2
check "$tools/hia-planner" 9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f
check "$tools/hia-writer" f50a33c484fe5aaf5580334900dbb5da45da70ef8618a8f78c5cbc29e34fbef9

build_pair() {
    timeout 20 "$tools/hia-compiler" < "$1" > "$2"
    timeout 20 "$tools/hia-native" assemble < "$1" > "$2.again"
    cmp "$2" "$2.again"
    check "$2" "$3"
    chmod 500 "$2"
}
build_pair "$here/frame.hepta" frame fc71884e91dca2b04a6bcf921a5f014cd3176e0c9a5cd84d3d154039f82b6fce
{ printf R; cat "$src/assembly_core_frontend.hepta"; } | timeout 20 ./frame > reader.hepta
check reader.hepta 01f207047541f9b9b91abdcc29fc34c67721fa2a9621d9d1fee8e6d87dec7e30
build_pair reader.hepta reader 5991f1fedfa9c249f2812dcde5be0ac75b6a5c11e2143e86e6a2779c3ea47631
build_pair "$here/../hia_workspace_frontend/batch.hepta" records 918a9ce4b2201fa618a305a0c7bb58620e78b4fa5c8a549a2c6b1f22da54e135

count=0
batches=0
total=0
while read -r name source graph workspace frames; do
    [[ $name =~ ^[a-z][a-z0-9_]{0,47}$ ]]
    mkdir -- "$name"
    cd -- "$name"
    input=$src/$name.hepta
    check "$input" "$source"
    { printf P; cat "$input"; } | timeout 20 ../frame | timeout 20 "$tools/hia-planner" > plan
    check plan "$graph"
    rank=0
    while true; do
        { printf 'S%03d' "$rank"; cat plan "$input"; } | timeout 20 ../frame > "source.$rank"
        read -r next < <(od -An -N8 -tu8 "source.$rank")
        [[ $next =~ ^[0-9]+$ ]] && ((next == 0 || (next > rank && next < 256))) || exit 1
        tail -c +9 "source.$rank" | timeout 20 ../reader | timeout 20 ../records >> bodies
        batches=$((batches+1))
        rank=$next
        if ((rank == 0)); then break; fi
    done
    # The adapter owns every split and binary field. Bash relays only
    # the next rank and the total bytes consumed so far.
    parts=0
    for module in 0 1 2 3; do
        rank=0
        cursor=0
        while true; do
            {
                printf 'F%03d%d' "$rank" "$module"
                head -n1 "$input"
                cat plan
                dd if=bodies iflag=skip_bytes,count_bytes skip="$cursor" count=900000 bs=65536 status=none
            } | timeout 20 ../frame > packet
            read -r next consumed < <(od -An -N16 -tu8 packet)
            [[ $next =~ ^[0-9]+$ && $consumed =~ ^[0-9]+$ ]] || exit 1
            ((consumed > 0 && consumed <= 900000 && (next == 0 || (next > rank && next < 256)))) || exit 1
            tail -c +17 packet > "frame.$parts"
            timeout 20 "$tools/hia-writer" < "frame.$parts" > "segment.$parts"
            [[ $(od -An -N1 -tu1 "segment.$parts") -eq 1 ]]
            tail -c +2 "segment.$parts" >> pending
            parts=$((parts+1))
            cursor=$((cursor+consumed))
            rank=$next
            if ((rank == 0)); then break; fi
        done
        [[ $cursor == "$(stat -c%s bodies)" ]]
    done
    [[ $parts == "$frames" ]]
    check pending "$workspace"
    check "$input" "$source"
    mv pending workspace.json
    count=$((count+1))
    total=$((total+parts))
    printf '%d %s %d\n' "$count" "$name" "$parts"
    cd -- "$work"
done < "$here/domain.txt"
[[ $count == 62 && $batches == 71 && $total == 256 ]]
printf '%s\n' HIA_WORKSPACE_STREAM_PASS
