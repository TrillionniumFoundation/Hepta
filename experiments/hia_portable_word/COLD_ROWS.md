# Four HIA sources from a text bootstrap on Linux

[The text bootstrap](COLD_WORD.md) ends with a compiler and tools for
Linux AArch64. [This continuation](cold_rows.sh) builds the existing
Linux x86-64 compiler from that result, rebuilds it twice on x86-64 and
executes the same four workloads on both architectures. x86-64 runs
natively. AArch64 runs under QEMU Linux user mode 10.2.1.

## Replay

Use the prior Linux tools, the Hepta source tree at
`a3b05d17d91020620cb13b0b07c62a414d56752e` as ROOT and this directory
as WORD. NEW and FRESH are different new directories under a private
parent on a filesystem that permits execution. If NEW is already the
retained output of cold_word.sh, start at the second line.

```sh
bash "$WORD/cold_word.sh" "$ROOT" "$NEW"
bash "$WORD/cold_rows.sh" "$ROOT" "$NEW" "$FRESH" >cold_rows.log
cmp cold_rows.log "$WORD/cold_rows.log"
cmp "$FRESH/receipts.txt" "$WORD/cold_rows.receipts.txt"
cmp "$FRESH/products.sha256" "$WORD/cold_rows.products.sha256"
(cd "$FRESH" && sha256sum --check --strict --quiet products.sha256)
```

The continuation verifies the preceding manifest and all its entries.
No compiler image is needed as a separate input to these two scripts.
The second script adds 39 native processes and 42 emulated invocations.
[The receipts](cold_rows.receipts.txt) give the engine, product, observed
status and product SHA-256. A native status is a process exit code,
a guest status is the HIA return value. [The manifest](cold_rows.products.sha256)
covers 152 entries including receipts, requests and result bytes.
Guest timings vary and the full replies stay in FRESH outside the
manifest. Each guest invocation checks text before and after the call,
a bounded positive elapsed time, status and exact reply length.
For refusals it also requires the untouched output flag.

## Compiler and workload path

The original HIA c3 compiler first assembles
[selfhost.hepta](../../examples/hia_bootstrap/selfhost.hepta) for
AArch64. This cross compiler emits x64/x0 from the same body with the
existing `selfhost_exec` entry selected in the module header.
The two further native builds x64/x1 and x64/x2 must be byte-identical
to x64/x0. All three are 628,650-byte Linux executables with SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
The same header selection exposes the native v2 normalizer.
The host edits no instructions in these two sources.

On each architecture the [parser](word_input.hepta) produces a bare
HIAWRD01 packet and the [adapter](ROW_ADAPTER.md) emits a v2 batch
program. Both packet copies, both v2 texts and both normalized HIA
sources must agree. AArch64 also runs the HIA indenter to provide the
layout its c3 compiler accepts. The compilers assemble the batch
programs and both sets of executables process identical row bytes.
Each row field and each result is an eight-byte little-endian word.

| Source | Fields | Rows | Selection |
| --- | ---: | ---: | --- |
| [gray8](gray8.hepta) | 1 | 769 | Rounding thresholds and boundaries |
| [channel](channel.hepta) | 1 | 256 | All values of the selected byte |
| [invert](invert.hepta) | 3 | 60 | Cartesian product including high bits |
| [weighted](weighted.hepta) | 6 | 256 | Two varying channels and a modular sequence |

The concatenated 1,341 results occupy 10,728 bytes on each side.
Their shared SHA-256 is
`f8890cfcf31b390f8775efb674d14d23143228687867872798b8e429227fa47c`.
The [retained log](cold_rows.log) includes this digest and the two
manifest and receipt identities.

Both parsers also accept a syntactically valid zero-divisor source.
Both adapters must reject that packet before producing a program.
Changing the rounding constant from 32640 to 32639 gives a valid
fifth program whose result at 32640 is 0 while the original returns 1.
All five programs reject a batch with one extra byte on each ISA.

Bash, mawk and standard utilities prepare fixed inputs, frame calls,
select entries, run processes and check bytes. The HIA tools implement
the source and object transformations. This replay requires no Python,
Node, C compiler or external linker. It runs only the pinned programs.
The separate [scalar proofs](DUAL_ROWS.md) and adapter tests cover the
wider 43-source set. They do not prove whole executable safety. This
Linux run supplies no additional evidence of physical mobile execution.
