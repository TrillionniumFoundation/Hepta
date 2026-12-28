# Native Core JSON CLI construction

The input tree was `fbb26c03df794be86df320a81ddf310439e36012`.
The seven product files in `products.sha256` produce
`30cbe387ac31ca3362d2491020569963952e32c8` before these experiment
files. The support document is generated. Rebuild it and repeat cold
admission on a different source tree.

## Scope

`tools/build_hia_core_json_cli.py` accepts an optional
`--source-builder-manifest` and `--source-builder-manifest-sha256` pair
for a same-source classic v3 builder. The default construction remains
unchanged. Classic source-builder selection and keyword qualification
are mutually exclusive. The initialized keyword compiler still requires
its complete independent qualification and the explicit ELF output
profile. No new selector or production service was activated.

The new HIA profile, frame and classic selection command has SHA-256
`637fe512121b8e5d2ce2d9c012dcf647f29693b157c81e126111cbd9e56059af`.
The executable profile of the original HIA packer has SHA-256
`2ccf5b3e584a27fded581e61284cf9bc25cdfa65be0202eaed16568fee3945f3`.
Only its module label changes. These two commands are build tools.
The original packer image, frontend image, frames and three 854,113-byte
products are pinned to the independent historical builds in
`original.json`.

The selected path builds the frontend through the shared candidate
builder. It also compiles the original packer, creates the source packages,
forms the complete profile-specific `HIAJCLI1` frame and packs the final
image using sealed HIA commands. The ELF route digests the actual cold
receipt, compiler, executable, frontend, packer and four sources with HIA.
It emits the canonical v1 compiler selection bytes. The host independently
checks them against the existing manifest owner and exact JSON grammar.
The classic selection document is published last. The other profiles do
not issue compiler authority.

## Results

- The source check passed. The current-source cold run passed 11 checks
  in 101.46 seconds. The initialized keyword run passed all five outer
  checks and 5,171 nested checks. Its nested run took 98.72 seconds. Both
  retained their original 180-second limits. A first temporary filesystem
  exhausted its user quota while writing a cold report. The incomplete
  attempt supplied no evidence to this run. A fresh disk directory was
  used for all reported builds and tests.
- `audit.json` compares the original reference, default, selected CLI and
  independently observed selected API outputs. It accounts for 24 sealed
  calls in flat, 34 in ELF and 24 in exec. The audit blocks host compilation,
  host pack invocation and host rendering of runtime selections. The ELF
  selection matches the default on the same cold run. Its provenance
  naturally changes across distinct source contracts and cold runs.
- `consumers.json` records all 37 original Core JSON CLI and public
  selfhost tests. The original VM, bootstrap and packing checks ran first.
  The harness compared their bytes and selected the three new products
  for the original execution assertions. It observed 21 flat, 10 ELF and
  eight exec launches, including traced commands. The public API fixture
  also constructed its own selected compiler. The test set covers installed
  wheel use, source modifications, typed callers, refusal and syscall checks.
- `tests.json` links 112 distinct tests. In addition to those 37 consumers,
  the unchanged real keyword producer suite passed five cases using the
  qualified B3 initialized image. The other 70 checks covered source
  ownership, helpers, entrypoints, frontend and packer regressions.
- `controls.json` contains 44 refusals, including mixed compiler families,
  altered inputs, changed images, malformed selections, timeouts, evidence
  drift and competing publication. `bounds.json` covers 44 direct requests
  to the sealed generator. The synthetic bodies and test frames were never
  published or executed as generated code.

The host retains source and authorization checks, child transport, independent
byte verification, diagnostics and filesystem links. This verifies the three
classic paths and the existing keyword boundary. It does not establish
all-input equivalence or replace the entire hosted CLI.

## Reproduction

Use the project cold toolchain on Linux x86-64, a private executable
filesystem with sufficient user quota, a C compiler, GNU binutils, strace
and the offline wheel prerequisites. The run used CPython 3.14.4 plus a
CPython 3.12.16 packaging environment. Leave HIA selectors unset and
set `CHECK_PYTHON` to the packaging interpreter's absolute path. Set
`SEED` to the reviewed compiler path with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
Run `bash experiments/hia_native_core_cli/run.sh` from the source root.
The script retains raw evidence under the printed directory. Its fresh
fixture hashes select only its test outputs. A deployment needs separately
trusted pins.
