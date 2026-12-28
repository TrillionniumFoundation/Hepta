#!/bin/bash
# Fixed eight-role HIAREL01 producer. Only HIA writes package bytes.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
if [[ $# != 5 || $1 != /* || $2 != /* || $3 != /* || $4 != /* || $5 != /* ]]; then
    echo 'usage: bash produce.sh /g3 /service /planner /writer /fresh' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
mkdir -m 700 -- "$5"
cd -- "$5"
check() {
    local sha
    sha=$(sha256sum < "$1")
    [[ ${sha%% *} == "$2" ]] || { echo "Unexpected digest for $1" >&2; exit 1; }
}
check "$1/compiler" 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
check "$1/flat" c0741c1214d58e4af2bcb2dbb51027585c329ae61f0689162f8a89982cca20f0
check "$1/exec" 66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2
check "$1/hia-release" 7e9308354b35debe06b440b4b2561d586c325c440c63c6dcfe1c6302a7cde7a9
check "$1/hia-select" 109cd418eec4b992e010af885e1d81cf99db29b0c22087ee2434cc2696a60556
check "$2" 4f6fdefa1d6249cd226a357a13781486498343d348f47c561c4c6c2e29a55187
check "$3" 9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f
check "$4" f50a33c484fe5aaf5580334900dbb5da45da70ef8618a8f78c5cbc29e34fbef9
check "$here/pack.hepta" cffe8e4f5da1d68b7f53e9420fc37dacc0c22fbab59c0e24c80b7b63e2f25587
timeout 20 "$1/exec" assemble < "$here/pack.hepta" > pack
timeout 20 "$1/compiler" < "$here/pack.hepta" > from-compiler
cmp pack from-compiler
check pack 145215e3d7fd9eb9f4df4f3a9145c17775de2ad84df85c97b7d15bdd669dc399
chmod 500 pack

stream() {
    local pack=$1
    shift
    local -a sizes=()
    local item index offset
    for item in "$@"; do
        sizes+=("$(stat -Lc %s -- "$item")")
    done
    index=0
    for item in "$@"; do
        for ((offset=0; offset<sizes[index]; offset+=524288)); do
            {
                printf '%08d' "$index" "$offset" "${sizes[@]}"
                dd if="$item" bs=524288 skip=$((offset/524288)) count=1 iflag=fullblock status=none
            } | timeout 20 "$pack"
        done
        index=$((index+1))
    done
}
for profile in flat exec; do
    stream ./pack "$1/compiler" "$2" "$1/$profile" ./pack "$3" "$1/hia-release" "$1/hia-select" "$4" > "$profile.pack"
done
check flat.pack 063a2d4156ecf473c1458ece9f5148951b90135c699c63598973af923299a656
check exec.pack 7e9676f92eb36f1671e75500e55175dac357a1bdc7693cfd6b5f95f5d6b5c0e6
sha256sum flat.pack exec.pack
