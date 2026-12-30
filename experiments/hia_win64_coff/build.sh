#!/bin/bash
# One existing HIA command compiles this Win64 object writer on Linux.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || { echo "usage: build.sh SEED NEW_DIR" >&2; exit 64; }
here=$(dirname "$(realpath -e -- "$0")")
seed=$(realpath -e -- "$1")
mkdir -m700 -- "$2"
cd -- "$2"
hash() {
    local got
    got=$(sha256sum < "$1")
    printf %s "${got%% *}"
}
case "$(hash "$seed")" in
    e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9|\
    4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2|\
    157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e) ;;
    *) echo "unregistered HIA seed" >&2; exit 1 ;;
esac
[[ $(hash "$here/assemble.hepta") == 6dd15f0b0a3d465923af9c6e198b0b64fa907db918430ec0b58de7166782bfca ]]
timeout 60 env -i LC_ALL=C PATH='' "$seed" < "$here/assemble.hepta" > hia-win64
[[ $(hash hia-win64) == 0299a466736c4cad33586be23b7999467d24c63bdc210c24da1026bf28d8b963 ]]
chmod 500 hia-win64
timeout 10 env -i LC_ALL=C PATH='' ./hia-win64 < "$here/weighted.reg" > weighted.obj
[[ $(hash weighted.obj) == ea4ce097bba2b586530967519e6734a7cb4ae90e493908bc649a431223ee98cb ]]
sha256sum hia-win64 weighted.obj
