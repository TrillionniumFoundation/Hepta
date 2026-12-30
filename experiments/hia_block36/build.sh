#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Upgrade a trusted Linux x86-64 source kit into a fresh directory.
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
[[ $# == 2 ]] || { echo "usage: build.sh RELEASE FRESH_OUT" >&2; exit 64; }
B=$(realpath -e -- "$1")
D=$(dirname "$(realpath -e -- "$0")")
W=$(realpath -m -- "$2")
mkdir -m 700 -- "$W"
(
    cd "$B"
    echo '65d9680fccc092bc143eb2818fcc6807bc2a3d20bec31a6e99de168de2368791  SHA256SUMS' | sha256sum --check --strict --quiet
    sha256sum --check --strict --quiet SHA256SUMS
)
cd "$W"
install -m 500 "$B/frame.sh" .
mkdir src
for f in prefix normalize.flat shared.flat frontend.flat gate.flat admit.flat version.flat render.flat render-flat.flat enum lower pack linker; do
    install -m 600 "$B/src/$f.hepta" src/
done
./frame.sh src | cmp - "$B/rebuild.bundle"
patch --batch --fuzz=0 -s src/shared.flat.hepta <"$D/shared.patch"
./frame.sh src > rebuild.bundle
sha256sum --check --strict --quiet <<'SUM'
6974fc66cf7a952b7fa3621f62f1eb818b98ba68158de82183f7231def7067ec  src/shared.flat.hepta
89232257cc0c6c0e4834a0c2ecb748f73ff930f527255a9942ed7ac75d772f6d  rebuild.bundle
SUM
"$B/hia-self" <rebuild.bundle >hia-self
echo '4cc7618f19d810c6c7693d06bf2044a23f905d463a0c622206fc073f0f5883d2  hia-self' | sha256sum --check --strict --quiet
chmod 500 hia-self
./hia-self <rebuild.bundle | cmp - hia-self
./hia-self <"$B/rebuild.bundle" | cmp - "$B/hia-self"
sha256sum hia-self rebuild.bundle
