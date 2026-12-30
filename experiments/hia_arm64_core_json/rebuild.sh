#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# G3 is the trusted region assembler. No compilation of the fixture programs here.
set -euo pipefail
umask 077
[[ $# == 4 ]] || exit 64
D=$(cd "$(dirname "$0")" && pwd -P)
C=$1
G3=$2
S=$3
B=$4
case "$(uname -m)" in
  aarch64) host=() ;;
  x86_64) host=(qemu-aarch64) ;;
  *) exit 64 ;;
esac
mkdir -- "$B"
file_digest() {
    printf '%s  %s\n' "$1" "$2" | sha256sum --quiet --strict -c -
}
file_digest faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa "$G3"
file_digest b81d15e97584ca4e89da7808913b2cb69905265f7af052eee024758240b18256 "$C/new.hepta"
patch -s -F0 -o "$B/json4.hepta" "$C/new.hepta" <"$D/entry.patch"
file_digest 20a1f3d8352ec1eb4f8c9525e9b737af3df0284e10e4c8373ab88cf5e113252e "$B/json4.hepta"
"${host[@]}" "$G3" <"$B/json4.hepta" >"$B/builder"
file_digest b9e6c0f2571938dd5487e7bdd7b500fed6174978cc95b514b80dafeb38b522b5 "$B/builder"
chmod 500 "$B/builder"
(cd "$S" && sha256sum --quiet --strict -c "$D/filters.sha256")
for tool in version render render-flat admit enum lower; do
    case "$tool" in
      enum|lower) input="$S/$tool.hepta" ;;
      *) input="$S/$tool.flat.hepta" ;;
    esac
    "${host[@]}" "$B/builder" <"$input" >"$B/$tool"
done
(cd "$B" && sha256sum --quiet --strict -c "$D/tools.sha256")
chmod 500 "$B"/{version,render,render-flat,admit,enum,lower}
