# Native release metadata sources

The release owner captures three primary HIA programs from its admitted current
Core source view. Each program is compiled by the selected selfhost compiler and
packed through the source builder's explicit three-role ABI. The source view
must include these files before starting the owner:

| Program | Current source | Native request |
| --- | --- | --- |
| Member plan and packer reuse | `examples/hia_bootstrap/source_release_member_plan.hepta` | Complete member TSV, then the returned `HIARLST1` plan |
| Stage framing and member checks | `examples/hia_bootstrap/source_release_stage_plan.hepta` | `HIASTF01` or `HIASTC01`; explicit text plans use `HIASTG01` |
| Compiler manifest | `examples/hia_bootstrap/source_compiler_manifest.hepta` | `HIACMF01` and nine length-delimited inputs |

These files are maintained as primary HIA. They have no required Python source
renderer and are selected from the same current Core tree as the rest of the
release. Their language headers remain explicit: the member and manifest
programs use v9; the stage program uses its verified v8 Core subset. New
convenience syntax does not change their canonical Core semantics.

## Construction and calls

The three source-builder roles are `source_build_policy.hepta`,
`selfhost.hepta`, and `source_build_packer.hepta`. For each program, select its
primary source as the policy and the admitted selfhost as the compiler. Member
and stage planners use the current source-build packer as their third object.
The compiler-manifest program uses `core_json_cli_packer.hepta` as its third
object, because the program independently rebuilds the selected JSON compiler
executable. The enclosing executable is still emitted by the source builder's
existing pack operation.

All three executables take the explicit `build` argument and read one complete
request from stdin. A refused request returns a nonzero status with no stdout.
Input extents, aliases, counts, and required resource categories are part of the
native protocol.

## Member order and reuse

The first line of the member table is `members<TAB>count<LF>`. Every subsequent
line names a release member, its packer source, and ordered `alias=source`
inputs. The `HIARLST1` response preserves the table's member and source order.
Submitting that complete response produces `HIARUSE1` with one index per
member: the first preceding use of the same packer. A consumer must check that
the index refers to that packer and is never a future member.

The current selected member table is generated from the declared release
members. Its actual bytes and origin are admitted before invocation. Missing
rows, duplicate members or aliases, traversal paths, truncated records, and
trailing data are refused.

## Framing, source bindings, and text plans

`HIASTF01` selects a stage, operation, ordinal, and ordered pieces. The program
constructs the thirty existing constructor, helper, Store, Read, ownership,
SQLite, and migration wire operations. The caller supplies complete explicit
inputs; the program does not infer effects or source identities from context.

`HIASTC01` checks the relevant ELF envelope, application placement, adapter
binding, relocation instructions, and entrypoint relationships. The source-bound
adapter declaration is read from the packer program and checked against the
captured adapter source and actual linked bytes. The host-side comparison uses
the shared `tools/hia_native_adapter_binding.py` implementation.

The optional `HIASTG01` text-plan protocol has its own limits: at most sixteen
stages and 128 outputs. Every stage requires compile, kit, output, and framing
records. Dependencies must identify an earlier declared producer, or an
explicit base input. The current source-view producer DAG is a separate
declaration; its stage count does not alter this text-plan protocol.

## Compiler manifest binding

The `HIACMF01` header contains the lengths of these nine ordered inputs:

1. The admitted cold report.
2. The actual selfhost compiler image.
3. The selected `hia-core-json` executable.
4. Its JSON frontend image.
5. Its JSON CLI packer image.
6. The current support contract.
7. The JSON CLI packer source.
8. The JSON frontend source.
9. The selfhost source.

The native program recompiles the three source images, rebuilds the executable,
and emits the complete compiler-manifest JSON. Qualification compares those
bytes against the manifest emitted by the current ordinary Core JSON builder,
including the actual cold report and source identities. Changed images,
changed compiler sources, inconsistent extents, and trailing data are refused.

## Verification and release integration

`tests/test_hia_release_metadata_primary.py` always parses and verifies the
three primary sources. Its native controls use an explicitly pinned component
context and retain every request, stdout, and stderr. They cover the complete
selected member table and reuse schedule, all thirty framing operations,
adapter and entrypoint mutations, complete text-plan categories, and the actual
current compiler manifest.

The current cold contract includes the primary files and this test. The source
view also checks the release owner's complete capture requirements before an
installation attempt. Component results are bound to their selected compiler,
source bytes, tools, and original process-owner limits. Release qualification
requires the resulting same-version Core and Runtime combination to complete
installation, Worker execution, package verification, upgrade, and recovery.
