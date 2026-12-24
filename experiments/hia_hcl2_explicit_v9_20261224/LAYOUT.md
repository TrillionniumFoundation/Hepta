# HCL2 private scratch layout repair (actual native regression)

The prior exact HCL2 producer inherits an old HCL1 module metadata interval
[1021888,1029312), which overlaps the existing scalar literal value/flag cache
[1022128,1040560). In particular, actual SSA slots 2 and 130 overlap the first
import/export record words. The native parser assigns compact slots in first
occurrence order: using a textual name `v130` alone does not reach slot130.
An initial diagnostic with a sparse textual name was therefore not a valid
collision witness; the corrected tests use every intervening real SSA definition.

Actual old HCL2 slot130 constant42 overwrites the record and refuses reason68,
input/output retained. Original HCL1 v8 separately reproduces the same refusal.
Two isolated old HCL2 valid-source cases (slot130 max-u64 constant and slot2
constant with a typed import) terminate the actual producer process exit134 before
return. Exact source/packet and pre-entry receipt hashes are recorded. No
post-return output or canary claim is possible for either abort.

The new **HCL2 implementation only** relocates the complete module metadata
interval to [1010448,1017872), the unused classic export/keyword workspace in
this exact reached author. The native source uses the original inline keyword
scanner, not classic export/keyword module initialization. Independently inspect
all original reached source expressions and exact AST substitution: seven
changed author functions, four address constants, no other code differences.
The literal optimization, source protocol, effect/ownership checks, all caps,
120 functions/1448 blocks/7646 operations remain unchanged. This new source
identity is separate from prior unqualified HCL2; old HCL1 itself is unchanged
in this experiment and must not be treated as repaired or accepted.

Actual fixed selected producer: all five test objects emitted with correct
complete symbol/relocation inventory. Non-overlapping slots match prior object
bytes exactly. Colliding slots preserve both literal values and independently
relocated metadata. Ten returned producer observations plus two actual isolated
old aborts, no target execution in this stage.

The independently verified transformed 201-function NDU response has exactly
one structural split of an original >256-block function, preserving all decisions
in its two bounded functions (see separate source/hosted oracle). The four exact
layout-fixed native producer calls accepted all four large ET_REL objects
207360/214648/159512/167040 bytes, 256 real external relocations in total. Complete
typed inventories match, input/output canaries and unused output unchanged. No
large linked response or cold/installed/ordinary authority is asserted by this
object stage.

## Reproduce the actual old failures and repaired object stage

```sh
python3 -B generate_layout_fix.py /absolute/Hepta
# Run each exact former failing fixture in a separate disposable process;
# save its stdout and exact exit receipt. The observed exit was 134 for both.
python3 -B qualify_layout_old_abort.py /absolute/Hepta /absolute/prior-producer-fixture max-export >old-max.log
# Record exit status immediately in old-max.exit.
python3 -B qualify_layout_old_abort.py /absolute/Hepta /absolute/prior-producer-fixture import >old-import.log
# Record exit status immediately in old-import.exit.
python3 -B qualify_layout.py /absolute/Hepta /absolute/prior-producer-fixture /absolute/new-layout-fixture old-max.log old-max.exit old-import.log old-import.exit
python3 -B qualify_full_packets_fixed.py /absolute/Hepta /absolute/new-layout-fixture /absolute/exact-split-packets /absolute/new-full-object-fixture
```

The exact split packet manifest SHA256 is
8ac78a3868bce0f9bbaeb1a736a239c4c129bfbf9642f4cf4ead616c130d1a78.
