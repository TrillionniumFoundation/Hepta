# Native CLI and encoder runtime manifests

The optional v3 source builder carries two additional executable HIA commands.
The first hashes actual input bytes using the original HIA SHA-256 program
body. The second consumes a role tag and binary digests. It emits the exact
runtime JSON for CLI control, format, the enclosing bundle and machine
encoding. Both commands are built with the pinned native compiler and checked
against the matching cold sources and reviewed executable identities.

The host still verifies every digest, accepted schema, filename, byte layout
and source binding. Diagnostic JSON stays hosted. The selected CLI prepares
all files in memory before using verified no-replace publication. The root
manifest is the last link. Independent source and receipt checks bracket
publication. A failure withdraws only links still owned by the operation.
An interrupted native command leaves its stdout, stderr and failed receipt
in a private directory. No production selection or activation is performed.

## Results

The tested product tree was `f6bdcee633f6220aa2a54fa3962f944818002c84`
before adding the experiments, based on
`aec6b193b7d0771cdd999ca126a6ede30b0100dd`.
The first cold run passed all 11 checks in 75.56 seconds. A second clean
checkout ran the full script from scratch and passed all 11 checks in
71.64 seconds. Both runs kept the original 180 second cold limit.
`replay.json` compares the two independently issued receipts and checks
all stable fields, including test IDs and counts per encoding operation.

The audit denied the original Python runtime JSON writers, source envelope
writers, compiler and pack calls. It observed sealed child identities and
compared actual stdin and stdout hashes with the receipts. The bootstrap
used 22 HIA executions including both original source-kit checks. Across
the four selected product builds, 57 HIA commands ran. These included ten
digest calls, four runtime JSON commands and 24 source framing commands.
All four published manifests were byte-identical to native stdout and to
both v1 and v2 builds. All ten role images and both release ELF products
matched the earlier routes.

- `reference.json` compares 16 files from the ordinary default builds with
  v3 using the same admitted cold evidence. All 16 matched byte for byte.
- `report.json` records products and 31 rejection cases. Thirteen changed
  admissions caused no output directory. Twelve altered command outcomes
  caused no publication. Six publication races tested evidence and pin
  changes, withdrawal and preservation of competing replacements.
- `tests.json` records 195 distinct successful tests, including installed
  CLI and wheel coverage, checked release and the original kernel cases.
  Both selected suites consumed HIA-generated runtime manifests. The
  dedicated encoder recorded 93,605 native entries and zero retained entries.
- `variants.json` covers an independent in-memory differential test.
  A single-byte change to each source changed only its expected digest.
  Both child digests in the CLI bundle tracked those changes. This test
  never compiled, executed or published the modified sources. The native
  digest command accepted exactly 1 MiB and rejected a larger input.
  All seven malformed rendering requests returned no output.

## Reproduction

Start in the Linux x86-64 source root with the normal offline prerequisites,
strace, GNU binutils and a private executable filesystem supporting
O_TMPFILE. Set `SEED` to the absolute reviewed compiler path and
`CHECK_PYTHON` to the absolute packaging and Z3 interpreter. Leave HIA
selectors unset. The measured run used CPython 3.14.4 for the CLI suite,
CPython 3.12.16 and Z3 4.15.4 for checked encoding.

Run `bash experiments/hia_runtime_manifest/run.sh`. The script prints a
private output directory and keeps all raw observations there. It derives
pins from its own fresh fixtures. A deployment must use independent trusted
pins. For the in-memory variant check, supply the printed directory to
`python3 -I -B experiments/hia_runtime_manifest/variants.py "$work"`.
Run the separate default comparison using
`python3 -I -B experiments/hia_runtime_manifest/reference.py "$work"`.
After two independent runs, compare their output directories with
`python3 -I -B experiments/hia_runtime_manifest/compare.py "$first" "$second"`.
