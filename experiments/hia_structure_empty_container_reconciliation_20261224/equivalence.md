# Exact equivalence argument for the empty-container scope discharge
The original _decode invokes _structure only on its own decoded graph or the
private detached snapshot of exact caller-owned dict/list inputs. No callback
from the caller owns the graph being traversed. The transformation does not
alter snapshot creation, strict input decoder, canonical selection, original
canonical output, internal detached decoding, verifier, any limit, or the
selected native intake/canonical path. The exact source AST outside _structure
is identical.

For any nonnegative built-in length C, 2 + max(0,C-1) equals 2 for C=0 and C+1
for C>0. The same byte-size arithmetic is performed at the same point before
key byte checks. The candidate retains exactly the original current-node
count, queued-node decrement, count and depth refusal, exact type check,
cycle probe, active insertion, child len, queued budget check, and queued
increment. For dictionaries it retains the original string key iteration and
byte accounting with identical original error order. All scalar paths and
string accounting unchanged.

For C>0 the candidate executes the same original child capture, pending
extension, depth increment and closing marker. For C=0 and a stable private
container, values has no members. Original pushes (current,depth,leaving),
extends by no values, increments depth, tests size, then next iteration
recognizes the private close marker, restores depth, removes current identity,
and continues. The candidate tests exactly the same size at the same logical
point, giving the same first rejection if over budget, or removes current
identity and continues without the intermediate marker. After discharge,
pending, active, count, queued, size, depth and string_sizes are pairwise
identical. A malformed active-repeat still rejects before reaching this path.
There is no depth check on an original close marker, so no depth check is
removed; the current-node bound already ran. Empty dictionaries have zero
keys, and shared empty containers seen in distinct scopes each still consume
their own node/bytes. Induction over original loop transitions, contracting
only the unobservable no-child close transition, establishes identical return
size or first rejection for stable private graphs, including cycles and
aliases. Mutable caller graphs retain exact original bounded capture; the
direct private helper is not newly exposed as an API. No external concurrent
mutation is treated as a supported _structure input.

The independent differential covers original function AST, exact original
module globals and explicit candidate, 24,180 structure checks across ten
budgets with malformed, cycles, aliases, empty/nonempty, surrogates, scalar
and queue/depth/byte boundary combinations. Actual _decode differential
includes default and separately matching-current HIA native selected decode
and canonicalization, exact per-case call order and result/errors. Original
unit tests remain unchanged. Instrumented shape readback is diagnostic only;
benchmark uses fresh isolated uninstrumented exact independent reference.
