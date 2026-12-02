# Slot public observations v4

This is a new, explicit finite observation contract. It does not certify the
old `original-v1` contract or discard its failing observations. The original
248 cases, all 7,574 derived cases, original observer source, original reader,
and original qualifier remain unchanged. Their raw evidence remains evidence
of their own contracts.

## Measurement boundary

V4 explicitly selects the existing `deferred-json-snapshots-v3` capture
revision. That revision guards only the two JSON snapshot measurements against
automatic cyclic collection and restores the previous collector state. It
does not change product calls, explicit collection, provider inputs, object
release, or exception handling. Its exact AST rewrite, source pin, two changed
snapshot expressions and two seal statements are checked independently.

The complete v3 raw observation records are mandatory. A separate public
stream omits precisely the process-wide return count at the original
`World.observe` explicit `gc.collect()` call. A frozen case must declare
`settings.collect = true`; its event must have the exact original event
position, phase `explicit-gc`, name `observer.gc.end`, and the sole value key
`collected`. That value must be a nonnegative integer, excluding booleans.
Its value must equal the actual builtin callback's collected plus
uncollectable counts. The collector begin/end events remain in place. No
other key, value, event, lifetime, finalizer, exception, or ordering is removed.

The witness observes actual `gc.callbacks` notifications at the exact frozen
`World.observe` code object and unique explicit collection source line. It
records start/stop pairs for the input-declared case IDs in order. It neither
calls nor replaces `gc.collect`, changes collector settings, nor clears
another callback. Missing, extra, incomplete, reordered, or synthetic callback
events reject the observation. The builtin, original method code, prior
callbacks and collector configuration must remain intact.

## Complete gate and custody

Both original groups run twice in independent processes before any candidate.
Original complete raw observations and traceback bytes must match. All 7,822
candidate public records are compared with the independent original, with
type-sensitive values and original collector event positions. Candidate
children never consume expected observations. All raw records, tracebacks,
progress, post-seal diagnostics, runtime/command/results, witness and public
streams are retained and bound. One final re-read covers the complete set
across every lane, together with source, input, product and expectation freezes.

The original budgets remain 180 seconds per original child, 1,800 seconds per
candidate child and for the full supervisor, and 5 seconds for cleanup. The
existing Source3 and Native6 method bodies remain unchanged; their complete
matrix helper explicitly selects this new qualifier. Native admission still
requires the actual declared manifest, matching source and mapped image; a VM
run cannot establish native or whole-stack qualification.

Every independent report includes both the full v3 raw differences and the
new public differences. A public PASS is labelled only as v4. It explicitly
sets `original_v1_qualified = false`, retains any raw-v3 HOLD, and leaves
`whole_stack_qualified = false`.

## Reason for the explicit revision

The original v1 full VM run on candidate `75bc834c9ccb52658e56fc8fa2872f0628ec348b`
finished within the original budget and failed. Seven derived cases differed
after measurement allocation: their consumer snapshots were identical. The
same seven inputs in isolated fresh processes produced identical complete
records for original Python, original loop-v8, unrolled-v8, prior word-v9 and
the candidate. Full-sequence original Python versus isolated original Python
itself differed in six cases. This exposed automatic collection during JSON
measurement rather than permitting those lifetime differences to be ignored.

The existing capture-v3 full run then compared every original field: all
7,574 derived cases matched; only three process-wide collector total leaves
differed in the 248 original cases. That diagnostic retained all nine original
v1 failures and all three v3 counter differences. It is not itself v4
qualification. V4 requires its own complete execution and actual collector
witness under the unchanged budget.
