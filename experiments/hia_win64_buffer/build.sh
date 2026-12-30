#!/bin/bash
# HIA-only compilation, pack and link. Use an exclusive trusted directory.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 3 || $# == 4 ]] || { echo 'usage: build.sh HEPTA SEED NEW_DIR [WIN64_SCALAR_DIR]' >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
scalar="$root/experiments/hia_win64_source"
if [[ $# == 4 ]]; then scalar=$(realpath -e -- "$4"); fi
mkdir -m700 -- "$3"
cd -- "$3"
hash() {
    local got
    got=$(sha256sum < "$1")
    printf %s "${got%% *}"
}
run() {
    timeout 60 env -i PATH='' LC_ALL=C "$1"
}
word() {
    local i v=$1
    for ((i=0;i<8;i++)); do
        printf '%b' "\\$(printf '%03o' "$((v & 255))")"
        v=$((v >> 8))
    done
}
blob() {
    word "$(stat -c %s -- "$1")"
    cat -- "$1"
}
case "$(hash "$seed")" in
    21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc|\
    e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9|\
    4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2|\
    157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e) ;;
    *) echo "unregistered HIA seed" >&2; exit 1 ;;
esac
cp -- "$here/assemble.hepta" "$scalar/pack.patch" .
cp -- "$root/examples/hia_bootstrap/"{assembly_core_frontend,elf_static_linker,native_filter_packer}.hepta .
cp -- "$root/experiments/hia_all_pipeline/pack.hepta" pack.original
sha256sum -c --strict --quiet <<'PINS'
0d19c073dae4a8928008bff73740ca7b0f7ae5a124330eb80067b81efcbc2351  assemble.hepta
ce5bc4967b29f85f200ed1ca8595d49e50f2e2e4afe65f3e1511e3a24465605b  pack.patch
645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e  assembly_core_frontend.hepta
39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f  elf_static_linker.hepta
63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d  native_filter_packer.hepta
1471198144f4c6b76f974420ff4992f302abce92a1bf1455a5a450dacd532506  pack.original
PINS
patch --batch --silent --fuzz=0 -o pack.hepta pack.original < pack.patch
[[ $(hash pack.hepta) == 7495221603e0a587b0e2866f9cc0887f67e4b2ece449c71acff6ca7616469c2b ]]
sed '1s/ assembly_core_frontend$/ pipeline_native/' assembly_core_frontend.hepta | run "$seed" > frontend.raw
sed '1s/ selfhost_exec$/ pipeline_native/' assemble.hepta | run "$seed" > win.raw
sed '1s/ native_filter_packer$/ selfhost_exec/' native_filter_packer.hepta | run "$seed" > filter
run "$seed" < pack.hepta > pack
run "$seed" < elf_static_linker.hepta > link.raw
sha256sum -c --strict --quiet <<'PINS'
bf493b94b0ff3fe54757dd34632185a5675f8901a5d0b630dda67ac82aead323  frontend.raw
96e0817222d8cb00acd55a888d57402d56abb56e871144f1cc881f993da63f18  win.raw
eb76d523387c1f674f4e9f689333e75f561c40cb3f9f43691bb442c75566b9ff  pack
ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518  filter
86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca  link.raw
PINS
chmod 500 pack filter
{ printf HIAFLT01; blob link.raw; } | run ./filter > hia-link
[[ $(hash hia-link) == 9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4 ]]
chmod 500 hia-link
{ printf HIAXKL02; word 0; } | run ./pack > start.o
{ printf HIAXKL02; word 1; cat frontend.raw; } | run ./pack > frontend.o
{ printf HIAXKL02; word 2; cat win.raw; } | run ./pack > win.o
sha256sum -c --strict --quiet <<'PINS'
e868eb1e4b2527a91f2212a4ba122df432af5dda491272a91c14521f06b87d4a  start.o
59b278695e3afa0d8a2374f2823db583712767db48e657b33846b1c03b37ee46  frontend.o
ec1dc88c248cbe46f1106d79f93ce5d10fff9b43943d3b3c1c7f5cfae226f976  win.o
PINS
{
    printf HIALNK01
    word 3
    word 9
    word 0
    printf hia_probe
    blob start.o
    blob frontend.o
    blob win.o
} | run ./hia-link > hia-win-buffer
[[ $(hash hia-win-buffer) == acf5e9352de9f2e535d4bfdd1aa05e5654d450c29690c4330e22b283539fa80c ]]
chmod 500 hia-win-buffer
sha256sum hia-win-buffer
