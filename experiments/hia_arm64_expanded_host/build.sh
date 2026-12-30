#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
export LC_ALL=C
umask 077
if [[ $# != 3 ]]; then
  echo 'usage: build.sh HEPTA_ROOT ORIGINAL_STAGE3 FRESH_OUTPUT' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd -P)
src=$(realpath -e "$1/experiments/hia_a64_cli/cli.hepta")
seed=$(realpath -e "$2")
mkdir -- "$3"
cd "$3"

source "$here/runtime.sh"
check "$src" 83052f5315fb1c6b15fb8394a67bce5f743b729db273d7f1139ec948b7611e6d
check "$seed" eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f
patch --batch --silent --fuzz=0 -o cli.hepta "$src" < "$here/cli.patch"
check cli.hepta 9e39eabb5f7740e95374d9520fd7e0885a8d3d747f8d13eba72b473cda6b2754
for round in 1 2 3; do
  invoke "$seed" < cli.hepta > "stage$round"
  seed=$PWD/stage$round
  check "$seed" 5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed
  chmod 500 "$seed"
done
cmp stage1 stage2
cmp stage2 stage3
sha256sum cli.hepta stage1 stage2 stage3
