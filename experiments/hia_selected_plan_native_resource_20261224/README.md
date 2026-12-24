# Explicit native HIA scalar source resource candidate

The exact 8,559-byte selected source-plan descriptor from #1492 is encoded
as an independent closed primitive v8 HIA source module. It has explicit
three public scalar entrypoints: byte length, word count, and bounded
u64 word query. Nine private scalar groups select exact little-endian
64-bit literal words. There are no memory/foreign/owner inputs, effects,
runtime user-supplied code, host callbacks, allocator, write effect or
new MCP authority.

Source has 12 functions, 30 blocks and 4,319 operations, within the declared
aggregate native compiler limits. This is a source design bound, not
proof that the matching native selfhost compiler has accepted this input.
The generated source SHA256 is
c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143,
canonical Core SHA256 18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02.
The original checked JSON descriptor SHA256 is
985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8.

Independent source-structure checker proves the exact 1,070 indexed word
literals and disjoint full u64 interval partition: valid [0,1070) and invalid
[1070,2^64) returning zero. Actual legal source word/partition/invalid-result
mutants rejected by the independent checker. This is exact source-level
semantic evidence under the defined unsigned select/call/Core semantics,
not whole machine ISA proof.

Actual direct x64 hosted emitter and original stock Core reference VM:
26 sampled VM calls in final bounded reproduction, plus a separate full stock Core VM run of all 1,077 queries; both runs also completed 1,077 actual linked native calls covering all 1,070
valid words, 5 representative out-of-range values and both length queries;
the complete recovered 8,559 bytes were byte-identical. Actual three
public loaded symbol spans rechecked. Native object SHA256
4d989c11ca97307ad322275643a558c1c9823725264888fc453969c2efb60e92.
The actual all-byte native run is not a self-host compiler, installed MCP
resource or production activation. The two actual reports distinguish the full VM run from the final sampled VM reproduction. Source gate checks exact generator output.

Reproduce from the exact source-tree fixture:

```sh
python3 -B generate_segmented_native_resource.py /abs/Core/docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json selected_plan_native_resource_segmented.hepta --check
python3 -B check_source_resource_shape.py /abs/Core /abs/Core/docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json selected_plan_native_resource_segmented.hepta /abs/new-shape.json
python3 -B probe_native_resource_bounded.py /abs/Core selected_plan_native_resource_segmented.hepta /abs/Core/docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json /abs/new-actual
python3 -B probe_native_resource_full.py /abs/Core selected_plan_native_resource_segmented.hepta /abs/Core/docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json /abs/new-full
```

Next gate is the original matched native selfhost compiler on this exact
explicit new input and actual native resource read, without host codegen
fallback. Native MCP resource registration remains separate.
