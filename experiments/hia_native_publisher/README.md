# Native artifact publisher construction

The product tree before adding these experiment files was
`61c95fa08d51e2d42a57da8531dc920ea5ae0a5e`. Its base was
`daf75d078f5e12beb01f4c9c9ed1d2717665b48a`. Check the ten product
files with `sha256sum -c experiments/hia_native_publisher/products.sha256`
at the source root. Regenerate the cold support document and repeat cold
admission when integrating on another tree.

## Selection and reviewed commands

Passing both `--source-builder-manifest` and
`--source-builder-manifest-sha256` to
`tools/build_hia_artifact_publication.py` selects a trusted v2 or v3
builder bound to the same compiler, cold receipt and current source.
The v1 record lacks native source envelopes. A publisher selector already
in the environment would recursively use a publisher to construct its
successor. The new route refuses either case. Omitting the pair retains
the original construction path.

Two new build commands have explicit SHA-256 pins.

| Build role | SHA-256 |
| --- | --- |
| HIA profile and frame generator | `7d8fd3cd1378dc1eab85882f546bff977dec52996f128cb3251d785fc4b1ebe2` |
| Executable profile of the existing packer | `e6b039179cf0aa6a15e059c49f1486c9cc466d5bdb558cb597422be2f736e79d` |

The profile command only changes the module name to `selfhost_exec`. The
host checks every byte of the packer body. Neither command grants runtime
authority. The three original images and the 131,180-byte `HIAPUB01`
frame matched the ordinary builder under both selections. All three
routes produced the same 135,310-byte `hia-artifact` executable with
SHA-256 `9a2b309742fa705a10367a5bfa4529d1238a0f922ccacc6c916405192ad8b613`.
Their selection documents differ in provenance. All retain the original
v1 runtime schema, operation list, payload rules and source verification.

## Evidence

The two independent cold runs passed all eleven checks in 75.31 and
80.92 seconds under the existing 180-second gate. `replay.json` compares
the two sets of receipts after validating their individual hashes and
removing run-specific provenance. The remaining product, test and
refusal observations agreed.

- `report.json` records the first audit. Its subprocess hook observed
  17 sealed native invocations. Nine formed source envelopes, three ran
  the source builder, and five produced the packer profile, two length
  records, the complete frame and the ELF. The audit blocked host
  compilation, batch assembly and pack invocation. All 24 rejection
  and interference cases refused publication or withdrew the builder's
  own links. Injected child timeouts and stderr retained diagnostic bytes.
- `tests.json` accounts for 251 distinct test IDs. The original 107
  consumer tests covered publisher and store operations, Worker use,
  installed resources and a selfhost producer. The fixture wrapper
  supplied the selection pair and observed seven actual native publisher
  builds. A further 65 release-tool tests and 79 checked encoder tests
  passed. The encoder reported 93,605 native calls and zero retained
  entries.
- `ledger.json` covers a real isolated installed-release ledger build
  under the explicit publisher selector. Six publish and verify operations
  completed. In the interference case three further withdrawals preserved
  the competing manifest and removed the builder's own links.
- `bounds.json` records six successful direct requests and thirteen
  refusals on the sealed generator. Both builds agreed, including exact
  1 MiB output, oversized inputs and outputs, wrong module names, unsigned
  length extremes and trailing data. No rejected request emitted bytes.

The host still admits the cold inputs, transports commands, checks
outputs independently, renders diagnostic and selection JSON, and
publishes the verified files with the selection document last. This
experiment used private local roots. No live service, journal, default
route or activation changed. Filesystem checks give point-in-time
assurance and do not implement crash recovery.

## Reproduction

Use Linux x86-64, an executable private filesystem supporting
`O_TMPFILE`, the project's cold prerequisites, GNU binutils, Clang 20
and strace. The runs used CPython 3.14.4 with offline packaging support
and a separate CPython 3.12.16 interpreter with packaging dependencies
and Z3 4.15.4. Leave HIA selectors unset. Set `CHECK_PYTHON` to the
absolute path of that second interpreter and `SEED` to the absolute
path of the reviewed compiler with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
The script derives pins for its own fresh fixtures. A deployment requires
separately trusted pins.

Run `bash experiments/hia_native_publisher/run.sh` from the source root
twice using distinct clean checkouts. Preserve both printed output
directories. The script retains the raw cold reports, diagnostic files,
selection documents, observations and test logs. For each directory run
`python3 -I -B experiments/hia_native_publisher/bounds.py "$work"`.
To compare both sets of evidence use
`python3 -I -B experiments/hia_native_publisher/compare.py "$first" "$second"`.
