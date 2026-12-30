# Shared calls and expanded records in the HIA x86-64 experiment

[The replay](check.py) checks 34 named Lean theorems, 81 finite VM
comparisons and six counterexamples to changed rules. The
[record](result.json) lists the exact modules and theorem names.
The proofs concern the extracted guard expressions, a model of how the
checker combines them and the stated layouts. Full HIA and machine-code
refinement remain open.

## What the checker proves

[HiaSharedCalls.lean](HiaSharedCalls.lean) folds the current argument
against all prior slots in reverse order. This models the active loan
pass after signature discovery. Each pair uses the actual tags, formal
tags and roots. An independent check handles type compatibility and
the call arity. For every list accepted by this model, two positions
with the same resource root have read-only formals and neither actual
is an owner. A writable formal requires a mutable actual and is unique
among resources on its root. Through 16 slots, arbitrary mixtures of
reads and mutable views may repeat when all formals are read-only.
Repeated resource names on CFG edges still fail the separate edge rule.

For the existing view-only domain, `certify_iff` proves an executable
certificate equivalent to `HiaCapabilityCalls.Ready` and a length bound
of 16. In particular the forward proof derives the alias clause by
induction over the argument scan. It first checks distinct formal names,
view kinds, actual membership and absence of live children against the
supplied frame. Kinds 2 and 3 map to HIA tags 6 and 7. These checks
do not prove how a real frame, root table or child relationship was built.

[HiaSharedLayout.lean](HiaSharedLayout.lean) derives width bounds from
the per-position rejection tests. Signatures, entry blocks and call
arguments remain limited to 16. Only integers and booleans qualify
for the extra non-entry slots. Five internal results fit. The proofs
cover byte offsets, disjoint intervals and preservation under a
bounded byte update. Representative ranges use exclusive ends.

| Storage | Ranges, in bytes |
|---|---|
| 320-byte block record | 25 pairs of 32-bit name and type fields in [32,232), successors in [288,304), relationship bytes in [304,320) |
| 320-byte function record | Parameters in [48,176), results in [192,232), entry at [264,272), origins in [272,312) |
| Scratch | 25 argument words in [569344,569544), five output pairs in [3001408,3001488), return consumes in [3001536,3001576) |
| Frame bottom | Edge staging up to [0,400) or call staging up to [0,256). They reuse the same space at different times. |
| Call results | Five results use [480,560). Up to four use a prefix of [512,576). |
| SSA and saved fields | SSA slots start at 576 or higher and end before the final 16 bytes. |

The model uses the maximum declared SSA index `h < 4096`, `v ≤ h`
for each slot, and the profile's record-count bounds. The displacement
lemma checks low-32-bit recovery for negative byte offsets in frames up
to 66,128 bytes. Stack availability, initialization, register effects,
caller validity, other workspace regions and the lifetime of reused
space require separate arguments.

## Binding to the implementation

1. The replay checks fixed inputs and invokes [author.py](../hia_x64_additional/author.py)
   on the trusted baseline. It captures the output of `outputs` in memory
   and requires the emitted assembly to equal the complete supplied
   `shared.hepta` byte for byte. The assembly SHA-256 is
   `3f137dee15c36a999e1f3815a4a79acb75e882f7265cf393f292d9797e74188f`.
   The named profile SHA-256 is
   `074d5741f3efda21bc0731a9884ac9b16bd14a514a948ae20497dd51e1953059`.
2. [The extractor](extract.py) translates selected predicates and
   address expressions in that profile's AST. Lookup results become
   explicit parameters. Stack addresses are rebased to the frame bottom.
   [HiaExtracted.lean](HiaExtracted.lean) must be byte-identical to the
   extraction. Its numeric comments refer to the named intermediate
   text. The report records the corresponding `fN` slices in the
   assembly by authoring order and digest.
3. [The finite comparison](samples.py) assembles the fixed text into
   checked Core and calls four internal functions in the Python VM.
   Lean checks 40 pair outcomes of `loan_call` using synthetic active
   tables, four arity tests, 32 tag queries and five frame sizes.
   The helper in isolation does not include the separate type check.
   Six additional Lean examples detect changed predicates or offsets.
   Alterations exist only in the extraction test. No native image runs.
4. Fresh Lean builds use trust level zero and reject warnings, admitted
   proofs and new axioms. Each named theorem's dependency report must
   stay within the standard `propext`, `Classical.choice` and `Quot.sound`.
   The Python extractor, data projection, reference VM, trusted source
   tree and Lean distribution remain in the trust boundary. The exercise
   does not verify every loop iteration of the HIA implementation,
   discovery-pass reachability or lowering from the named intermediate.

## Replay

Use the trusted baseline `13127fddfeb53bae9c595f2df8f5b1cc92237fd9`
as `ROOT`, the installation from [the additional profile](../hia_x64_additional/README.md)
as `CURRENT` and the repository's pinned Lean 4.19 Linux x86-64 checker
as `LEAN`. Set `PYTHON` to the project interpreter. Supply
`--additional DIR` if `hia_x64_additional` is outside the sibling directory.

~~~sh
set -eu
D=experiments/hia_shared_profile_lean
"$PYTHON" -IB "$D/check.py" "$ROOT" "$CURRENT/shared.hepta" "$LEAN" > replay.json
cmp replay.json "$D/result.json"
~~~

All Lean products are temporary. The report is deterministic in the
pinned toolchain and contains no installation paths.
