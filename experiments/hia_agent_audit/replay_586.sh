#!/bin/bash
# Run the locked 586d7e1 source set with FRAMES. No target is executed.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
if [[ $# != 3 || $(uname -sm) != 'Linux x86_64' ]]; then
    echo 'Usage on Linux x86-64: bash replay_586.sh SOURCE_ROOT COMPILER NEW_DIRECTORY' >&2
    exit 64
fi
here=$(cd -P -- "$(dirname -- "$0")" && pwd)
root=$(cd -P -- "$1" && pwd)
mkdir -m 700 -- "$3"
work=$(cd -P -- "$3" && pwd)
cp -- "$2" "$work/compiler"
cp -- "$here/products.plan" "$work/plan"
cd -P -- "$work"
digest() {
    local row
    row=$(sha256sum <"$1")
    printf '%s' "${row%% *}"
}
decode() {
    if [[ "$1" != - ]]; then printf '%s' "$1" | base64 -d; fi
}
inventory() {
    (cd "$root" && find . -name '*.hepta' -type f -printf '%P\n' | sort)
}
[[ $(digest plan) == 49c66f375deb96beb5d33ca37244558ac6984b31540d697300b16363d3e7effc ]]
pin=358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db
[[ $(digest compiler) == "$pin" ]]
chmod 500 compiler
awk '$6 == 0 { print $1 }' plan > names
inventory > actual
cmp names actual
[[ $(wc -l <names) == 611 ]]
: > receipts
: > refused
: > sources.sha256
current=
while read -r path original syntax status route seq prefix suffix expected; do
    if [[ "$seq" == 0 ]]; then
        current=$path
        cp -- "$root/$path" input
        [[ $(digest input) == "$original" ]]
        printf '%s  %s\n' "$original" "$path" >> sources.sha256
        if [[ "$status" == 2 ]]; then
            rc=0
            env -i PATH= ./compiler <input >raw 2>err || rc=$?
            [[ $rc == 2 && ! -s raw && ! -s err ]]
            printf '%s %s %s\n' "$path" "$rc" "$route" >>refused
        fi
    fi
    [[ "$path" == "$current" ]]
    if [[ "$prefix" == - && "$suffix" == - ]]; then
        request=input
    else
        { decode "$prefix"; cat input; decode "$suffix"; } >frame
        request=frame
    fi
    env -i PATH= ./compiler <"$request" >product 2>err
    [[ -s product && ! -s err ]]
    observed=$(digest product)
    [[ "$observed" == "$expected" ]] || { echo "product mismatch $path $seq" >&2; exit 65; }
    printf '%s %s %s %s %s %s\n' "$path" "$syntax" "$route" "$seq" "$(stat -c %s product)" "$observed" >>receipts
done <plan
[[ $(wc -l <receipts) == 620 && $(wc -l <refused) == 49 ]]
[[ $(digest compiler) == "$pin" ]]
inventory > final
cmp names final
(cd "$root" && sha256sum --check --strict --quiet "$work/sources.sha256")
sha256sum compiler plan sources.sha256 receipts refused
awk '{ n += $5; a[$6]++ } END { print NR, length(a), n }' receipts
