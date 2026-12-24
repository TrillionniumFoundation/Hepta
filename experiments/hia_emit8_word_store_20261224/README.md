# Explicit f45 guarded qword emission experiment (non-adopted)

Exact #1547 source and actual admitted historical B3 are the independent
predecessor. This explicit development author leaves default compiler source
and all frozen derivations unchanged. The generated candidate contains exactly
one changed function, f45 (emit_bytes), out of 126. In the original phase-2
guarded in-range arm, remaining==8 uses the existing v9 little-endian word
store instead of the original byte loop. Other lengths, phase0/1, exact
capacity guards, cursor/status and original short prefix trap path are
unchanged. Source default author re-render before/after was byte-identical to
the original. Candidate source SHA f3c65add24819151abe6101b6c34fee2654df8a1dc504066e2be3ade7d082a35.

Pinned Z3 4.15.4 independently proves ten local arithmetic/byte extraction
obligations for the complete in-range qword. Actual original B3 emitted the
candidate 628,791-byte image f1cd7748237dc42a251e202127cd083e50d5bcc57586f17bb015575be7ad033c
and the exact isolated old/new helper fixtures. Original f45/f25/f38/f39
transitive authored bodies are isolated with only function renumbering in a
small f0 wrapper. 132 finite rows across phase0/1/2, remainder0..8 and >8,
valid alignments, exact 1MiB boundary, negative inputs and malformed phases,
each executed by old/new Core VM and actual B3-built fresh native helper
(528 calls). A separate expected model, raw output and entire 1MiB workspace
matched all calls, including 25 trap rows with native SIGILL, no guard writes.
A real short prefix (capacity8, cursor5, remaining8) writes only three bytes
and traps at cursor8; actual shared output/workspace captured intact.
Five complete original-vs-candidate native compiler cases (original selfhost,
resource, bytesum, resource-short, malformed) retained full raw output,
workspace, status. Original selfhost output exactly original B3; original
resource exact 79200-byte object and independent historical digest. Owner
180+3 complete/ECHILD. No new matching cold qualification.

## Actual paired timing (mixed result, retain original)

32 balanced AB/BA pairs; both maps held during pairs; each actual call starts
with fresh guarded same source/output/workspace. Every full output, workspace
and status matched prior correctness result. Pinned candidate versus original
actual entry-only CPU and monotonic wall times:

| Workload | Pairs | summed CPU original/candidate | CPU ratio | wall ratio | candidate faster CPU pairs |
|---|---:|---:|---:|---:|---:|
| Original selfhost | 8 | 5.30644s / 5.17737s | 0.97568 | 0.97414 | 6 |
| Exact resource | 8 | 1.60253s / 1.66339s | 1.03797 | 1.03615 | 3 |
| Bytesum | 8 | 0.01457s / 0.01438s | 0.98717 | 0.97511 | 4 |
| Resource short | 4 | 0.61226s / 0.63033s | 1.02950 | 1.04542 | 1 |
| Malformed | 4 | 0.000110s / 0.000104s | 0.94561 | 0.69159 | 3 |

The selfhost improvement does not transfer robustly to the second large
resource. Short NO_SPACE is phase1 and cannot directly exercise the new
phase2 test: layout effects and host variance remain confounded. Tiny cases
are noisy. The added phase2 remaining==8 branch may cost shorter-emission
paths, but observed mixed timing does not isolate causality. Retain baseline;
no robust global speedup, default adoption or new source-matching cold claim.
Actual original 180+3-second owner and cleanup bounds unchanged.

## Reproduction

On the exact admitted original source root, run these explicitly (not an
installed route):

```sh
python -B author_candidate.py --root EXACT_ROOT --output NEW_GENERATED \
  --explicit-emit8-word-store
python -B prove_word_store.py NEW_PROOF.json
python -I -S -B qualify_emit8.py --root EXACT_ROOT --compiler EXACT_B3 \
  --cold ORIGINAL_COLD_REPORT --generated NEW_GENERATED --output NEW_CORRECTNESS
python -I -S -B benchmark_emit8.py --root EXACT_ROOT --compiler EXACT_B3 \
  --cold ORIGINAL_COLD_REPORT --candidate NEW_CORRECTNESS/candidate/candidate-compiler.image.bin \
  --correctness NEW_CORRECTNESS/candidate/correctness.json \
  --qualification NEW_CORRECTNESS/qualification.json --output NEW_TIMING
```

The solver step requires pinned Z3 4.15.4. The native comparison uses actual
B3-emitted images only and makes no host-emitter or general machine-program
claim. The original cold, author generator, installed/default/native
authority and production are unchanged. Research only, DENY_ALL.
