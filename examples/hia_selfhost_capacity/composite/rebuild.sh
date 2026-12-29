#!/bin/bash
# Recompile twelve frozen HIA images and add a standalone nominal JSON packet entry.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 3 ]]; then
    echo 'Usage: bash rebuild.sh PRIMITIVE_BUILD HIA_BOOTSTRAP NEW_DIRECTORY' >&2
    exit 64
fi
here=$(dirname "$(realpath -e -- "$0")")
mkdir -m 700 -- "$3"
cp -- "$1"/{tuples,borrowed,render,borrowed.render.hepta} "$here"/{entry.hia.inc,body.hepta,images.list} "$3/"
root=$(realpath -e -- "$2")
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
pin body.hepta 0bdd7d82c26fa4808e09e3a32f4adf4d5c256f55830888d8fef39001489592ee
pin entry.hia.inc 77ad89325ed42c447a3befca264c4135edccc01548a7370f58d6a3888e1eee95
pin images.list 25ab3618be04fd70246b56b1d6c2c1166866dc893107d6c3f5c7b7bd995f7072
pin render fa9af76760a8eed8638e55b79b7dbc526bfe4333470e8389ac722d7a7004ff6e
pin borrowed.render.hepta 8c06a14c5316a537676fc1fb25c182789959bbde055c565d5bc3bbbc0ead6366
chmod 500 borrowed tuples render
while read -r role source source_sha image_sha; do
    cp -- "$root/$source" "$source"
    pin "$source" "$source_sha"
    emit ./borrowed "$source" "$source.flat" "$image_sha"
    printf '%s %s\n' "$role" "$image_sha"
done <images.list
for compiler in tuples borrowed; do
    emit "./$compiler" body.hepta "$compiler.body" 9bf842d5f45169b1139bb76ffceb56323778feda2e6c7c96a0ec3f4c6c32b942
    chmod 500 "$compiler.body"
    emit "./$compiler.body" nominal_json.hepta functions.hia.inc a361f07d2ee77a3235f1914ce82da652263589cb9da672c3d1660ed4a91290d8
    cat entry.hia.inc functions.hia.inc > "$compiler.packet.hepta"
    pin "$compiler.packet.hepta" e09a1ebd0d65d6fc0c75aa1647a204ccf69d90826c67348ca4fbe34502b86856
    emit "./$compiler" "$compiler.packet.hepta" "$compiler.packet" 3f0a2afdb7ae38b4d8323557c950616424defdf980f90387f3b2ef51dff342b5
done
cmp tuples.packet.hepta borrowed.packet.hepta
cmp tuples.packet borrowed.packet
cp -- borrowed.packet packet
chmod 500 packet
sha256sum borrowed packet borrowed.packet.hepta
