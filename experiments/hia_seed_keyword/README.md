# Rebuild the original compiler after changing code generation

A released HIA compiler produced a keyword compiler. That compiler
recompiled itself, incorporated a change to the generated wrapper and
returned to the original fixed point when given the original source again.
The final keyword executable rebuilt the original non-keyword CLI.
Its 628,650 bytes matched the single seed. The recovered CLI then
regenerated all [128 backend and candidate images and 133 manifests](../hia_seed_backend/README.md).
The independent inventory checker compared them with the earlier
post-rollback inventory. All bytes agreed.

## Direct run on Linux x86-64

The input checkout was [38c94fa](https://github.com/TrillionniumFoundation/Hepta/commit/38c94faeeaa293b72e7c5b413e110257bb8f0e66).
The seed came from the generation-3 private selection in the b348e7a
backend replay. Its executable SHA-256 was
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.

| Group | Source | Compiler producing the first member | Result |
| --- | --- | --- | --- |
| E1 to E3 | Original | Released CLI | Three identical inventories |
| M1 to M3 | Modified | E3 | M1 differs from M2, M2 matches M3 |
| R1 to R3 | Original | M3 | R1 differs from E1 and M3, R2 and R3 match E1 |

[The edit program](change_frame.hepta) is specific to the pinned 452,203-byte
keyword semantic source. It changes the stack reservation inside f13
from 64 to 80 bytes, retaining 16-byte alignment. The driver checks the
complete input and output digests. The program rejects the already changed
source, a short input and a trailing byte. The first generation made with
each replacement still has its predecessor's wrapper. Reversing the
source change takes one more generation to recover the original bytes.

An exploratory run supplied the R1 digests. The [driver](from_seed.sh)
then pinned [all 72 products](products.sha256) before two fresh replays.
The second replay used the first recovered compiler. Both directories
were byte-identical. In each run the original and changed component
images and flat bundles matched the separately qualified keyword images.
The executable and relocatable products for E2, E3 and M1 through M3
also match the reference [delivery results](../hia_native_keyword_build/successors.json).
The SHA-256 of each stdout log was
`2511eafebf197d1276ecec0e183bb3bb7d0304b89c83d98cb7cd094e3d425cb2`.

Each trace contained 126 HIA launches, including 21 negative controls,
and zero connect calls. Bash and the system utilities handle files,
input concatenation, process limits, digest checks and comparisons.
The driver supplies each component's fixed initializer length after
checking it. The HIA frame and packer programs construct the delivered
formats. The direct runs invoked no Python interpreter, external code
generator or linker. The original seed, host supervisor, reference
digests and separate acceptance tests remain dependencies.

## Separate hosted checks

| Original suite | Commit | Cold checks and seconds | Outcome |
| --- | --- | --- | --- |
| [Backend](backend-b348e7a.json) | b348e7a | 11 of 11 in 96.501 | 51 images, 54 manifests, 138 refusal cases, 3 installed wheels |
| [Keyword](keyword-6234595.json) | 6234595 | 11 of 11 in 84.186 | 5 outer and 5,171 nested checks, 81 refusals, 3 delivery profiles |

Each original suite reported 118 distinct tests. The suites overlap.
The separate acceptance runs retained the original limits, source
admission, system linker where required, wheel packaging and installed
consumer checks. They did not activate production services. Their
source revisions differ from the direct replay. The equality claims
refer to products, not identical source trees.

## Reproduction

Use a reviewed absolute seed path, a clean checkout of the input commit
as ROOT and a fresh absolute path OUT outside that checkout. HERE points
to this experiment. Use a private executable Linux filesystem.

```sh
set -eu
python3 -ISB "$HERE/verify.py"
bash "$HERE/from_seed.sh" "$ROOT" "$SEED" "$OUT"
python3 -ISB "$HERE/verify.py" --work "$OUT"
bash "$ROOT/experiments/hia_seed_backend/from_seed.sh" "$ROOT" "$OUT/recovered" "$OUT/backend"
python3 -IB "$ROOT/experiments/hia_seed_backend/check.py" "$OUT/backend"
```

The first check verifies the public projections. The second also
reads the local 72 products, all 27 component frames, edited source,
restored executable and flat compiler. Use a separate OUT when repeating
the build. Keep the raw process traces and installation records private.
