#!/bin/sh
# Rebuild fixed, reviewed inputs only. No installation or persistent selection.
set -eu
umask 077
cd "$(dirname "$0")"
case "${1:-}" in
  x86_64) first=hia-as-x86_64; second=hia-wide-x86_64; src1=fused.hepta; src2=wide.hepta
    toggle=c7dc325905cd16c907a5a6ce34eac955b7aa7e603f0d6031d47f01b8f219ac6b ;;
  arm64) first=hia-as-arm64; second=hia-mixed-arm64; src1=assembler.hepta; src2=mixed.hepta
    toggle=36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb ;;
  *) echo 'Use sh replay.sh x86_64 or sh replay.sh arm64 [absolute-qemu-aarch64-path]' >&2; exit 64 ;;
esac
if [ "$#" = 2 ]; then
    [ "$1" = arm64 ] && [ -x "$2" ] || exit 64
    case "$2" in /*) runner=$2;; *) exit 64;; esac
else
    [ "$#" = 1 ] || exit 64
    runner=
    case "$1-$(uname -m)" in x86_64-x86_64|arm64-aarch64|arm64-arm64) :;; *) exit 64;; esac
fi
sha256sum -c SHA256SUMS
tmp_base=${TMPDIR:-/tmp}
if [ ! -d "$tmp_base" ]; then tmp_base=$PWD; fi
base=$(mktemp -d "$tmp_base/hia-self.XXXXXXXX")
trap 'rm -rf "$base"' EXIT
trap 'exit 1' HUP INT TERM
run() {
    if [ -n "$runner" ]; then "$runner" "$1"; else "$1"; fi
}
rebuild() {
    tool="./$1"
    for gen in 1 2 3; do
        path="$base/$1.$gen"
        run "$tool" < "$2" > "$path"
        cmp "./$1" "$path"
        chmod 500 "$path"
        tool="$path"
    done
    run "$tool" < toggle.hepta > "$base/$1.toggle"
    actual=$(sha256sum "$base/$1.toggle")
    [ "${actual%% *}" = "$toggle" ]
    chmod 500 "$base/$1.toggle"
    printf 'Hepta HIA\n' > "$base/input"
    printf 'hEPTA\000hia\052' > "$base/expected"
    run "$base/$1.toggle" < "$base/input" > "$base/out"
    cmp "$base/expected" "$base/out"
    run "$base/$1.toggle" < "$base/out" > "$base/restored"
    cmp "$base/input" "$base/restored"
    printf '%s passed three generations and both example runs\n' "$1"
}
rebuild "$first" "$src1"
rebuild "$second" "$src2"
if [ "$1" = x86_64 ]; then
    run "./$second" < "$src1" > "$base/recovered"
    cmp "./$first" "$base/recovered"
    run "./$first" < emit.hepta > "$base/emit"
    value=$(sha256sum "$base/emit")
    [ "${value%% *}" = 5d6888d2cfdd2bd6174dcb4a4d650e7b7d04ea1a50f5f6b27abe5474a6377e1e ]
    chmod 500 "$base/emit"
    printf 'a+b' | run "$base/emit" > "$base/fold"
    [ "$(wc -c < "$base/fold")" -eq 14 ]
fi
