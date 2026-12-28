#!/bin/bash
# Check exact lengths and independently change every manifest slot.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 2 && $1 == /* && $2 == /* ]] || exit 2
b=$(realpath -e -- "$1")
mkdir -m 700 -- "$2"
cd -- "$2"
cp "$b"/{frame,units.list,modules.list,manifest-input} .
chmod 500 frame
sha256sum --quiet -c - <<'PINS'
27fbb5dfbc46fbe3913e0bdfff95f9812d6f3c7bbb87df53fb7c878dbacac1f9  frame
61774b676c1749dd0f4b64ea9c45b3eee3dc991504be7173ca0d886e4712d5e0  modules.list
8e9325b6cdf5ece01d9d32966fb9477d1bcd6806ea0c8f5292b576022ed94535  units.list
PINS
total=0
bad() {
    local code=0
    timeout 20 ./frame <"$1" >reply 2>err || code=$?
    [[ $code == 2 && ! -s reply && ! -s err ]]
    total=$((total+1))
}
edges() {
    head -c -1 request >short
    bad short
    printf X >>request
    bad request
}
while read -r tag key src raw packet fixed; do
    { printf %s "$tag"; cat "$b/flat/$key"; } >request
    timeout 20 ./frame <request >good
    printf '%s  good\n' "$packet"|sha256sum --quiet -c -
    edges
done <units.list
while read -r -a row; do
    {
        printf %s "${row[0]}"
        for name in "${row[@]:2}"; do cat "$b/images/$name"; done
    } >request
    timeout 20 ./frame <request >good
    timeout 20 "$b/commands/bundle_packer" <good |cmp - "$b/modules/module-${row[0]}.bin"
    edges
done <modules.list
{ printf R; cat "$b/images/loader" "$b/images/owner" "$b/manifest" "$b/images/JSON_hub"; } >request
timeout 20 ./frame <request >good
timeout 20 "$b/commands/packer" <good |cmp - "$b/hia-agent-store"
edges
cp manifest-input request
timeout 20 ./frame <request |cmp - "$b/manifest"
edges
for ((i=0;i<4;++i)); do
    for size in 00000000 01048577 0x112233; do
        cp manifest-input request
        printf %s "$size" |dd of=request bs=1 seek=$((1+40*i)) conv=notrunc status=none
        bad request
    done
    cp manifest-input request
    dd if=/dev/zero of=request bs=1 seek=$((9+40*i)) count=32 conv=notrunc status=none
    bad request
done
for input in '' R xQ '!q'; do
    printf %s "$input" >request
    bad request
done
[[ $total == 82 ]]
echo "PASS 31 frames and $total refusals"
