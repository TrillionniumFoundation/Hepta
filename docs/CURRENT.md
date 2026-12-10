# HIA: current implementation and acceptance

Audit snapshot: **2026-12-10**. This index separates the published main source,
the native rewrite candidate and the observed installed service. Evidence for
one revision or profile does not qualify another.

See the [complete Chinese audit](HIA_FULL_AUDIT_20261210_ZH.md) and
[retained validation observations](evidence/hia-full-audit-20261210/validation.json).

## Original native CI findings and subsequent repairs

The native candidate at `3b420e3` / tree `bf4b9eb` has unresolved source-custody, current-caller, formal-inventory and cold-owner failures. The PR merge `57eeeb77` has the same tree. The original 77-test custody gate has 75 passes, one failure and one error; the 95-test formal gate has 94 passes and one error. Static proof-source closure expands from 40 declared modules to 234 real modules including producer dependencies. This concerns source-independence qualification, not proof that an existing theorem is false.

Two scoped repairs are published: `4c67da5` preserves generator registration footers (both original commands pass; all nine outputs are byte-identical), and `5153139` installs missing pinned setuptools. The latter enables imports, but the separate Python 3.14.4 six-selector check has 14 passes and five setup errors. Original retained CI used Python 3.12.14. Neither repair qualifies whole native delivery. [Original jobs, source identities, log hashes and repair scope](evidence/hia-full-audit-20261210/native-ci-observation.json).


### Current source repair

Published **`1021fec22af909a20d45a5305176b4bbbbb671ee`**, tree **`131e693ff0577846fe4a59d3216c54c869089928`**, passes **107 source custody/import controls together, zero skips, in 9.876 seconds on Python 3.12.14**. The GitHub tree equals the fixed test tree. This combines original custody77, optional9, new custody8, original admission-source4 and new custody-leaf9. The selected source files and four separately recorded unregistered package drafts remain unchanged during the run.

Historical fixtures and refusal conditions remain intact. Three independent custody modules remove producer imports; unchanged import boundaries yield a complete 48-file declared/actual closure. Public object identities and nine original reader definitions are preserved. Full package/caller relations, fresh matching cold, formal95 and native Worker lifecycle qualification remain separate. See [the exact source evidence](evidence/hia-full-audit-20261210/source-custody-repairs.json).

At exact runtime `1bc18d8e`, genuine GitHub Hygiene, helper-contract and fixed-candidate integration workflows have succeeded. The integration uses Hepta `0ca52f59` and a Python Worker with native helpers; complete Rust CI remains in progress at the observation. Native65 Context HOLD is unchanged. See [the CI scopes](evidence/hia-full-audit-20261210/runtime-genuine-successes.json).

## Audited revisions

| Surface | Observed source identity | Meaning |
| --- | --- | --- |
| Hepta main baseline | `421c2ca28c664cedc14fe3b840bedaa29f9d47c8` | Tree `e87aa4d35be4c1f717f0d456f72157618256535d`, identical to the reviewed `9496a6a` tree |
| Native rewrite baseline | `hia-native-finalization-20261209` at `4bc562c3cea636eb44160bc6ba2e401bd86b7954` | Separate candidate; its additional native and AArch64 work is not main adoption |
| Integrated native CP source | Local `65ffe1a`, published same-tree `07b3957057d7ab18915a70753cebe1375f0129ac` | Tree `aa6e8fe43ba35338d35d6e45ba5ea99124981bfa`; all six CP stages and Worker installation pass; request six, `hia_context`, fails with exit 4 |
| Later reference-package source | Published `3b420e3fe0a08fc9892a98ec48ff5f7b7557dea3`, same tree as local `f2f6a8f`; materialized source `7d67a96c218c361b3ea3fbac1233a94288a5c4a1` | The same `7d` source passes its cold gate, reference-wheel build and original installed API test; complete native Worker acceptance is separate |
| Native source-custody successor | Published `1021fec22af909a20d45a5305176b4bbbbb671ee`; tree `131e693ff0577846fe4a59d3216c54c869089928` | 107 source controls pass together; package, formal95, cold and native Worker qualification remain separate |
| hepta-runtime main baseline | `4cecfc3a5d3e1ab227b663751a3057ee30cdd10a` | Rust host and transport integration, with an explicitly configured HIA worker |
| Runtime original full gates | `27af7d5656953aa672089c760b996a2bc52555fc` | All twenty original gates pass on this frozen source |
| Runtime native-route component source | `0ffdb8ea889b5701faa66430e23a8d661869781d`, tree `209d7d9982708eb950a3edea5233bd288a039cfb` | All eleven planned component gates, including release, pass; the installed native MCP campaign reached terminal HOLD at Context |
| Later external acceptance configuration | Published `7466bb7f53f3d04c25178bb13f94cc6cf7dbe5a7`, same tree as local `9b5b631`; tree `04fabb5e0e59046329dd0a4a12cb03e7ea433d3f` | External qualifier configuration only; all 5,364 product files are unchanged; publication is not a new product or MCP qualification |
| Runtime source-ledger repair | Published `3e73307d`, local `07289136`, tree `d6ad63828d66636123c1937b02a7fef6971da18f` | Only current source projection fields change; original mapping and 362 tests pass. Historical raw authenticity was not recertified |
| Independent native Describe controls | Published `1bc18d8e`, local `00a9882c`, tree `1eeb2136183165a0684f279dc80f473e0ff2d9e7` | Five entry checks pass with the original `0ff` binary and `65` installation. The full lifecycle remains HOLD |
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
All six original CP stages now pass on this exact source, including the
1,013.079-second installed-source rebuild. Each confirms terminal process groups
and native-only descendants. The original Worker installation subsequently passed in 1,370.092 seconds:
677 members, installation identity, first describe/read and three artifact
requests succeed. The sixth original request, `0006-hia_context`, then ended
with **exit 4**, empty stdout and a launcher refusal. Its process group reached
a confirmed terminal state; subsequent request cases were not reached. The
complete Worker campaign therefore failed on this exact source.

The retained boundary observation and static source review identify a metadata
layout mismatch: current metadata has a 240-byte header while two constants in
the generated HIA still use 224. The existing generator's in-memory output
differs only at those two constants; a separate third occurrence of 224 is
unchanged. An offline source candidate has been prepared with SHA-256
`45ccd776872b0b6bed0bc01de40b2374a69b584d53c6356ad241834f27df73bf`.
Further native diagnosis was stopped by a tool safety check. The candidate has
only been retained as an offline patch; it has not been applied to the product,
executed, deployed or qualified, and the failure is not marked closed.
See the [original failure and static-candidate status](evidence/hia-full-audit-20261210/native-context-status.json).

An independent native-branch installed API test exposed a stale packaged
cold-build authority pin before reaching the API call. The actual native trace
shows exit 65 after reading the source authority; umask 022 did not repair it.
The native-produced post-projection assets are now published at `7beb21f`
(local `994607d`, tree `0dab41e8e2e9e32daca2587e6233374285c28ebe`).
Thirteen publication assets, 1,924 source entries and fourteen frontend inputs
were independently checked. The unchanged five-test regression failed four
assertions on the old assets and passed all five on the repaired assets.

The actual portable-source entry produced a new `d0f30eb` source and passed
its own original 180+3-second cold gate in **109.900388 seconds**, with fourteen
checks, sixty phases and nineteen families. A subsequent reference-wheel build
using that same source and B3 failed after 70.499 seconds: `AgentResourceBuild`
correctly refused the missing `docs/HIA_NATIVE_SOURCE_AUTHORITY.json` resource.
At that historical `994607d`/`d0f30eb` source, the installed API was not reached.
That cold pass and wheel failure remain recorded separately; no full CP or
Worker qualification is transferred from `65ffe1a`.

The subsequent resource-declaration source
`f2f6a8fbc4113519bcf8dd1c41f316d8eed37184`, tree
`bf4b9eb8602806612dcc226132f41d5be0966788`, is published as same-tree
`3b420e3fe0a08fc9892a98ec48ff5f7b7557dea3`. It adds the three missing explicit
resource includes and their regression. Its normal portable-source entry
produced `7d67a96c218c361b3ea3fbac1233a94288a5c4a1`, tree
`8617ad96bbc51283e7adf00d3798f3e7afd2f4d6`. This same `7d` source passed the
unchanged 180+3-second cold gate in **121.805058501 seconds**, with fourteen
checks, sixty phases and nineteen families. Its original reference-wheel build
then passed in **426.577428672 seconds**. The unchanged installed CLI/Core API
test passed **one test in 6.938 seconds, with no skips**, using that wheel and
its SHA through the fixture's existing input route.

The installed test forbids host-codegen and authoring imports, checks equal
CLI/API/source-CLI object bytes and confirms refusal after an installed packer
is changed. This is the explicit Linux x86-64
`hosted-api-with-matching-native-components` reference profile, which includes
a Python reference Worker; it is not complete Native Worker delivery. An earlier
attempt to combine `f2` host source with `d0f` cold evidence was correctly
rejected by the unchanged same-source guard and is retained as such. See the
[separate f2/7d reference acceptance](evidence/hia-full-audit-20261210/packaged-reference-f2.json).
Source qualification, remote publication and online activation remain separate.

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

The frozen runtime `27af7d5` completed **all twenty original gates** in
7,432.778 seconds, with tracked source clean before and after. All-feature
nextest passed 2,730 tests with 46 original skips; no-default passed 2,685 with
34 original skips. The release build and four shipped-binary behavior gates
also passed. The authoritative owner confirms successful terminal publication
and complete durable logs. Independent-host environment differences are retained.

Genuine GitHub common-native-helper integration and helper-contract workflows
also succeeded for runtime `63b5d42` and Hepta `0ca52f5`. The common integration
includes actual cold/language/MCP/SSH/replay controls but still reports
`whole_worker_native=false`. This is distinct from the new native Worker route.

A producer-backed regression separately found persisted `launch_unknown`
incorrectly returned as accepted. The original predicate failed; the repaired
unknown case and confirmed ACK control both passed. The fix and explicit native
Worker route are published at `c944b46`. Their separate `0ffdb8e` product gate
has now passed **all eleven original component gates**, including format, both
feature check/clippy configurations, both HIA/owner subsets, eleven catalog
checks, the external CLI entry and the release build. The tested staged tree
is `209d7d9982708eb950a3edea5233bd288a039cfb`, unchanged after the run; the
qualification clone's HEAD remains the base and is not presented as the
candidate commit. These component results do not transfer the old `27af7d5`
twenty-gate qualification to the new source or establish installed MCP E2E.

A later acceptance-configuration change, local
`9b5b631b8c8dc71a59e38e26b1b7136bc7de7d11`, is published as
`7466bb7f53f3d04c25178bb13f94cc6cf7dbe5a7`, with the same tree
`04fabb5e0e59046329dd0a4a12cb03e7ea433d3f`. It changes only the external
qualifier; all 5,364 product files remain unchanged. The actual same-installation
native MCP request and recovery chain has terminal status HOLD at Context, with the Worker context
failure above still open. Neither source is claimed deployed or established as
the cause of the older online UNKNOWN. See the
[native-route component record](evidence/hia-full-audit-20261210/runtime-native-components.json).
See [the full stage and CI record](evidence/hia-full-audit-20261210/runtime-validation.md).

## Agent entry and optimization

The existing MCP integration already exposes eleven tools: describe, artifact,
read, context, inspect, candidate, verify, emit, evaluate, adopt and rollback.
Discovery describes the actual input grammar, capability profiles, budgets,
unsupported cases and proof assumptions. These resources support learning in
context without making prior HIA-specific training a deployment requirement.
The actual fresh-context result below covers one small scalar task; it does
not establish the model's training provenance or general language mastery.

The earlier online observation used Linux x86-64 / SysV AMD64, the direct native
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

The current main source already provided exact paginated `resources.tool_catalog`
and complete `verification_examples` before this audit's baseline. Its original
four discovery tests now pass in 4.473 seconds with no skips, including real
Core proof/emission behavior from discovered templates. This corrects attribution
of the old installed-service gap; it is a local integration result, not a fresh
online agent campaign or native Worker installation qualification.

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

## Main 0ca finite performance observation

The exact repaired main source `0ca52f5` was also measured using the existing
affine ABI protocol, with only the checkout path and expected source commit
changed. All 256 u8 inputs passed for each loaded image. Across 31 shuffled
paired rounds and the same indirect-call driver, four HIA variants took
**2.19–2.68 times the GCC 14.2 -O3 -flto C++ control time**. This single scalar
microbenchmark does not rank whole languages. That earlier main-branch
measurement environment had no Rust compiler; the later native `65` campaign
separately includes a same-run Rust comparison, recorded below. CPU affinity
was fixed but hardware frequency and co-tenants were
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
| Linux x86-64 | Main direct object backend, explicit bounded selfhost compiler, finite Safe Core validator, existing MCP entry; the same-source scalar object runs on five actual LAN hosts | Complete default native Worker/runtime cutover and retained-caller regression |
| Linux AArch64 | Rewrite candidate includes A64/ELF paths; the same-source study now generates an A64 ELF object through the native HIA compiler | Actual Linux AArch64 target execution, same-revision installation and ordinary release integration |
| Android AArch64 | Physical-device compiler/packer succession, real codegen mutation, target-built Core JSON and independent ABI calls pass at exact `4bc562c`; the separate same-source scalar study passes all 256 inputs and the wrong-oracle exit-23 control via USB | Whole-language, installed Worker, application/package/permission and recovery gates remain separate |
| macOS ARM64 | Candidate HIA-native Mach-O emission and an independent C caller pass 31,362 checks; the separate same-source scalar study passes all 256 inputs and its wrong-oracle control | Complete ISA/ABI coverage, independent machine proof, cold chain, installed Worker and recovery |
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

### Same-source execution on six LAN computers and one USB phone

A separate experiment feeds the exact same **291-byte HIA source**, SHA-256
`0b5d0ab949e3ccc95de1b7b6b247c17f1894711f5fb6050b068907a425fbf884`,
to native HIA compiler images and generates x86-64 ELF (856 bytes), AArch64
ELF (1,272 bytes) and ARM64 Mach-O (968 bytes) objects. Generation with clean
and deliberately different workspace contents yields identical target bytes.

The x86 object runs on `ai395`, `desktop`, `pocket4`, `rog` and `x230`; the
Mach-O object runs on `mac`. **Each of these six actual hosts** passes all
256 inputs for `(3*x+1) mod 256`, exits 0 and reports checksum 32,640. Each
same caller also exits 23 when its expected value for input 137 is deliberately
wrong. Object hashes remain unchanged. C compilers build the independent caller
and link the existing HIA object; they do not generate the HIA function.

The first `pocket4` status read encountered an SSH error; a later observation
of the same job confirmed exit 0, complete durable output and terminal
publication. It was not counted as a pass from an unconfirmed launch. The
`main` hardware alias is not an additional tested Mac. Exact source/object pins,
per-host outputs and terminal observations are retained in the
[same-source LAN record](evidence/hia-full-audit-20261210/lan-portability.json).

The Android execution of this same source now passes through USB: independent AArch64 callers return 0 and 23 for correct and wrong oracles, respectively. Both retain all 256 actual outputs. The original HIA source, object and text remain unchanged, and the private test directory is removed. This is separately recorded from the older `4bc562c` phone qualification. See [the actual Android observation](evidence/hia-full-audit-20261210/android-same-source.json). This experiment establishes a finite
source-portability result across the tested CPU/OS targets. It does not qualify
a common binary, a compiler installed on every host, a full Worker, performance,
new machine proofs, mobile applications or GPU/NPU execution.

## Remaining product gates

1. Resolve and qualify the generated metadata-layout candidate before closing
   the failed native Worker context request; then complete the original request
   and durable-state route, including refusal, replay, unknown, restart and recovery.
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

## Later runtime CI observation: 2026-12-10 14:10 UTC

At exact `c944`, common-native-helper integration and helper-contract workflows completed successfully. Full CI was cancelled after the successor publication. Repository Hygiene failed at retained REA evidence consumers because the stored ledger differs from the current source projection; later steps were skipped. That historical failure is retained. The later ledger repair and original gate results are recorded below; the checker remains unchanged. The new `7466` runs were still queued at this observation. See [actual metadata](evidence/hia-full-audit-20261210/runtime-ci-latest.json).

## Latest terminal observations

The normal native MCP campaign is **HOLD**. It uses the actual `0ff` build, `9b` client and `65` installation. Describe, six reads and three artifact captures completed; Context then returned `unknown/HIA_WORKER_TERMINATED`, and its original process exited 4. All 12 original jobs have confirmed durable terminal observations. The temporary listener is closed. Candidate, proof, emission and evaluation were not reached. See [the terminal evidence](evidence/hia-full-audit-20261210/runtime-native-e2e.json).

Published `3e73307d` has the same tree as local `07289136`: `d6ad63828d66636123c1937b02a7fef6971da18f`. Only five source size/hash pairs and the derived ledger digest changed. The original mapping check and 362 tests passed on desktop. Historical raw authenticity was not recertified; prior failures remain recorded. See [the ledger repair](evidence/hia-full-audit-20261210/runtime-ledger-repair.json).

The same-source program passes on five Linux computers, one Mac and one Android phone. The phone uses USB and an independent AArch64 caller. The separate same-run scalar benchmark measures HIA at 13.644381 ns/call, Rust at 1.893376 and C++ at 1.901879. The paired HIA/comparator ratios are 7.209858 and 7.188136. This is one program on one host, with no universal ranking or NDU claim. See [the method and measurements](evidence/hia-full-audit-20261210/affine-three-language.md).

The independent native Describe entry campaign passes five checks: exact catalog, native owner/report/request binding, same-request restart without a new job, three wrong SHA refusals, and unchanged sources/installations. All eight logical HIA calls are Describe only; the protocol retains 45 Describe calls/observations including original-operation polling. Four original owners have complete durable terminal records. The original run03 HOLD remains byte-identical. Context and the optimization lifecycle were not run in this scope. See [the independent entry evidence](evidence/hia-full-audit-20261210/runtime-native-entry-controls.json).
