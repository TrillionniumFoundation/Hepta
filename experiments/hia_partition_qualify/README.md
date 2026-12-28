# HIA backend qualification on two source snapshots

The earlier planner experiment combined a fused scanner with the compact compiler. This follow-up tests that compiler against existing checks, isolates the smaller set of changes that passes, and measures the same scanner again. This directory only contains experiments. The production compiler, release hashes, gates, support contract and installed services remain unchanged.

## Which backend passed

[full.patch](full.patch) changes two authoring files. The HIA emitter copies block arguments directly when the source and target blocks have distinct SSA slots. It retains staged copies on self edges. A store that leaves the exact SSA word live in RAX can supply a register move at the very next emission position. The final buffer address uses an indexed memory instruction after the existing bounds checks.

The regenerated selfhost program is 470,942 bytes with 1,526 of 1,536 blocks. On each snapshot, only the two authoring files and their generated program and support contract differed from the checkout. The compiler's three flat generations were byte-identical, SHA-256 `cbe4d7fa8fcd6245655dc5b7aeb17f5a3cbcf1f1ec504db1ccc956fe5ad6ef56`. The modified-wrapper experiment converged at generation two. Both snapshots produced the same generation sequences.

| Source | Direct fixed Core checks | Exported cold checks | Cold wall time | Compared controller inputs and outputs |
|---|---:|---:|---:|---:|
| [57627c2](verification.json) | 5,157 / 5,157 | 5,157 / 5,157 | 60.763 s | 1,206 pairs |
| [399323c](repeat.json) | 5,157 / 5,157 | 5,157 / 5,157 | 137.946 s on retry | 1,206 pairs |

The first 399323c cold run reached the unchanged 180-second deadline under concurrent load and ended with return code −9 at 180.513 seconds. Its six passing and five failing checks, cleanup result and receipt digest remain in [repeat.json](repeat.json). The second run in a separate output path passed all 11 outer checks. The standalone direct check has a different execution path and took 269.900 seconds under load. Both cold successes used the original wall limit.

The support contract binds 2,089 files on the first checkout and 2,101 on the second. Both receipts bind the isolated regenerated source, which differs from the pinned production M0 source. Promotion would need fresh M0 and installation qualification.

### Why compact remains on hold

[families.py](families.py) independently built the stock and compact generations and ran the existing 19 families with compact occupying the modified-compiler slot. [families.json](families.json) preserves 7 failing checks out of 5,076. Five name and module checks compare a fixed stock wrapper mutation against the supplied compiler. That comparison cannot establish compact compiler identity. The other two expose a genuine gate mismatch. The 120-function saturation fixture produced 897,152 bytes with short encodings and returned success. The validation expects capacity overflow and zero published output. The full variant drops those shorter immediate and displacement encodings. No fixture or expected result changed.

## Complete programs and controller checks

[owners.py](owners.py) used both compiler CLIs and the guarded native compiler interface on 62 real owner sources at 57627c2. The full compiler built [fused.hepta](../hia_partition_next/fused.hepta) into a 56,946-byte executable. Every weighted SCC and assignment matched the original records. The workspace binder verified 248 modules, including every assigned function body. The 399323c repeat checked that all 62 inputs and both reference inventories were unchanged.

* Each compiler emitted flat images and ELF objects for 58 sources covering 60 roles. Every object had exactly the corresponding flat bytes in its text section and linked with undefined symbols forbidden. Combined flat bytes fell from 7,455,829 to 5,533,627. Combined ELF bytes fell from 7,489,408 to 5,567,256.
* Both compilers rejected direct emission for `agent_response_schema`, `mcp_input_diagnostic`, `mcp_sdk_request` and `mcp_service_setup`. All four required empty CLI output and unchanged guarded output. [owners.json](owners.json) records all products. Only the catalog received independent execution tests across all four flat and linked forms.
* Eight catalog cases ran on each form. The registered 451,950-byte input returned the same resource-limit code `0xfffffffd` in the small guarded workspace. The original packed stdio profile independently accepted that input and returned 155,883 bytes plus eight framing bytes. The comparison requires both observations.
* On each checkout, both stock and full ran all 26 controller tests. The verifier compared 681 sealed requests across seven filters and 525 additional private-buffer URI observations byte for byte. Whole-controller qualification still awaits `agent_schema`, `agent_response_schema` and `agent_verify_response_schema`.

## Remeasured planner

Two independent builds produced identical executables. Each ran 24 passes over the same 62 sources with separate processes and complete stdin and stdout. Every tool occupied each position four times per source and build. The untimed checks required 333 valid and 182 refusal cases per tool and build plus one warmup per source. Static Rust and C++ used native CPU tuning, level 3 optimization and LTO. The 17,856 timed invocations ran on two distinct physical cores. All times below are median milliseconds per 62-source pass. CPU includes child user and system time.

| Program | Wall 1 | Wall 2 | Pooled wall | Pooled CPU | Median paired full / program wall |
|---|---:|---:|---:|---:|---:|
| Fixed HIA | 151.963 | 145.614 | 149.468 | 139.406 | 0.1819 |
| Earlier word scanner | 43.704 | 40.934 | 42.792 | 35.953 | 0.6315 |
| Compact + fused, HOLD | 29.373 | 26.614 | 27.097 | 20.829 | 1.0011 |
| Full + fused | 28.254 | 26.705 | 27.702 | 20.610 | 1.0000 |
| Rust | 26.397 | 21.618 | 23.545 | 16.575 | 1.2169 |
| C++ | 23.069 | 19.177 | 20.144 | 14.139 | 1.3270 |

Full + fused beat the previous word scanner in all 48 passes and all 62 per-source medians. Against compact it won 24 of 48 passes. It still took 21.69% longer than Rust and 32.70% longer than C++ by the median of paired ratios. This statistic differs from dividing marginal medians. [timing.json](timing.json) binds both complete sample files. [summary.json](summary.json) reports all paired counts.

## Offline checks

Run these commands from this directory alongside the other three partition experiments.

```bash
python3 -I -S -B review.py
python3 -I -S -B test_qualification.py
python3 -I -S -B analyze.py | cmp - summary.json
```

## Rebuild in private directories

Use Linux x86-64, a Python environment with the normal Hepta authoring dependencies, binutils, Rust, g++ and static runtime libraries. Set absolute resolved paths for two clean Git checkouts and the trusted M3 executable. Set `ROOT` to 57627c2c9bf1f14af4938989fe1023ef56a3022c, `SECOND` to 399323c908b81c55857b08ed94bba332d7121a73 and `SEED` to an executable with SHA-256 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`. Choose a new absolute `OUT` outside all source directories. Select two permitted CPUs on separate cores for the last step.

```bash
set -eu
umask 077
HERE=$PWD
BACKEND=$(realpath ../hia_partition_next)
FAST=$(realpath ../hia_partition_fast)
COMPARE=$(realpath ../hia_partition_compare)
mkdir -m 700 "$OUT" "$OUT/first" "$OUT/repeat" "$OUT/tmp"
export TMPDIR="$OUT/tmp"
T="$OUT/first"
V="$OUT/repeat"
if python3 -I -S -B families.py "$ROOT" "$SEED" "$BACKEND" "$T/family-1"; then
  echo 'Unexpected compact acceptance' >&2
  exit 1
fi
test -s "$T/family-1/families.json"
python3 -I -B owners.py "$ROOT" "$SEED" "$BACKEND" "$T/tasks-2"

check_isolated_compiler() {
  base=$1
  work=$2
  checkout=$3
  (
    umask 022
    git clone --local --no-hardlinks "$base" "$work/$checkout"
    cd "$work/$checkout"
    git apply --check "$HERE/full.patch"
    git apply "$HERE/full.patch"
    python3 -I -S -B tools/generate_hia_selfhost.py
    python3 -I -S -B tools/generate_hia_selfhost_contract.py
    python3 -I -S -B tools/generate_hia_selfhost_contract.py --check
    git diff --check
    umask 077
    python3 -I -S -B tools/qualify_hia_selfhost.py --output "$work/full-chain.json"
    python3 -I -B tools/replay_hia_selfhost_cold.py --output "$work/full-cold.json"
    python3 -I -S -B tools/qualify_hia_controller_stdio.py --directory "$work/stdio-full"
  )
  (cd "$base" && python3 -I -S -B tools/qualify_hia_controller_stdio.py --directory "$work/stdio-stock")
}
check_isolated_compiler "$ROOT" "$T" latest
python3 -I -S -B review.py --work "$T" > "$T/verification.json"
check_isolated_compiler "$SECOND" "$V" isolated
python3 -I -S -B confirmation.py --work "$V" --first "$T" > "$V/repeat.json"
python3 -I -B timing.py --root "$ROOT" --compiler "$SEED" --backend "$BACKEND" \
  --fast "$FAST" --compare "$COMPARE" --cpus 3 6 --output "$T/timing-1"
python3 -I -S -B analyze.py --backend "$BACKEND" --records "$T/timing-1" > "$T/timing-1/summary.json"
```

For the retained repeat, the second cold output was `second.json`. The confirmation command used `--cold second`, which requires the original deadline failure alongside the successful rerun. Fresh successful runs use the default path. Raw private test artifacts remain outside the source trees. Offline tests verify the published receipts and streams and do not rerun the compiler or the native controller.
