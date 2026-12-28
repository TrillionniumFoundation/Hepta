# Explicit encoder pin on the installed object CLI

This experiment exercises `hia build --backend native` with two independent
option parsers, the ordinary hosted parser and the selected HIA parser.
The input is the two-function wraparound example from
`tests/test_hia_agent_entry.py`. Both assembly and imported Core JSON enter
the regular build command. The CLI receives an empty PATH. Each parser makes
12 negative calls and builds the same object before, during and after
selection for each grammar. Diagnostics must match exactly. The verifier
then links each of the 12 objects in a separate operation and exercises both
exports at seven u32 inputs including wraparound.

The patch was applied to `c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`.
The isolated test tree before adding this experiment was
`71fb90563d1618d42a22ea2d8f15cfb21574403a`. The fixed Core cold replay
passed all 11 checks in 107.759 seconds with its original 180 second bound.
The source-only and native suites ran 11 and 30 tests. The two additional
source-builder cases ran with an explicitly selected, sealed HIA source
builder and the original 20 second batch deadline. Both CLI companion
images matched the ordinary compiler output. A separate 50 tests covered
public build profiles, machine plans, direct objects, ordinary agent entry
and the language registry. This comparison made no
change to Worker authorization, activation, or the default code generator.

## Reproduction

Use a clean Linux x86-64 source tree, a supported CLI Python runtime
(CPython 3.14.4 in this run), GNU ld and an environment with the repository's
offline packaging prerequisites. Set `PACKAGING_PYTHON` to the absolute
path to that interpreter. Start with HIA selectors unset. Run from the
repository root. The new directory remains available for evidence review.

```bash
set -eu
export PYTHONDONTWRITEBYTECODE=1 SOURCE_DATE_EPOCH=1767225600
unset PYTHONPATH PYTHONHOME
root=$PWD
out=$(mktemp -d)
make source
python3 -B -m unittest tests.test_hia_build_profiles tests.test_hia_build_machine_plan \
  tests.test_hia_program_native.DirectObjectTests tests.test_hia_agent_entry tests.test_hia_language_registry
python3 -B -m unittest tests.test_hia_cli_native.CliSourceTests \
  tests.test_hia_machine_encoding_native.MachineEncodingSourceTests
python3 -B tools/replay_hia_selfhost_cold.py --output "$out/cold.json"
compiler=$(python3 -B -c 'import json,sys
cold=json.load(open(sys.argv[1]))
assert cold["status"]=="COLD_SELFHOST_REPLAY_PASS" and all(cold["checks"].values())
print(json.load(open(cold["nested_report"]))["generations"][-1]["produced_image"])' "$out/cold.json")
export HEPTA_HIA_TEST_PACKAGING_PYTHON="$PACKAGING_PYTHON"
export HEPTA_HIA_CLI_COLD_REPORT="$out/cold.json"
export HEPTA_HIA_MACHINE_ENCODING_COLD_REPORT="$out/cold.json"
export HEPTA_HIA_CLI_FIXTURE_EVIDENCE="$out/cli"
export HEPTA_HIA_MACHINE_ENCODING_FIXTURE_EVIDENCE="$out/encoder"
python3 -B -m unittest tests.test_hia_machine_encoding_native.MachineEncodingNativeTests \
  tests.test_hia_cli_native.CliNativeTests
python3 -B -m tools.build_hia_source_build --compiler "$compiler" \
  --cold-report "$out/cold.json" --output "$out/builder"
export HEPTA_HIA_CLI_SOURCE_BUILDER_MANIFEST="$out/builder/build.json"
export HEPTA_HIA_CLI_SOURCE_BUILDER_MANIFEST_SHA256=$(sha256sum "$out/builder/build.json" | cut -c1-64)
export HEPTA_HIA_CLI_FIXTURE_EVIDENCE="$out/cli-sealed"
python3 -B -m unittest \
  tests.test_hia_cli_native.CliNativeTests.test_actual_source_builder_pair_keeps_original_companion_images \
  tests.test_hia_cli_native.CliNativeTests.test_selected_source_builder_pin_failure_has_no_compile_fallback
unset HEPTA_HIA_CLI_SOURCE_BUILDER_MANIFEST HEPTA_HIA_CLI_SOURCE_BUILDER_MANIFEST_SHA256
mkdir "$out/wheel-source" "$out/test"
git ls-files -z | tar -cf - --null -T - | tar -xf - -C "$out/wheel-source"
"$PACKAGING_PYTHON" -I -B -m pip wheel --no-index --no-build-isolation \
  --no-deps --wheel-dir "$out/wheels" "$out/wheel-source"
cd "$out/test"
python3 -B -m venv --without-pip "$out/runtime"
python3 -B -m pip --python "$out/runtime/bin/python" install --no-index \
  --no-deps --no-compile "$out"/wheels/*.whl
"$out/runtime/bin/python" -I -B "$root/experiments/hia_encoder_cli_pin/qualify.py" \
  --cli-manifest "$out/cli-sealed/qualified/manifest.json" \
  --encoding-manifest "$out/encoder/qualified/manifest.json" \
  --encoding-manifest-sha256 099dc37105e3a98129531eabca739cad7431c4e1f06ae75ea314a8b2b6f2c0ed \
  > "$out/installed.json"
cat "$out/installed.json"
```

The last pin names this recorded encoder. A different authorized build
requires its own independently verified pin. Reproduction uses a locally
built, trusted source-builder fixture. The pin on its build record checks
that the selected file stays identical. The installed command retains
hosted Core validation, ELF writing and publication. The separate linker
observations confer no execution authority on any product route.
