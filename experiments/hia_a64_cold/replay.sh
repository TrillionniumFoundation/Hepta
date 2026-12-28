#!/bin/bash
# Reproduce the frozen compiler with exactly the support files used for ARM64.
set -euo pipefail
umask 077
phone_seed=false
if [[ ${1-} == --phone-seed ]]; then
    phone_seed=true
    shift
fi
if [[ $# -lt 2 || $# -gt 3 || "$2" != /* ]]; then
    echo "usage: bash replay.sh [--phone-seed] FROZEN_GIT_ROOT /absolute/new-output [PRIVATE_DEVICE_MANIFEST]" >&2
    exit 2
fi
root=$(cd -- "$1" && pwd -P)
project=$(cd -- "$(dirname -- "$0")/../.." && pwd -P)
commit=c462f377d6c8da77b61e2f1ede73a70ddd1b59a4
test "$(git -C "$root" rev-parse HEAD)" = "$commit"
test "$(git -C "$root" rev-parse 'HEAD^{tree}')" = ac3e528a5cfebde9734bcad321f4b5207418461d
rev=$(git -C "$project" rev-parse HEAD)
parent=$(cd -- "$(dirname -- "$2")" && pwd -P)
out="$parent/$(basename -- "$2")"
case "$out/" in
    "$root/"*|"$project/"*) echo 'output must be outside both checkouts' >&2; exit 2;;
esac
mkdir -m 700 -- "$out"
mkdir -m 700 -- "$out/source"
printf 'frozen %s\nexperiment %s\n' "$commit" "$rev" | tee "$out/revisions.txt"

# The full current partition directory contains a second qualify.py that
# shadows hia_v9_arm64/qualify.py. Keep only the four measured planner inputs.
git -C "$root" archive "$commit" hepta tools examples/hia_bootstrap docs/HIA_SELFHOST_CORE_SUPPORT.json |
    tar xf - -C "$out/source"
git -C "$project" archive "$rev" hepta/hia_v9_aarch64.py \
    experiments/hia_native_partition/{partition.hepta,native_partition.py,controls.py,records.json} \
    experiments/{hia_v9_arm64,hia_compiler_android,hia_a64_self,hia_a64_static,hia_a64_native,hia_a64_arena,hia_a64_cold} |
    tar xf - -C "$out/source"

if [[ $phone_seed == true ]]; then
    git -C "$project" archive "$rev" experiments/{hia_a64_resident,hia_a64_awk} |
        tar xf - -C "$out/source"
    dir="$out/source/experiments/hia_a64_awk"
    verify="$dir/verify_awk.py"
    live="$dir/run_awk.py"
    python3 -IB "$verify" --root "$root"
    python3 -IB "$dir/test_evidence.py"
    python3 -IB "$dir/test_machine.py"
else
    dir="$out/source/experiments/hia_a64_cold"
    verify="$dir/audit.py"
    live="$dir/run_cold.py"
    python3 -IB "$verify" --root "$root" --recover "$out/retained"
    python3 -IB "$dir/test_evidence.py" --root "$root"
fi
if [[ $# == 3 ]]; then
    python3 -IB "$live" --root "$root" --manifest "$3" --output "$out/live"
    python3 -IB "$verify" --root "$root" --compare "$out/live/results.json"
    echo 'LIVE Android receipt matched'
else
    echo 'OFFLINE replay only. No device commands issued.'
fi
