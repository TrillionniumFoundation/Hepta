# HIA: current implementation and acceptance

Audit snapshot: **2026-12-10**. This index separates the published main source,
the native rewrite candidate and the observed installed service. Evidence for
one revision or profile does not qualify another.

See the [complete Chinese audit](HIA_FULL_AUDIT_20261210_ZH.md) and
[retained validation observations](evidence/hia-full-audit-20261210/validation.json).

## Audited revisions

| Surface | Observed source identity | Meaning |
| --- | --- | --- |
| Hepta main | `421c2ca28c664cedc14fe3b840bedaa29f9d47c8` | Tree `e87aa4d35be4c1f717f0d456f72157618256535d`, identical to the reviewed `9496a6a` tree |
| Native rewrite branch | `hia-native-finalization-20261209` at `4bc562c3cea636eb44160bc6ba2e401bd86b7954` | Separate candidate; its additional native and AArch64 work is not main adoption |
| hepta-runtime main | `4cecfc3a5d3e1ab227b663751a3057ee30cdd10a` | Rust host and transport integration, with an explicitly configured HIA worker |
| Installed MCP | Actual `hia_describe` and tool responses | Runtime/source identity must be checked independently; successful calls do not imply either repository's latest source is deployed |

The former v75-v77 index is retained at its
[exact historical revision](https://github.com/TrillionniumFoundation/Hepta/blob/421c2ca28c664cedc14fe3b840bedaa29f9d47c8/docs/CURRENT.md).
Its historical PR, source counts, pending runs and failures are not current
acceptance claims. In particular, draft PR #893 is not a complete inventory of
subsequent work.

## Language and backend

HIA has independent explicit assembly syntax, structured Core schemas, opcode
semantics and verification. The current assembly is typed abstract assembly:
resource operations, block arguments and internal calls require lowering and
ABI construction, rather than a universal one-source-op/one-ISA-op mapping.
The ordinary direct backend writes x86-64 instructions and ELF object bytes
without a C/Rust compiler, LLVM or an external assembler. Its default
implementation is Python-hosted. Shared-library construction separately invokes
the selected linker.

The explicitly selected selfhost backend runs the HIA compiler and frontend in
sealed native executables. It accepts a bounded primitive Core profile with
scalar exports and requires an operator-selected compiler manifest and its
SHA-256 pin. This audit branch also makes that explicit selection available
through `build_core`; it does not change the Agent service's default compiler.
Semantic bridges, persistent service and foreign effects still have separate
owners.

The main baseline's `check_hia_core_only.py` returned PASS with 181 `.hepta`
source files and 188 production Python modules. The tracked tree has 2,888
files. These are inventory counts, not an assertion that every Python owner has
been replaced or every source line has been proved correct.

## Observed self-bootstrap and delivery

The current main support profile is
`selfhost-core-linux-x86_64-v92p-native-closed-output-before-exec`.
A new independent baseline cold replay completed in 158.260247616 seconds under
the unchanged 180-second work and 3-second cleanup limits. All 11 outer checks
passed; the original 38-phase nested campaign completed 5,049 checks. The
complete original compiler images satisfy `B1 = B2 = B3`; the changed-source
images satisfy `M1 != M2 = M3 != B3`. This establishes the tested compiler
profile's native succession, not whole-language or whole-product correctness.

The repaired main candidate was then frozen at remote
`0ca52f59a568e778648b719f9c53d925b3bc1b3b` (local `3ce4602`, tree
`bc045f0ea0d843e986b89eec6e8edf0563a4e08b`) and independently cold-rebuilt
again after the journal fix. It passed in **148.885543865 seconds**, with the
same 180+3 budgets, 11 outer checks, 38 phases and 5,049 nested checks. The
owner exited before deadline and completed cleanup with ECHILD. All 2,891
exported Git blobs, 925 cold-source entries, 38 raw phase archives and six B/M
image hashes were checked. See the [exact frozen-source summary](evidence/hia-full-audit-20261210/cold-final-0ca52.json).

The main compiler source has 125 functions, 1,470 blocks and 8,136 instructions
against limits of 128, 1,536 and 8,192. The remaining headroom is only 3 functions,
66 blocks and 56 instructions. Extending the complete backend needs a deliberate
module/ABI and capacity design; increasing a limit alone is not qualification.

For the separate `4bc562c` native candidate, the retained completed source
pipeline reports a 60-phase cold pass, ordinary release, installation,
verification and byte-identical installed-source rebuild. The original native
Worker installer also completed successfully. Its subsequent first
`--installation-manifest` invocation returned **exit 2 with empty output**.
No request cases ran in that campaign. The terminal report retains
`passed=false`, `whole_native_delivery_qualified=false` and
`whole_stack_rewritten_in_hia=false`. Installation success is therefore not a
successful complete Worker migration.

The first failure has now been independently reproduced against the original
installed image and unchanged configuration: a trailing `--installation-manifest`
returns 2, while the already-supported leading form returns the expected
identity. A production HIA entry fix, including the controller request order,
is retained in [PR #1239](https://github.com/TrillionniumFoundation/Hepta/pull/1239).
Its ten native entry tests pass. Real request preflight subsequently exposed a
stale native journal catalog binding, now repaired on that separate branch.
Further actual native checks found stale catalog pins in five schema products
and the rollback policy. Their component repairs and the complete immutable
Worker installation have separate gates; complete Worker acceptance remains open.

The later exact `d32190a` campaign passed all six CP stages, the 677-member
native installation and installation-manifest, but its first `hia_describe`
exited 4. The complete campaign failed. Subsequent fixes do not retroactively
qualify that source. Both MCP bootstraps, both diagnostics and the exact catalog
generator were repaired; a transitive 53-product review then found and repaired
the default v1 process bridge's missing unknown flag. Its 56 native cases and
20 targeted tests passed. The native public Core API adapter passed 11 component
tests, including independent C callers for its bounded v6-v9 inputs.

The integrated candidate is published at `07b3957057d7ab18915a70753cebe1375f0129ac`,
tree `aa6e8fe43ba35338d35d6e45ba5ea99124981bfa`, identical to local frozen `65ffe1a`.
Its support was produced by the original native preparation owner; only 11
source identities changed and the qualification predicates/budgets did not.
The complete original CP-to-Worker controller is running on this exact source.

An independent native-branch installed API test also exposed a stale packaged
cold-build authority pin before reaching the API call. The real native trace
shows cold-build exit 65 after reading the source authority file. Repeating with
umask 022 did not repair it. The correct repair is regeneration through the
existing native packer and frontend binding owners, followed by the original
portable-cold and installed API gates; that work remains separate from the
running integrated campaign.

## Repairs and integration evidence

The audit adds a public, explicitly pinned `build_core(..., backend="selfhost")`
route and an opt-in `hia.scalar-acyclic-bitvector-traps.v2` proof profile for
primitive scalar Core v8. The old proof profile remains unchanged. The v8 proof
checks every module function, retains first-trap behavior and rejects calls,
loops, resources and loans. Actual Agent verification and emission consume the
scoped result. The separate
`hia.scalar-acyclic-direct-calls-bitvector-first-traps.v2` profile now checks each
public scalar export and its actual reachable call closure, with unchanged
finite call bounds. It permits valid inlining and deletion of private helpers;
unreachable private behavior and normal-return totality are not claimed. Agent
emission and required-claim consumption recompute each call proof. Separate v2
totality queries establish normal return only when their own obligations pass.

The final combined proof, Safe Core, public selfhost API and native journal
suite completed **178 tests in 60.044 seconds**, with no skips, failures or
errors. It explicitly selected a separately rebuilt B3 image and repaired
development journal manifest. This suite is an integration regression result;
the separate final-source cold replay above supplies the new cold qualification.
An initial run correctly refused its native setup because neither allowed
compiler-selection environment variable had been supplied. The support contract
was regenerated and checked against all 924 declared source files.

Extending the catalog also required updating the main native journal's four
embedded SHA-256 words. Its previous native image actually refused the current
catalog with reason 7. The regenerated HIA now accepts the exact current bytes
and refuses changed bytes, including equivalent JSON formatting. Installed-wheel
requests, source/catalog drift refusal before SQL, and restart/replay checks
pass. The independent native rewrite candidate has the same class of correction
against its own different catalog; their pins and qualification remain separate.

The companion runtime repair binds successful source-capture results to the
requested UTF-8 bytes, exact byte length, optional path digest and capture bound.
The original implementation failed the new negative tests. Its catalog update
is a source change, not an assertion that the observed online service has been
upgraded. Final runtime gates remain tied to their own immutable commit.

The frozen runtime all-feature nextest completed 2,730 tests successfully with
46 original skips retained. Its no-default nextest completed 2,685 tests with
34 original skips; fifteen of the original twenty gates have passed, and the
release stage is running. A separate genuine producer-backed regression found
that persisted `launch_unknown` was incorrectly treated as accepted. Its original
predicate fails the new test while the confirmed ACK control passes. The minimal
fix and explicit native Worker route are undergoing separate gates. Neither is
claimed deployed or the established cause of an older online UNKNOWN.

## Agent entry and optimization

The existing MCP integration already exposes eleven tools: describe, artifact,
read, context, inspect, candidate, verify, emit, evaluate, adopt and rollback.
Discovery describes the actual input grammar, capability profiles, budgets,
unsupported cases and proof assumptions. A fresh model can learn the language
through these resources and structured failures; pretraining on HIA is not a
prerequisite.

The observed installed profile uses Linux x86-64 / SysV AMD64, the direct native
backend, and a Python-hosted worker. A real tool campaign produced a shared ELF,
independently checked its retained machine bytes and executed its workload.
This finite experiment is not a whole-language safety or performance result.

A separate fresh-context agent learned the wrapping-u8 syntax through real MCP
discovery and its first baseline import was Core-admitted. It retained an
identity candidate, but the original candidate import became UNKNOWN; two
identical-key observations preserved that outcome. It did not complete proof,
emit or evaluation. The client also rendered the verify argument as an opaque
intersection rather than a discoverable complete inputSchema. See the
[fresh-context experiment](evidence/hia-full-audit-20261210/fresh-agent.md) for
the exact positive result, recording gap and incomplete scope.

Agent-selected transformations and machine plans can remain outside the trusted
emitter. Each candidate still needs independent verification and measurements.
The current NDU macro policy is a finite caller-side advisory planner; it is not
an MCP tool registered as an autonomous optimizer and does not grant adoption
or execution permission. Its discovery explicitly leaves learned macro
dynamics and recursive utility evaluation unproved. All model/tool/build/proof
and measurement costs must be charged against a strong ordinary baseline.

## Formal boundary

[Safe Core](HIA_SAFE_CORE_MACHINE_VALIDATION.md) independently checks final
x86-64 ELF bytes for its finite, unsigned, acyclic single-function model.
It binds the actual Core, object, linked image, ABI/loader structure and solver
queries. The raw borrowed-range API has an explicit caller contract; the Agent
projection is narrower. The Python models/decoder, solver, loader, foreign
memory assumptions, OS and hardware remain in the trust boundary.

The seven retained Lean files prove selected finite or abstract properties.
They are not an end-to-end proof of every HIA schema, compiler pass, target,
runtime or service. `whole_language_soundness_proved`, complete compiler
refinement and unconditional physical safety remain false/unestablished.
A proof receipt or hash is never a substitute for the property it claims to
prove.

## Current finite performance observation

The exact repaired main source `0ca52f5` was also measured using the existing
affine ABI protocol, with only the checkout path and expected source commit
changed. All 256 u8 inputs passed for each loaded image. Across 31 shuffled
paired rounds and the same indirect-call driver, four HIA variants took
**2.19–2.68 times the GCC 14.2 -O3 -flto C++ control time**. This single scalar
microbenchmark does not rank whole languages, and the environment has no Rust
compiler. CPU affinity was fixed but hardware frequency and co-tenants were
not controlled. The explicit register plans did not produce a speedup here.

All four already-measured HIA object/final ELF pairs then passed independent
Safe Core verification with pinned Z3 4.15.4, producer imports forbidden and
no re-emission. Exact Core/object/final identities, all checker source hashes
and all 20 retained SMT files were independently rechecked. The first collector
invocation correctly refused the unavailable solver; that observation is
retained separately, not counted as a proof pass. See [method and results](evidence/hia-full-audit-20261210/affine-current.md).

A further six-variant study reused the original five images and driver exactly.
Removing only `product→rbx` produced a 199-byte text instead of 205 bytes, but
31 paired rounds and 372 million timed calls established no improvement over
the old v4 plan: ratio 1.015907, 95% interval 0.987599–1.030177. The new image
was slower than canonical and C++ in that experiment and was not adopted.
Its exact measured bytes nevertheless passed the independent bounded machine
proof. See the [negative plan study](evidence/hia-full-audit-20261210/affine-plan-study.md).

## Platform boundary

| Target or product surface | Audited capability | Remaining acceptance |
| --- | --- | --- |
| Linux x86-64 | Main direct object backend, explicit bounded selfhost compiler, finite Safe Core validator, existing MCP entry | Complete default native Worker/runtime cutover and retained-caller regression |
| Linux AArch64 | Rewrite candidate has a direct A64/ELF hosted reference emitter, explicit API and native qualification workflow | Same-revision target execution and integration into the ordinary supported release |
| Android AArch64 | Fresh physical-device compiler/packer succession, real codegen mutation, target-built Core JSON and independent ABI calls pass at exact `4bc562c` | Current whole-language, installed Worker, application/package/permission and recovery gates |
| macOS ARM64 | Candidate HIA-native Mach-O emission and real independent C caller pass 31,362 checks on an ARM64 Mac | Complete ISA/ABI coverage, independent machine proof, cold chain, installed Worker and recovery |
| iOS ARM64 | Candidate native emission produces iOS Mach-O; linking that object as macOS is correctly rejected | Actual iOS execution, signing/policy, SDK/runtime and application lifecycle |
| Windows | A separate PE/COFF, Win64 ABI, runtime and installation qualification is required | No general native product acceptance follows from the Linux path |
| Phone GPU / NPU | CPU AArch64 encoding establishes no accelerator backend | Separate device ISA/runtime, SDK and execution evidence required |

Portable Core source and per-target lowering are a practical design. A single
native binary is not portable across these instruction sets and operating-system
ABIs. Cross-host runtime access is a separate property from local HIA execution.

Fresh Android evidence at the exact `4bc562c` tree:

| Gate | Observed result | Retained report SHA-256 |
| --- | --- | --- |
| Target compiler/packer succession | PASS; 31 native invocations | `9cac661ed24dff401c87f0a98fae9f3a8091c05c644c38534405d7a22709c6b4` |
| Real codegen change and target Core JSON construction | PASS; 29 native invocations, including four invalid-input refusals | `abb20c6abca940d5c170d6df2642921604e5ef30b4643fa5f79f5b523c997f0c` |
| Independent physical ABI caller | PASS; 2,048 checked calls and two negative controls | `8d69f25521d47a9b1493bf05cfcb799d9149bec869b499d1657a036fb92812a0` |

The ABI caller checks exact SP restoration and alignment, x18, x19-x29,
d8-d15, return values, output and a trailing canary. Its independent caller is
assembled by Clang; the HIA-produced images are retained without modification.
All three reports still set `full_cold_qualified=false` and `MCP_qualified=false`.
They establish physical execution of these bounded profiles, not Android app
delivery or a complete native runtime.

Fresh Apple evidence consists of 11 original native Mach-O tests with 80 actual
native calls, followed by execution on macOS 26.6.2 ARM64. An independently
compiled C caller checked scalar identities, up to sixteen arguments, mixed
narrow/signed/bool/stack arguments, a private helper, owned allocation and 128
exports. All 31,362 checks passed; the intentionally wrong oracle exited 23,
and iOS-as-macOS linking exited 1. Object hashes remained unchanged. This does
not establish every callee-saved register property, full machine refinement,
iOS execution or complete native Mac delivery. See [retained observation](evidence/hia-full-audit-20261210/macos-native.md).

## Remaining product gates

1. Finish the complete native Worker request/manifest and durable-state route;
   exercise real success, refusal, replay, unknown-outcome, restart and recovery.
2. Integrate the native compiler, linker, public API, CLI and runtime on one
   immutable source and selected installation, then reproduce that installation.
3. Expand the compiler's bounded profile through explicit module/ABI design and
   qualify original and modified-source fixed points for the new profile.
4. Extend independently checked semantics/ISA/ABI coverage before enlarging
   safety claims; reject unsupported proofs and solver unknowns.
5. Establish full-cost optimization value on real tasks and fair C++/Rust
   baselines with repeated measurements; no universal speedup is claimed.
6. Qualify each actual target/device and artifact format, then merge reviewed
   histories and retire old owners only after the replacement serves their callers.

**Whole-product native replacement is incomplete.** Keep
`whole_native_delivery_qualified=false`, `old_stack_can_be_removed=false` and
`production_activated=false` until the corresponding complete gates pass.
