#!/bin/bash
# Reconstruct the measured source subset. No device access or tool installation.
set -euo pipefail
umask 077
root=$(cd -- "$1" && pwd -P)
project=$(cd -- "$(dirname -- "$0")/../.." && pwd -P)
commit=c462f377d6c8da77b61e2f1ede73a70ddd1b59a4
[[ $(git -C "$root" rev-parse HEAD) == "$commit" ]]
[[ $(git -C "$root" rev-parse 'HEAD^{tree}') == ac3e528a5cfebde9734bcad321f4b5207418461d ]]
[[ $2 == /* ]]
mkdir -m 700 -- "$2"
git -C "$root" archive "$commit" hepta tools examples/hia_bootstrap | tar xf - -C "$2"
cd -- "$2"
mkdir -p experiments/hia_native_partition
cp -- "$project/hepta/hia_v9_aarch64.py" hepta/
cp -- "$project"/experiments/hia_native_partition/{partition.hepta,native_partition.py,controls.py,records.json} \
    experiments/hia_native_partition/
cp -R -- "$project"/experiments/{hia_v9_arm64,hia_compiler_android,hia_a64_self} experiments/
python3 -IB experiments/hia_a64_self/audit.py --root "$root"
python3 -IB experiments/hia_a64_self/test_profile.py
