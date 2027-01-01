# Core value-resolution diagnostic result v1

## Implemented scope

This explicit component records three original refusal branches in the retained whole-Core HIA algorithm:

| HIA reason | Original exception code | Message parameters |
| --- | --- | --- |
| VALUE_UNDEFINED | E_HIA_SSA | function, block, name |
| VALUE_NONLOCAL | E_HIA_SSA | function, block, name |
| VALUE_CONSUMED | E_HIA_RESOURCE | name |

The result preserves the complete original message, ordered location fields, and ordered related values. Instruction diagnostics retain every original operand, including duplicates. Terminator diagnostics do not invent an operation index or related-operand list.

The original declaration/export pass precedes body traversal. Within an instruction, operand value resolution still precedes opcode and local instruction contracts. Resource state, branch traversal, edge arguments, calls and returned-loan publication retain their original order. The host does not resolve values or call a verifier to select a different error.

All other Core refusals remain `UNPROJECTED_CORE_REFUSAL`. Their owner exception is `UnprojectedCoreRefusal`, with the real raw status and no fabricated language error tuple. Raw status zero is exposed as `core_status_accepted`; it provides no execute, adopt, default-backend, or transferable-proof authority.

The ordinary Python `_decode` and object-materialization contract remains separate. This image retains the existing integer-only Core wire decoder. The previously observed 1.0, 1e0, -0.0 and 1e999 refusal domain is unchanged. This component does not inherit the separate standalone instruction-contract experiment's full JSON-number domain, or remove the ordinary large-integer materialization boundary.

## Retained algorithm and compiler capacity

`tools/generate_hia_core_value_result.py` derives its program from the existing whole-Core author. Only two retained functions receive diagnostic annotations. `value()` records a reason immediately after the original refusal status write. `check_block()` records instruction or terminator context before the same original resolution. Removing only the new `vset` and `value_record` expression annotations reproduces every original retained function AST.

The original module has 76 functions, 1,442 blocks and 7,269 operations plus terminators. The new module has 81 functions, 1,477 blocks and 7,581 operations plus terminators. Its largest function has 217 blocks, its largest function parameter list has 7 entries, and its largest block parameter list has 15.

The existing limits remain 128 functions, 1,536 total blocks, 8,192 total operations plus terminators, 256 blocks per function, and 16 function/block parameters. This output layer fits them. It does not justify enlarging them to combine every future diagnostic module.

The generated HIA is 396,877 bytes, SHA256 `d67d0fd79d1811729e59c634ed308270a349fef9733672f5510c644e2c603b77`.

The entry guard includes the complete retained diagnostic allocation: the 8,192-byte table, eight bytes per bounded node, and the 160-byte retained trailer. These remain part of the required state alongside the value-result regions. A state one byte below that complete requirement returns the original ABI refusal before entering `core_admission`. This allocation correction changes only entry function `f0`; the other 80 complete HIA function bodies remain unchanged.

## Byte ABI and explicit owner

The three borrowed buffers contain immutable submitted bytes, owned scratch state, and owned decoded arena. Original Core scratch and arena budgets are retained. State appends a bounded related-span table, a 256-byte public result frame and 64 bytes of private traversal context. The result protocol is `hepta.hia.core-admission-result.v1`, scope 4.

Before rendering text, the owner validates version/scope, status/reason/disposition, same-call challenge and echo, input length, reserved fields, exact buffer sizes, the arena header and every selected span/table boundary. Function, block and value identifiers use the original admitted ASCII identifier domain. The host renders only HIA-selected spans.

The challenge is a same-call tag. The caller owns input, source, image, manifest, mapping and invocation binding. A packet is not a transferable proof.

`NativeCoreValueResult` requires the original six-argument ctypes ABI, and an entry address equal to its held image mapping. It checks readable, executable, nonwritable mapped bytes against the selected image hash before and after invocation. `CoreValueResultSelection` additionally retains and rereads the manifest, actual source/package resource and image snapshots before and in finally after the call. A returned diagnostic must match that same input and source/image. There is no new default or environment selector.

The thin `_invoke_native_entry` function lets the qualifier observe the real FFI call without replacing the admitted ctypes pointer. A successful group requires attempts before entry, completed returns and immutable-input checks to agree.

## Completed source/VM evidence

The original four-test source/VM run passed with no skips. It compared 32 frozen inputs through original and new HIA: one accepted identity, 18 fully projected refusals and 13 deliberately unprojected refusals. Every old/new raw status agreed. Every projected exception tuple agreed with the independent Python reference, including the exact message, ordered location and duplicate related values.

The run made 67 private VM invocations: 32 original, 32 new functional calls, one new real-frame baseline and two new short-scratch controls. Twenty-four mutations of real producer buffers were rejected. Maximum observed steps were 823,848 under the unchanged 3,000,000-step, 256 MiB heap and 256 call-depth guards. Native executions were zero.

The initial ENOSPC preparation failure is retained separately. The successful later storage-prepared run does not relabel it. Its complete original records, buffers, source identities and terminal receipt have their own Library archive and immutable hash.

Subsequent source-only owner controls passed six tests. Offline replay matched all 32 complete tuples and all 24 original mutations. No new VM or native image was invoked. The isolated-layout and exception-prefix fixture preparation failures are retained; neither changed the HIA author, generated HIA, original inputs or expected exceptions.

An executor reset later removed the temporary native harness. The consumer, generator, tests and generated HIA were restored byte for byte. The qualification parent, child and fixture metadata wrapper were explicitly reconstructed as a new version; the cases helper changed only the new wrapper pin. The original 32 inputs, expected reference tuples and recorded old HIA statuses were retained from the saved original archive. This new version has its own source-only gate. It does not inherit the lost harness's source identity or physical snapshots.

## Permanent finite native qualification

Run the committed entry only from a complete clean exact checkout:

```sh
python -B tools/qualify_hia_core_value_result.py \
  --expected-commit <full exact commit> \
  --output <fresh absolute directory outside the checkout>
```

The component, generator, tests, fixture and qualifier must all be committed current-tree members. The qualifier rejects promisor objects, partial-clone configuration, object alternates, dirty source and inherited manifest/Git overrides. Every tracked raw blob and Git owner-execute mode is checked with stable physical identity before and after execution. The current source contract must validate.

The build route is original build_seed, B1 seed-shared, B2 flat with byte-equal B1/B2, then compilation of the committed new HIA with B2. Existing compiler guards remain 20 seconds wall, 10 seconds CPU and the original resource limits. Original seed-linker identity/link limits remain 10/60 seconds with original cleanup.

The frozen plan contains two groups of 16 functional inputs and one protocol/custody group. Every functional input runs through both the real image and explicit Selection: 64 entries. The protocol group fixes 51 observations and 10 entries. The planned total is 74 native entries and 115 observations in three groups.

Each group retains 20 seconds wall, 10 seconds CPU, 256 MiB address space, 8 MiB stack, 16 MiB individual file, 32 descriptors and 3-second cleanup. No timeout retry or budget increase is permitted.

The protocol group covers four native full-buffer baselines, the original 24 mutations, accepted/unprojected/terminator field refusals, tag/flags/length binding refusals, short buffers, the distinct public over-byte ValueError and raw HIA BYTE_LIMIT behavior, wrong manifest identity, actual during-call drift of each selected file, retained original mapped bytes after those drifts, and four actual FFI identity/signature negatives.

Every complete functional tuple is retained in its own file. The parent compares it byte for byte with the frozen independent expected tuple and reconciles every input, result binding and control label. Diagnostics are not truncated. Original stdout/stderr, produced artifacts, observations and receipts are archived and verified.

No native PASS is inherited from the original source/VM run, program-structure component, or independent backend-support component. Native qualification requires a fresh complete clean published exact commit and its own original execution result.

## Failure and trust boundaries

A child can fail during setup before child result.json exists. The original owner failure still remains a failure. Failure-side totals derived only from available completed group reports are lower bounds. ECHILD concerns direct children; it does not establish MCP ownership cleanup.

A final qualification PASS requires original owner exit zero and successful archive verification. An intermediate PASS-valued result file alone is insufficient. An archive is a backup of bytes, not a reconstruction of a live owner or old inode identity.

The selected compiler/image and operator-controlled host remain part of the trust base. Snapshot checks and finite controls do not prove correctness for all input, resist arbitrary same-process modification, or establish whole-language formal safety.

## Integration requirements

Register the HIA resource in NATIVE_SOURCE_FILES and MANIFEST.in, add the dynamic source binding, select the explicit source test classes and native CLI in CI, and update author, language-inventory and support contracts in the established dependency order. Installed-wheel qualification remains separate.

The production/default input chain, complete whole-Core structured diagnostics and ordinary object-materialization contract remain unfinished work outside this unit. Execution durations are qualification observations, not a Rust/C++ performance comparison.
