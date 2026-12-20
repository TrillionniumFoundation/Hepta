# Call entry events and complete caller-before prefixes

This bridge relates the complete `before` State in the existing call-resource
`Bound` witness to the original action prefix at that call's entry event.
It retains the event, anchor, action and returned-call tables and every
preceding proof. It adds no tick, physical action, trusted axiom or execution
authority.

## The finite relation

`formal/selected/HiaObservedCallEntries.lean` defines `Located` over the
original event and anchor lists. At the selected event index there must be
a call operation. The next event must be a callee entry with exactly this
returned `Call.site.frame`, and that entry must precede this call's return
event. Every anchor before `cut` must precede the call event; every anchor
from `cut` onward must be at or after it. This is a partition of the entire
original anchor list, not a Python assertion that a chosen cut is suitable.

`Entry` requires that location check, a cut within the original action list,
and that every forwarded return action of this call occurs at or after the
cut. It then quantifies one accepted layout, one complete before State and
the original input/output name maps. The same witnesses must satisfy:

1. The existing `Reflected` contract relation for this call's arguments,
   results and return contracts.
2. The existing `Bound` relation for those arguments/results and the call's
   complete after State.
3. An original `Walk` from the initial State through `actions.take cut` to
   that exact before State, including heap bytes as well as capabilities.

`entry_before_endpoint` combines an `Entry` with the existing `Endpoint`
for the same call. The cut is strictly before the return endpoint because
the endpoint is one past this call's final forwarding action. The existing
endpoint theorem continues to identify the complete after State with the
original return prefix. Neither side introduces a new simulated action.

`AllEntries` retains every original call, including all repeated loop
instances. Empty call lists remain valid. The finite conclusion
`observed_bound_call_entries` covers the four original observations in each
complete proof. A State may recur at more than one call; reachability alone
therefore does not establish entry identity. The event, callee-frame and
anchor-partition checks distinguish those calls.

## Checked composition and source size

The existing returned-loan bridge already proves the original full-list
prefix at each forwarding action and retains the short action segment
between consecutive forwarding boundaries. The entry producer chooses
this call's first forwarding action and the preceding segment boundary.
It unfolds only the original action definitions between the entry cut and
that forwarding action, and checks their equality to the corresponding
suffix of the retained segment. The original `prefix_of_append_take`
theorem then yields the exact entry prefix. Every original action definition
and preceding prefix proof remains present and unchanged.

The generated `hia_entry` command syntax names each sample, call, event,
cut, first forwarding action and segment boundary explicitly. It emits
one ordinary constructor theorem per original call, using the original
`Reflected`, `Bound`, `Walk` and prefix theorems. The final finite theorem
composes those constructors against the complete original returned-call
list. Short `e0`–`e3` abbreviations retain the exact original State, events,
anchors and full action list. No macro discharges an obligation itself.
Every generated theorem uses the ordinary command elaborator and kernel,
with the original per-declaration resource limits.

Closed location and length decisions use Lean 4.19's `decide +kernel`.
That built-in tactic submits the ordinary decision proof to the same
kernel; it does not use native evaluation. Every anchor remains checked.
A local irreducibility hint prevents automatic expansion of `AllEntries`
during theorem composition; its checked constructors and `entry_nil`
retain the original recursive definition.

The whole previous proof remains an exact byte prefix of each new complete
proof. The final output, including the model, syntax and every call witness,
is checked against the original two-MiB bound. No proof splitting, omission
of calls, option increase or unchecked native decision procedure is used.

## Producer and qualification

`tools/hia_counted_call_entries.py` regenerates the preceding binding
manifest through the original chain. For each call it verifies the actual
caller event, child frame, next entry event, return event, caller snapshot
and original effect boundary. It compares the complete projected snapshot
with the existing physical prefix State, then emits the corresponding
kernel obligations using the original proof names. Manifest fields that
describe emitted obligations do not claim a kernel run; `kernel_checked`
remains false in this producer manifest. The qualification report records
the result of checking the complete proof separately.

The original counted-call gate appends this bridge after the complete old
proof and keeps all twelve observations, 63 calls and forwarding
constructions, 126 resource parameter slots, 126 resource return slots and
297 load/store events. All previous 43 kernel negative controls remain.
Five additional controls target this relation:

1. Change the call-entry event index while retaining the original tables.
2. Change the action cut while retaining the original prefix witness.
3. Change only the before heap. An earlier theorem proves that the same
   capability/name `Bound` still holds; the new whole-State Walk must fail.
4. Omit a call entry while retaining the complete returned-call list.
5. Give a later call an earlier call's entry event and reachable prefix.
   Their complete before States are equal. Earlier theorems prove that the
   borrowed prefix reaches that State and satisfies its own event partition
   and the later return-action bounds. The new call-frame correspondence
   must nevertheless fail.

Each control retains its entire positive proof as an exact byte prefix,
then submits a separate incorrect witness in a fresh namespace. The error
must occur inside that witness declaration. An earlier failure, parser
error or timeout does not qualify as rejection. The cross-call control
retains the full original `case_0` proof and all new positive entries,
while the other controls use an independently checked original one-cycle basis.
All complete positive observations remain mandatory. Six Python controls
check the original inventory, event identity, full heap State, complete
anchor partition, omission and regeneration of binding inputs.

The original 900-second overall gate, 60-second per-kernel limit, two-MiB
complete proof bound and one-MiB combined kernel output bound remain in
force. Source and toolchain identities are retained by the existing gate.

## Scope

These are finite relations over the emitted original observations, together
with the preceding trace alignment, accepted layouts, call validity,
bindings and endpoints. The generic theorems are conditional on their
stated premises. Source/event/snapshot extraction still runs in Python;
this is not a general proof of the observer, checker, evaluator or exporter.
In particular, the selected adjacent call/entry-event representation is
not a theorem about arbitrary native calls or asynchronous execution.

General checker, exporter, evaluator and native ABI refinement flags remain
false. This bridge does not add owned-resource, recursive or non-forwarding
call profiles. It does not connect the new obligations to an installed
ordinary `hia_verify` or Worker path by itself; those integrations require
their own candidate-bound inputs, proof-source/toolchain identity, original
job recovery and actual product qualification.
