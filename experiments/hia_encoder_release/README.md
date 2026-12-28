# Private release of the checked x86-64 encoder

This experiment connects three existing interfaces at Hepta `15953e5f4ed37db5d45d226e5aab9745dd303d6c`.

- [Native publication](../../docs/HIA_RELEASE_INSTALL_NATIVE.md) admits a flat immutable `HIAREL01` package, installs it, and checks the complete installed directory.
- [Native release selection](../../docs/HIA_RELEASE_SELECTION_NATIVE.md) requires both a sequence number and the current package digest. A status response describes the record. Only a successful verify operation checks installed bytes against the expected package.
- [Checked scalar execution](../../docs/HIA_MACHINE_ENCODING_NATIVE.md#checked-scalar-release) requires an explicit administrator-selected execution profile and an independently pinned encoding manifest. Selection on disk grants no execution authority.

Between `15953e5` and `3e0ee52`, the two publication and selection interfaces and the checked encoder entry are unchanged. The complete support manifest changed. This qualification applies only to `15953e5` and cannot be transferred to a later release without admitting that release's sources, compiler and wheel.

The original installed comparison fixes the wheel payload at `f94386a`. Two payload files changed by `15953e5`, namely `hepta/hia_current_module_sources.py` and `hepta/_data/docs/HIA_SELFHOST_CORE_SUPPORT.json`. The new observer pins the updated 512-file inventory and reuses the original program transformations, proof checks, rejection cases, execution observers and Worker envelope audit without editing those drivers.

## Release boundary

The driver reads the exact Git tree and checks all 4,597 tracked members. The original three builders each admit the same complete cold report and B3 image. The result binds both native executables, the manifest, the encoder image and the independently supplied wheel digest. A trusted operator supplies the wheel. Its full archive digest may vary between builds, while the installed payload and its correspondence with the checked sources remain fixed.

Both releases contain the same wheel. The explicit HIA release additionally contains the native encoder manifest and its exact relative image. All package entries are read-only data with mode `0400`. The driver selects the reference package at sequence 1, the HIA package at sequence 2 and the original reference package again at sequence 3. Each stage uses a fresh virtual environment. The wheel comes from the selected release directory, never from the build directory. Product imports must resolve inside the new environment.

Each observation holds the native protocol's shared lock. An independent selector must refuse a competing change with exit 18. The driver runs native verify before and after using the selected package, checks the installer separately and checks the lock's named identity. It supplies Worker flags only for the approved profile and validates each Worker request and response. A previous backend pin must be rejected with exit 2 before the new Worker opens a state root. CLI object comparison uses the existing explicit manifest environment variable for the HIA stage only.

## Reproduce

Use x86-64 Linux, Python 3.12, GNU cc and a filesystem supporting executable private directories, flock and atomic no-replace publication. Use a clean checkout of the commit above, keep this experiment outside that checkout, and start with no ambient `HEPTA_HIA_*` selections. The host Python venv needs the standard solver and schema dependencies. The test venv receives copies of the declared installed dependency files, then pip installs only the selected wheel offline. The hosted interpreter and these dependencies remain trusted external inputs.

Set `SOURCE` and `EXPERIMENT` to absolute paths. The original cold command has a 180-second qualification limit. An existing passing complete same-source report is acceptable when accompanied by its original B3 and source inventory.

```bash
set -eu
umask 077
WORK=$(mktemp -d)
python3.12 -m venv "$WORK/host"
PY="$WORK/host/bin/python"
"$PY" -m pip install 'pip==25.0.1' 'setuptools==78.1.1' 'wheel==0.46.3' \
  'z3-solver==4.15.4.0' 'jsonschema==4.26.0'
mkdir "$WORK/build" "$WORK/wheels"
git -C "$SOURCE" archive 15953e5f4ed37db5d45d226e5aab9745dd303d6c | tar -x -C "$WORK/build"
SOURCE_DATE_EPOCH=1767225600 "$PY" -I -B -m pip wheel --no-index --no-build-isolation \
  --no-deps -w "$WORK/wheels" "$WORK/build"
WHEEL="$WORK/wheels/hia_core-0.3.0-py3-none-any.whl"
sha256sum "$WHEEL"
python3 -B "$SOURCE/tools/replay_hia_selfhost_cold.py" --output "$WORK/cold.json"
COLD="$WORK/cold.json"
B3="$WORK/cold.cold/qualification.evidence/B3.image.bin"
```

For a reviewed wheel, supply its independent SHA-256 as `WHEEL_PIN`. The recorded archive used `5d60f9d254134f915bbc2caacbbc5a439ca46ed28c81090f1e8b208de291333d`.

```bash
cd "$WORK"
"$PY" -I -B -u "$EXPERIMENT/qualify.py" --source "$SOURCE" --cold-report "$COLD" \
  --compiler "$B3" --wheel "$WHEEL" --wheel-sha256 "$WHEEL_PIN" --output "$WORK/run"
"$PY" -I -B "$EXPERIMENT/audit.py" --private "$WORK/run"
"$PY" -I -B "$EXPERIMENT/audit.py"
"$PY" -I -B "$EXPERIMENT/cold_controls.py" --source "$SOURCE" --compiler "$B3" \
  --cold-report "$COLD" --output "$WORK/denials"
```

The private audit checks the two packages, installed bytes and modes, final 192-byte selection record, native streams, Worker streams, launch paths and the observer projections. The audit without arguments checks this published report. Preserve the original absolute paths for private checks. Keep raw frames, client state, solver inputs and command lines private.

## Observed identities

| Stage | Native selection | Files | Expected behavior |
| --- | --- | ---: | --- |
| 1 | `49261d1dad523c4a861dfe496bcfb9ddd41bb7d00ee6d6aa92f1951536783df3` | 1 | Checked reference execution |
| 2 | `1c3046859cd5f3668d928f9f50d350bb47f94dac3473b0a75c0f862e3bf24802` | 3 | Checked HIA byte encoding |
| 3 | `49261d1dad523c4a861dfe496bcfb9ddd41bb7d00ee6d6aa92f1951536783df3` | 1 | Restored reference execution |

The manifest SHA-256 is `099dc37105e3a98129531eabca739cad7431c4e1f06ae75ea314a8b2b6f2c0ed`. It is pinned separately from both the package and the wheel. The native installer and selector receive empty executable search paths. Only a newly created private root can be used.

## What this measures

At each stage the original `depth4` and `repeated` transformations compare different Core programs using all-input relation proofs and 256 concrete inputs. A deliberately divergent program agrees on the original three examples. Its independent refutation and concrete counterexample are required. Each stage must produce the same final object and shared-library bytes as the others for each given program. The execution identity must change for the HIA stage and recover after rollback.

The three stages completed 240 checked Worker calls, including 48 expected tool refusals. Eighteen separate execution children supplied 270 queries and 36 before/after loaded-image checks. The two native release tools returned 39 receipts or refusals, including 13 expected refusals. Eight additional CLI or Worker selection controls and two stale-backend requests failed closed. Both the retained raw files and the portable report passed the audit.

The package and selection controls cover bad bytes, attempted overwrite, changed installed image, activation of the changed package, no-op, missing previous release, stale sequence, wrong package and a competing publisher. One intentionally damaged installation lives in a separate control directory. The observed release directories stay intact.

`cold_controls.json` preserves two earlier complete cold reports re-admitted on separate hosts, two additional timeouts and all 18 independent builder refusals. The reported build used the 160.015-second complete run. The independent 68.032-second run had the same 2,075-file map and compiler hash. Both additional runs reached the 180-second deadline and passed only 6 of 11 checks. The three builders rejected both timeouts, an older complete report, a changed generation, stale source bytes and a failed cold condition before creating output. To replay retained reports, append one `--refused-report` per real input to the cold controls command.

This is an isolated development qualification. It does not change the installed system default, authorize a service restart, establish an unattended upgrade, migrate existing leases, provide an external anti-rollback anchor or qualify Rust MCP. The native lock is advisory. A non-cooperating same-UID writer and simultaneous restoration of the whole private root are outside this experiment.

A [second same-tree build](confirmation.json) passed all 11 cold checks in
125.48 seconds under the original 180-second limit. The native installer,
selector, encoding manifest and encoder image reproduced the four files
used in the Worker trial. The original timeouts remain in the cold record.
