#!/bin/sh
# Rebuild a 2 x 2 set of host and target compilers. Do not install the outputs.
set -eu
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
ulimit -c 0
cd "$(dirname "$0")"
case "${1:-}" in
    x86_64) test "$#" = 1 && test "$(uname -m)" = x86_64 || exit 64 ;;
    arm64) test "$#" = 1 && test "$(uname -m)" = aarch64 || exit 64 ;;
    both) test "$#" = 2 && test "$(uname -m)" = x86_64 || exit 64
          case "$2" in /*) ;; *) exit 64 ;; esac
          qemu="$2"; test -x "$qemu" ;;
    *) echo 'sh rebuild.sh x86_64 | arm64 | both /absolute/path/to/qemu-aarch64' >&2; exit 64 ;;
esac
test "$(uname -s)" = Linux
sha256sum --check --strict --status SHA256SUMS
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
cp arm64.hia.hepta x86.hia.hepta toggle.hepta hia-arm64 hia-x86_64 "$tmp/"
cd "$tmp"
chmod 500 hia-arm64 hia-x86_64
a=dc12796728564735e9f3eeabdd01465580f246912270a3c25ce942510b3b5f69
ax=1a4320c6ef930e8f4077ec47e94a904fc8cfb21eb2350f207aed1e22f16788ba
xa=a4d1e2ae4f7492bb1883176d3ad47c4609d12181d990946e9497acc99015a2b8
x=a4d8a66057e9660690d5251ab71c8753740bb35700898c1cac3d127a7376d3cb
emit() {
    if test "$1" = arm && test -n "${qemu:-}"; then
        timeout -k 3 120 env -i PATH= "$qemu" "./$2" <"$3" >"$4" 2>diagnostic
    else
        timeout -k 3 120 env -i PATH= "./$2" <"$3" >"$4" 2>diagnostic
    fi
    test ! -s diagnostic
    actual=$(sha256sum < "$4")
    test "${actual%% *}" = "$5" || { echo "identity mismatch $4" >&2; exit 1; }
    chmod 500 "$4"
    echo "OK $2 + $3 -> $4"
}
if test "$1" != arm64; then
    emit x hia-x86_64 x86.hia.hepta xx "$x"
    cmp xx hia-x86_64
    emit x xx arm64.hia.hepta xa "$xa"
    emit x xa arm64.hia.hepta aa-from-x "$a"
    cmp aa-from-x hia-arm64
    emit x xa x86.hia.hepta ax-from-x "$ax"
fi
if test "$1" != x86_64; then
    emit arm hia-arm64 arm64.hia.hepta aa "$a"
    cmp aa hia-arm64
    emit arm aa x86.hia.hepta ax "$ax"
    emit arm ax x86.hia.hepta xx-from-a "$x"
    cmp xx-from-a hia-x86_64
    emit arm ax arm64.hia.hepta xa-from-a "$xa"
fi
if test "$1" = both; then
    cmp xa xa-from-a
    cmp ax ax-from-x
    emit x xx-from-a toggle.hepta toggle-x c7dc325905cd16c907a5a6ce34eac955b7aa7e603f0d6031d47f01b8f219ac6b
    emit arm aa-from-x toggle.hepta toggle-a 36fd3085f05287ce724f645ac62d9ddc387a087b29d7600776485620e78375cb
    printf 'Hia Check 123!' >input
    timeout 10 env -i PATH= ./toggle-x <input >first
    timeout 10 env -i PATH= "$qemu" ./toggle-a <first >second
    cmp input second
    printf 'hIA\000cHECK\000\021\022\023\001' >expected
    cmp first expected
    timeout 10 env -i PATH= "$qemu" ./toggle-a <input >third
    cmp third expected
    timeout 10 env -i PATH= ./toggle-x <third >fourth
    cmp fourth input
    echo 'OK toggle in both directions'
fi
