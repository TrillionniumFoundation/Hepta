# Native compilation and manifests for 54 HIA candidates

The reference tree was `61c95fa08d51e2d42a57da8531dc920ea5ae0a5e`.
The seven product files in `products.sha256` produce
`fbb26c03df794be86df320a81ddf310439e36012` before these experiment
files. Check the paths from the repository root. If integrating with
another source tree, regenerate the support contract and rerun admission.

## Rebuild all runtime images and manifests from one compiler

On [79a31d3](https://github.com/TrillionniumFoundation/Hepta/commit/79a31d33a707f6cdcec0c2e221a7cfc7eee77aea),
the [seed replay](from_seed.sh) regenerated the executable compiler and
its flat image. The successor compiled the HIA digest and candidate
commands, then the 54 pinned sources. The two HIA commands produced
all runtime manifests. A second replay took the first regenerated compiler
as its seed. All 54 pairs of images and manifests matched byte for byte,
including the revised machine encoder. Their images total 11,143,195 bytes.

The [second trace](seed_result.json) counted 279 HIA launches. No Python,
external compiler, linker or network connection appeared in that build.
Bash and system utilities still handled files, deadlines, comparison and
the independent digest checks. The script requires the reviewed initial
compiler. This scope excludes cold admission, selection, promotion and
server deployment. Retain the ordinary gate for those checks.

Use absolute paths to a reviewed seed and two unused output directories
under a private executable filesystem on Linux x86-64.

```bash
exp=experiments/hia_native_candidates
bash "$exp/from_seed.sh" "$PWD" "$SEED" "$FIRST" > "$LOG_A"
bash "$exp/from_seed.sh" "$PWD" "$FIRST/compiler" "$SECOND" > "$LOG_B"
cmp "$LOG_A" "$LOG_B"
python3 -IB "$exp/check_seed.py" "$FIRST" --compare-roles "$SECOND/roles"
```

The [offline verifier](check_seed.py) cross-checks the complete role set,
original source files, all manifest fields, inventory digest and the
independent references. Changing one byte of the second encoder manifest
failed comparison. Each build also refused 54 overlong manifest requests
and two malformed requests with no output. For a separate v3 builder
run, substitute its `selected` directory for `$SECOND/roles`.

## Current BSWAP build

The original table stays frozen. Only the machine-encoding role changed.
[Its separate reference](bswap_reference.json) uses the 39,080-byte
image from the [independent dedicated build](../../docs/evidence/hia-encoder-e3566b1/bswap.json).
The matrix keeps the original 53 other rows and records both reference
hashes. It compares every selected build against a fresh ordinary build.
The component gate now requires 16 distinct tests, including the new
byte-swap case. The cold builder also runs the loaded and fresh Worker
release checks on the exact checkout. The shared image comparison uses
the same 80 caller tests. The original measurements below describe the
earlier compiler and its original references.

## Integrated checkout

A subsequent clean checkout of 630afeb50d97f85d5008cf8fcce3ba6626a6519b
passed the selected [54-role matrix](630afeb/matrix.json) and [170 distinct tests](630afeb/tests.json).
Its cold run took 177.34 seconds against the unchanged 180-second limit.
The [shared and dedicated encoder comparison](630afeb/encoder.json)
again observed the same 79 tests and 93,605 native operations per run.
The controls, consumer results and 383 direct boundary checks reproduced
the earlier files byte for byte. Run
`python3 -IB experiments/hia_native_candidates/630afeb/check.py`
from the repository root to verify the integrated projection.

## Selection

The shared `tools/build_hia_json_preflight.py` function and CLI accept
the existing `--source-builder-manifest` and
`--source-builder-manifest-sha256` pair. Supply a trusted v3 source builder
from the same classic cold qualification. Omitting the pair retains
the original compiler and runtime JSON path. The CLI's explicit
`--candidate` choice defaults to `preflight`. The keyword compiler
remains separately qualified for the Core JSON frontend. Mixing it
with the new builder is refused before output.

One new build-time command uses the reviewed executable SHA-256
`040dbfef40e248579d914ddd3abb5443abe0f223ec36f045fd71ee7d72450abb`.
The HIA role table fixes the module header, source filename, output
name and protocol version. Only `assembly-core` uses v9 assembly.
The two scalar object roles retain their original `selfhost` header.
The table emits 45 v1, six v2 and three v3 runtime schemas.
The 54 existing candidate images now also have reviewed pins on this
route. Every pin came from the prior unmodified builder. The image
digests and runtime selection bytes remain unchanged.

Each selected build runs nine sealed commands. Two form the source
package for the new helper. The source builder compiles the helper,
which forms the original candidate's package. The builder compiles that
package. Three HIA SHA-256 invocations digest the actual cold compiler,
image and source. Finally the helper emits the original manifest bytes
from the role number and digests. Independent host checks cover the
current source contract, returned names, modes, echoes, extents, images,
digests, exact JSON grammar and captured evidence. Publication uses the
existing verified links with the runtime manifest last.

## Qualification

- `original.json` records all 54 historical products and their manifests.
  `matrix.json` compares those references, ordinary current builds and
  native current builds. All 54 distinct images total 11,141,348 bytes.
  The audit observed 486 sealed child invocations and checked the
  command inputs and outputs. It blocked the hosted compiler and runtime
  manifest renderer. Four selected CLI builds also matched the API.
- `consumers.json` records 44 direct admissions. The original composite
  builders loaded nine more components as three bundles. The original ELF
  linker builder consumed the native filter and the linker. These four
  composed fixtures explicitly supplied the new selection to each
  underlying build. The linker produced an executable that returned 37.
  A malformed request returned 2 without output. The selected preflight,
  decoder, canonicalizer and Core frontend passed their positive and
  duplicate-key cases.
- `controls.json` records 34 rejection or interference cases. A changed
  package, role, digest, JSON field, child status, selection or receipt
  prevented publication. The audit retained partial diagnostics and
  checked withdrawal without deleting a competitor's replacement.
- `bounds.json` covers 383 direct sealed requests. All 54 roles accepted
  an exact 1 MiB package and their original manifest input. All 275
  negative requests produced no output. Synthetic package bodies were
  never compiled or published.
- `tests.json` accounts for 91 candidate and source-binding regressions
  and 79 original encoder tests through the dedicated cold builder.
  The 170 test IDs were distinct. The latter observed 93,605 native
  calls with no retained entries. `encoder.json` compares the
  exact same 79 callers against the shared builder's image through the
  existing explicit development mode. Both modes produced identical
  encoder bytes, manifest bytes and native call counts. The additional
  comparison does not qualify the shared route for cold dispatch.
- The independent cold passes completed in 158.13 and 67.39 seconds.
  Both passed the eleven original checks under the 180-second limit.
  An intervening run reached that limit. The owner confirmed cleanup
  and the failed receipt remains in `timeout.json`. No downstream
  material from that run was admitted. The retry kept the same Git
  tree and deadline and used a fresh executable temporary filesystem.
  `replay.json` checks both successful runs, including every image and
  manifest on disk.

The host still owns admission, process transport, diagnostic and bundle
JSON, and verified filesystem publication. The consumer checks provide
admission for all roles and behavior for the selected examples. They
do not prove all-input equivalence or migrate every outer application
builder. This experiment used isolated directories and did not activate
a production Worker, journal or default route.

## Reproduction

Use the normal cold toolchain on Linux x86-64 with an executable
private filesystem supporting O_TMPFILE. The runs used CPython 3.14.4,
GNU binutils, a C compiler, Clang 20 and an offline CPython 3.12.16
environment with packaging dependencies and Z3 4.15.4. Leave HIA
selectors unset. Set `SEED` to the absolute path of the reviewed HIA
compiler with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`
and `CHECK_PYTHON` to the absolute solver interpreter path. The script
uses the hashes of fresh local fixtures. Deployed selections require
independently trusted pins.

Run `bash experiments/hia_native_candidates/run.sh` from a clean source
root. The current script also runs the boundary cases and shared encoder
comparison. Inspect `bounds.json`, `tests.json`, and `encoder.json` under
the printed output directory. Each invocation needs an unused directory.

For two independent successful runs use
`python3 -I -B experiments/hia_native_candidates/compare.py "$first" "$second"`.
The comparison reads the actual on-disk images, runtime manifest and
execution receipts before removing per-run timestamps and evidence hashes.

To resample the earlier baseline, set `exp` to the absolute path of
this experiment, change directory to the original reference checkout
and run `python3 -I -B "$exp/reference.py" "$fresh" "$reference_cold"`.
Use an unused directory for `fresh` and that checkout's matching cold
receipt. The script checks the original builder and all historical bytes.
