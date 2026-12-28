# Sealed source compilation of the dedicated instruction encoder

The product command and the selected-caller qualification both accept an
explicit source-builder record and digest. The ordinary invocation is
unchanged. The selected route compiles the original 30,865 byte assembly
in one sealed HIA source-builder child and checks the exact echoed source
and result. A driver audit hook observes subprocess creation and checks the
live descriptor's bytes and seals. Negative controls exercise all eleven
cold flags separately, a compiler change, absent or wrong pins, a different
cold record, image drift and builder changes after execution and publication.
Run these controls in a fresh Python process because the hook remains active.

`report.json` is the actual output of `audit.py`. `qualification.json` is a
path-free projection of the fixed Core replay, selected batch receipts,
caller suites and installed wheel run. The original checkout was
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4` with the installed CLI pin patch.
The isolated tree including both product patches was
`aacf3135ddafd1a479376256ec2f4299fd5505bb` before adding these experiments.

The initial caller gate ran on CPython 3.14.4 without a solver. Its component
and ordinary groups passed. Checked release refused the unknown proof at
setup. The same source and cold inputs passed all 79 tests with CPython
3.12.16 and the pinned Z3 4.15.4. The direct runtime manifest and image are
byte-identical across the ordinary and sealed builds. The installed CLI
comparison used CPython 3.14.4, the same sealed source builder for both CLI
companions and the encoder, and a fresh isolated wheel installation. Its
report exactly matched `../hia_encoder_cli_pin/report.json`.

## Reproduction

Start at the source root on Linux x86-64. Use a supported CLI Python as
`python3`, and set `CHECK_PYTHON` to an absolute Python executable with
the project's packaging tools and pinned Z3 binding. Start with HIA
selectors unset. Retain the new output directory to inspect all evidence.

```bash
set -eu
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1 SOURCE_DATE_EPOCH=1767225600
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$CHECK_PYTHON"
root=$PWD
out=$(mktemp -d)
make source
python3 -B -m unittest tests.test_hia_machine_encoding_native.MachineEncodingSourceTests
python3 -B tools/replay_hia_selfhost_cold.py --output "$out/cold.json"
compiler=$(python3 -B -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and all(cold["checks"].values())
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$out/cold.json")
common=(--compiler "$compiler" --cold-report "$out/cold.json")
python3 -B -m tools.build_hia_source_build "${common[@]}" --output "$out/builder"
record="$out/builder/build.json"
pin=$(sha256sum "$record" | cut -c1-64)
sealed=(--source-builder-manifest "$record" --source-builder-manifest-sha256 "$pin")
python3 -B -m tools.build_hia_machine_encoding "${common[@]}" --output "$out/reference"
python3 -B -m tools.build_hia_machine_encoding "${common[@]}" "${sealed[@]}" --output "$out/selected"
cmp "$out/reference/machine-encoding.image.bin" "$out/selected/machine-encoding.image.bin"
cmp "$out/reference/manifest.json" "$out/selected/manifest.json"
python3 -B experiments/hia_encoder_source_builder/audit.py "${common[@]}" "${sealed[@]}" \
  --reference "$out/reference" --output "$out/audit" > "$out/audit.json"
"$CHECK_PYTHON" -B tools/qualify_hia_machine_encoding_native_callers.py \
  --cold-report "$out/cold.json" "${sealed[@]}" --evidence "$out/qualified"
python3 -B -m tools.build_hia_cli_native "${common[@]}" "${sealed[@]}" --output "$out/cli"
mkdir "$out/wheel-source" "$out/test"
git ls-files -z | tar -cf - --null -T - | tar -xf - -C "$out/wheel-source"
"$CHECK_PYTHON" -I -B -m pip wheel --no-index --no-build-isolation --no-deps \
  --wheel-dir "$out/wheels" "$out/wheel-source"
cd "$out/test"
python3 -B -m venv --without-pip "$out/runtime"
python3 -B -m pip --python "$out/runtime/bin/python" install --no-index --no-compile \
  --no-deps "$out"/wheels/*.whl
"$out/runtime/bin/python" -I -B "$root/experiments/hia_encoder_cli_pin/qualify.py" \
  --cli-manifest "$out/cli/manifest.json" --encoding-manifest "$out/selected/manifest.json" \
  --encoding-manifest-sha256 099dc37105e3a98129531eabca739cad7431c4e1f06ae75ea314a8b2b6f2c0ed \
  > "$out/installed.json"
cat "$out/audit.json" "$out/installed.json"
```

This reproduction hashes a locally bootstrapped fixture. Production use must
supply an independently trusted builder pin. The successful image-build
observation counts only the selected compilation step. Bootstrap of the
source builder, artifact publication and the qualification harness still
use hosted code. Worker authority, default activation and the existing
cold qualification contract remain unchanged.
