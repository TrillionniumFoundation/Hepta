# Pure HIA complementary binary64/integer and Q32 conversion

Additive exact source experiment on unchanged stock Hepta
50fa70272c8f5528172b644b21d3d5630890e451
tree7525e5bbc2edd81efe5c127950244954aa06df04, ordinary Core v8
integer operations. Existing #1587 classification/partial order,
#1598 binary64-to-unscaled-signed-i64 RNE and all previous interfaces
unchanged. This supplies the missing inverse, unsigned conversion
and scaled Q32 numerical bridge without typed FP admission.

## Explicit raw ABI

All input/output values below are raw u64 encodings, except status
exports return u32. Signed integer input/result raw encoding means
two's complement i64; Q32 raw integer represents integer*2^-32.

| Export | Meaning |
|---|---|
| u64_to_binary64_bits | unsigned unscaled integer -> binary64 RNE |
| i64_bits_to_binary64_bits | signed unscaled integer -> binary64 RNE |
| u64_q32_to_binary64_bits | unsigned Q32 -> binary64 RNE |
| i64_q32_to_binary64_bits | signed Q32 -> binary64 RNE |
| binary64_rne_u64_status/value | binary64 -> unsigned unscaled integer RNE |
| binary64_rne_u64_q32_status/value | binary64 -> unsigned Q32 RNE |
| binary64_rne_i64_q32_status/bits | binary64 -> signed Q32 RNE |

The last three pairs are two separate scalar exports over the exact
same checked internal pair operation. Status0 success,1 NaN,2
infinity,3 finite range/negative unsigned out-of-range; every refusal
returns value bits0. Finite inputs are rounded once, then range
checked. Negative-to-unsigned is accepted only when rounded value
is zero; negative zero and negative half ties correctly produce0.
Signed min -2^63 is representable; positive +2^63 is outside signed
range. Unsigned values up to2^64-1 are mathematically in range (binary64
can only represent a subset exactly). Signed/unsigned integer zero
has only one representation and converts to positive FP zero.
Forward conversion never produces NaN, infinity or subnormal from
these finite integer/Q32 ranges. No flags or floating hardware
environment modifications. No ordinary typed f64 ABI or production
admission.

## Algorithm and actual scoped proof

Source11,663 SHA256
2cb8cd120e87751ca8230f4aa6a519fddfbdca92acb6a5b6c1de892a56a1b6dd;
verified Core25,863 SHA256
725607a45cffb2e65142081457aefa441288558f383c0b336197d0cbd948e269.
16 functions/211 actual Core operations. Reuses original #1618
shift_jam and round_pack bodies byte-identically and pins that
original 21-query actual source proof.

Forward: exact six-stage highest-set-bit selection, signed magnitude
via modular two's-complement negation (including i64 min), left
align or right-jam to bit55, encoded exponent p+1023-scale (scale0 or
32). One existing independently checked RNE pack. Reverse: classify
input exponent/fraction and sign; for normal magnitude sig ×
2^(encoded_exponent-1075+scale), exact right-shift quotient/remainder
and ties-even (1..53 shifts), or left shift1..11 (including0 shift),
below-half maps zero, above maximum exponent refuses. Apply exact
signed/unsigned limits *after* RNE. NaN/Infinity priority from original
input, not finite scaling overflow.

23 new actual source Z3 4.15.4 UNSAT queries: exact highest bit
and checked shift counts; normalized forward jam and RNE domain;
signed magnitude; reverse exponent partitions/scale, independent
additive-bias RNE, no left overflow, status priority and bounds,
exact compositional output/zero on refusal, below-half/negative
unsigned behavior and six literal scale/sign boundary queries.
Initial combined reverse result query returned unknown at30s; retained
as non-pass. Separately proved the exact result selection using
already proved magnitude and status, with explicit composition.
No full ISA/backend or whole-language safety proof claimed.

10 actual stock VM mutation negatives discriminate forward sticky,
ties-up, sign, Q32 scale and reverse ties-up, negative unsigned,
unsigned high exponent, signed Q32 min, special status, Q32 scale.
No mutated machine execution.

## Actual result validation

Independent arbitrary-precision integer-times-powers-of-two rounding
oracle and ordinary independent compiled Rust1.95 f64 conversion
agree on all rows. Rust uses exact power-of-two scaling, original
NaN/Infinity classification and explicit range check after
round_ties_even, *before* any integer cast. HIA code uses integer only.
Rust comparison is semantic evidence, not same language-generated text.

Forward corpus: 67,208 rows = 26 signed/unsigned edges,766 all
integer leading-bit-strata,880 all relevant exact RNE midpoint
and adjacent rows,65,536 seeded random raw integer values.
Reverse corpus: 126,054 rows =54 signed FP boundaries,57,344
all exponent/fraction/sign strata,3,120 exact scaled/unscaled
half-integer neighbors,65,536 seeded random raw binary64 encodings.
Forward four results each; reverse six status/value results each.

Actual stock VM 566 forward rows/2,264 calls +874 reverse rows/
5,244 calls =7,508. Actual native x86-64 268,832 forward +
756,324 reverse scalar calls = **1,025,156**, all exact. Complete
linked HIA text9,104 bytes pre/post; independent40 original call
relocations; two changed links rejected without execution.

Actual identical stock AArch64 object re-emitted/archive verified,
original independent Rust reference re-executed, actual QEMU10.0.13
guest ran the same complete **1,025,156** calls, same two exact
FNV row digests ecb53b81875af006 and 0126fcc9be7d153e. Full linked
HIA text9,708 bytes pre/post,26 function spans,40 original CALL26,
two changed links rejected without execution. Actual host and guest
CPU30s/AS256MiB/stack8MiB/FS16MiB/FD32/core0, exit0 stderr0.
Guest execution is not physical ARM/Android/macOS/installed runtime.

| Reverse mode | OK | NaN | Inf | Range |
|---|---:|---:|---:|---:|
| u64 | 65,137 | 68 | 4 | 60,845 |
| u64 Q32 | 62,472 | 68 | 4 | 63,510 |
| i64 Q32 | 65,410 | 68 | 4 | 60,572 |

Packed little-endian forward rows (u64 input+4 results)2,688,320
bytes SHA2562e862f386ad064631402c0a5bdde04037acecf62b2906f05946f127224140cdd;
reverse rows (input+6 outputs)7,059,024 bytes SHA256
ceb1d90d1b332494caa1c7a26966db0628c579c04eb6b165d99665c25d553202.
Exact regenerateable fixture9,747,368 bytes SHA256
bd215d92c60d289f348648cdb3f4f566c68cbe4935d7632d4fd0801a5a4d5a12.
Not published bulky. No performance ranking claimed from correctness
tests; independent hardware conversion plans remain separate work.

## Reproduce

Use exact clean stock Core checkout and prior immutable source/proof
objects, existing Z3 4.15.4, Rust1.95 and pinned official A64 toolcache.
Fresh outputs outside stock source.

    python3 -I -B EXP/verify_source.py --hepta CORE --z3-package Z3 --output EXP/NEW_SOURCE_PROOFS.json.gz
    python3 -I -B EXP/qualify.py --hepta CORE --rustc RUSTC --output NEW_X64
    python3 -I -B EXP/qualify_a64.py --hepta CORE --full-experiment NEW_X64 --toolcache AARCH64_CACHE --output NEW_A64

Published exact HIA source, actual proof queries, Rust/independent
oracle and test observer/qualifiers, machine artifact archive and actual
dual-target report. x64 report20,776 SHA256
a804e30cb82c42dfe3bd0979dd30f1ee709fb20dc9ce871072fd768c908f9821;
A64 guest report9,711 SHA256
6349c7a75e34bc33dafc8ebd21202745cfb1936d8ced1d4b9078846dbbfb604a.
No ordinary FP type expansion, default/owner/runtime/install or
production change.
