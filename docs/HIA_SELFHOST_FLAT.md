# Flat x86-64 entry and caller

This opt-in check reads the B2 image used by the B3 invocation in the
[bootstrap capture](HIA_SELFHOST_FILL.md). It checks the original bytes
without calling the entry point. It grants no execution authority.

## Structural checks

The decoder consumes all 628,108 bytes and 93,776 instructions. Starting
from the public wrapper and 126 hidden prologues, the verifier derives
1,520 block intervals from branch targets. Their ordered direct calls,
outgoing jump targets, return sites and fill counts correspond to Core.
The inventory contains 1,814 direct calls inside the hidden functions,
403 returns and six fills. One self-call in f45.b10 becomes a jump to
f45.b0. A structural match alone leaves the effects of those bodies open.

## Semantic checks

The public wrapper passes the six SysV AMD64 words to the hidden caller
and returns the result word in RAX. Its domain assumes mapped disjoint
nonwrapping descriptors of at most 1 MiB, immutable separate code, readable
source, writable output and workspace, and a valid aligned stack with
32 KiB of fresh space for the checked prefix. The flat wrapper has no
seed-style ABI rejection path. This check makes no claim about invalid
descriptors or stack usage of the remaining callees.

The proof derives each frame from the ordered Core values. It checks
probes, a 16-byte stride per argument, separate result slots and the
alignment and separation of the wrapper, f0 and four word helpers.
The symbolic executor follows both arms of the f0 transfers. It checks
unsigned conditions, UD2 guards, little-endian byte and word accesses,
the CLD and REP STOSB operands, actual arguments at each call and the
contents of outgoing slots. Each reachable transfer must preserve the
next Core invariant and agree on byte memory. All nine local returns
must return a zero-extended u32.

For f36 through f39 it derives the word effects from the flat instructions
for in-bounds accesses in a full workspace. Only b0 and b1 are needed in
f36 because b2 is unreachable under that contract. The corresponding
Core effects are proved again by the prerequisite checker. This covers
26 word helper calls and three constant fills in f0. At 24 further calls
the local proof uses a common arbitrary result and byte array on matching
normal returns with an intact caller frame. These assumptions remain open.

The two paths before any open call need none of those assumptions.

* A short workspace returns 0xfffffffe and leaves byte memory unchanged.
* A full workspace reaches the first scanner call in f0.b8 at byte 3,239.
  Its source and workspace arguments and every workspace byte agree with
  the Core prefix, for any initial contents.

The proof reruns seven local comparisons after changing one byte of a
decoded instruction in memory. Each must yield a satisfiable mismatch
under the original assumptions. The controls cover the initial unsigned
branch, return code, fill count and value, status offset and scanner
argument and result pointers. Original files remain unchanged.

The full image still needs the other flat callee proofs and a composition
argument for termination and normal results. The observed B3 return and
the Core progress result remain separate from these local checks.

## Reproduction

Use a clean checkout and private output directories. Set BOOTSTRAP to the
retained `qualification.evidence` directory and prepare the two supplied
original pairs as in the seed entry checks.

```sh
tool=tools/qualify_hia_selfhost_flat.py
head=$(git rev-parse HEAD)
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --bootstrap-directory "$BOOTSTRAP" \
    --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --bootstrap-directory "$BOOTSTRAP" \
        --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_flat \
    tests.test_hia_selfhost_fill \
    tests.test_hia_selfhost_seed_entry tests.test_hia_selfhost_tables \
    tests.test_hia_selfhost_progress tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```

Each trial adds 125 solver replays to 6,526 prerequisites. The report
`flat.json` binds the digest of `fill.json`, the input identities, the
instruction inventory, the f0 intervals and events, the negative controls
and all new solver inputs.
