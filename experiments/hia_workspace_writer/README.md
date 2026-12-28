# Write modular Core workspaces in HIA

[The planner](../hia_native_partition/README.md) assigns every function
to a component and module. [The writer](writer.hepta) consumes that plan
and emits the complete canonical workspace. It preserves source order,
collects cross-module imports, derives the corresponding exports and
exports f0 from the final module. HIA writes the module names, interface
records, separators and all workspace framing.

The host still verifies assembly, provides canonical individual function
records in original order, transports segments, checks visibility and
body identity, and computes the separate audit facts. It also retains the
existing workspace validator and resource limits. The selected
[Word64 command](../hia_word64_consumers/run_word64_consumer.py)
independently reruns the original partitioner and requires equality of
both byte strings before starting the compiler owner. It fails on a
mismatch. Both executable paths must be supplied together. Selection
is explicit and has no effect on the default path.

## Stream contract

A frame starts with the full binary call graph and partition record.
Four little-endian u64 values give the output module, first function
rank, exclusive final rank and namespace length. A byte selects version
8 or 9. The lowercase ASCII namespace follows. Each subsequent item
is a u64 byte count and one previously verified function. Each input
is bounded at 900,000 bytes. The command has a 1 MiB output region.
At most 128 definitions plus typed imports are permitted per module.
The remaining capacity covers the fixed framing, up to 128 exports
and 127 imports, each with a namespace at most 48 bytes long.

Every successful response starts with byte 1. The caller removes this
transport byte and concatenates the rest in module and rank order.
Empty segments can occur when no definition in a batch belongs to the
selected module. Only the concatenated workspace is submitted for
admission. Invalid framing returns status 2 with zero output. A frame
is never treated as a source or execution authorization.

## Evidence

Both the M3 executable compiler and the rebuilt Agent assembled the
same 71,259-byte writer and 64,014-byte planner. The
[62-source run](results.json) on
[135c62a](https://github.com/TrillionniumFoundation/Hepta/commit/135c62a1adedf3b6f5305546c867b4cdfa9aacbf)
emitted 256 segments totaling 20,580,952 workspace bytes. Each workspace,
plan and complete partition record matched the original digests.
The two largest workspaces required eight segments each. The
[synthetic controls](controls.json) exercised 16 combinations of shape,
chunk size and Core version with 646 segments. A separate valid frame
and 27 invalid inputs checked native status and byte counts. These
synthetic records test serialization without asserting Core validity.

The [four compiler trials](owners.json) used the f94386a compiler and
original G3 predecessors. They cover all four earlier single-module
refusals. Each used ten compiler calls and 25 bridge calls with the
original process owner. The linked and classic output digests reproduced
the [original package](../../docs/evidence/hia-native-f94386a/package.json).
An initial attempt imported a second copy of the workspace adapter. The
compiler's source inventory rejected it. The selected path now passes
the already captured protocol and binding directly. The original source
map remains enforced. These trials leave the target images unexecuted.

## Replay

Use a clean checkout of 135c62a for `ROOT` with the observers in a
separate directory. Retain the two producers from a private
[M3 replay](../hia_m3_agent/README.md). Use a fresh external folder.

```sh
python3 -IB experiments/hia_workspace_writer/audit.py
python3 -IB experiments/hia_workspace_writer/qualify.py --root "$ROOT" \
    --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --output "$FRESH"
python3 -IB experiments/hia_workspace_writer/controls.py --root "$ROOT" --writer "$FRESH/writer"
```

To run the compiler path, build the Word64 object and slot packer with
the driver directories used for this trial. Keep an unmodified f94386a
compiler checkout and its original G3 predecessor runs. Add both
`--native-planner "$FRESH/partition"` and `--native-writer "$FRESH/writer"`
to the [original Word64 command](../hia_word64_consumers/README.md).
If the archived source driver moves, rebuild the predecessors that
depend on its absolute location. Keep the original report digests.

[The package driver](package.py) repeats this for every role and
checks all three native products against the earlier package. It starts
no services. Give it the directories and digests from those builds.

```sh
python3 -IB experiments/hia_workspace_writer/package.py --root "$COMPILER" \
  --reference "$PWD/docs/evidence/hia-native-f94386a/package.json" \
  --baseline "$BASE" --baseline-sha256 "$BASE_SHA" \
  --generations "$G3" --generations-sha256 "$G3_SHA" \
  --object "$OBJECT" --object-sha256 "$OBJECT_SHA" \
  --slot-packer "$SLOT" --slot-packer-sha256 "$SLOT_SHA" \
  --planner "$FRESH/partition" --writer "$FRESH/writer" --output "$DEST" --jobs 3
```
