# Eight-byte HIA string scan and direct record copies

[The writer](words.hepta) uses the [bulk serializer](../hia_record_bulk/README.md)
grammar. It scans eight string bytes per iteration and reads immutable
input ranges directly for instructions, destinations and jump terms.
Those shapes contain scalars, arrays of strings, already sorted name/type
pairs or a single attribute. Their children therefore keep their original
byte order. Larger objects still read the already-canonical children.
Unknown layouts restart in the bounded HIA parser.

## Byte classification

Each little-endian word holds eight lanes. Keep each low seven-bit
value and save the original high bits as error flags. For a low value
`u`, the high bit of `u+95` is clear precisely when `u < 33`. The
high bit of `u+1` is set precisely at 127. A constant `c` is equal
to `u` precisely when the high bit of `(u XOR c)+127` is clear.
The two constants are 34 and 92, the quote and backslash. The largest
sum is 254, so none of the additions carries into an adjacent lane.

The first marked high bit is isolated by `marks & (0 - marks)` under
unsigned wraparound. Shifting right seven yields a one at bit 8 times
the lane number. Multiplication by `0x0001020304050607` places the lane
number in the high byte of the low word. The original unmasked byte must
be an exact quote for success. The scalar tail handles fewer than eight
remaining bytes. A marked byte after an earlier closing quote cannot
invalidate the next token.

## Tests

[Both versions](result.json) were built from source by the installed G3
compiler and Agent. The specialized-only image rejects the general restart.
All 71 original batches passed on both images. The ordinary writer and
the original bounded reference also agreed on 4,043 controls, including
all byte values at every lane, 65 tail lengths and the previous 1,930
fixtures. The narrow image was exercised separately on all except the 75
original generic controls. The offline audit also checks all 255 nonempty
marker patterns. The scope is the compact reader dialect. The selected
release and default writer are unchanged.

Use absolute paths. ROOT is a clean d4d84c5 checkout, EXPERIMENTS contains
the two preceding experiments, BASELINE is the first build directory of
the [original comparison](../hia_record_compare/README.md), G3 contains
the reviewed compiler and executable-profile Agent, and FRESH is a new
private directory outside the source trees.

```sh
python3 -IB generate.py "$ROOT" | cmp - words.hepta
python3 -IB verify.py "$ROOT" "$EXPERIMENTS" "$BASELINE" "$G3" "$FRESH"
python3 -IB audit.py
```
