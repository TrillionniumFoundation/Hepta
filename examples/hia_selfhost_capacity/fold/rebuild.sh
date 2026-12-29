#!/bin/bash
# Replay one explicitly selected plan on the fixed provider source. No target search at build time.
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'Usage: bash rebuild.sh INPUTS_BUILD PRIOR_CAPACITY FROZEN_ROOT NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$4"
root=$(realpath -e -- "$3")
cp -- "$1"/{base-compiler,base-wide,candidate,hia-verify-core,reader.hepta,whole.hepta,whole.json,flow} "$4/"
cp -- "$1/second/compiler" "$4/compiler"
cp -- "$2/multi/plans.list" "$4/"
cp -- "$here"/{fold.hepta,aliases.list,input.sha256} "$4/"
cd -- "$4"
pin() {
    local digest
    digest=$(sha256sum < "$1")
    [[ "$2" == "${digest%% *}" ]] || { echo "Unexpected $1 $digest" >&2; exit 1; }
}
emit() {
    local code=0
    timeout -k 2 180 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic || code=$?
    [[ $code == 0 && -s $3 && ! -s diagnostic ]] || { echo "Unexpected $1 $2 to $3 status $code" >&2; exit 1; }
    if [[ $# == 4 ]]; then pin "$3" "$4"; fi
}
check() {
    local code=0
    timeout -k 2 180 env -i PATH= "$1" < "$2" > response 2> diagnostic || code=$?
    [[ $code == "$3" && ! -s response && ! -s diagnostic ]] || { echo "Unexpected $1 $2 status $code" >&2; exit 1; }
}
pin input.sha256 8d533b5c2edc17b7f79daf1af693e4d78c227315f42e8103ac31f859819bf95a
sha256sum --check --strict --status input.sha256
chmod 500 base-compiler base-wide candidate hia-verify-core compiler flow
emit ./base-wide reader.hepta reader
emit ./base-wide fold.hepta fold
chmod 500 reader fold
head -c 197747 whole.hepta > controller.hepta
tail -c +197748 whole.hepta > providers.inc
pin providers.inc 09aae106d2f13cb5dc48e0986bda763151c099fb8a55b59a3d1c736ffddab29d
cat aliases.list providers.inc > request
check ./fold providers.inc 2
emit ./fold request selected.inc 269b84f850b322909cba1a7fba74bcd2936bfafec5634fde8a2ea5c9003bd0a8
emit ./fold request replay.inc
cmp selected.inc replay.inc
cat controller.hepta selected.inc > selected.hepta
[[ $(wc -c < selected.hepta) == 1551869 ]]
emit ./reader selected.hepta selected.json
check ./candidate selected.json 0
check ./hia-verify-core selected.json 3
emit ./base-compiler whole.hepta reference
cmp flow reference
emit ./compiler whole.json original
cmp flow original
emit ./base-compiler selected.hepta baseline
emit ./compiler selected.hepta selected
emit ./compiler selected.json replay
cmp selected baseline
cmp selected replay
[[ $(wc -c < selected) -lt $(wc -c < flow) ]]
chmod 500 selected
mkdir results
index=0
while read -r name src tape function_json core_json assembly product; do
    ((index+=1))
    cp -- "$root/$name" "results/$index.raw"
    pin "results/$index.raw" "$src"
    emit ./flow "results/$index.raw" "results/$index.before" "$tape"
    emit ./selected "results/$index.raw" "results/$index.after" "$tape"
    cmp "results/$index.before" "results/$index.after"
done < plans.list
[[ $index == 5 ]]
sha256sum --check --strict --status input.sha256
sha256sum fold controller.hepta selected.inc selected.hepta selected.json flow selected
wc -c whole.hepta selected.hepta whole.json selected.json flow selected
