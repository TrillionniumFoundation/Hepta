#!/bin/bash
# Make the repository's HIA primitive renderer runnable with the standalone stdin ABI.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh BORROWED_BUILD assembly_renderer.hepta NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$3"
cp -- "$1"/{tuples,borrowed} "$here"/{entry.hia.inc,body.hepta} "$3/"
cp -- "$2" "$3/assembly_renderer.hepta"
cd -- "$3"
pin() {
    local sum
    sum=$(sha256sum < "$1")
    [[ $2 == "${sum%% *}" ]] || { echo "unexpected $1" >&2; exit 1; }
}
emit() {
    timeout -k 2 30 env -i PATH= "$1" < "$2" > "$3" 2> diagnostic
    [[ ! -s diagnostic ]]
    pin "$3" "$4"
}
pin tuples f5f2049d94439e6f6a6d60358bd9b1fce4195705a3b58df893fa839b450e2ece
pin borrowed a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
pin body.hepta 3826af425fa7f96693594720519302cd06c283fbef65f457d4379f88f53e6eed
pin assembly_renderer.hepta 53ad69161318e508b2333947b459e1d7b3ce7675a2593e42c0f506a778fbb89e
pin entry.hia.inc 1193387b3ef51bc7a2c8b20e39cead2a7cd5ab95cab464537ffbe6ebe593557f
chmod 500 borrowed tuples
for compiler in tuples borrowed; do
    emit "./$compiler" body.hepta "$compiler.body" 91e91120cbfbe0dba049c21ad4572703bd5cb89d3a390c2894e51df361539ba3
    chmod 500 "$compiler.body"
    emit "./$compiler.body" assembly_renderer.hepta functions.hia.inc 6381cbdcf323c23c5de7d2d07da9aca914e2f1cc09f55eb4d8d4d9289bdd9b1f
    cat entry.hia.inc functions.hia.inc > "$compiler.render.hepta"
    pin "$compiler.render.hepta" 8c06a14c5316a537676fc1fb25c182789959bbde055c565d5bc3bbbc0ead6366
    emit "./$compiler" "$compiler.render.hepta" "$compiler.render" fa9af76760a8eed8638e55b79b7dbc526bfe4333470e8389ac722d7a7004ff6e
done
cmp tuples.render.hepta borrowed.render.hepta
cmp tuples.render borrowed.render
cp -- borrowed.render render
chmod 500 render
sha256sum borrowed render borrowed.render.hepta
