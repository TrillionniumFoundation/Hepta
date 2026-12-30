#!/bin/bash
# Source preparation only. This stage uses no bootstrap binaries.
set -euo pipefail
umask 077
export LC_ALL=C PATH=/usr/bin:/bin
[[ $# == 2 ]] || exit 64
here=$(dirname "$(realpath -e -- "$0")")
source=$(realpath -e -- "$1")
out=$(realpath -m -- "$2")
mkdir -m 700 -- "$out"
cd "$out"
bootstrap="$source/examples/hia_bootstrap"
experiments=$(dirname -- "$here")
wide="$source/experiments/hia_wide_direct/wide.hepta"
patch --batch --fuzz=0 -s -o stage.hepta "$wide" <"$experiments/hia_unified_x64/unified.patch"
patch --batch --fuzz=0 -s -o shared.hepta stage.hepta <"$experiments/hia_x64_additional/shared.patch"
rm -f -- stage.hepta
# The CLI emitted by the small profile maps 3 MiB and supplies 1 MiB
# of scratch. Its assembler still runs with 3 MiB scratch.
sed 's/13402800451997335345/13402765267625246513/;s/3458765309480017920/1152922300266323968/' shared.hepta >small.hepta
patch --batch --fuzz=0 -s -o gate4.hepta "$wide" <"$experiments/hia_core_admit_wide/state4.patch"
sed '1s/ assembly_v2_frontend$/ selfhost_exec/' "$bootstrap/assembly_v2_frontend.hepta" > normalize.hepta
sed '1s/ assembly_core_frontend$/ selfhost_exec/' "$bootstrap/assembly_core_frontend.hepta" > frontend.hepta
sed '1s/ core_admission$/ selfhost_exec/' "$bootstrap/core_admission.hepta" > admit.hepta
{
    cat "$experiments/hia_v6_native_bridge/gate.hepta.inc"
    sed -e '1d' -e 's/^fn f0(/fn f76(/' "$bootstrap/core_admission.hepta"
} > gate.hepta
sed -e '1s/ core_json_frontend$/ selfhost_exec/' \
    -e '23c\  v28:u64 = const() {"value":1}' \
    -e '25c\  v30:u64 = const() {"value":16384}' \
    -e '28c\  v33:u64 = const() {"value":128}' \
    "$bootstrap/core_json_frontend.hepta" > render.hepta
sed '23s/{"value":1}/{"value":0}/' render.hepta > render-flat.hepta
cp "$experiments/hia_x64_additional/version.hepta" .
sha256sum --check --strict --quiet "$here/sources.sha256"
mkdir support
cp "$experiments/hia_unified_x64/hia-x64" support/
cp "$experiments/hia_x64_additional"/{hia-json-core,extra.sha256} support/
pin=e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77
sed "s/^[a-f0-9]*  emit$/$pin  emit/" "$experiments/hia_unified_x64/commands.sha256" > support/commands.sha256
