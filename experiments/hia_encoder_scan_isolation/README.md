# Installed scalar and SIMD authorization boundaries

Hepta `0833b58fbced0cbeac2c45b3349ad9474f9aa81d` adds an opt-in [x86-64 scan API](../hia_scan_release/README.md). This experiment tests the relationship between that API, the installed HIA instruction encoder and the checked scalar Worker. It uses a fresh private release root and never selects a system installation.

## Result

On Linux x86-64, native release publication and selection completed 28 calls, including five expected refusals. Each stage installed a wheel from the release directory after native verification under a shared selection lock. The reference package, the HIA package and the rollback used sequences 1, 2 and 3. The Worker and catalog identities stayed constant. The backend identity changed and returned to its original value. Both transitions rejected a request carrying the previous backend pin before creating state.

The 515-file installed payload includes all three new scan modules. The ordinary scan object and the explicitly requested SSE2 scan object differ from each other and each remains identical across all three stages. Inside the pinned byte-encoder scope, ordinary lowering made 2,550 HIA encoding calls and reproduced the reference object byte for byte.

The separate SIMD API built, installed, independently relinked and executed SSE2, AVX2 and AVX-512BW libraries. For both functions, 20 lengths included tail and vector boundaries and the maximum allowed input. Each also exercised empty, null and over-limit calls. Each ISA ran 46 calls before the incompatible selection and 46 after leaving it. All 276 observations matched. Each ISA refused five mixed-owner operations under the HIA byte encoder, covering emission, publication of an existing image, combined build, verification and installation. No rejected path published a library.

The 28 Worker boundary requests distinguish storage authority from execution. They included eight expected refusals.

| Request | Observed outcome |
| --- | --- |
| Admit the original valid scan Core | Core admission proved |
| Emit that scan through the checked scalar backend | Rejected by the scalar-call profile |
| Supply an extra SIMD field to the tool or its codegen record | Both rejected by the installed schema |
| Use an unissued backend profile or reuse an artifact profile after removing its root | Both stale profiles rejected |
| Capture the library with a freshly issued profile and no permitted root | Path authority refused |
| Capture the exact installed library and receipt under an authorized private root | Both accepted as input without execution authority |
| Present the captured receipt as a checked build receipt | Artifact authority refused |
| Pair the captured library with a real scalar receipt | Receipt binding refused |
| Request the correct scalar proof afterward | Native refinement proved |

Five more process-level tests rejected the CLI and Worker SIMD switches, a SIMD execution-profile substitution, an ambient manifest and a wrong pin. The original changed `depth4` checked-release scene then ran 40 Worker calls, including eight tool refusals, three separate native execution children, 45 queries and six loaded-image observations. Its reopened lease returned 32. The earlier [two-case comparison](../hia_encoder_comparison/README.md) and [private release lifecycle](../hia_encoder_release/README.md) cover additional controls.

## Reproduce

Use the exact clean compiler checkout above as `SOURCE` and a separate copy of this directory as `EXPERIMENT`. Supply two distinct passing cold reports from that tree as `COLD` and `INDEPENDENT`, with the first report's exact B3 image as `B3`. Both complete source maps must agree. The recorded reports passed all eleven checks in 63.435 and 64.463 seconds under the original 180-second limit. The driver checks all 4,644 Git members and all 2,079 contract entries.

Use the [private publication helper](../hia_encoder_release/qualify.py) as `PRIOR`. Its SHA-256 is `497f30582a89431b1efa6435f7732747ed5cf052577d06b463a71a09c6a74ccd`. The helper supplies only the original build, publication, selection and venv routines. This experiment has its own complete source and wheel admission. Use a host with all three ISAs on every online CPU, GNU ld and cc, Linux advisory locking and executable private storage. The recorded Python version was 3.12.16. Keep ambient HIA selectors unset.

```bash
set -eu
umask 077
WORK=$(mktemp -d)
python3.12 -m venv "$WORK/host"
PY="$WORK/host/bin/python"
"$PY" -m pip install 'pip==25.0.1' 'setuptools==78.1.1' 'wheel==0.46.3' \
  'jsonschema==4.26.0' 'z3-solver==4.15.4.0'
mkdir "$WORK/build" "$WORK/wheels"
git -C "$SOURCE" archive 0833b58fbced0cbeac2c45b3349ad9474f9aa81d | tar -x -C "$WORK/build"
SOURCE_DATE_EPOCH=1767225600 "$PY" -I -B -m pip wheel --no-index --no-build-isolation \
  --no-deps -w "$WORK/wheels" "$WORK/build"
WHEEL="$WORK/wheels/hia_core-0.3.0-py3-none-any.whl"
sha256sum "$WHEEL"
```

Set `WHEEL_PIN` to the independently reviewed archive digest. The recorded value was `89812a353819d606e66eefed826df2071e3e5fba4566acc921f588277cf8603c`. Wheel metadata can affect the archive digest. All installed package bytes still require the fixed inventory.

```bash
cd "$WORK"
"$PY" -I -B -u "$EXPERIMENT/qualify.py" --source "$SOURCE" --prior "$PRIOR" \
  --compiler "$B3" --cold-report "$COLD" --independent "$INDEPENDENT" \
  --wheel "$WHEEL" --wheel-sha256 "$WHEEL_PIN" --output "$WORK/run"
"$PY" -I -B "$EXPERIMENT/audit.py" --private "$WORK/run"
"$PY" -I -B "$EXPERIMENT/audit.py"
```

Keep the original private root, tool requests, artifacts and local installation paths private. The last command checks the published path-free report. SIMD template checks apply to the explicit finite scan domain. This evidence grants no SIMD authority to the checked Worker, no general backend proof and no Rust MCP or service activation claim.
