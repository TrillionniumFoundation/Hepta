#!/bin/bash
# Rebuild the controller, installer and all three tools from text and bounded3.
set -euo pipefail
export PATH=/usr/bin:/bin LC_ALL=C
umask 077
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
spec=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
work=$(realpath -m -- "$3")
[[ "$work/" != "$root/"* && "$work/" != "$spec/"* ]] || exit 2
mkdir -m 700 -- "$work"
cd -- "$work"
mkdir -m 700 src flat commands wires store
check() {
    local h
    h=$(sha256sum < "$1")
    [[ ${h%% *} == "$2" ]] || { echo "mismatch in $1" >&2; exit 1; }
}
cp -- "$2" compiler
check compiler f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501
chmod 500 compiler
cp -- "$spec"/{frame.hepta,sources.list,packers.list,roles.list} .
check sources.list 9c7acf2dfd10600307ccb311f0cf0f530a52832383f8b659df2bab85250b871b
check packers.list 511a07ad38e08d83ffd6c2af4de7fa826dc6e5cd52bda37fcac53a0ff192f613
check roles.list be404d134fd4b2e02492295dfed23d0bd91f99544a9bdb3f5864229b94ea0f7d
check frame.hepta e8016ad1f16af2bbcf89386e2d3ac07304823b8bf2f329fb2657cb8dad894164
run() {
    timeout 20 "$1" 2> diagnostic
    [[ ! -s diagnostic ]]
}
run ./compiler <frame.hepta >frame
check frame e27c5ceb5b821f94a1db4e43282db08d5dc94817bdc92aca33a1d93b7aed30a2
chmod 500 frame
while read -r name source image; do
    cp -- "$root/examples/hia_bootstrap/$name.hepta" "src/$name"
    check "src/$name" "$source"
    run ./compiler <"src/$name" >"flat/$name"
    check "flat/$name" "$image"
done <sources.list
while read -r name source image; do
    { printf P; cat "src/$name"; } | run ./frame >"commands/$name.hepta"
    check "commands/$name.hepta" "$source"
    run ./compiler <"commands/$name.hepta" >"commands/$name"
    check "commands/$name" "$image"
    chmod 500 "commands/$name"
done <packers.list
while read -r -a row; do
    name=${row[1]}
    {
        printf %s "${row[0]}"
        for part in "${row[@]:5}"; do cat "flat/$part"; done
    } | run ./frame >"wires/$name"
    check "wires/$name" "${row[3]}"
    run "./commands/${row[2]}" <"wires/$name" >"store/$name"
    check "store/$name" "${row[4]}"
    chmod 500 "store/$name"
done <roles.list
catalog=HIA_AGENT_NATIVE_TOOL_CATALOG.json
install -m 400 -- "$root/docs/$catalog" "store/$catalog"
check "store/$catalog" e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9
(cd store; sha256sum *) > inventory.sha256
check inventory.sha256 d15acc893cd55bfaabaf271a7bfaf691b93cfc0145d3edee7882f525b1bdf9c8
echo "PASS 41 source bodies, 13 packers, 22 executables and catalog"
