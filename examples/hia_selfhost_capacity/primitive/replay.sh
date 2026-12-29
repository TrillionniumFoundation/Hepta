#!/bin/bash
# Check every frozen source, selection, intermediate and object. No outputs are executed.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash replay.sh TOOL_DIRECTORY CHECKOUT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$2")
mkdir -m 700 -- "$3"
cp -- "$1"/{render,borrowed} "$here"/plans.list "$3/"
cd -- "$3"
pin() {
    local sum
    sum=$(sha256sum < "$1")
    [[ $2 == "${sum%% *}" ]] || { echo "unexpected $1" >&2; exit 1; }
}
pin plans.list f06b718644c062df7770877a9e3d41938158053699aeea4790f0b57e199337e7
pin render fa9af76760a8eed8638e55b79b7dbc526bfe4333470e8389ac722d7a7004ff6e
pin borrowed a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
chmod 500 render borrowed
i=0
while read -r name source header assembly image; do
    cp -- "$root/$name" "$i.raw"
    pin "$i.raw" "$source"
    timeout -k 2 30 env -i PATH= ./render < "$i.raw" > "$i.asm" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$i.asm" "$assembly"
    {
        if [[ $header != - ]]; then printf '%s\n' "$header"; fi
        cat "$i.asm"
    } > "$i.request"
    timeout -k 2 30 env -i PATH= ./borrowed < "$i.request" > "$i.product" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$i.product" "$image"
    i=$((i+1))
done < plans.list
[[ $i == 42 ]]
printf '%s\n' "$i primitive JSON products matched"
