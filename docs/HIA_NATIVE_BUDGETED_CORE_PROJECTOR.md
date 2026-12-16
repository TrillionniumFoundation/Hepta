# Native complete-Core budgeted module projection

This explicit candidate implements module selection, call/import/export
relationships, and complete request serialization in HIA. Its normal source
author is `tools/generate_hia_native_budgeted_core_projector.py`; the generated
program is `examples/hia_bootstrap/native_budgeted_core_projector.hepta`.
It reuses the frozen four-function serializer in
`tools/hia_native_budgeted_module_json.py`.

## Input and retained admission

The three-buffer entry takes one immutable JSON input, one output/scratch
buffer, and one private workspace. The input object has exactly these fields:

```json
{
  "schema": "hepta.hia.native-budgeted-core-projection.v1",
  "core": "the complete primitive hepta.hia.program.v9 object",
  "partition": {
    "schema": "hepta.hia.core-module-partition.v1",
    "scope": "whole-program",
    "root": null,
    "modules": [{"name": "module_name", "functions": ["f0"]}]
  },
  "public_entry": "f0"
}
```

The string shown for `core` is explanatory; the actual value is the complete
Core object. Every original function must occur exactly once in the explicit
partition. The native policy checks the original function inventory and
signatures, actual call targets and arities, function and module dependency
relations, and module capacities. It copies all selected function bodies;
it does not rebuild bodies from a host-generated selection.

The caller must still perform the retained complete Core admission, including
SSA, CFG, types, effects, and resource/borrow flow, before consuming the result
as a compilation request. This policy is not a replacement for those checks.
The existing complete-Core and budgeted body validators remain part of the
current implementation. A schema check, a complete partition, or matching
request bytes alone does not prove arbitrary program semantics.

The retained call domain permits the existing `f45` self-tail site with its
original signature and site shape. Other function recursion and mutually
dependent modules are rejected. Actual cross-module imports follow the
complete original Core function order. Exports follow each module's definition
order, with the public root appended when needed. The public root has the
original `readbuf, mutbuf, mutbuf -> u32` signature.

## Capacities and storage

The original module limits remain unchanged: at most 128 definitions plus
imports, 1,536 blocks, and 8,192 ordinary operations in each module. An
individual function retains its 256-block and 16-argument/edge-parameter
limits. The complete input permits up to 1,024 functions, 64 modules,
16,384 actual call records, 1,048,576 JSON nodes, and JSON depth 128. The
retained full Core admission separately enforces value/SSA and operation
semantics.

The private workspace allocation is 75,874,440 bytes, inherited from the
existing workspace JSON transport allocation. Decoder nodes retain their
56-byte representation. After decoding, the private module tables begin at
the next aligned address beyond the actual decoded arena; they require
569,984 bytes. The entry verifies the complete extent before writing them.

The output allocation is 16 MiB because the unchanged JSON decoder also uses
that region as temporary key storage. The final append operation and packet
limit are **8 MiB in total**, including every header and module length. The
larger allocation does not raise the result limit.

## Output

The program returns a complete `HIANBP01` packet. Its first 32 bytes are four
little-endian u64 values: magic, version 1, module count, and public module
index. Each module then contributes one u64 length followed by the complete
canonical `hepta.hia.bp-json.v1` request. The request contains the full
original function bodies and exact borrowed/scalar import signatures.

`hepta.hia_native_budgeted_projection_wire.decode_native_budgeted_projection_wire`
checks the byte framing and returns the individual immutable request bytes.
It consumes the packet exactly and selects `elf` for the declared public
module and `flat` for the others. That transport does not parse Core JSON,
choose functions, infer imports, or perform semantic admission. The wire
format and its bounds are documented in `HIA_NATIVE_BUDGETED_PROJECTION_WIRE.md`.

## Evidence and open work

The normal source author generate/check and portable complete admission have
produced a 64-function, 1,031-block, 4,106-operation projector. The source
model compares the actual 8,724-operation compiler and 8,262-operation
capacity program against their already admitted module requests, all bytes
included. The model executes the generated policy/serialization function
bodies with a host JSON-to-arena and primitive-memory oracle; it is explicitly
not HIA VM or machine-code execution.

Normal native construction, execution on those complete inputs, same-source
production binding, and full cold qualification are separate observations.
The candidate does not change any default selector, old monolithic 8,192-op
input limit, module capacity, deadline, or release qualification. A later
HIA-native admission/orchestration stage must consume its own real production
artifacts before the remaining host admission and build coordination can be
described as closed.
