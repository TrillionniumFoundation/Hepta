#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Offline HIA components. No program produced from a request is executed.
set -euo pipefail
umask 077
[[ $# == 6 ]] || exit 64
D=$(cd "$(dirname "$0")" && pwd -P)
G3=$1
BUILDER=$2
LARGE=$3
AS=$4
WIN=$5
B=$6
case "$(uname -m)" in
  x86_64) host=(qemu-aarch64) ;;
  aarch64) host=() ;;
  *) exit 64 ;;
esac
pin() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --quiet --strict -c -
}
pin faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa "$G3"
pin b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5 "$BUILDER"
pin 48b7b872833fe30782893c2d8ad7a85d061638a0b75d3d30c7b55fc9f2a3feaa "$LARGE"
pin 5ce7df1ee6fa3586d3857f80e777c75cb3aa5e6c47a3738d886338c08f037bcf "$AS"
pin c0f3eed8bb3f3d36e7261c5ef474b7d0f9ccf2325991d24a0ad2871e483e5378 "$WIN"
pin 78d23eb793bedab40eea1a8a8f33e8ebdfa0f39d0c71eda9a6bde4ed8380eb5f "$D/driver.hepta.inc"
pin d83e60af10ff4fe4eee125282736de278dc89283dc7a3ff366ef619dbe9e38e5 "$D/combine.hepta.inc"
mkdir -- "$B"
"${host[@]}" "$G3" <"$LARGE" >"$B/large"
pin 032ad2e55485560b7125ff8c997868056f87dbe9b944c5983ac68ab558a56d1a "$B/large"
chmod 500 "$B/large"
"${host[@]}" "$B/large" <"$D/combine.hepta.inc" >"$B/combine"
pin da5cb46db0f0f4aa2a9bf51369ec7ca552c23a6fde625ab0406cd65d4b5e452c "$B/combine"
chmod 500 "$B/combine"
"${host[@]}" "$BUILDER" <"$D/driver.hepta.inc" >"$B/driver"
pin 22f25bbd7ca3acfd465076c4fdcd4d38084ec27161f01ecf62b93eb642c0ce32 "$B/driver"
"${host[@]}" "$BUILDER" <"$WIN" >"$B/windows"
pin c0fe0c813664677b9196d4708e46d2b7028b8e0eccacd5b1c4404009be5d6480 "$B/windows"
cat "$AS" "$B/driver" "$B/windows" | "${host[@]}" "$B/combine" >"$B/hia-target"
pin 40dd4391884e37d09d44bce0b0c804d95b06c3ec7e81fa0e4fd154a99da6becf "$B/hia-target"
chmod 500 "$B/hia-target"
