# Named HIA programs on two Linux architectures

[Three v2 applications](symbols_expected.json) use ordinary functions,
branches, loops and byte buffers. They have no generated row wrapper,
scalar packet or application-specific emitter. The HIA v2 normalizer
already keeps symbolic spellings, and the x86-64 compiler can assemble
that output. The existing AArch64 path expects numbered identifiers.
Its indenter rejects all three compact named programs.

[The new pass](numbered_symbols.hepta) turns the same compact v1 bytes
into numbered v1 for the AArch64 indenter. It runs on native Linux
x86-64 and on Linux AArch64 under QEMU. In the comparison, compiling
the numbered input also reproduces each complete x86-64 image.

## Replay

Use the same isolated Python 3.12, Z3 4.15.4, Linux x86-64 and QEMU
AArch64 Linux user mode 10.2.1 environment as in
[WIDTH_DIVISION.md](WIDTH_DIVISION.md). ROOT is the clean Hepta tree at
`a3b05d17d91020620cb13b0b07c62a414d56752e`. WORD points here, and
REV is the retained output of [reverse_cold.sh](REVERSE_COLD.md).
Leave Hepta selection variables unset.

```sh
python3 -IB "$WORD/symbols.py" --hepta "$ROOT" --reverse "$REV" >symbols.json
cmp symbols.json "$WORD/symbols.json"
```

The [driver](symbols.py) checks all application source and executable
identities before running them. It rebuilds the [checked
backend](CHECKED_CAST.md) from pinned sources. The host prepares test
inputs, invokes the programs, performs independent Core comparisons
and checks the results. There is no device or service interaction.

## Named programs

The normalizer resolves v2 shorthand and comments. Each new program
then goes through the following checks.

1. Run the HIA normalizer and symbol pass on both architectures and
   compare compact sources. Check that applying the symbol pass twice
   gives the same bytes.
2. Assemble the original source with the existing Core API. Use
   [the prior fixture renamer](../../tools/hia_selfhost_names.py) on
   function, block and value fields and compare both the full Core
   document and its canonical rendering with the HIA result.
3. Require the named and the numbered compact inputs to produce
   identical x86-64 executables. Require the two checked compilers
   to emit identical AArch64 images from the numbered canonical source.
4. Run the products on both architectures, compare every byte with the
   independent formulas and feed actual returned bytes into the next
   stage. Negative inputs must return no output. On the guest the
   observer must also report an untouched output buffer.

| HIA application | Functions | Blocks | Accepted inputs | Refusals | Input bytes accepted | Output bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [RGB to gray](rgb_gray.hepta) | 3 | 6 | 13 | 4 | 32,328 | 10,776 |
| [Run-length encoder](run_pack.hepta) | 3 | 9 | 24 | 2 | 29,455 | 29,898 |
| [Run-length decoder](run_unpack.hepta) | 2 | 9 | 24 | 8 | 29,898 | 29,455 |

Counts are per architecture. Gray uses
`(77*r + 150*g + 29*b + 128) // 256` on one to 4,096 complete RGB
triples. Encoding splits runs after 255 bytes and requires room for
the worst case of two bytes per input byte. The decoder validates
every count and the entire output length before its first store.
It accepts positive counts with a combined length of at most 4,096.
All 13 gray outputs survive the round trip. Additional inputs exercise
the 255 boundary, long runs and the maximum alternating frame.
The results include three guest-only tests with undersized application
outputs.

## Scope and limits of numbering

The HIA pass accepts the compact emitter spelling in these fixtures,
with the exact v1 v9 `selfhost_exec` header, a final LF, at most 65,536
input bytes and a 1 MiB workspace. The first scan records definitions
in declaration order. Function names are global, block and value names
are local to each function. Entry block parameters provide the formal
definitions. The second scan resolves uses, including forward calls,
both arms of a branch and loop back edges. An unresolved use or
duplicate definition fails. A name may span at most 128 bytes.
The table has 4,096 slots and a 64-probe limit. A matching slot
requires equal namespace, length and every name byte. Output is staged
in workspace until the second scan and final capacity check succeed.

The spelling pass operates on an already constrained input format.
It cannot establish types, legal effects, SSA dominance, valid call
signatures or memory safety. The test separately checks the original
and transformed Core. It makes no claim for arbitrary v1 text, exports,
return loans, external symbols or syntax outside these fixtures.

[The replay](symbols.json) covers 12 rejected symbol inputs per
architecture, two additional guest capacity checks and recovery.
Two equal-length names in one function, `color_130` and `color_509`,
start at slot 1476 and resolve to different values. The test also
reuses the same spellings across function, block and value namespaces
in the symbol pass itself and all 43 earlier row programs.
The earlier seven-field product trace stays unchanged.

Seven local Z3 checks cover the grayscale range, indexing, two encoder
loop implications, two decoder bounds and table and output arithmetic.
They assume the stated invariants. They do not prove the complete
programs, emitted machine code or general safety. The guest observations
are emulated, and the test measures no physical-device performance.
