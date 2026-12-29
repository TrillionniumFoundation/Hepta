# Executing the cold word products and the public Linux objects

These are two separate tests. The first runs HIA tools rebuilt by HIA and
then runs their arithmetic output. The second calls the distinct public
Linux backends for exactly the same sources. The arithmetic covers four
authored examples, 38 generated cases and a deliberately incorrect rounding
rule. All execution takes place on a Linux x86-64 test host.

| Input to the observer | How it is exercised | Positive cases | Additional control |
| --- | --- | ---: | ---: |
| HIA x86-64 parser and emitter | Native processes with fixed stdin and pinned executable bytes | 294 outputs plus 28 with renamed exports | Malformed sources, semantic refusals, bad packets, retries and an incorrect rule |
| Shared A64 arithmetic text | Static Linux caller from [emulate.py](emulate.py) under QEMU | 1,931 inputs twice | 2 calls |
| Linux x86-64 objects | Shared ELF, native Agent scalar runner | 1,931 calls | 1 call |
| Linux AArch64 objects | Independent finite caller under QEMU | 1,931 calls | 1 call |

## Reproduction

Use the clean Hepta checkout `a3b05d17d91020620cb13b0b07c62a414d56752e`
as ROOT, this directory as WORD and a new private output directory as NEW.
Use a clean environment without HEPTA selectors. The retained toolchain
includes Python with repository dependencies, QEMU AArch64 user mode
10.2.1, GNU ld, Clang and ld.lld. The optional independent reference uses
Node and its standard library. Run in an empty scratch directory.

```sh
node "$WORD/check_returns.mjs"
bash "$WORD/cold_word.sh" "$ROOT" "$NEW"
python3 -IB "$WORD/run_products.py" --hepta "$ROOT" --text-only "$NEW" >run-products.json
python3 -IB "$WORD/run_linux.py" --hepta "$ROOT" >run-linux.json
node "$WORD/check_returns.mjs" run-products.json run-linux.json
```

If [cold_word.sh](COLD_WORD.md) has just completed, reuse its output
directory and skip the second line. The two observers never install tools
or select a production backend. They use local temporary files and the
fixed experiments only. Their JSON contains hashes and counts. The second
command alone retains the earlier pure-text bootstrap boundary. Both Python
observers add dependencies for checking and executing the products.

## How the products reach the arithmetic caller

[run_products.py](run_products.py) verifies the published manifest and
each of its 73 files before running a guest. It uses the actual third cold
generation to compile the HIA [cross compiler](../../examples/hia_bootstrap/selfhost.hepta)
in all four modes, checking the packet, text, relocatable object and executable.
That guest consumes the two retained compact v1 sources from the text run.
The new x86-64 executables must match the earlier X and FRAMES references
before native execution. There is no host assembler or linker in this step.

The native and emulated tools independently replay the previous six
application batches. Each side must reproduce 42 programs in seven modes,
four renamed exports in the same modes, 67 parser refusals and 271 emitter
refusals. Two additional valid / invalid / valid sequences check recovery.
The native transport starts one process per input, so recovery here only
establishes correct fresh invocations. Empty output with status 2 maps to
the prior refusal record. A signal, unexpected nonzero status or leaked
output fails the comparison. Including the rounding control, the native
tool path takes 996 processes.

The arithmetic caller embeds the original gray8 product from the text run,
then 41 further native-tool products and the control. Every text must match
an independent emitter. Seven gray8 results also match the original
packaging byte for byte. The static caller supplies both clean and all-ones
unused register bits, capturing the full returned register on every call.
The same arithmetic text appears in five object targets. This checks the
shared instructions under Linux emulation. No Android, Apple or Windows
loader, OS ABI, signing workflow or physical device is exercised.

## Separate public Linux execution

[run_linux.py](run_linux.py) rechecks both public object producers against
the two Linux entries of each original row in [windows.json](windows.json).
The original 84 Linux object identities are required. The deliberately
different program is counted separately.

* Linux x86-64 uses the existing verified object build and GNU ld, with
  server-derived scalar signatures. The [Agent runner](../../hepta/hia_agent_runner.py)
  checks the sealed image and loaded symbols, applies child limits, collects
  actual results and requires confirmed termination.
* Linux AArch64 reuses the [finite execution gate](../../tools/qualify_hia_aarch64_main.py).
  It emits the program in an independent process. Clang compiles the
  finite C caller and runtime. LLD links that caller to the direct HIA
  object. The observer independently reconstructs all CALL26 displacements,
  checks the complete linked HIA text and verifies every printed return and
  all four allocation counters.

Neither public Linux producer is identified here as a self-hosted HIA
implementation. For example, gray8 has 395 bytes of Linux x86-64 text,
432 bytes of public Linux A64 text and 208 bytes of shared A64 leaf text.

## Independent result check

[check_returns.mjs](check_returns.mjs) computes the expected returns from
integer formulas without importing Hepta. With no arguments it predicts
the three digests. With two reports it checks aggregate results, row order,
per-program returns, both Linux object identities, and the five shared A64
sections of each program against the retained object inventory.

| Bytes hashed | SHA-256 |
| --- | --- |
| 1,931 unsigned 64-bit little-endian returns | `8a1ee86bcbe7b8fd56cf0a26ad2eecf4b9b0b666ecd2e68419190eacffdfdab3` |
| Same, followed by the one control return | `c09f7b36c8a8dafab125a87935423d81b0379f49c8cd0e39fba7a9cb275dc726` |
| 3,864 full-register captures, sixteen low-first nibbles A through P each | `9a6c935b93ba8b5e2be9f2afdee2d3a4a76a8f18708c85793f7314d93f9f3a28` |

Changing the rounding constant from 32640 to 32639 changes gray8(32640)
from 1 to 0. This deliberately different program is valid and executable.
Its observable disagreement checks that the test distinguishes a known
wrong result. Finite observations and matching report fields do not prove
general semantic equivalence or authenticate a third-party report. These
experiments include no timing or relative performance claim.
