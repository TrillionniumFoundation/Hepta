# Explicit cached decimal byte scanner f31 (non-adopted)

Separate source-only candidate against the actual original #1547 admitted
B3, not either prior f45/f23 experimental compiler. The predecessor #1585
preserves both earlier mixed results. This explicitly authored candidate
changes just f31 (decimal) of 126 functions; all original default sources
re-render exactly and no frozen module author or derivation is altered.

The old loop uses two checked byte loads for admission and one for the accepted
digit. The new loop reads only at pos<n, caches unsigned digit byte-48, and
checks digit<10. Sentinel 10 handles end without any read. The accepted digit
loop uses the same first-digit capture, prior-error-preserving fail52
overflow predicate, wrapping value*10+digit, count and pos advancement; after
the loop exactly the same fail53 invalid/leading-zero predicate and u32
cursor store occur. Overflow does not cause early termination. Independent
pinned Z3 4.15.4 discharges 12 local arithmetic/error/location/advance/first
digit/termination obligations. Loop induction preserves the full tuple
(pos,value,count,first,error,location) at every accepted byte; original
source is immutable in the explicit byte ABI. No read at or past end;
no arbitrary invalid pointer or async mutation guarantee.

One exact lexical scan of the original selfhost input has 12,079 admitted
decimal digits across 3,489 tokens, and the exact resource input 23,511 digits
across 2,161 tokens. For accepted digits only, 24,158 and 47,022 repeated
byte reads are removed per scan respectively; these are structural lexical
opportunities, not measured native counts or speed. The independent lexical
counter preserves the original identifier and keyword shortcut rules.

Candidate source SHA b3ae7d3928777c487c2bb52868a69fdf890c4adf4423960e79e85924cdfdde99
actually compiled by original B3 to 627,592-byte image SHA
997be9999e956d569b25cd958285b85afb047573c84b6d3f43e2d08ea637fd03.
Actual exact old/new helper closures compiled by B3 and separately verified.
618 finite rows × four old/new VM/native calls = 2,472 calls, including every
one of 256 byte values at token start and after an accepted digit, values
near/over u64 maximum, leading zeros, prior nonzero error retention, start/end/
n=0 and high-u64 cursor, source tail at actual 1MiB capacity and six real
SIGILL short-result trap rows. Independent expected model and entire raw
output/workspace agree; observed error fields 284 zero, 295 fail53, 13 fail52,
26 preserved prior71. Complete 1MiB shared workspace readback on traps.
Seven actual full old/candidate compiler inputs exactly match full raw
output/workspace/status. Included exact original B3 output, 79,200-byte
resource object, bytesum, short NO_SPACE, malformed INVALID, explicit
leading-zero INVALID first53 and overflow INVALID first52 no-write.
Owner180+3 completed exit0 ECHILD. No new matching cold qualification.

## Balanced actual paired entry timing (mixed)

40 AB/BA pairs on seven exact verified workloads; fresh guarded buffers per
call, same actual admitted predecessor/candidate maps. Every measured
status/output/workspace byte matches prior verified result. Other candidate
timing sessions are not cross-run matched.

| Workload | Pairs | summed CPU original/candidate | CPU ratio | wall ratio | candidate faster CPU pairs |
|---|---:|---:|---:|---:|---:|
| Original selfhost | 8 | 5.61793s / 5.86472s | 1.04393 | 1.04504 | 3 |
| Exact resource | 8 | 1.64258s / 1.49477s | 0.91002 | 0.91821 | 7 |
| Bytesum | 8 | 0.01896s / 0.02237s | 1.17989 | 1.17773 | 2 |
| Resource short | 4 | 0.55817s / 0.64597s | 1.15729 | 1.16024 | 1 |
| Malformed | 4 | 0.000097s / 0.000099s | 1.01931 | 1.01526 | 1 |
| Leading zero invalid | 4 | 0.000542s / 0.000356s | 0.65667 | 0.65960 | 4 |
| Overflow invalid | 4 | 0.000353s / 0.001159s | 3.28648 | 3.21536 | 1 |

Resource-specific timing improves but dominant selfhost worsens and short
resource also worsens. Tiny cases have strong timing noise/outliers.
This does not establish a generally beneficial compiler or a cold-timeout
solution; structural reduction is proved but causal performance attribution
is not. Retain original baseline. No broad speed, default/installed/production
change, new owner or cold claim.

## Reproduction

On exact original source and admitted B3 (not prior experimental images):

```sh
python -B author_candidate.py --root EXACT_ROOT --output NEW_GENERATED \
  --explicit-f31-cached-digit
python -B prove_decimal.py NEW_PROOF.json
python -B count_decimal_source_tokens.py --root EXACT_ROOT --output NEW_COUNTS.json
python -I -S -B qualify_decimal.py --root EXACT_ROOT --compiler EXACT_B3 \
  --cold ORIGINAL_COLD_REPORT --generated NEW_GENERATED --output NEW_CORRECTNESS
python -I -S -B benchmark_decimal.py --root EXACT_ROOT --compiler EXACT_B3 \
  --cold ORIGINAL_COLD_REPORT --candidate NEW_CORRECTNESS/candidate/candidate-compiler.image.bin \
  --correctness NEW_CORRECTNESS/candidate/correctness.json \
  --qualification NEW_CORRECTNESS/qualification.json --output NEW_TIMING
```

Proof requires pinned Z3 4.15.4. Actual native objects are reproducible from
source; exact source, generated HIA, helper fixtures, proof/lexical counts,
raw-result identities and owned qualification receipts are retained.
Research only, DENY_ALL. No installed resource, runtime authority,
production or global refinement claim.
