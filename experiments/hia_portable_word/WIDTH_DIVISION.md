# Keeping checked unsigned division at the authored width

The [checked adapter](CHECKED_AUTHOR.md) widened narrow unsigned operands
to u64 and narrowed the quotient. The [candidate](width_adapter.diff)
lets f16 pass the original operands directly to f15 for
`int.div.checked`. Each changed scalar function loses two widening casts
and one narrowing cast. The preflight checks still require a proven
nonzero divisor and a bound for each checked conversion.

## Reproduction

Use the clean ROOT at `a3b05d17d91020620cb13b0b07c62a414d56752e`,
the WORD experiment directory and the private REV output from
[reverse_cold.sh](REVERSE_COLD.md). Use Linux x86-64, Python 3.12
with Z3 4.15.4, QEMU AArch64 Linux user mode 10.2.1 and no Hepta
selection variables. The [driver](width_division.py) builds the earlier
adapter with checked_adapter.diff, then applies width_adapter.diff in
memory to obtain the candidate. Both use the same checked backend.

```sh
python3 -IB "$WORD/width_division.py" --hepta "$ROOT" --reverse "$REV" >width_division.json
cmp width_division.json "$WORD/width_division.json"
```

Before running the applications, the driver checks both seven-field
traces in the [previous format](CHECKED_AUTHOR.md). The earlier trace
is `6385fac9564265b5938104cd046f8aaef5084fd5a023b1b46705e7c11f331de6`.
The new trace is
`deae25f0f55a20edaf603b1f375ba95447bf7b04d951c802cc7921e6d7a043d3`.
All seven fields match across the two variants for 38 of 43 programs.

## What the choice changes

[The report](width_division.json) measures bytes for each changed
program. AArch64 text is the range from file offset 8192 to the
declared end of the file-backed load segment. The last program is
a deliberately different rounding control.

| Source | Unsigned division | x86-64 ELF, wide to direct | AArch64 text, wide to direct |
| --- | --- | ---: | ---: |
| gray8 | u32 / 65280 | 3284 to 3247 | 2564 to 2528 |
| u8.division | u8 / 3 | 3414 to 3373 | 2692 to 2656 |
| u32.division | u32 / 3 | 3391 to 3354 | 2696 to 2660 |
| divided_stack_u32 | u32 / 3 | 3762 to 3725 | 3188 to 3152 |
| wrong_rounding | u32 / 65280 | 3284 to 3247 | 2564 to 2528 |

For the four changed positive programs, minimizing x86-64 file size
saves 152 bytes and minimizing AArch64 text size saves 144 bytes.
Minimizing AArch64 file size retains the baseline because alignment
leaves the files equally large. The driver makes no changes to the
selected adapter. It collects no timing data.

## Evidence and limits

Z3 checks the widening identity over the full unsigned dividend range
for each changed site, using the width and positive constant read from
the resulting Core. The driver repeats all 43 scalar checks and the
three checked-cast bounds. These proofs cover the stated arithmetic
conditions. Machine-code behavior is tested separately.

Each variant runs on native Linux x86-64 and emulated Linux AArch64.
The runs check 1,931 positive rows and the input 32640, where gray8
returns 1 and the control returns 0. The extra 3,072 rows exercise
all u8 dividends with four addends, then the lowest and highest 512
u32 dividends in both three- and six-input formulas. Their ordered
output digest is
`05099f09edb0a153da00f890c8b23c0b528644de18b40ed1a9e4e5a18cfbc66b`.

Each adapter on each architecture refuses four zero-divisor packets
and a channel mask of 511 after the frontend accepts their syntax.
Each of the 43 applications refuses its batch with a trailing byte.
These checks apply to this fixed unsigned profile and do not establish
general dynamic division, signed division or physical ARM behavior.
