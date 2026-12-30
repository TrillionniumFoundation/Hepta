#!/bin/bash
# One existing HIA command compiles the HIAREG01 Win64 object checker on Linux.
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
    157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e) ;;
    *) echo "unregistered HIA seed" >&2; exit 1 ;;
esac
[[ $(hash "$here/check.hepta") == 2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3 ]]
timeout 60 env -i LC_ALL=C PATH='' "$seed" < "$here/check.hepta" > hia-win64-check
[[ $(hash hia-win64-check) == 2ae65ab66cea1f21f3256be362231fba8ee70684745fd9edc4e39e35b77948ae ]]
chmod 500 hia-win64-check
sha256sum hia-win64-check
