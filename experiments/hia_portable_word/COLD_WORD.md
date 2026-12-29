# Pure-text start for the fixed gray8 workload

This route takes eight plain-text inputs plus [cold_word.sh](cold_word.sh).
It exercises the earlier [awk bootstrap](../hia_a64_awk/README.md) and the
new v2 tools on Linux through QEMU user mode. It uses the original HIA
compiler and observer. There is no Python, C compiler, external linker,
prebuilt program image, device session or generated machine-code template
among the inputs. The original awk work already booted this compiler on
a physical Android device. This replay concerns the complete path to the
new word parser and emitter in emulation.

## Reproduce

Use an ordinary Linux environment with Bash, GNU core utilities, sed,
mawk and QEMU AArch64 user mode 10.2.1. The script selects the standard
system binary directories. ROOT is the Hepta source tree tested at
`a3b05d17d91020620cb13b0b07c62a414d56752e`. WORD is this directory.
Choose a new output directory with a private parent. Both source trees
remain read-only.

```sh
bash "$WORD/cold_word.sh" "$ROOT" "$NEW"
cmp "$NEW/receipts.txt" "$WORD/cold_expected_receipts.txt"
cmp "$NEW/products.sha256" "$WORD/cold_expected_products.sha256"
(cd "$NEW" && sha256sum --check --strict --quiet products.sha256)
```

The last three commands independently compare the run with the two
optional prediction tables. They are unnecessary for the bootstrap
itself. The script has its own checks before every guest launch. The
tables contain expected identities calculated before the Linux run.
They contain no executable material or timings.

| Text inputs | Role |
| --- | --- |
| [lower.awk](../hia_a64_awk/lower.awk) and [machine.awk](../hia_a64_awk/machine.awk) | Lower the pinned compiler to checked awk and evaluate its three-buffer ABI |
| [cold.hepta](../hia_a64_cold/cold.hepta) | Generate the compiler's first static executable and three identical successors |
| [assembly_v2_frontend.hepta](../../examples/hia_bootstrap/assembly_v2_frontend.hepta) and [word_indent.hepta](word_indent.hepta) | Produce compact and indented numbered v1 from each v2 author source |
| [word_input.hepta](word_input.hepta) and [native_a64.hepta](native_a64.hepta) | Parse the word program and emit AArch64 text, objects and an archive |
| [gray8.hepta](gray8.hepta) | Clamp, round and narrow the unsigned numerator |

## What is checked

The awk interpreter performs 22,651,017 operations and terminators on
224,876 source bytes. It returns a 327,680-byte AArch64 ELF. Each new
compiler starts as its predecessor's actual output. The three successor
files also have to compare byte for byte to the first file. Generation 3
builds the normalizer, indenter, frontend and emitter. All 30 guest
invocations require exact request framing, the expected exit and result
status, checked extents, positive bounded timing and both loaded text
readbacks. The script retains the full binary replies under the new
directory. The portable digests exclude their variable clock fields.

| Mode | Product | Bytes |
| --- | --- | ---: |
| 0 | AArch64 machine text | 208 |
| 1 | Android ELF64 relocatable | 888 |
| 2 | macOS arm64 Mach-O | 552 |
| 3 | iOS arm64 Mach-O | 552 |
| 4 | iOS Simulator arm64 Mach-O | 552 |
| 5 | Windows arm64 COFF | 290 |
| 6 | Windows arm64 archive | 512 |

A broken source must fail in the frontend. A zero-divisor edit must
produce the expected packet and fail only in the emitter. Both refusals
must have empty bodies. A fresh-process retry then reproduces the first
packet and machine text. The [larger cold replay](BOOTSTRAP_COLD.md)
separately checks recovery within a still-running guest.

The expected 30-line receipts file has SHA-256
`54cfd65a32c61284897151627a2c72f54a3bc13bc99cacd027a99b1ec7d07b85`.
The expected 73-line product inventory has SHA-256
`de0e350aeed55e4ff269ddacece80f773b808adfa24b4c4e40c391db8af81c39`.
The inventory covers eight full images, the source requests, intermediate
results, returned bytes, awk lowering and the receipt stream.

These target objects are comparison outputs. The script executes only
the pinned HIA tool images under emulation. It does not test the final
scalar code on Android, Apple or Windows hardware. The input hashes limit
this small replay to known sources. The independent Core verifier and the
larger corpus checks remain in the other experiments.
