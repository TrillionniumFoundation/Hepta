#!/bin/bash
# Invoke the repository's existing consumer tests on the seed replay.
set -euo pipefail
umask 077
[[ $# == 3 && $1 == /* && $2 == /* && $3 == /* ]] || exit 2
root=$1
build=$2
work=$3
mkdir -m 700 -- "$work"
cd "$root"
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON"
python3 -IB - "$build" "$work" <<'PY'
import json
from pathlib import Path
import sys
build, work = map(Path, sys.argv[1:])
products = build / "products"
bundle = {k + "_manifest": str(products / ("machine_" + k) / "manifest.json")
          for k in ("state", "instructions")}
bundle["encoding_manifest"] = str(build / "candidates/roles/machine-encoding/manifest.json")
(work / "inputs.json").write_text(json.dumps(bundle))
PY
export HEPTA_HIA_MACHINE_ENCODING_DEVELOPMENT_MANIFEST="$build/candidates/roles/machine-encoding/manifest.json"
export HEPTA_HIA_MACHINE_STATE_DEVELOPMENT_BUNDLE="$work/inputs.json"
export HEPTA_HIA_MACHINE_INSTRUCTIONS_DEVELOPMENT_BUNDLE="$work/inputs.json"
export HEPTA_HIA_MACHINE_OBJECT_DEVELOPMENT_MANIFEST="$build/products/machine_object/manifest.json"
export HEPTA_HIA_EXECUTION_OBSERVATION_DEVELOPMENT_MANIFEST="$build/products/execution_observation/manifest.json"
export HEPTA_HIA_CORE_EMITTER_DEVELOPMENT_MANIFEST="$build/products/core_emitter/manifest.json"
export HEPTA_HIA_CORE_LOWERING_DEVELOPMENT_MANIFEST="$build/products/core_lowering/manifest.json"
export HEPTA_HIA_BYTE_WRAPPER_DEVELOPMENT_MANIFEST="$build/products/byte_wrapper/manifest.json"
"$CHECK_PYTHON" -B tools/run_hia_unittest_gate.py \
    tests.test_hia_machine_encoding_native tests.test_hia_machine_state_native \
    tests.test_hia_machine_instructions_native tests.test_hia_machine_object_native \
    tests.test_hia_execution_observation_native tests.test_hia_core_lowering_native \
    tests.test_hia_core_emitter_native tests.test_hia_byte_wrapper_native \
    > "$work/tests.out" 2> "$work/tests.err" || { tail -c 1200 "$work/tests.err"; exit 1; }
tail -c 160 "$work/tests.err"
