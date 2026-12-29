# Preserving checked casts from authored HIA through two Linux backends

The earlier [row adapter](ROW_ADAPTER.md) proved a bound before emitting
a wrapping cast for a checked conversion. With the [checked
backend](CHECKED_CAST.md), a private HIA adapter can keep the author's
checked spelling all the way to the executable. The independent bound
check remains in the adapter.

## Reproduction

Use ROOT at `a3b05d17d91020620cb13b0b07c62a414d56752e`, WORD and
REV as in CHECKED_CAST.md, with isolated Python 3.12, Z3 4.15.4 and
QEMU Linux user mode 10.2.1 on Linux x86-64. Leave Hepta selection
variables unset. Both source changes are applied in memory.

```sh
python3 -IB "$WORD/checked_author.py" --hepta "$ROOT" --reverse "$REV" >checked_author.json
cmp checked_author.json "$WORD/checked_author.json"
```

The [driver](checked_author.py) runs a native Linux x86-64 path and
an emulated Linux AArch64 path. The host prepares fixtures and frames,
runs the programs, verifies results and carries out the Core and Z3 checks.

## What changed

The [HIA adapter delta](checked_adapter.diff) changes f14 and f16 and
adds f17. It preserves tag 20 of bare HIAWRD01 as an explicit checked
cast. Internally generated wrapping conversions keep their former
spelling. Existing range checks and operand verification are unchanged.
A zero divisor and a channel mask changed from 255 to 511 both parse.
The two adapters refuse both packets with no returned program, and
the guest reports untouched output.

For each of the [43 sources](rows_expected.json) both HIA parsers
produce identical packets. Both adapters, normalizers and indenters
agree on each intermediate HIA source. The checked backend running on
the two architectures must emit identical Linux AArch64 executables.
The original x86-64 HIA compiler builds its native executables directly.
Before the arithmetic tests the driver checks SHA-256 over all 43
ordered tuples. Each tuple concatenates the seven lowercase hexadecimal
digests of author source, packet, row v2 source, compact and indented
v1 sources, x86-64 image and AArch64 image, followed by LF.
The expected digest is
`6385fac9564265b5938104cd046f8aaef5084fd5a023b1b46705e7c11f331de6`.

Only the following three programs change. All 40 others retain their
prior source and both executable identities.

| Source | Checked conversion | Bound |
| --- | --- | --- |
| gray8 | Rounded quotient to u8 | Clamping keeps the quotient at most 255 |
| channel | Masked u32 lane to u8 | The mask is 255 |
| wrong_rounding | Control quotient to u8 | The rounding constant is one smaller |

For each changed case Z3 evaluates the re-parsed f1 prefix and asks
whether the pre-conversion operand can exceed 255, or an earlier check
can fail, for any u32 lane and permitted row offset. Only after ruling
out both does the test recover the earlier wrap form for the independent
scalar proof. This comparison form is never selected for the new
arithmetic runs. The checker also compares the emitted SSA tag and
24-byte AArch64 guard insertion. The x86-64 side has execution and
identity checks, without an x86-64 instruction-level proof.

[The result](checked_author.json) covers 43 scalar proofs, 1,931 positive
rows and a distinguishing row on each architecture. Input 32640
returns 1 for gray8 and 0 for the deliberately changed control. Each
of the 43 image pairs also rejects an extra byte appended to its row
batch. These are fixed arithmetic and format checks. They make no claim
of general safety, deployment, physical ARM execution or a speedup.
