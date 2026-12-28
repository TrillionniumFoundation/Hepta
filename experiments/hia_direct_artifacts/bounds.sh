#!/bin/bash
# Replay every frame and change each byte of the two adapter identities.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 2 && $1 == /* && $2 == /* ]] || exit 2
b=$(realpath -e -- "$1")
mkdir -m 700 -- "$2"
cd -- "$2"
cp "$b/frame" companion
cp "$b/manifest" .
echo '0f17ef93fa401e65a6258f4879625c68cdc64d8ab0049f76171ef5e3746cfe62  manifest'|sha256sum --quiet -c -
echo '0b892e6d3ba0aca0923369b32cefd3940ad47bd0deef32a82e5be71fdea0ad24  companion'|sha256sum --quiet -c -
tool=./companion
positive=0
negative=0
bad() {
    local status=0
    timeout 20 "$tool" <"$1" >out 2>err || status=$?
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
trial P "$b/publisher.in" "$b"/flat/{policy,sha}
trial E "$b/embed.in" "$b/flat/capture"
trial L "$b/link.in" "$b"/{start.o,read.o,component.o}
for idx in 2 3; do
    printf "\\$idx\\0\\0\\0\\0\\0\\0\\0" >role
    trial "$idx" role
    if [[ $idx == 2 ]]; then
        trial S "$b/start.o" "$b/adapter2"
    else
        trial T "$b/read.o" "$b/adapter3"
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
[[ $positive == 7 && $negative == 167 ]]
tool=./manifest
timeout 20 "$tool" <"$b/pins" >out
cmp out "$b/request/manifest.json"
positive=$((positive+1))
head -c -1 "$b/pins" >input
bad input
{ cat "$b/pins"; printf X; } >input
bad input
for ((j=0;j<96;++j)); do
    old=$(od -An -tu1 -j "$j" -N 1 "$b/pins")
    printf -v octal '%03o' "$((old^1))"
    cp "$b/pins" input
    printf '%b' "\\$octal" | dd of=input bs=1 seek="$j" conv=notrunc status=none
    bad input
done
[[ $positive == 8 && $negative == 265 ]]
echo "PASS $positive frames and $negative refusals"
