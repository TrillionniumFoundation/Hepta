# HIA partitioning of the MCP compiler sources

[partition.hepta](partition.hepta) is the native planner. It scans an
already admitted assembly program, extracts source ranges, instruction
counts and calls, and walks the complete call graph using an iterative
Tarjan algorithm. Each strongly connected component stays together.
The order is deterministic by function rank. The uncalled entry comes
last. A greedy assignment uses the actual count of operations, keeping
one component for every remaining module. Multiplying the accumulated
weight by the number of remaining modules avoids rounded division.

The input is one byte for the requested module count followed by the
assembly. This explicit profile supports 2 to 64 modules and up to 256
contiguously numbered functions starting at f0. The output contains
three little-endian 64-bit words for function count, component count and
part count. Each function has five words for operation count, start,
exclusive end, component and module. A row-major byte call matrix follows.
Offsets refer to the original assembly. The workspace uses 128 KiB.

[The opt-in adapter](native_partition.py) first verifies the complete Core.
The planner supplies every grouping decision. The adapter checks every
body span, edge and operation count against the verified program, constructs
the module interfaces in source order, then uses the existing workspace
admission and partition binding. The scanner alone does not verify HIA
syntax or authorize execution. Python still handles Core verification,
serialization and the original workspace checks. No default compiler path
or source limit changes.

## Independent results

The [M3 compiler and rebuilt Agent](../hia_m3_agent/README.md) both
produced the same 64,014-byte executable. Using source commit
[c462f37](https://github.com/TrillionniumFoundation/Hepta/commit/c462f377d6c8da77b61e2f1ede73a70ddd1b59a4)
the planner handled 8,209,909 bytes in 62 inputs covering 64 roles,
2,112 functions and 2,104 components. All 62 four-module workspaces and
their complete partition records matched the Word64 reference byte for
byte, including four earlier single-module refusals. The [new hashes](records.json)
also matched the [original files](original.json) retained on a different
host from the [MCP build](../hia_mcp_native_rebuild/README.md). The
earlier build used the original adapter. Its outputs serve as a check
on these new inputs.

A separate set of graph fixtures covered 79 singleton-only graphs and
110 with multi-function cycles. Forty-three requests had insufficient
components and eleven further invalid requests were refused without
publishing bytes. These synthetic graphs exercise the planner directly,
outside the Core admission path.

## Reproduction

The two reviewed programs come from the native section of the M3 replay.
Use the measured checkout for `ROOT` and private paths outside that checkout.
The generator is a source authoring tool. The checked-in assembly is compiled
by each of the independent native producers.

```sh
python3 -IB experiments/hia_native_partition/qualify.py --root "$ROOT" \
  --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --output "$FRESH"
python3 -IB experiments/hia_native_partition/controls.py --root "$ROOT" --tool "$FRESH/partition"
python3 -IB experiments/hia_native_partition/audit.py
```

For a private comparison retain the original build and provide its own
independently recorded digest.

```sh
python3 -IB experiments/hia_native_partition/compare.py --build "$MCP_BUILD" \
  --build-sha256 "$BUILD_SHA" --records "$FRESH/records.json"
```
