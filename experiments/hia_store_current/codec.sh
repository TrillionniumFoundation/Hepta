#!/bin/bash
# Compile the original HIA codec and build its pinned manifest using native tools.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
old=$(realpath -e "$1")
build=$(realpath -e "$2")
d=$(dirname "$(realpath -e "${BASH_SOURCE[0]}")")
mkdir -m700 -- "$3"
cd "$3"
cp "$build"/{g3,g3.flat,direct,hash} .
cp "$old/examples/hia_bootstrap/agent_store_transport.hepta" "$d/codec.hepta" .
sha256sum --quiet -c - <<'PINS'
e302968ba573e5f4e7e04a18e90881b0af0dcb40076f5300f131dc676db63255  g3
acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9  g3.flat
f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501  direct
3dd9b57001c65e9ba55489bb5b14678e752ea48dafd01450c67d5786985f3d68  hash
141e8714639e7f20fcad2a4247012e819eede4703dbe33a24a827efe19139877  agent_store_transport.hepta
69b9dc07ebe506b9eda08f7c810028e22926dd7a732072a21cc886693bc3e060  codec.hepta
PINS
timeout 20 ./g3 <agent_store_transport.hepta >agent-store-transport.image.bin
timeout 20 ./direct <codec.hepta >render
for input in g3.flat agent-store-transport.image.bin agent_store_transport.hepta; do
    timeout 20 ./hash <"$input"
done >pins
sha256sum --quiet -c - <<'PINS'
0ce9b620ae71bc0771323b6f17de7fa59e65885538a6b6d65980f307506375e7  agent-store-transport.image.bin
232b175d4e3f2513d2188652cf3e00a9870761af9702e51ddb60c9c7a8e6fc1d  render
ce8289eaa3d2f81cfce5694865ad3f9f0feecbf4691a4380843c0a658ee90771  pins
PINS
chmod 500 render
timeout 20 ./render <pins >manifest.json
echo '3c052b120961811479859ff54ef1424291266ed038cce217f343a3170af026e5  manifest.json'|sha256sum --quiet -c -
chmod 400 manifest.json agent-store-transport.image.bin
reject() {
    local status=0
    timeout 20 ./render <bad >out 2>err || status=$?
    [[ $status == 2 && ! -s out && ! -s err ]]
}
head -c 95 pins >bad
reject
{ cat pins; printf X; } >bad
reject
for ((i=0;i<96;i++));do
    prev=$(od -An -tu1 -j "$i" -N 1 pins)
    printf -v octet '%03o' "$((prev^1))"
    cp pins bad
    printf '%b' "\\$octet" | dd of=bad bs=1 seek="$i" conv=notrunc status=none
    reject
done
sha256sum manifest.json agent-store-transport.image.bin render
echo "PASS native transport and 98 invalid digest inputs"
