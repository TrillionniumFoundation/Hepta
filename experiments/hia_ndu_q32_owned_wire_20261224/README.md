# HIA-private NDU raw original decoder and semantic owner

The prior native raw JSON binder used an unchanged HIA decoder and an
immutable native-produced arena transferred by the trusted test owner.
This experiment removes the **foreign arena as input** completely.

Two distinct explicit Direct native borrowed-byte entrypoints:
- `owned_wire_128k(raw,output,role,ordinal,budget)`: original previous
  experimental 131072-byte, 8192-node, depth16 raw lane.
- `owned_wire_1m(raw,output,role,ordinal,budget)`: full original raw
  wire cap 1048576, conservative 524289 node cap and depth128.
  A 1048577-byte original input is refused by the real original provider
  and the unchanged 1MiB foreign byte ABI. No ordinary foreign limit,
  B2/G3 wrapper, default profile or production path is enlarged.

Both use the exact existing HIA JSON decoder Core function bodies and the
preceding typed wire binder, except a narrow private arena `arena_ok`
capacity/used-bound change. The earlier standalone binder remains unchanged.
The new native Core owner computes private sizes from original bounded
arena-size equations, checks cap and the caller-supplied private allocation
budget **before** any actual allocations, executes optional
`buffer.try_new` twice, sets native decoder node/depth limits in the new
zeroed scratch, calls the exact decoder on the original raw input, ends
both mutable loans, borrows the internally produced decoder arena read-only,
requires actual decoder returned used extent equal to the arena's header
used field and within allocated capacity, calls the original typed semantic
projection, ends the local read loan and drops both allocated owners.
All failed allocation paths drop their real/empty owners. No arbitrary
external arena is a parameter. The native decoder has its own exact syntax
and duplicate checks before semantic binding.

Role0 = full structural shape; role1 = exact 240-byte original header;
role2 = original candidate projection at explicit ordinal (prefix up to
41208 bytes); role3 = finish missing-abstain check. The owner invokes the
existing native numerical path immediately after each admitted typed
candidate before moving to the next ordinal, preserving original order
of prior projection versus later semantic failure. Test owner materializes
the returned typed binary fields, not raw JSON. Existing native arithmetic,
rank, recursive receipt, full evaluation frames and native SHA all consume
actual typed fields. Raw original wire bytes remain the selected hash input.

The two private deliberate memory budgets are **720960 bytes** (589888
arena +131072 scratch maximum) and **38797432 bytes** (30408824 arena
+8388608 scratch maximum). Dynamic allocations are typically much smaller.
Actual full original 1 MiB raw case measured both maximum allocations
exactly in the test-only native allocator observer; both freed, zero live.
Default ordinary VM heap 16MiB is not increased; full raw 1MiB is actual
Direct evidence, not an ordinary VM pass.

Status codes retain original decoder and typed binder local classes.
4294966981 invalid profile/role, 4294966982 outside bounded raw profile,
4294966983 private allocation budget refusal before allocations,
4294966984 actual allocator failure. All explicit error/allocator/budget
paths preserve the target output bytes completely.

## Actual evidence

84 genuine original raw observations: 642 actual private owner calls, 443
actual numeric paths, 36 actual raw SHA calls and 25 complete no-write
refusal outputs; 36 accepted fully typed native
projections and complete native numeric vectors/raw SHA equal to original;
46 tested original refusals at corresponding stages; one actual original
131073-byte accepted input refused only by the explicit 128k profile and
now accepted in the separate full owner; one >1MiB raw original refusal
and actual foreign ABI no-write refusal.

Five separately replayed actual complete native evaluation-v2 digests
are equal to genuine corrected original Rust, including:
- 128 long-ID complete tie (80012 original raw bytes) and maximum512
  horizon (114918 raw bytes) on 128k owner;
- 131073 and exactly **1048576** raw bytes on the full owner. Full boundary
  final native/Rust digest
  `46697ab5f8036c0ce73e1319afa0852b365972975a0a1d0149b4875b41bcbf31`;
- 914063-byte actual typed request with eight 512-event candidates
  plus abstain (not merely whitespace), final native/Rust digest
  `d90b73152f955e4f374ed2836adb1b10054eed21a3c27db612100b1c1a8d0628`.

Thirteen actual native allocation observations link the exact normal
emitted object separately with a test-only local C allocator observer. It
interposes only that test image's calloc/free relocations; it is not part
of the normal machine image or language runtime. First/second native
allocator failures are actually injected in both profiles: allocation
attempts 1/2, successful allocations 0/1, nonnull frees 0/1, zero live
bytes, output unchanged. Exact-budget success; one-byte-less zero
allocation refusal; malformed decoder inputs both freed. Independent
existing VM deterministic allocator failure attempts 1 and 2 return the
same code and zero live local owners/loans/bytes; empty and real owners
are dropped exactly. No fabricated allocation or ordinary VM heap claim.

Ten all-domain bounded size/count/heap SMT UNSAT lemmas and exact Core
resource/ownership control-flow contract. Actual typed verifier rejects a
missing owner drop and conflicting still-live mutable loan. Three actual
wrong-semantic native owner variants (wrong private used check, strict
rather than inclusive budget, incorrect full-cap limit) produce
differential mismatches. This is not a whole native code-refinement theorem,
native production transport, response-wire author, authentication/adoption,
or absolute safety claim.

## Reproduce

From root, use the exact separately built corrected original Rust provider
and its verified build identity:

```sh
python -B experiments/hia_ndu_q32_owned_wire_20261224/generate.py --check
python -B experiments/hia_ndu_q32_owned_wire_20261224/qualify.py \
  --oracle-hepta-root /path/to/corrected/provider/source \
  --identity /path/to/actual/identity.json --output /new/owner
python -B experiments/hia_ndu_q32_owned_wire_20261224/qualify_allocator.py \
  /new/alloc /new/owner/owned.o /new/owner/original-owned-raw-requests.json
python -B experiments/hia_ndu_q32_owned_wire_20261224/full_digest.py \
  --oracle-hepta-root /path/to/corrected/provider/source \
  --identity /path/to/actual/identity.json --output /new/full-digest
python -B experiments/hia_ndu_q32_owned_wire_20261224/prove_owner.py \
  /new/proofs /new/owner/owned-controls.json
```

The canonical selected replay has 208/208 independent disposable Direct and
51/51 VM cases. The earlier overbroad reference suite hit its separate 360s
overall timeout after 80 completed actual VM records and all 208 Direct;
that earlier whole VM run is not marked passed. Canonical VM uses all small
local refusal cases and one successful role per profile, unchanged per-batch
deadline and heap/steps budgets.
Large raw controls in the full profile are native only. All experiments
deny authority and leave production/default admission unchanged.
