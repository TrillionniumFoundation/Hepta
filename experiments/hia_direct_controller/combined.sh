#!/bin/bash
# One pinned native seed to an installed service and its complete controller.
set -euo pipefail
export LC_ALL=C PATH=/usr/bin:/bin
umask 077
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$(realpath -e -- "$1")
seed=$(realpath -e -- "$2")
dest=$(realpath -m -- "$3")
[[ "$dest/" != "$root/"* ]] || exit 2
mkdir -m 700 -- "$dest"
cd -- "$dest"
bash "$root/experiments/hia_seed_release/cold.sh" "$root" "$seed" "$dest/service"
bash "$root/experiments/hia_direct_controller/release.sh" "$root" "$dest/service" "$dest/control"
flat=3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d
pkg=2fa9a1555c83ef0a483d7776b3cf57a856e9a95a509f472d9717a262c2c94d5e
store="$dest/service/releases"
current="$store/$flat"
cmp "$current/hia-release" control/native/store/hia-release
cmp "$current/hia-mcp-service" service/tools/hia-mcp-service
timeout 20 "$current/hia-select" verify "$store" 3 "$flat" <service/flat.pack | cmp - service/verified-3.json
mkdir -m 700 repro
timeout 20 "$current/hia-release" install "$dest/repro" "$pkg" <control/package >repro.json
timeout 20 control/native/store/hia-directory-package-build "$dest/repro/$pkg" >repacked 2> receipt
cmp repacked control/package
cmp receipt control/digest
for item in control/controller/"$pkg"/*; do
    cmp "$item" "repro/$pkg/${item##*/}"
done
echo HIA_SEED_SERVICE_AND_CONTROLLER_PASS
