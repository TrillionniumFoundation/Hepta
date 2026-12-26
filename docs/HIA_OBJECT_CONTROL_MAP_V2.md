# Optional control-flow locations in x86 object files

`hepta.hia_program_native.emit_assembly_machine_with_map` accepts
`include_terminators=True` to return an
`hepta.hia.assembly-object-source-map.v2` document alongside its ordinary
`HIAProgramMachine`. Omitting the argument retains the v1 map and the existing
instruction-only behavior. The argument must be a boolean.

```python
from hepta.hia_program_native import (
    emit_assembly_machine_with_map,
    locate_assembly_object_instruction,
)

image, mapping = emit_assembly_machine_with_map(
    source,
    source_name="example.hia",
    machine_plan=checked_machine_plan,
    include_terminators=True,
)
location = locate_assembly_object_instruction(
    source,
    image.object_bytes,
    "/functions/0/blocks/0/term",
    source_name="example.hia",
    machine_plan=checked_machine_plan,
    include_terminators=True,
)
```

This is an explicit hosted API option. Existing Runtime tools and callers do
not silently select v2. The accepted target remains the existing x86-64 Linux
ELF object profile. Primitive HIA assembly retains its exact original and
canonical parser positions.

## What a terminator location records

A v2 map includes the existing operation nodes and one `kind: terminator` node
for each Core block. The structural path ends in `/term`. The source and
canonical spans come from the corresponding parser nodes. `ret`, `jump`,
`branch` and `trap` all receive ranges.

The observer surrounds the same renderer invocation that emits the object.
It records that function's actual block-label results and positions, operation
calls, trap label, and emitted bytes. Operations must cover the block prefix
contiguously. The remaining bytes up to the next emitted block, or the actual
trap stub for the final block, form that block's terminator range. An empty
operation list is supported. A zero-byte operation such as `loan.end` remains
`status: no_code`; it receives no location and does not consume the following
terminator's range.

Function and block order may differ from source order under an explicit checked
machine plan. Nodes retain their source paths. `emission_order` records their
actual byte order. `operation_count` and `terminator_count` give the separate
inventories, and `terminator_inventory_complete` records successful observation
of every admitted Core block.

The observer checks the recorded function bytes, block boundaries, and each
operation's original path-to-range binding again at finalization. Existing
rel32-slot checks and actual ELF section/relocation
checks still apply. Each nonempty node names a `.text` section interval and an
interval in the produced ELF file, both with exclusive ends, plus the digest
of the final bytes. Object-location queries re-emit and compare the complete
supplied object before returning a range.

## Scope of the result

The opt-in path observes the existing reference or explicitly selected native
Core lowering owner. It changes no lowering method, instruction selection,
machine-plan decision, Core ABI or object bytes. Each observer belongs to its
own emitter, including nested and concurrent invocations.

Prologues, alignment padding, ABI wrappers, trap stubs and individual
non-instruction tokens remain outside these source ranges. A terminator may
contain several machine instructions, including edge-argument moves and
branch fixups. The map describes that emitted range; it does not establish a
machine-level semantic refinement theorem.

The object can still contain unresolved relocations. Shared-library offsets,
virtual addresses and loaded addresses require separate observations of those
transformations. Composite and module origin reconstruction remain unsupported
by this API. Accordingly `all_machine_bytes_mapped`, `relocations_resolved`,
`mapping_grants_admission` and `backend_refinement_proved` remain false.

## Verification

The original v1 suite remains `tests.test_hia_machine_source_map`. The additional
`tests.test_hia_machine_control_source_map` suite covers all four terminators,
blocks without operations, actual parser and ELF positions, reordered functions
and blocks, final rel32 operands, zero-byte loan termination, exact-object
queries, altered observations, concurrent and nested emitters, and observer
cleanup after failure.

The native-owner test requires an explicit source-bound
`HEPTA_HIA_CORE_LOWERING_DEVELOPMENT_MANIFEST`. It prevents entry to the retained
reference `_Function` methods while checking the selected native owner's
render, operation and block-label invocations. A skipped native-owner test does
not establish native-path coverage. Execution receipts must state the exact
source, manifest, commands and results separately from this API description.
