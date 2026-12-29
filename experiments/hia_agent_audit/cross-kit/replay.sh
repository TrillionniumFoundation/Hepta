#!/bin/sh
# Use only these fixed, independently checked inputs on a trusted development host.
set -eu
umask 077
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
case "${1:-}-$(uname -m)" in
  x86_64-x86_64) [ "$#" = 1 ] || exit 64 ;;
  arm64-aarch64|arm64-arm64) [ "$#" = 1 ] || exit 64 ;;
  arm64-x86_64) [ "$#" = 2 ] && [ -x "$2" ] || exit 64
    case "$2" in /*) :;; *) exit 64;; esac ;;
  *) echo 'Usage: sh replay.sh x86_64 | sh replay.sh arm64 [absolute-qemu-path]' >&2; exit 64 ;;
esac
runner=${2:-}
tmpdir=${TMPDIR:-/tmp}
[ -d "$tmpdir" ] || tmpdir=$PWD
out=$(mktemp -d "$tmpdir/hia-cross.XXXXXXXX")
trap 'rm -rf "$out"' EXIT
trap 'exit 1' HUP INT TERM
run() {
  if [ -n "$runner" ]; then "$runner" "$1"
  else "$1"
  fi
}
check_image() {
  value=$(sha256sum "$1")
  if [ "${value%% *}" != "$2" ]; then echo "Digest mismatch for $1" >&2; exit 1; fi
}
self_build() {
  tool=$1
  for k in 1 2 3; do
    generated="$out/$2-$k"
    run "$tool" <"$2.hepta" >"$generated"
    cmp "$1" "$generated"
    chmod 500 "$generated"
    tool=$generated
  done
  printf '%s: three identical self builds\n' "$2"
}
arm=4a1d148ab66da5500f4fa0dc188198dc3fd9afc8fbecbea08a4fa27e4ae0a4f4
if [ "$1" = x86_64 ]; then
  self_build ./hia-linux-x86_64 tuples
  run "$tool" <bool.hepta >"$out/cross"
  check_image "$out/cross" 69e5a21329be15c011daa7742ac48bb6c64eb04c015a9a01c55c02fd9d43ec22
  chmod 500 "$out/cross"
  run "$out/cross" <named.hepta >"$out/previous"
  cmp hia-arm64 "$out/previous"
  run "$out/cross" <bool.hepta >"$out/arm"
  check_image "$out/arm" "$arm"
  object=76bbbeb3ae20010b78065335b7536351d0486ffe30540d500ed5556f6a74f79d
  link=9f5cd35da1c19efbf50177905a029cc5da446aed94c8f049a20e553ec113fb78
  score=34486cbb02fc687c64f768febefa0095abd1bc8d8fe1439d791f3d0fa8910dba
else
  self_build ./hia-arm64 named
  run "$tool" <bool.hepta >"$out/arm"
  check_image "$out/arm" "$arm"
  chmod 500 "$out/arm"
  self_build "$out/arm" bool
  object=11037fa3a446cadae8ad311c96b2f98c49b2817ac17063fde75436945442d5ba
  link=a059d089f50ff0c25ae634b4a3b1d84875b104a15e536636893df7a61a01535c
  score=c4865742cb570c9f5b3db7ebe53b30ad30780f4255e60baa0d4d09e827ab951d
fi
for cmd in object link score; do run "$tool" <"$cmd.hepta" >"$out/$cmd"; done
check_image "$out/object" "$object"
check_image "$out/link" "$link"
check_image "$out/score" "$score"
chmod 500 "$out/object" "$out/link" "$out/score"
printf 'a+b:combine' | run "$out/object" >"$out/sum.o"
check_image "$out/sum.o" ab791a6a6752af518f3735fd8e1ab32c2862102ca6fb067c891490cfb01975a5
run "$out/link" <"$out/sum.o" >"$out/sum.so"
check_image "$out/sum.so" a3c7f291a8da96765d44521d6c197781e91a18577faf9e7eeb42a2cbcc5badff
run "$out/score" <mixed.bin >"$out/table"
check_image "$out/table" 3dfac64989876eb3625a0b4789fa59b89df5bf42368767932ca7ddc166e3381d
printf '%s: matched ARM64 compiler, x86-64 object, x86-64 shared image and 32 scores\n' "$1"
