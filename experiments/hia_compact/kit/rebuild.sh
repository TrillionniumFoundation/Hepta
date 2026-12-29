#!/bin/sh
# Rebuild only the exact inputs in this kit. All outputs stay in a temporary directory.
set -eu
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
ulimit -c 0
cd "$(dirname "$0")"
test "$(uname -s)" = Linux
qemu=
case "${1:-}" in
    x86_64) test "$#" = 1 && test "$(uname -m)" = x86_64 || exit 64 ;;
    arm64) test "$#" = 1 && test "$(uname -m)" = aarch64 || exit 64 ;;
    both) test "$#" = 2 && test "$(uname -m)" = x86_64 || exit 64
          case "$2" in /*) ;; *) exit 64 ;; esac
          qemu="$2"; test -x "$qemu" ;;
    *) echo 'sh rebuild.sh x86_64 | arm64 | both /absolute/path/to/qemu-aarch64' >&2; exit 64 ;;
esac
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
trap 'exit 1' HUP INT TERM
cp *.hepta *.inc seed-x seed-a SHA256SUMS rebuild.sh README.md "$tmp/"
cd "$tmp"
sha256sum --strict --check --status SHA256SUMS
chmod 500 seed-x seed-a
pin() {
    h=$(sha256sum < "$1")
    test "${h%% *}" = "$2" || { echo "identity mismatch $1" >&2; exit 1; }
}
emit() {
    if test "$host" = a && test -n "$qemu"; then
        timeout -k 3 120 env -i PATH= "$qemu" "./$1" < "$2" > "$3" 2>diagnostic
    else
        timeout -k 3 120 env -i PATH= "./$1" < "$2" > "$3" 2>diagnostic
    fi
    test ! -s diagnostic
    pin "$3" "$4"
    printf '%s OK %s -> %s\n' "$host" "$1" "$3"
}
tool() {
    emit "$@"
    chmod 500 "$3"
}
{ cat header.inc; tail -n+10 author.hepta; } > splice.hepta
pin splice.hepta 8aa5eb2ff48c4d758c7fd65395193794e64e6a423f765bf90c07ae170cc29115
cat borrowed.hepta bounded.inc > x.request
cat status.hepta arm.inc > a.request
cat old-selector.hepta selector.inc > pick.request
x=f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a
a=29f8b4f5f01389a04e46b16574b7ea658f2dd979c30404571740a00b7bf41f27
ax=e054a8b53784b66fe74a70aa6048eb85ee0060ca39818fed47fc84b760d784b6
xa=5c7424165247157bcd11dc71b14ee8abce90e9675042b875396aa74ea21b44af
case "$1" in x86_64) hosts=x ;; arm64) hosts=a ;; both) hosts='x a' ;; esac
for host in $hosts; do
    if test "$host" = x; then
        tool seed-x splice.hepta splice 92e51b1aba02319f629705952e6f4e9e786aebe77b35fa259fe4655fb57bd505
    else
        tool seed-a splice.hepta splice f9ee88af10aa069bef84755684a61235522b83ff6c6a4e4c90e494111083f53d
    fi
    emit splice x.request "$host.x.hepta" 17648943c3add617236b58f32a4490fa54ef2cf1a50b6d09ffbac17e838543e9
    emit splice a.request "$host.a.hepta" 176b3630c9308fe4b35fa7127dae32062925f4312615eb8a3366bdc70c632c46
    emit splice pick.request "$host.pick.hepta" 7aa2bf76ef401cf0a32b89be56682e4cfa8bc03280bb14b6fe887010451bc216
    if test "$host" = x; then
        tool seed-x x.x.hepta xx "$x"
        tool xx x.a.hepta xa "$xa"
        tool xx linear.hepta owners-x a4d1e2ae4f7492bb1883176d3ad47c4609d12181d990946e9497acc99015a2b8
        emit owners-x x.x.hepta from-x.ax "$ax"
        tool xx x.pick.hepta pick-x 1438ec226a1bfaa8a510ca625804af8f17c150c630342f529987575a58cbfa1a
        tool xx compact.hepta format-x 7b53a7a73e2e77ec79071e06731db0418a56cc117d79586e11bc7a7c9284c02c
        tx=xx; ta=xa
    else
        tool seed-a a.a.hepta intermediate 265eec49b717ac4963961f6a3f3b922966452bfc4430b4a4b1078f9ebf7e1d06
        tool intermediate a.a.hepta aa "$a"
        tool seed-a a.x.hepta ax "$ax"
        emit ax a.a.hepta from-a.xa "$xa"
        tool aa a.pick.hepta pick-a 044039abbda6f418f6703b7542ccfaf3987a0f9b76fea75e8a821327f716e70a
        tool aa compact.hepta format-a 9566a13e0e6cdb64b65dd1d21dd4f5b030e1b37786efb7b3aad1b89462c2e999
        tx=ax; ta=aa
    fi
    emit "$tx" "$host.x.hepta" "$host.final-x" "$x"
    emit "$ta" "$host.a.hepta" "$host.final-a" "$a"
    emit "format-$host" floor.hepta "$host.floor" 303dac208d7025cf485c498bbcd37a5b2a13e801f252f0f08fb534903245f6fb
    emit "$ta" "$host.floor" "$host.floor.o" 48ba93b35b5b17ae793a976b4d40273345cfa26ff8801e8b43d5d244068017fc
    emit "format-$host" setup.hepta "$host.setup" da5d85b4301d1ab2c45d5911eb748e6bfb1978aadeefd403bb1e5a0fd6a76c16
    { printf F; cat "$host.setup"; } > "$host.F"
    { printf O; cat "$host.setup"; } > "$host.O"
    emit "pick-$host" "$host.F" "$host.flat-request" 7f4527bc40fabc71f1edfab117e5713a6987599d6cd76f5b184f0e50251bb60e
    emit "pick-$host" "$host.O" "$host.object-request" 1a98c4567de8eb9795a20408d8a7c99184967775d73e531f1474c66fa8512628
    emit "$tx" "$host.flat-request" "$host.setup.flat" c2c7dc196fda0af44159c0331087d3f5acbf6a8913773a1d58b66d023a77b1b8
    emit "$tx" "$host.object-request" "$host.setup.o" e9ace11e9b3fa067217209fb5cb358a0b8ec2fbc7fd7fb6c8114ae3acc5113ce
    rm -f splice
done
if test "$1" = both; then
    cmp from-a.xa xa
    cmp from-x.ax ax
    for k in x.hepta a.hepta pick.hepta final-x final-a setup floor floor.o setup.flat setup.o; do
        cmp "x.$k" "a.$k"
    done
fi
echo 'PASS compact authoring and native rebuild'
