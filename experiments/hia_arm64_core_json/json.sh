#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Four explicit protocols. Never guess a second mode on rejection.
set -euo pipefail
umask 077
[[ $# == 3 ]] || exit 64
B=$1
mode=$2
W=$3
case "$mode" in
  private) render=render-flat ;;
  exports|enum|task) render=render ;;
  *) exit 64 ;;
esac
case "$(uname -m)" in
  aarch64) host=() ;;
  x86_64) host=(qemu-aarch64) ;;
  *) exit 64 ;;
esac
D=$(cd "$(dirname "$0")" && pwd -P)
(cd "$B" && sha256sum --quiet --strict -c "$D/tools.sha256")
mkdir -- "$W"
admission() {
    "${host[@]}" "$B/admit" <"$1" >"$W/$2"
    [[ ! -s "$W/$2" ]] || exit 75
}
case "$mode" in
  enum) "${host[@]}" "$B/enum" >"$W/core" ;;
  task) "${host[@]}" "$B/lower" >"$W/core" ;;
  *) head -c 1048577 >"$W/core" ;;
esac
[[ -s "$W/core" ]] || exit 75
admission "$W/core" first
"${host[@]}" "$B/version" <"$W/core" >"$W/promoted"
[[ -s "$W/promoted" ]] || exit 75
admission "$W/promoted" second
"${host[@]}" "$B/$render" <"$W/promoted" >"$W/text"
[[ -s "$W/text" ]] || exit 75
cat "$W/text"
