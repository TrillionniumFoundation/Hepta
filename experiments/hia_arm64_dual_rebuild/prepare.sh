#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
export PATH=/usr/bin:/bin LC_ALL=C
if [[ $# != 4 ]]; then
    echo 'usage: prepare.sh HEPTA_ROOT EXPANDED_HOST TARGETS FRESH_DIRECTORY' >&2
    exit 64
fi
here=$(cd "$(dirname "$0")" && pwd -P)
base=$(realpath -e "$1/experiments/hia_a64_cli/cli.hepta")
host=$(realpath -e "$2")
targets=$(realpath -e "$3")
source "$host/runtime.sh"
check "$base" 83052f5315fb1c6b15fb8394a67bce5f743b729db273d7f1139ec948b7611e6d
check "$host/targets.sha256" 1071ad599cac989aac58d860ef2c6b0963d9ad880bf4a3b47f561fa4abd96824
(cd "$targets" && sha256sum --check --strict --quiet "$host/targets.sha256")
mkdir "$4"
cd "$4"
mkdir src targets
patch --batch --silent --fuzz=0 -o src/compiler.hepta "$base" < "$host/cli.patch"
for name in join plan; do
    cp "$here/$name.hepta.inc" "src/$name.hepta"
done
while read -r hash name; do
    if [[ $name == route.hepta ]]; then
        patch --batch --silent --fuzz=0 -o "targets/$name" "$targets/$name" < "$host/route.patch"
    else
        cp "$targets/$name" targets/
    fi
done < "$host/targets.sha256"
bash "$here/frame.sh" HIAARM01 src > self.bundle
bash "$here/frame.sh" HIACRA01 targets > cross.bundle
check self.bundle e87c06d54a7dce061ee7ec46bb9ebf9a42da7d1c602b695a6dc22a403ce4b383
check cross.bundle 0e61cdfd6e765f11be9b1851d5330914aae798fb175b0b1150f933ffd914784a
sha256sum self.bundle cross.bundle
