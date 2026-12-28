#!/bin/bash
# One fresh private journal, typed HIA requests and independent process reopens.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
built=$(realpath -e -- "$1")
inputs=$(realpath -e -- "$2")
out=$(realpath -m -- "$3")
here=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
for dir in "$built" "$inputs" "$here"; do
    [[ "$out/" != "$dir/"* ]] || exit 2
done
mkdir -m700 -- "$out"
cd "$out"
mkdir state release runs
check() {
    printf '%s  %s\n' "$2" "$1" | sha256sum --check --strict --quiet -
}
cp "$here/journal.hepta" .
check journal.hepta 81f78bfc1e4f467bf793ca1b7525bd0f0478fdb63f9dcdfb11d7781b07586cea
install -m500 "$built/direct" direct
check direct f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501
cp -R "$inputs" data
check data/checksums a94ce1b6710332a272320eafb3b70147d6cbfa29430c331818d0b56901e00782
(cd data && sha256sum --check --strict --quiet checksums)
while read -r digest name; do
    mode=500
    [[ $name != module-* ]] || mode=400
    install -m"$mode" "$built/release/$name" "release/$name"
    check "release/$name" "$digest"
done <<'PINS'
8d90262832d879b0a0a4fc1db97e643ce38a985be5d302018646eb0dea3f9fe9 hia-agent-artifact-capture
8fe2d7cf27c24d8b304e29ea5a3b761812b895afd0628c9a743eb29fdb5f7985 hia-agent-batch-commit
133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e hia-agent-store
091475d6bb521c69541a10438f45fe17a28c58a36c6f3046c439516e6d0bd6e2 hia-agent-store-init
8ff9106e08e231484dfa1be805a33002b354d64f85995d507d0908c68ef80116 hia-artifact
38e25a6d686369a2330914699bd232fa6042712d6257ff956e77ba8126037927 hia-sqlite-agent-cost-sequence
dfc3c6707417f5c2f072b5928f3ad2807e7a9f9b52b46b9c9ba17779abdafd9d module-0.bin
1f9e39e9bed039f96aed1dc2aa11888a8a8571dfc3c3532fbb7eeed64071b338 module-1.bin
42c32ac46151bdc95ccc68b38e19b50cfeaa69416f376eed7935ffaef8781cf6 module-2.bin
df0d20a814381c3a5a7b733e2c99bb66b6f7ad13c63a73ca6b44213644d18a39 module-3.bin
PINS
chmod 500 release
timeout 30 ./direct < journal.hepta > journal
check journal 3349eedd17c93724c59fd8d1a7f6fd1001ab1f02df5ad7fd2b9abd0e5aab6d37
chmod 500 journal
timeout 10 ./release/hia-agent-store-init "$out/state" store < /dev/null > init
i=0
while read -r num rc; do
    printf -v want '%03d' "$i"
    [[ "$want" == "$num" ]]
    ((i+=1))
    { printf W; cat "data/$num.in"; } | timeout 10 ./journal > "runs/$num.request"
    timeout 10 ./release/hia-agent-store "$out/state" store "$out/release" < "runs/$num.request" > "runs/$num.reply"
    received=0
    { printf V; cat "data/$num.in" "runs/$num.reply"; } | timeout 10 ./journal > "runs/$num.verdict" || received=$?
    [[ "$received" == "$rc" ]]
    cmp "runs/$num.verdict" "data/$num.out"
done < data/plan
[[ $i == 125 && ! -e state/state.sqlite3 ]]
sha256sum runs/*.request runs/*.verdict > checked.sha256
sha256sum checked.sha256
