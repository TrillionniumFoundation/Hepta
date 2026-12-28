#!/bin/bash
# Install the complete v26 package from a cold service build and original HIA text.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
g=$(realpath -e -- "$2")
work=$(realpath -m -- "$3")
spec=$(dirname "$(realpath -e -- "${BASH_SOURCE[0]}")")
[[ "$work/" != "$root/"* && "$work/" != "$spec/"* && "$work/" != "$g/"* ]] || exit 2
mkdir -m 700 -- "$work"
cd -- "$work"
check() {
    local h
    h=$(sha256sum < "$1")
    [[ ${h%% *} == "$2" ]] || { echo "mismatch in $1" >&2; exit 1; }
}
check "$g/direct/bounded3" f7fe3276bd5e34ab784c4acd3584c0d747e3b327160e07d5e126057f5d557501
check "$g/products/hash.cmd" 3dd9b57001c65e9ba55489bb5b14678e752ea48dafd01450c67d5786985f3d68
check "$g/bootstrap/private/g3/compiler" 763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60
check "$g/bootstrap/private/g3/exec" 66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2
bash "$spec/build.sh" "$root" "$g/direct/bounded3" "$work/native"
bash "$spec/boundaries.sh" "$work/native" "$work/controls"
cp -- "$spec"/{manifest.hepta,members.list} .
check manifest.hepta 5ce2be50629284e58636899eb6a2998f7409dda1131b58a4057e4b2cff46405b
check members.list a436c251026d8f52ff5f74a28913f40e41f7a38f18fbb8170008c7ab5c0fe5c2
timeout 20 "$g/bootstrap/private/g3/compiler" < manifest.hepta > manifest
timeout 20 "$g/bootstrap/private/g3/exec" assemble < manifest.hepta > agent
timeout 20 "$g/direct/bounded3" < manifest.hepta > direct
check manifest 5f4e56244fad350b845397439d78df5a9c067700ff25c2651dc75e6d93231509
check direct 49b5473cc261786907eedab8910539f7c6580e7cd28b7082c8498053009d4ba9
cmp agent manifest
chmod 500 manifest direct
store="$work/native/store"
mkdir -m 700 stage controller
while read -r name; do
    mode=500
    if [[ $name == *.json ]]; then mode=400; fi
    install -m "$mode" -- "$store/$name" "stage/$name"
    timeout 20 "$g/products/hash.cmd" < "stage/$name"
done <members.list > pins
check pins 70a47a18487a0faba36037d36305f2bedf51716f8b7b7d20ef649d5d58c4cb6a
timeout 20 ./manifest <pins >stage/hia-controller.json
timeout 20 ./direct <pins | cmp - stage/hia-controller.json
check stage/hia-controller.json 9a9e77ad95c8ef1211b41888d9b16630ea3099d20ea0eba6f426149172c7cf7e
chmod 400 stage/hia-controller.json
reject() {
    local code=0
    timeout 20 "./$1" < mutant > reply 2> diagnostic || code=$?
    [[ $code == 2 && ! -s reply && ! -s diagnostic ]]
}
for maker in manifest direct; do
    head -c -1 pins > mutant
    reject "$maker"
    { cat pins; printf x; } > mutant
    reject "$maker"
    for ((i=0;i<19;++i)); do
        cp pins mutant
        dd if=/dev/zero of=mutant bs=32 seek="$i" count=1 conv=notrunc status=none
        reject "$maker"
    done
done
echo "PASS 42 manifest refusals"
pkg=2fa9a1555c83ef0a483d7776b3cf57a856e9a95a509f472d9717a262c2c94d5e
pack="$store/hia-directory-package-build"
install="$store/hia-release"
timeout 20 "$pack" "$PWD/stage" >package 2> digest
check package "$pkg"
printf '%s\n' "$pkg" | cmp - digest
bad=0
timeout 20 "$install" install "$PWD/controller" "$pkg" <pins >reply 2>error || bad=$?
[[ $bad != 0 && ! -e controller/$pkg && ! -s reply ]]
timeout 20 "$install" install "$PWD/controller" "$pkg" <package > installed.json
final="$PWD/controller/$pkg"
[[ $(find "$final" -mindepth 1 -maxdepth 1 | wc -l) == 20 ]]
for member in stage/*; do
    file="$final/${member##*/}"
    [[ -f $file && ! -L $file && $(stat -c %a "$file") == "$(stat -c %a "$member")" ]]
    cmp "$member" "$file"
done
timeout 20 "$pack" "$final" >again 2>check.digest
cmp package again
cmp digest check.digest
sha256sum package stage/hia-controller.json
echo "HIA_DIRECT_CONTROLLER_INSTALL_PASS"
