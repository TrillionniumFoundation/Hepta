# The first unresolved compiler call is f30

At [31f3717](https://github.com/TrillionniumFoundation/Hepta/commit/31f37178e6431f076b83aafd8a224daba9047a3b)
the [caller proof](../../docs/HIA_SELFHOST_F0_CALLS.md) matched the original
117-instruction public wrapper and 3,276-instruction body. A short admitted
workspace returns `0xfffffffe` without changing data. For a full workspace
the two descriptors and all workspace bytes are determined up to the first
call to f30 in block b8 at 0x1e8e. No unproved callee returns before that
point.

| Item | Per input | Four inputs |
| --- | ---: | ---: |
| Ten buffer contracts checked again | 95 | 380 |
| Caller checks including both composed paths | 115 | 460 |
| Solver replays in fresh contexts | 210 | 840 |

The four inputs are a dedicated-encoder build, the same build as supplied
bytes, and both original objects and images from the [SSH trials](../../docs/evidence/hia-mcp-e61e613/compiler/README.md).
All four passes use the complete artifacts. The [summary](summary.json)
stores four helper receipts and one common caller payload. The
[checker](verify.py) reconstructs the four caller receipts by inserting
their different helper hashes and checks the digests of the original bytes.
It joins every helper, input and query to the [earlier checks](../hia_compiler_buffer_proof/README.md).
The counts describe repeated checks of the same formulas.

The 52 blocks have 53 call sites. Four helper contracts cover 26 sites.
Three use the specified libc memset behavior. The remaining 24 sites
invoke 16 unverified functions. Matching returns, data and caller slots
at those sites are assumptions. The three loop edges preserve the checked
invariants. The proof does not establish loop termination or unconditional
refinement of f0. The eight entries from the scalar experiment and ten
buffer entries have separate contracts. The original Worker status and
release permissions are unchanged.

## Reproduce

Run `python3 -ISB verify.py` here for the retained evidence. For the full
four-way check, follow the [buffer experiment](../hia_compiler_buffer_proof/README.md)
through extraction of the two original SSH artifacts in a fresh OUT.
Use the checkout and driver below in the same environment. D now points
to this directory in the checkout containing this evidence.

```bash
set -euo pipefail
head=31f37178e6431f076b83aafd8a224daba9047a3b
pin=ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e
test "$(git rev-parse HEAD)" = "$head"
test -z "$(git status --porcelain)"
tool=tools/qualify_hia_selfhost_f0_calls.py
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --encoding-manifest "$M" --encoding-manifest-sha256 "$pin"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --supplied-directory "$OUT/$k"
done
python -ISB "$D/verify.py" "$OUT"
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```

All 21 tests passed in the clean checkout. The optional directory check
reconciled the 40 original validations and all 840 query files with the
saved evidence. No target compiler entry was invoked during verification.
