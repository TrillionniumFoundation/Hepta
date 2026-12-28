# Installed HIA encoder comparison

The experiment targets Hepta commit `f94386a753e5812a18f73afab68d749010ac271d` on x86-64 Linux. It runs the same checked-release requests with the default byte encoder and the pinned HIA byte encoder. Each selection gets a private state root. Only client helpers, the catalog and two Core programs are copied from the source tree. Product imports must resolve to the installed wheel.

## Reproduce

Use an existing isolated wheel venv or create one from a clean copy of the indicated commit. Supply a trusted cold-build manifest with its image beside it and its separately recorded SHA-256. The reference run used Python 3.12.14, `z3-solver==4.15.4.0` and `jsonschema==4.26.0`. The installed 311 Python modules and 201 resource digests are fixed in the driver. The wheel archive can differ in metadata.

Set `SOURCE` to the checkout root, `EXPERIMENT` to this folder, `MANIFEST` to the manifest file and `PIN` to the independent digest. The reported manifest digest is `099dc37105e3a98129531eabca739cad7431c4e1f06ae75ea314a8b2b6f2c0ed`. Run outside the checkout with no ambient `HEPTA_HIA_*` settings.

```bash
set -eu
umask 077
WORK=$(mktemp -d)
python3.12 -m venv "$WORK/venv"
PY="$WORK/venv/bin/python"
"$PY" -m pip install 'z3-solver==4.15.4.0' 'jsonschema==4.26.0'
mkdir "$WORK/build"
git -C "$SOURCE" archive f94386a753e5812a18f73afab68d749010ac271d | tar -x -C "$WORK/build"
"$PY" -m pip wheel --no-deps -w "$WORK/wheels" "$WORK/build"
"$PY" -m pip install --no-deps --no-compile "$WORK"/wheels/hia_core-0.3.0-*.whl
"$PY" -B -I "$EXPERIMENT/compare_installed.py" \
  --client-root "$WORK/build" --manifest "$MANIFEST" --sha256 "$PIN" --output "$WORK/run"
"$PY" -B -I "$EXPERIMENT/check_controls.py" \
  --run "$WORK/run" --manifest "$MANIFEST" --sha256 "$PIN" --output "$WORK/controls"
```

The main run uses one Worker at a time. The launcher requires the installed console script's interpreter to match the supplied venv. Each run and audit refuses an existing output directory. Keep the entire output private, including command paths, request bodies, service state and proof queries. Only `run/report.json` and `controls/controls.json` contain the selected path-free measurements and hashes.

## Acceptance and limits

- The checked-release objective freezes the actual original program and artifact-size metric. The v8 candidate combines two calls adding one into one call adding two with u32 wraparound. The v9 candidate drops two forwarding functions while keeping a direct call. Each pair must differ in canonical Core and final image.
- The original, modified and deliberately divergent programs each need Core admission and exact native refinement. Independent all-input equivalence must prove the actual modified pair and refute the divergent pair. The latter agrees on the three original smoke inputs. Its returned counterexample is replayed against both Core programs.
- Each successful evaluation compares two independently loaded shared objects against an arithmetic oracle on all 256 u8 inputs or 256 distinct u32 samples. Wider coverage of u32 comes from the all-input Core and final-byte proof obligations. After adoption a reopened lease executes the candidate in a third child. Each child must supply 15 original queries and both complete executable segment observations.
- Rejections cover missing equivalence and native refinement, a refutation, reflexivity substituted for the true baseline, a different frozen baseline, a foreign verification receipt, incomplete and substituted adoption evidence and a released lease. The companion audit checks every retained request, response and Worker command. It also tests wrong or missing manifest pins, missing manifest and execution-profile arguments, and the CLI's missing-file refusal.
- The CLI selects the encoder through its environment for object comparison. The Worker pins the owner and manifest digest explicitly. Object files are compared byte for byte against Worker output and the two selections must match in object, machine text and shared-library SHA-256 and in execution results. Shared objects use the platform linker. Size changes measure the source transformation. No speedup, net benefit, hardware proof, whole-language result or Rust MCP qualification is inferred.

## Recorded results

Both encoders emitted identical object files and final shared libraries for each given program. All four runs passed. Each used 40 fresh Worker processes, including eight intentional refusals, and three independent native execution children. Reopening the lease returned 32 for the depth case and 37 for the repeated case on input 35. Calling either lease after release was rejected.

| Fixture | Machine code bytes | Object bytes | Shared library bytes | Frozen size verdict |
| --- | ---: | ---: | ---: | --- |
| depth4 | 563 → 319 | 1,608 → 1,184 | 13,840 → 13,752 | improved |
| repeated | 366 → 319 | 1,256 → 1,184 | 13,752 → 13,752 | unchanged |

One u8 counterexample was input 178, yielding 175 in the original and 47 in the divergent control. A u32 counterexample was 982319870, yielding 982319872 and 982450944. Another run may find different witnesses. The reports preserve the selected values and their concrete replay results.
