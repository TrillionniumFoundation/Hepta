# Explicit v5 workspace compilation — development, compile only

This separate experiment accepts a caller-partitioned `hepta.hia.core-workspace.v1` document whose modules contain primitive Core v8. It composes the existing, fixed native HIA graph, frontend, object producer and linker. It does not modify the ordinary compiler or MCP input limits, select an installed producer, issue a cold qualification, or execute the resulting target.

## Current status

The generic four-module path has a new compile-only observation: ten calls to the four fixed HIA owners completed under the existing 20-second owner deadline, with cleanup and ECHILD confirmed. The parent bound all ten products to their exact guarded native outputs; the resulting target was not loaded or executed. The original fourteen protocol controls and eight publication-binding controls pass. This qualifies only the observed explicit input and source map, not ordinary MCP ingress, full cold startup, all inputs or retirement of the host implementation. The same generic input path also compiled 140 functions and 10,296 operations across four modules and correctly refused three actual graph/whole-Core negative cases. Exact identities, timings and the publication-gap reproduction are recorded in [OBSERVATIONS.md](OBSERVATIONS.md).

## Explicit input contract

The caller supplies module boundaries, visibility exports, typed-by-resolution imports and one public entry name. There is no automatic SCC partitioning or function renaming. Function names are globally unique, and an import alias must equal its original target symbol. The module graph must be acyclic between modules. Within a module, the existing complete Core admission and v5 producer determine which call/CFG forms are accepted.

The public function has exactly `(readbuf, mutbuf, mutbuf) -> u32` with `read, write, trap` effects. Its module exports exactly that entry. Other module exports grant import visibility and do not become additional executable ABI entries. Internal functions have one `u64` or `u32` result and at most one `readbuf` and two `mutbuf` formals. Primitive parameter/result slots use only `u64`, `usize`, `u32`, `u8`, `bool`, `readbuf` and `mutbuf`; nominal types and resource-return interfaces are outside this profile.

| Boundary | Unchanged bound |
| --- | ---: |
| Workspace JSON and graph-fact bytes | 8 MiB each |
| Linked objects / explicit modules | 64 |
| Global graph functions | 1,024 |
| Global graph imports / calls / visibility exports | 4,096 / 16,384 / 1,024 |
| Per-module function records, including typed imports | 128 |
| Per-module imports / visibility exports | 127 / 128 |
| Per-module blocks / operations | 1,536 / 8,192 |
| Per-function blocks / SSA names / parameter slots | 256 / 2,048 / 16 |
| Per-module conservative relocation upper bound | 12,000 |
| Frontend-produced packet / object image | 1 MiB each |
| Linker input / output / scratch | 8 MiB / 8 MiB / 16 MiB |
| Whole Core JSON nodes / nesting depth | Original Core limits, 262,144 / 64 |
| Frontend JSON node / depth policy | Original frontend limits, 1,048,576 / 128 |
| One complete pipeline | 20 s wall deadline, CPU 10 s, cleanup 3 s |
| Owned child address space / stack | 256 MiB / 8 MiB |

The structural checks are admission upper bounds, not a guarantee that every input within them compiles. Complete Core validation, HIA frontend node/packet bounds, operation/signature/resource policy, object/linker limits and the process budget still apply. No capacity is increased to turn a failure into success. The frontend uses its existing input-size-derived arena; the new owned-storage adapter permits that existing arena and the existing linker scratch without changing the old 1 MiB adapters.

## Actual phase order

1. Capture bounded immutable workspace bytes and transport graph facts.
2. Execute the selected HIA graph owner using fresh guarded storage.
3. Bind its actual header, dependency permutation, every original import and call target, visibility and public entry to the captured workspace. A supplied graph-result byte string alone is not native-execution evidence.
4. Verify the complete resolved Core containing every original function body before constructing any per-module wire input.
5. Follow the actual native graph order. For each module, derive exact import signatures from its admitted original targets, execute the HIA frontend, compare its actual packet with the independent host framing/rendering, then execute the HIA object producer.
6. Execute the HIA linker with those exact objects. Bind its resulting ABI descriptor and public wrapper to the retained entry object/symbol.
7. After the dedicated process owner confirms leader reaping, ECHILD, complete cleanup, no remaining children and no errors, reconcile the new guarded files and their original physical identities. Independently reconstruct the admitted workspace plan, require every retained graph result, frontend packet, object and linked payload to equal its own actual output prefix, and bind every next-stage input to the preceding product. Check that the object/linker tails remain untouched and retain the ABI/object checks. Publish a `COMPILE_ONLY_PASS` report only for the fully completed path.

Host framing and whole-Core checking remain part of the implementation. The host comparison constructs source assembly and transport bytes; it does not emit target machine code or replace a rejected native producer. The linked target is stored as `compiled.linked`, `compiled.elf` and `compiled.abi`. It is neither mapped executable nor called. Its ELF OS entry remains the existing deliberate trap.

## Selecting the four original compiler owners

`owner_selection.py` accepts one exact complete archive:

- Filename: `Hepta_Compiler_V5_Full_Backend_Reproduction_R2_20261217.zip`
- Size: 13,235,503 bytes.
- SHA-256: `d543527385a6eb7c66ef46402e6826d289157cebd528918933df6a2990337123`.
- Inventory: 195 unique ZIP members with complete CRC validation.

It validates the original R2 report, process owner, full-width results and actual guarded outputs, then copies only a closed set of twelve source/image/evidence members into a fresh private directory. It checks that each selected image's HIA source still matches the repository source. These copies preserve historical bytes and observation identity; they do not restore the former file, process or inode custody. The original 24-call reproduction, full compiler and all-input refinement claims are not expanded.

Only those four exact owner images may be loaded by `OwnedFlatCompiler`. It accepts no arbitrary submitted executable or native pointer. New source, output and workspace backing ranges are checked disjoint, and their logical lengths are passed unchanged using the existing six-argument owner ABI. Full RAX must be a zero-extended u32. Source, RX bytes, guards, whole output/workspace hashes and pre-entry request data are retained for every completed call. A trap or timeout leaves pending evidence and a HOLD; no missing stage is inferred complete.

## Source and process boundary

The observer freezes the current Python files under `hepta/`, `tools/`, v4, v5 and this new experiment, together with the four HIA owner sources. The exact source-map bytes are included in the owned request and rechecked by child and parent. Existing repository namespace admission runs before experiment imports; relevant loaded module origins are checked against that source map. Ambient native selectors and helper scopes are refused.

The interpreter, standard library, OS, loader and trusted repository import environment remain in the trusted computing base. File/source checks do not attest arbitrary previously executed Python bytes, defeat a malicious same-UID process, or prove native memory refinement. No new installation, agent, lease or target-execution authority is issued here.

The twelve copied owner files, source map and input are immutable inputs. All writable native regions are newly created private files. Parent inspection starts only after the original owner completion and cleanup conditions, with no additional deadline or retry. The `WORKSPACE_REJECTED` status records an ordinary admission refusal; unexpected exceptions, trapped calls, incomplete receipts and cleanup failures remain HOLD.

## Reproducible commands

Run pure protocol controls from a source checkout with its normal Python dependencies:

```sh
python -I -B experiments/hia_compiler_modules_v5_workspace/test_workspace_protocol.py
python -I -B experiments/hia_compiler_modules_v5_workspace/test_publication_binding.py
```

These controls construct explicitly synthetic graph results and output fixtures to test binding and refusal logic. Publication controls deliberately use a fake structural transport check: changing a product and updating its summary must still fail against the original output bytes. They do not load an HIA image, execute machine code, or qualify the pipeline.

On a Linux x86-64 host, invoke one explicit compile attempt in a new output directory outside the repository:

```sh
python -I -B experiments/hia_compiler_modules_v5_workspace/compile_workspace.py \
  --workspace /absolute/private/input-workspace.json \
  --entry begin \
  --owners-archive /absolute/private/Hepta_Compiler_V5_Full_Backend_Reproduction_R2_20261217.zip \
  --output /absolute/private/new-workspace-observation
```

The entry and partition are supplied by the caller. A successful process exit alone is insufficient: inspect `report.json`, the complete original owner receipt, child report and actual native observations. Existing output directories are never overwritten. Do not treat these example paths or commands as evidence that a run occurred.
