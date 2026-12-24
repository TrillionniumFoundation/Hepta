# Separate f23-only emit8 specialization (non-adopted)

The previous f45 experiment and its mixed actual timing remain intact in the
parent #1581. This is an independent candidate against original #1547 B3,
not compiled from or tested against the f45 candidate. The explicit author
changes only f23 (emit8) among 126 functions, and preserves f45 and every
other generated function byte-for-byte. Original default source render
before/after is identical. No frozen source derivation changes.

The original f23 tail-call to f45 remaining8 is specialized: phase0 returns,
phase1 counts exactly as before, guarded in-range phase2 uses existing v9
LE word store then the identical u32 cursor update. Other nonzero phase
values retain the original guarded no-write behavior. If capacity fails,
the unchanged original f45(...,8) is called without any intervening writes,
preserving original prefix writes/cursor/trap on short range. All original
limits unchanged; no arbitrary foreign-pointer guarantee.

Pinned independent Z3 4.15.4 proves 15 local obligations for phase partition,
same write/count/fallback, wrapped u32 cursor, full qword extent and exact
little-endian byte extraction. Exact actual original B3 emits explicit
candidate HIA source 049be402c9b3105220fae9cc5a58ff6c5603ec0f151909510fd343871b8f98a9
to 630,989-byte flat image d0848e5185208e912c666582e6fce22d2fe2962a775355de6e878e27db0b433e.
Separate helper wrapper invokes the actual old/new f23 for remaining8 and
the original f45 for other lengths; old/new actual transitive helpers
renumbered only for standalone entry. Independent expected model, Core VM
and fresh actual B3-compiled native images agree for 142 rows × four
execution arms = 568 calls, 27 real SIGILL/bounds trap rows. Include phases
0/1/2, all rem0..8 and >8, every alignment, short-prefix cases, 1MiB edge,
negative high-u32 cursor and phase values, malformed input. Compare entire
raw output buffer and 1MiB workspace, source and guards exact. Five complete
compiler inputs also match entire raw output/workspace/status, including
exact original B3 and 79200B resource object, short NO_SPACE and malformed
INVALID. Actual owner180+3 exit0 ECHILD complete. No new cold qualification.

## Balanced actual paired entry timing (mixed)

32 AB/BA pairs with fresh independent buffers each call, exact held maps;
every full output/workspace/status equals verified prior result. The two
candidate timing experiments are separate sessions, not cross-run matched:

| Workload | Pairs | summed CPU original/candidate | CPU ratio | wall ratio | candidate faster CPU pairs |
|---|---:|---:|---:|---:|---:|
| Original selfhost | 8 | 4.91315s / 4.96057s | 1.00965 | 1.01112 | 2 |
| Exact resource | 8 | 1.59699s / 1.51991s | 0.95174 | 0.95921 | 5 |
| Bytesum | 8 | 0.01213s / 0.01260s | 1.03867 | 1.03841 | 4 |
| Resource short | 4 | 0.52156s / 0.52525s | 1.00708 | 1.02546 | 2 |
| Malformed | 4 | 0.00077s / 0.000096s | 0.12459 | 0.13611 | 3 |

Selfhost CPU is modestly worse despite resource improvement. Resource paired
CPU ratios range .707–1.057 and selfhost .886–1.127; bytesum/malformed tiny
noise/outlier. The short workload traverses phase1 without actual word write,
so this test is not a direct measure of word-store savings. Neither source
candidate establishes a robust improvement across both important inputs;
retain original baseline. No cold timeout closure, unconditional gain,
default change, new execution authority or production activation.

## Reproduction

On exact original source and admitted B3 (not the f45 candidate):

```sh
python -B author_candidate.py --root EXACT_ROOT --output NEW_GENERATED \
  --explicit-f23-word-store
python -B prove_f23.py NEW_PROOF.json
python -I -S -B qualify_f23.py --root EXACT_ROOT --compiler EXACT_B3 \
  --cold ORIGINAL_COLD_REPORT --generated NEW_GENERATED --output NEW_CORRECTNESS
python -I -S -B benchmark_f23.py --root EXACT_ROOT --compiler EXACT_B3 \
  --cold ORIGINAL_COLD_REPORT --candidate NEW_CORRECTNESS/candidate/candidate-compiler.image.bin \
  --correctness NEW_CORRECTNESS/candidate/correctness.json \
  --qualification NEW_CORRECTNESS/qualification.json --output NEW_TIMING
```

Exact pinned Z3 4.15.4 for proof. All native images actually compiled
with original B3; no host emitter or widened cap. Source and machine hashes
and actual owner evidence are retained, executable bytes reproducible from
source. Research only, DENY_ALL.
