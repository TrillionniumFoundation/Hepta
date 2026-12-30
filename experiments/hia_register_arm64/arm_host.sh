#!/usr/bin/env bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
# Reuse the repository's ARM64 source bootstrap, entirely offline.
set -euo pipefail
umask 077
export LC_ALL=C
E=$(realpath -e "$1")
D=$(dirname "$(realpath -e "$0")")
C="$E/experiments/hia_a64_cli"
mkdir -m700 "$2"
cd "$2"
sha256sum --check --quiet - <<SUM
3fa5a4c58909b0b1ba731458db92a088432d7321a78c954c7814caa9382abdc0  $C/boot.sh
c955ccd2669fb1ed7d662fe8029d1c6416be3ff0b1584f5c7a6b5ca0f8c36908  $D/assemble.hepta
SUM
cp "$C/cli.hepta" "$C/machine.awk" "$E/experiments/hia_a64_awk/lower.awk" .
# Keep the original checks through stage0. Use QEMU for the native steps.
sed '/^n=0$/,$d' "$C/boot.sh" > seed.sh
bash seed.sh
for index in 0 1 2; do
    qemu-aarch64 "./stage$index" < cli.hepta > "stage$((index+1))"
    cmp "stage$((index+1))" stage0
    chmod 500 "stage$((index+1))"
done
qemu-aarch64 ./stage3 < "$D/assemble.hepta" > reg-arm64
sha256sum --check --quiet - <<'SUM'
eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f  stage3
5890cf3753392747c5529b10eda7ca99bfe415ce2897f1d27b49ffc5878a2629  reg-arm64
SUM

# This Python model supplies no bytes to either compiler or emitter.
python3.12 -IB - "$E" "$D" . <<'PY'
import sys
from pathlib import Path
from hashlib import sha256
root, here, temp = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
sys.path[:0] = [str(root / "experiments/hia_a64_cli"), str(root)]
sys.path.insert(0,str(root/"experiments/hia_v9_arm64"))
import qualify  # pre-bind the v9 reference before its build helper adds native_partition
import cli_seed
import cli
for target, src in (("stage3",temp / "cli.hepta"), ("reg-arm64",here / "assemble.hepta")):
    elf, text = cli.product(src.read_bytes())
    if (temp / target).read_bytes() != elf:
        raise ValueError("different " + target)
    print(target, len(elf), sha256(elf).hexdigest(), "text",len(text),sha256(text).hexdigest())
PY
chmod 500 reg-arm64
