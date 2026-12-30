#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Inputs are a trusted Hepta checkout, a verified expanded host and a fresh directory.
set -euo pipefail
umask 077
[[ $# == 3 ]] || exit 64
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
root=$(cd -- "$1" && pwd -P)
old=$(cd -- "$2" && pwd -P)
source "$root/experiments/hia_arm64_expanded_host/runtime.sh"
check "$old/cli.hepta" 9e39eabb5f7740e95374d9520fd7e0885a8d3d747f8d13eba72b473cda6b2754
check "$old/stage3" 5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed
check "$here/extend.patch" c911a22e9da1a81716d39a8d3b72ec4b6ed467403eed7489890d59cd2448f430
mkdir -- "$3"
cd -- "$3"
patch --batch --fuzz=0 --output=new.hepta "$old/cli.hepta" <"$here/extend.patch"
check new.hepta b81d15e97584ca4e89da7808913b2cb69905265f7af052eee024758240b18256
seed="$old/stage3"
for i in 1 2 3; do
    invoke "$seed" <new.hepta >"g$i"
    check "g$i" faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa
    seed="$PWD/g$i"
    chmod 500 "$seed"
done
cmp g1 g2
cmp g2 g3
sha256sum new.hepta g1 g2 g3
