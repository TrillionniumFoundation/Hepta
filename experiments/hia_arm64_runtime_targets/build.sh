#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Offline HIA components. No program produced from a request is executed.
set -euo pipefail
umask 077
[[ $# == 5 ]] || exit 64
D=$(cd "$(dirname "$0")" && pwd -P)
G3=$1
BUILDER=$2
WIDE=$3
AS=$4
B=$5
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
pin 0745eb65d8e8a780f4246548fad03ab99065183672670d839ee0e86fc6549f5d "$WIDE"
pin b10549c9e963ed4b03b514d6da76cb6024a6b234018d34fa391d7f58ccb4d910 "$AS"
pin 0d3fb80ea6e1da0cc8049bc9e3c07f9515855ffecda3246ea6497060de4bde9f "$D/windows.hepta.inc"
pin 3c8d876ffde778b989da80f916df8550fb4e551d788b027e06388f976e8dee2c "$D/driver.hepta.inc"
pin 383f14a5d76612575b0700c243182ef27c87fa7dc6db888151364ac6c81e8771 "$D/combine.hepta.inc"
mkdir -- "$B"
"${host[@]}" "$G3" <"$WIDE" >"$B/wide"
pin 5877104f414abba19c097789b8b30244c3a4e89e7808a1e5b64a9791fe0d7fb1 "$B/wide"
chmod 500 "$B/wide"
"${host[@]}" "$B/wide" <"$D/combine.hepta.inc" >"$B/combine"
pin 2c40ee4e582ee988c4ffb2b7a4bae41cc6fd81d17fbcc87ebb14eb0d8df7f8d5 "$B/combine"
chmod 500 "$B/combine"
"${host[@]}" "$BUILDER" <"$D/driver.hepta.inc" >"$B/driver"
pin ff02a35bd76b60be80081d6a371be2beaafdbc815675ca00c028987b37a62e23 "$B/driver"
"${host[@]}" "$BUILDER" <"$D/windows.hepta.inc" >"$B/windows"
pin e3c766ce19f9433e92e477693463fb77410b4b1dd41fcaa5c0d7a8038363ffc5 "$B/windows"
cat "$AS" "$B/driver" "$B/windows" | "${host[@]}" "$B/combine" >"$B/hia-target"
pin af9922f5edd48a6bab1f73a0a390e6fa376b0183c5963633a68a01dc44ee5d1e "$B/hia-target"
chmod 500 "$B/hia-target"
