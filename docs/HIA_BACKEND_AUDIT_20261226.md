# HIA backend and agent integration audit, 26 December 2026

HIA defines its own typed assembly language and can generate machine code directly.
Its Linux x86-64 compiler can compile itself in a bounded profile. An operator still
needs a host for parts of the ordinary toolchain, validation, deployment and state
management. Keep those owners until a source-matched replacement passes the same
acceptance tests.

## What was reviewed

| Snapshot | Coverage |
| --- | --- |
| Hepta `e8e4620c38ddad64a57a8fc54aed027fb85b82b7` | 4,515 tracked paths, including 399 HIA sources and 1,935 Python paths, 311 under hepta. Source gates, selected formal checks, object generation and execution. |
| Hepta remote heads before this work | 1,612 refs with 1,609 distinct tips. Two matched main, 27 were strict ancestors, 10 strict descendants and 1,573 had diverged. We compared histories and trees. We did not execute every branch. |
| hepta-runtime `ffc085a6bd719bad530e5b6ff3f2c7d221597a01` | Exact source pair, Rust 1.95 locked build, tool discovery, local domain, CI records and rewrite registry. |
| [Implementation candidate](https://github.com/TrillionniumFoundation/Hepta/commit/8f2d791e23e6fca42084f17267683eaa144d2a9a) | Tree `60ff02927f5b86c7a568f391409d6ce10555b582`. New checks below refer to this tree where indicated. No installed service was replaced. |

Path counts include evidence and third-party code. They cannot measure the fraction
of the compiler that is self-hosted. History and tree comparisons cover reachability
and changes. Semantic review concentrated on the parser, verifier, lowering,
object writer, bootstrap, worker, publication, agent and platform paths.

## Language, instruction selection and self-hosting

[Assembly](HIA_AGENT_ASSEMBLY.md) has named SSA values, block arguments, exact
types, control flow, traps, explicit effects, arithmetic modes, ownership and loan
origins. The [registry](HIA_LANGUAGE_REGISTRY.md) publishes two text forms over
primitive Core v6 through v9. The syntax has a meaning independent of any AI
model. Several instructions can implement one HIA operation. Lowering still has
to assign storage, obey the ABI, check bounds, encode instructions and resolve
relocations. A checked plan can make these decisions visible to the agent.

* The ordinary direct x86-64 backend writes machine bytes and relocatable ELF
  itself. This path needs neither LLVM code generation nor an external assembler.
  Shared output additionally uses a linker. Other selectable backends have their
  own dependencies.
* The [explicit selfhost build](HIA_PROGRAM_SELFHOST_BUILD.md) emits objects
  through an HIA frontend and native compiler for primitive v8/v9. The cold
  builder starts with a trusted seed. The successors run native HIA code.
  Source verification, process control, persistence and publication still rely on
  hosted components. The [standalone application](HIA_AGENT_STDIO_NATIVE.md)
  and the default installed worker have separate selection contracts.
* The [v95 compiler](../examples/hia_bootstrap/agent_store_compiler_v95.hepta)
  uses 126 of 128 functions, 1,520 of 1,536 blocks and 8,057 of 8,192 operations.
  The remaining 16 blocks constrain additions. These are compiler profile limits,
  separate from the public parser's limits.

### Candidate observations

A clean x86-64 Linux machine with Python 3.14.4 completed 11/11 source-only cold
checks in 73.998 seconds under the unchanged 180-second limit. B1, B2 and B3 each
had 628,108 bytes and digest
`b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
A changed compiler source produced a distinct first generation. Its second and
third generations agreed at
`3a4d38c179862df59622fe05f3a0ace6ed10be037e8a61798ea67b835d11fb83`.
The outer report digest was
`e5eb859a5686d84deebb72fc2fedce083d845f10d5bf34789a33a1ea03a58322`.
Two other environments exceeded the wall limit, with only 6/11 checks confirmed.
Partial observations do not count toward a pass.

The separate [modular experiment](../experiments/hia_compiler_modules_v9_generations/)
built M0 with 38 native calls, ran 19 stages and 175 native calls across three
transitions, and produced a passing generation report
`e5e9a15e140c195cc1731034d02b708ac49dd26517a9747a4e29eca0aa7ad979`.
We deliberately interrupted the M3 installation, Core composition and JSON/Core
composition. All three returned HOLD with no published installation. The process
owner reconciled guarded storage after ECHILD. Fresh builds passed. The fifth
profile passed five native cases, two package positives and twelve rejections.
It is an explicit canonical-object development profile. Producing the complete
compiler object does not demonstrate execution of that object by the worker.

The [v97 proposal](https://github.com/TrillionniumFoundation/Hepta/pull/2323)
expands the monolithic capacity to 160 functions, 1,600 blocks and 10,240
operations. On `13e440159`, v97 source capture succeeded while the older M3
and JSON/Core producers refused a mismatched compiler identity. The separate
[partition experiment](https://github.com/TrillionniumFoundation/Hepta/tree/040697f210fc549c59bf5e7da30d84416ac6a73b/experiments/hia_partition_owner)
matched all 69 replayed VM cases. The compiler graph split into 40, 43, 20 and
23 functions. The host still assembles and checks the split. Each module needs
room for imports. Rebuild the whole chain for each version before switching
the source pin. Relaxing the identity check would invalidate that comparison.

The same machine passed again under Python 3.12.3 in 122.049 seconds. A second
physical machine running Python 3.12.3 hit the 180-second timeout. Its alternate
3.13.12 interpreter lacked os.memfd_create and was rejected before native loading.

The fifth installation passed 19 direct worker checks across 73 worker processes.
The report digest was
`e618a4f4e8a7728b31a4fb32344e8afc24f215f64b37813992f0b1408c64d5bd`.
The worker did not execute the generated objects or use Rust MCP or SSH.
The [earlier Runtime CI attempt](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/51889130184/job/160426172021)
reached the MCP stage, then hit the job limit. The other four profiles passed.
Full fifth-profile transport remains a separate criterion.

## What an agent can decide

Use the model to propose changes informed by the source, target, telemetry
and objective. Expose the verified Core and [machine plans](HIA_AGENT_MACHINE_PLANS.md)
to agents. Keep deterministic encoding and independent replay. Replacing
verified bytes afterward would sever the proof binding.

1. Discover the installation, catalog, syntax examples, targets and profiles.
2. Freeze the workload, metric, baseline, cost policy and permitted effects.
3. Verify source changes and bind explicit plan choices to the admitted Core.
   Check frames, registers, order, instructions, objects and loaded mappings.
4. Test on held-out inputs. Count model, tool, verification and recovery costs.
5. Require a reproducible gain and a recoverable prior version before adoption.
   Observe ambiguous operations under their original identities.

The source pair exposed 12 HIA tools. Rust stdio listed 114 tools with HIA
disabled and 126 with it enabled. The installed endpoint advertised an older
11-tool family with assembly v1 and plans through v4.

| Test on wrapping byte addition by seven | Observations |
| --- | --- |
| Installed MCP v4 plan | Core, plan and both encoding checks passed. Both images returned correct results on all 256 inputs. Both frames were 96 bytes and both linked artifacts were 13,720 bytes. The frozen size outcome was unchanged. No adoption. |
| Source-paired local domain with v2 syntax and v5 plan | Assigning two values to r8 and r9 reduced the frame from 96 to 80 bytes and the object from 976 to 952 bytes. Both shared images were 13,720 bytes. All 256 inputs agreed. |

The installed run lacked complete external costs. The ctypes measurement
includes foreign call overhead. Net utility remains open. Runtime recorded
39 registered routes among 138 tool declarations. Registration alone cannot
establish native ownership end to end.

## Proof boundary and performance

[Selected x86 verification](HIA_SELECTED_X64.md) connects named SSA arithmetic
to a decoder over bytes extracted from linked ELF. The Lean result quantifies
over both u32 inputs under this model. Six linked bodies passed in three pairs.
All three swapped controls failed at the intended equality. Extraction, the
host projection, wrapper, full ISA, external calls, memory model, loader, OS
and hardware remain assumptions or additional proof obligations. The baseline
physical heap extension for counted_call_cfg case_0 exceeded its shared 60-second
limit. Comparing safety with Rust requires matched APIs, FFI, unsafe boundaries,
concurrency models and failure properties. Absolute safety remains unsupported.

The [timing study](../benchmarks/hia_scalar_comparison/README.md) used three
byte kernels, five implementations, 30 paired rounds and 2,097,152 calls per
batch on two logical CPUs of one host. The default took 2.03–2.88 times the
Rust or C++ time. Explicit leaf v2 median ratios were 0.987–1.003 against Rust
and 0.926–1.009 against C++. All twelve paired interquartile intervals included
one. The benchmark excludes inlining, LTO and vectorized callers. A
[finite search](HIA_X86_SEARCH.md) can minimize size within 146 recipes.
Global speed optimality does not follow from a bounded search or equivalence.

## Portability and next acceptance tests

The [portable builder](HIA_PORTABLE_SCALAR.md) generates four registered
objects and one experimental iOS device object from one restricted source.
The [paired check](../experiments/hia_scalar_pair/README.md) reproduced the
[recorded result](../experiments/hia_scalar_pair/observed-8f2d791.json)
for 22 shared files, 11 programs and 868 matched results on Linux x86-64
and macOS arm64. The Mac run bound integer ABI observations and loaded bytes.
The Linux reference covered functional results. GitHub macOS jobs cancelled
without runner steps remain unqualified. Emulation and unsigned cross-linking
leave mobile device execution, signing and lifecycle open.

| Order | Required result |
| --- | --- |
| 1. Reproducible compiler | Preserve v95. Qualify v97 separately through boundary cases, interruption, packaged cold bootstrap and full worker transport within budget. |
| 2. Native ownership | Replace one hosted responsibility at a time. Exercise ordinary build, update, refusal and cold restart without loading that owner. Rebuild with an independent seed. |
| 3. Authoring | Keep v2 for writing and canonical v1 for replay. Add registry-driven completions, feature diagnostics and source-to-byte locations. Require exact Core round trips for new syntax. |
| 4. Verification | Extend decoding to control flow, calls and heap effects. Check relocations, wrappers, memory permissions and loaded bytes per target. |
| 5. Optimization | Compare context-selected plans to default and the strongest fixed plan with identical data and cost limits. Include calls, branches, vector kernels, memory and application workloads. |
| 6. Devices | Negotiate OS, ISA, ABI, features and policy per device. Bind signed target manifests to the same Core. Test Android JNI/Bionic, signed iOS apps, suspension, upgrades, rollback, offline recovery and incompatible-device refusal. |

A LAN can connect a device to an execution host. Local execution needs a
compatible target and packaging on each device. No single executable here
covers arbitrary LAN devices.

## Follow-up measurements

The next reviewed Hepta source, `6ea8a58c4eb0f5a3d6ab760d8e3dd6fc1cfc06d8`,
passed the original 11 cold checks in 125.814 seconds. Its first three
generations and both changed-source successor hashes matched the observations
above. The paired [Runtime candidate](https://github.com/TrillionniumFoundation/hepta-runtime/commit/7a8aecafc5b46b87dc913d4ed77f653b656ab8a4)
verified the 12-tool catalog against actual worker discovery. The
[host sample](../experiments/hia_affine_hosts/README.md) reproduced the same
66,265 returns on all seven configured endpoint runs for the portable example.
No phone was present among these Linux and macOS endpoints.

The [HIA selector](../experiments/hia_plan_selection/README.md) now makes the
final decision between direct, v5 and leaf under a supplied minimum saving
and explicit charges. Its recorded retrospective replay ties fixed leaf exactly
on the second sample. Missing lifetime costs lead to retention of the incumbent.
This is an experimental decision function with no authority to adopt code.

The modular producer also reuses one fresh source observation within a check.
Generation and Core still retain independent source snapshots and must match
the reopened M0 file identities and bytes. No observation survives across checks
as a substitute for reopening the sources. In six alternating passes on the
same 1,124 files, the number of file reads for a recheck fell from 3,372 to
1,124. The median fell from 541 to 236 ms. These measurements omit the rest
of the installed worker, transport and journal. Later implementation changes
require their own full replay and matching Runtime source pin.

### Fifth composition and selfhost selector

The following measurements use fixed revisions. A later change to the checkpoint
writer or to the source closure requires another run. The reported hashes let an
operator compare the original private records. They are not public attestations.

* [Hepta 46d9136](https://github.com/TrillionniumFoundation/Hepta/commit/46d9136b1764351053d092ed17b5525b01f2be59)
  and [Runtime 22f1188](https://github.com/TrillionniumFoundation/hepta-runtime/commit/22f1188653f55c8ef5f3a7b4f6f13d9e8e3fbf38)
  were checked out separately. One Linux x86-64 host passed the eleven original
  cold checks in 87.351 s. Another reached the unchanged 180 s limit twice,
  including after the Rust build finished. Both failures retained six checks.
* The successful host completed 38 M0 and 175 generational calls. Each of M3,
  native Core and native JSON/Core withheld publication on controlled interruption,
  then published on fresh recovery. Five native cases, two positive packages
  and twelve rejection cases passed. The direct worker passed 19 checks across
  73 processes. Worker report SHA-256
  `b958cd3a138b753742836df0c3b0ab60b2b986c04118fe8671d5c0ed5b44ae58`.
* The actual fifth-profile Rust stdio MCP client reached a Python worker through
  private loopback SSH in three sessions. All 30 checks passed, including
  controller restart, fresh worker replay, fresh refusals and preserved source
  identity. There were 155 tool calls in 506.692 s and no cleanup errors.
  The 104 hia_read calls accounted for 261.761 s. We also reran the original
  Runtime selection functions through mcp_owner_binding against the retained
  records. The transport report was 30,894,251 bytes with SHA-256
  `7be47bc5e641a5164f1209f594b892855397e34d4f77837250f08dfe9642d822`.
  This development profile produced the expected 7,496 and 629,272 byte objects.
  It executed neither. Neither GitHub CI nor a production service was qualified.
* Separately, the cold B3 compiler generated the [HIA decision function](../experiments/hia_plan_selection/choose.hepta).
  [Runtime 8905d15](https://github.com/TrillionniumFoundation/hepta-runtime/blob/8905d1578b04078c78391867e5159b5d65bc933d/docs/HIA_SELFHOST_SELECTOR.md)
  reproduced the same 1,624 byte object. All 155 test invocations matched the VM
  and integer oracle. These invocations are independent of the 155 MCP requests.
  The 968 bytes of machine text cover 176 instructions. Z3 4.15.4 and cvc5 1.3.1
  both returned unsat for the six-word machine/Core and Core/objective
  disagreement queries. This result depends on the fixed object and model
  assumptions. It does not cover the production loader or all B3 emissions.
* On Hepta `6ea8a58`, the original counted-call Lean 4.19 gate completed both
  cases and all six principal rejection checks on a separate Linux host in
  531.16 s. Report SHA-256
  `fe45d524d581bfb13b5cb6a9a4047974fd3b4155aeefb917176fd8cc8b543fbe`.
  Local physical-heap replay on `46d9136` hit the shared 60 s limit in
  all three samples. Neither changing the time limit nor combining smaller
  diagnostic runs is a substitute for that check.

The [Android JNI experiment](../experiments/hia_android_affine/README.md)
now packages a Java API and a single arm64 JNI library in an AAR. One desktop
JVM using a Linux counterpart and a CPU emulator executing the Android library
passed 41 vectors and four smoke checks. Android installation, ART and Bionic,
physical devices and LAN behavior remain untested.
