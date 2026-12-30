#!/bin/bash
# One HIA selfhost_exec build. No external target assembler.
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
    21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc|\
    e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9|\
    4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2|\
    3c42ef1cbe7065941bef0e3d1c395686ee6dec2ed2c640f4b111f509203e8c4f|\
    157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e) ;;
    *) echo "unregistered HIA seed" >&2; exit 1 ;;
esac
[[ $(hash "$here/mobile.hepta.inc") == a484941d2c099c50a2859aa8654babefdb288e623c0bdb3bcd891dd7a4647b7b ]]
timeout 60 env -i LC_ALL=C PATH='' "$seed" < "$here/mobile.hepta.inc" > mobile-reg
[[ $(hash mobile-reg) == 032c33e75a4003130545c1768367eb5874cfaa223446fc5d581435ccd2bc3e62 ]]
chmod 500 mobile-reg
sha256sum mobile-reg
