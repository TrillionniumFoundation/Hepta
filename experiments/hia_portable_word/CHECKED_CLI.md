# A checked ARM64 command-line compiler built from text

[The existing ARM64 CLI](../hia_a64_cli/README.md) booted from text on a
physical Android device. That compiler takes a numbered HIA unit on
standard input and returns a freestanding ELF. It rejects the checked
casts in the new [three named applications](SYMBOLS.md). Here a
[four-hunk HIA change](checked_cli.diff) adds the same unsigned checks
as the [earlier framed compiler](CHECKED_CAST.md), while keeping the
existing raw interface. The new run uses emulated Linux AArch64 on
Linux x86-64. The earlier Android run does not qualify this change on
a physical device.

## Reproduce

Use Bash, mawk, GNU file utilities and QEMU AArch64 Linux user mode
10.2.1 on Linux x86-64. ROOT is the clean Hepta tree at
`a3b05d17d91020620cb13b0b07c62a414d56752e`, WORD is this experiment
directory and NEW must be a fresh private directory on an executable
filesystem. The [replay](checked_cli.sh) has no binary seed argument.
It reads only the eleven pinned source inputs. Python, a hosted
compiler, a prior HIA image and an external linker are all absent
from this build and application path.

```sh
bash "$WORD/checked_cli.sh" "$ROOT" "$NEW" >checked_cli.log
cmp checked_cli.log "$WORD/checked_cli.log"
cmp "$NEW/products.sha256" "$WORD/checked_cli.products.sha256"
cmp "$NEW/receipts.txt" "$WORD/checked_cli.receipts.txt"
(cd "$NEW" && sha256sum --check --strict --quiet products.sha256)
```

The first run established the exact digest of the 432,270-byte
translation of the changed source, along with the output manifest and
receipt digests. The final script checks both awk translations before
interpretation and checks the final [manifest](checked_cli.products.sha256)
and [receipts](checked_cli.receipts.txt) against those first-run locks.
Variable observation times stay in the local audit directory.

## Compiler and bootstrap

The raw compiler uses a different function layout from the framed
compiler. In the private copy, f10 recognizes both cast modes, f20
accepts tag 34, f21 checks width and arity, and f37 emits a narrowing
guard. The header and Unix entry stay unchanged. The original and
edited compiler units are both interpreted from text by the original
[lowerer](../hia_a64_awk/lower.awk) and [machine](../hia_a64_cli/machine.awk).
These are two runs of the same interpreter. They share that trust
assumption.

| Image | HIA operations and terminators interpreted | Machine body | Complete image | SHA-256 of image |
| --- | ---: | ---: | ---: | --- |
| Original | 19,769,062 | 272,888 | 327,680 | `eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f` |
| Checked | 19,969,125 | 275,312 | 327,680 | `f7297cd68687f432b5a62e339fa725084631c5735e7e88d50882cb7417b76d43` |

The original CLI can build the new compiler because the compiler
source itself uses the earlier instruction set. The result, k0, must
match the direct interpretation of the updated source. Each of the next
three generations builds that same source. All four executables agree
on every byte. k3 also rebuilds the original compiler exactly.

k3 builds the HIA v2 normalizer, indenter, symbol pass and x86-64
compiler for the AArch64 host. This last program emits both the native
x86-64 compiler and an x86-64 executable that targets AArch64. The two
host variants agree on all of these products. The x86-64 cross compiler
regenerates k3 and the AArch64 executable that produced it. The returned
k3 builds itself once more. The x86-64 compiler has digest
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
The reverse compiler has digest
`5f8a39332db45618e267a36dab9a9f80f41416a55e65443a8e5887e2de51c8de`.
Only the module header selects the x86-64 standalone output convention.

## Raw application path

The [log](checked_cli.log) covers 65 program invocations. These include
45 AArch64 runs with the existing audit option, seven AArch64 runs
with plain redirection and 13 native x86-64 runs. For audited runs
stderr carries the mapped HIA text, a return record and the same
text again. The checker compares these bytes with the image and
requires bounded positive elapsed time. A deliberate guard exit
leaves only the first text observation. All successful products are
taken from stdout. The plain rerun requires empty stderr.

Both architectures build and run the three ordinary named applications.
For 516 pixels, the gray stage writes 516 bytes. The encoder splits
a 257-byte run at 255, producing 12 bytes in all. The decoder recovers
the exact 516-byte input. A second AArch64 pass uses plain redirection
from the RGB program source through its executable, then the same
three-stage data path. The three original indenter refusals, three
legacy compiler refusals and three malformed application inputs all
require status 75 and empty stdout. A separate pinned change from 77
to 177 in the red weight makes white overflow u8. It must exit 86 with
empty stdout. The positive path then uses the original programs.

## Remaining assumptions

The CLI remains a compiler for an admitted, bounded profile. It does
not perform general Core verification. The shell orchestrates separate
HIA executables, checks identities and selects the fixed test inputs.
A full operating system, process execution, the Linux AArch64 ABI
and an initial interpreter remain dependencies. There is no network,
installation, release selection, phone deployment or service operation.
