#!/bin/bash
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
umask 077
ROOT=$(realpath -e -- "$1")
WORK=$(realpath -e -- "$2")
export TMPDIR="$WORK"
cd "$ROOT"
/usr/bin/python3.12 -B tools/replay_hia_selfhost_cold.py --output "$WORK/cold.json"
/usr/bin/python3.12 -B - "$WORK" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
from tools import qualify_hia_selfhost as q
from tools.build_hia_json_preflight import admit_cold_build
root = Path(sys.argv[1])
image = root / 'cold.cold/qualification.evidence/B3.image.bin'
admit_cold_build(image.read_bytes(), (root / 'cold.json').read_bytes())
out = root / 'seed'
out.mkdir(mode=0o700)
seed, _ = q.compile_stage(out, 'compiler-exec', image,
    q.profile_source(q.SOURCE.read_bytes(), 'selfhost_exec'), output_extension='.exe')
if sha256(seed.read_bytes()).hexdigest() != '763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60':
    raise ValueError('seed identity')
PY
SEED="$WORK/seed/compiler-exec.exe"
echo "compiler-exec seed ready"
sha256sum "$SEED"
EXP="$ROOT/experiments"
cd "$WORK"
bash "$EXP/hia_unified_x64/install.sh" "$ROOT" "$SEED" "$WORK/unified"
bash "$EXP/hia_x64_cold_suite/materialize.sh" "$ROOT" "$WORK/material"
"$WORK/unified/bin/emit" < "$WORK/material/shared.hepta" > emit
echo 'e154b06b5d39d833f5160de7f08c1b6c94e40cbcfffb6bf0d9115260ae8aae77  emit' | sha256sum -c -
chmod 500 emit
bash "$EXP/hia_complete_nominal/build.sh" "$ROOT" "$WORK/material" "$EXP/hia_native_pipeline" "$EXP/hia_enum_native" "$WORK/emit" "$WORK/nominal"
sha256sum nominal/g3/hia-complete
bash "$EXP/hia_inprocess_build/build.sh" "$WORK/nominal/g3/hia-complete" "$WORK/nominal" "$WORK/cold"
sha256sum cold/hia-self cold/rebuild.bundle
cold/hia-self < cold/rebuild.bundle | cmp - cold/hia-self
echo "self reproduction ok";date -u
