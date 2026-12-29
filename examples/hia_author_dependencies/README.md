# HIA author and bootstrap dependencies

This is a static supplement to `docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json`
and `docs/HIA_SELFHOST_CORE_SUPPORT.json`. The former owns the role-to-file
map. The latter owns the compiler's source inventory and trust declarations.
This report adds direct author entry points, selected bootstrap families,
three size checks and a byte comparison with the retained Runtime package.

## Reproduce or compare

The sample uses Hepta `c53a47f1727609d48b5a8464fc41dfc03d2b9bc7` and
hepta-runtime `48532f57f92e9ea1b30174df2f2efdd168a1ee92`. Run from a
Hepta checkout containing these scripts. Point the two arguments to the
source checkouts being compared. The script uses the standard library and
`git rev-parse HEAD` in Runtime. All project code is read as data. It makes
no writes. Without a comparison option it prints a new JSON report.

```sh
probe=examples/hia_author_dependencies
python -I -B "$probe/report.py" --hepta . --runtime ../hepta-runtime \
  --check "$probe/evidence.json"
python -I -B "$probe/report.py" --hepta . --runtime ../hepta-runtime \
  --since "$probe/evidence.json"
```

`--check` requires byte-identical report output. `--since` lists changed
keys by section and returns `{}` when nothing differs. A changed package
member fails its own manifest check first. Use an internally consistent
source package for comparisons. No generator is run to update a declaration.
Runtime's Git commit identifies the reference checkout. The script checks
on-disk package members against their declared sizes, digests and modes.
It does not authenticate the Git tree or replace the qualification tools.

## What still needs a host

| Operation | Present HIA implementation | Remaining dependency in this route |
| --- | --- | --- |
| Author the MCP package | All 62 canonical assembly files and one HTTP supplement are checked in | `tools/hia_mcp_author_closure.py` invokes Python generators and renderers for every source. No HIA replacement is selected for this authoring step. |
| Build syscall templates | HIA packers emit headers, copy assembled adapter bytes and bind the selected components | The service, bridge, audit and source-builder packer authors need GNU `as`, `nm`, `objcopy` and `objdump`. Linux syscall adapters remain assembly. |
| Bootstrap compiler | `selfhost.hepta` scans its own assembly, performs semantic checks and emits bounded x86-64 code | `generate_hia_selfhost.py` authors the source. Ordinary `build_seed` in `tools/qualify_hia_selfhost.py` uses Python assembly, machine emission and GNU ld. The B1–B3 stages consume the checked assembly through a supervised loader. |
| Rebuild an existing source kit | `source_build_bootstrap.hepta` constructs the frames. The selected HIA compiler and packer rebuild the policy, compiler and packer from their checked sources. | `tools/build_hia_source_build.py` requires matching cold evidence and separate executable pins for the native bootstrap. Python still admits, transports, reads back and publishes. This route does not recreate the Python authors. |
| Convert source representations | `assembly_core_frontend`, `assembly_renderer` and `core_json_frontend` implement bounded syntax or representation conversions | The MCP authoring route still uses `hepta.hia_agent_assembly.render_assembly`. The HIA renderer takes Core input. It does not lower the Python author AST or synthesize catalog policy. |
| Lower Core and emit bytes | Core lowering, emitter, byte wrapper, machine object and execution observation have 67 HIA units and five HIA literal pools | The five `tools/generate_hia_*` unit authors consume Python policy and IR modules. Hosted selection and continuation handling remain separately scoped. |
| Compile A64 scalar code | The directly maintained `arm64_scalar_lowering.hepta` assigns slots and emits instruction text. Other HIA sources include an A64 packet adapter and object writer. | The builder still needs a matching cold compiler. This lowerer is an explicit exception to generated source authorship. See `docs/HIA_ARM64_NATIVE_SCALAR_LOWERING.md`. |
| Qualify MCP sources | The programs contain service state machines, bridge transactions and replay, audit retention and recovery, JSON, schema and catalog operations | `tools/qualify_hia_mcp_author_closure.py` replays Python authors, compares complete source bytes and round-trips Core. Its report explicitly sets `native_target_entries` to zero. |

The inventory finds 215 Python generator files and 342 assembly files under
`examples/hia_bootstrap`, including subdirectories. All 215 generators and
311 of these assembly files are in the selfhost source contract. The 31
others are listed as a membership difference only. The direct author
analysis covers 63 MCP outputs, 32 selected single-file bootstrap and
backend outputs, and the five unit families above. It does not infer the
author of every assembly file from a similar filename.

## Exact scope of the comparison

* `mcp` and `bootstrap` keys are basenames under `examples/hia_bootstrap`
  with `.hepta` omitted. The MCP contract maps 64 roles to 62 sources.
  Canonicalization and streaming SHA are each shared by service and bridge.
  HTTP is separate. The 220 members include 152 Python files, 63 HIA files,
  three assembly templates and two JSON data files.
* Each `author` list names direct Python functions. Their files are hashed
  together in `direct_author_sha256`. The closure declares dynamic imports.
  The script checks the role roster, component names and function existence
  with Python ASTs and encodes the special routes explicitly. Response
  schemas use `profile="response"`, HTTP uses `allow_line_bom=False` and
  private JSON uses `wire_spans=True`. The bridge also applies its JSON
  duplicate-key policy. Direct fingerprints omit transitive imports.
  Consult the full source contracts before deciding which work to rebuild.
* The structural check counts canonical `fn`, `block` and indented operation
  lines after removing one terminator per block. It compares those totals
  against `tools/hia_selfhost_limits.py`. Only the MCP response schema and
  input diagnostic exceed these particular limits. Fitting all three gives
  no guarantee of type, effect, ABI, resource or native acceptance.
  The current selfhost source uses 126 of 128 functions, 1,520 of 1,536
  blocks and 8,057 of 8,192 operations.
* Runtime's `hia/native/public_hia_service_current_sources.json` retains an
  earlier Hepta package. All 221 files match that binding. The inner
  contract accounts for 217 members, plus the inner contract itself and
  three Runtime adapters. Against current Hepta, 199 members match, 18 differ
  and three are new. The role map is equal. Three HIA outputs differ.
* The frozen sealed-configuration generator binds six direct inputs.
  Its catalog and service bootstrap pins differ from current Hepta.
  The two service bootstrap files have the same length and structure.
  Replacing only the eight little-endian words holding the original catalog
  digest with the corresponding current words makes their bytes identical.
  The comparison is in memory. A change to the Runtime selection still
  requires a separately reviewed adapter and its own qualification.
