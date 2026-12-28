#!/bin/bash
# Replay every frame and change each byte of the two adapter identities.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 2 && $1 == /* && $2 == /* ]] || exit 2
b=$(realpath -e -- "$1")
mkdir -m 700 -- "$2"
cd -- "$2"
cp "$b/companion" .
echo 'b3e970f553853a976fc26e36bb987d3fc4bcbcd8e0f75295a21b957c87c7d5af  companion'|sha256sum --quiet -c -
positive=0
negative=0
bad() {
    local status=0
    timeout 20 ./companion <"$1" >out 2>err || status=$?
    [[ $status == "${2:-2}" && ! -s out && ! -s err ]]
    negative=$((negative+1))
}
trial() {
    local tag=$1 target=$2
    shift 2
    { printf %s "$tag"; if (( $# )); then cat "$@"; fi; } >request
    timeout 20 ./companion <request >out 2>err
    [[ ! -s err ]]
    cmp out "$target"
    positive=$((positive+1))
    head -c -1 request >input
    bad input
    { cat request; printf X; } >input
    bad input
    { printf '%s' -; tail -c +2 request; } >input
    bad input
}
trial I "$b/init.in" "$b/flat/namespace"
trial B "$b/batch.in" "$b"/flat/{writer,stager,producer}
trial E "$b/embed.in" "$b/flat/cost"
trial L "$b/link.in" "$b"/{start.o,input.o,component.o}
for idx in 0 1; do
    printf "\\$idx\\0\\0\\0\\0\\0\\0\\0" >role
    trial "$idx" role
    if [[ $idx == 0 ]]; then
        trial S "$b/start.o" "$b/adapter0"
    else
        trial T "$b/input.o" "$b/adapter1"
    fi
    for ((j=1;j<=72;++j)); do
        old=$(od -An -tu1 -j "$j" -N 1 request)
        printf -v octal '%03o' "$((old^1))"
        cp request input
        printf '%b' "\\$octal" | dd of=input bs=1 seek="$j" conv=notrunc status=none
        bad input
    done
done
head -c 1048576 /dev/zero >input
bad input
# Overlong input is rejected by the outer command before the HIA function.
printf X >>input
bad input 3
[[ $positive == 8 && $negative == 170 ]]
echo "PASS $positive frames and $negative refusals"
