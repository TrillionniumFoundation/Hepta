# HIA contextual optimization and native replay

These are development measurements for separately pinned source pairs. This
directory is a review kit. Use separate clean checkouts at the listed commits
when replaying experiments. Adding the kit to either compiler checkout changes
its source inventory.

| Workload | Hepta | Runtime |
| --- | --- | --- |
| Scalar plans, primary transport, Android | [3f622ab](https://github.com/TrillionniumFoundation/Hepta/tree/3f622aba742181d329ff87e59e1868bad097c658) | [9db1a70](https://github.com/TrillionniumFoundation/hepta-runtime/tree/9db1a70606c6710b77e4b4fcb53a6b59995e623d) |
| Capacity v97 | [13e4401](https://github.com/TrillionniumFoundation/Hepta/tree/13e44015971731d0e0e2efe6ef74fc8e868eb507) | [37b0be9](https://github.com/TrillionniumFoundation/hepta-runtime/tree/37b0be91a5c20335a60bcbe6df870b1fb3825037) |
| Capacity v97 M3 and discovery | [0ef53ce](https://github.com/TrillionniumFoundation/Hepta/tree/0ef53ce37e3faf910b85c13d7d74c731cc16f481) | [69204b8](https://github.com/TrillionniumFoundation/hepta-runtime/tree/69204b81f1cbf0a3cb40ec60a556a1cf44401a2c) |

## Six fewer HIA operations

The [short HIA implementation](compact/choose_short.hepta) changes two eligibility
checks and a gain check using unsigned-width identities. The independent
[scalar CFG check](compact/equivalence.py) at Hepta
[b190976](https://github.com/TrillionniumFoundation/Hepta/tree/b190976c89de8ff552c8b501d6d7f032986f2e23)
verified the two Core programs and rejected four incorrect comparisons.
The [v97 bootstrap](choose/CHOOSE_V97.md) emitted the exact 1,624-byte
baseline object after explicit normalization and export. The new object is
1,448 bytes. The [static checks](compact/README.md) cover both the
implementation and the independent integer objective for the short function.

The retained objects are fixed hex data. Review all 60 pairs without loading
them via `python3 -I -S -B compact/timing/benchmark.py --review compact/timing/paired.json`.
The [paired measurements](compact/timing/README.md) found median reductions of
15.86% and 24.24% on two logical CPUs of one host. These time the decision
function itself. The three-kernel lifecycle measurements below use a different,
earlier v3 plan and already include the effect of selecting an implementation.

## Decision

Reuse an admissible verified image first. For an unavailable implementation,
charge the cost of compilation, validation and switching against its expected
remaining work. Keep the incumbent when the required evidence is missing.
In the cached stream, the contextual policy spent 4.406 s versus 3.578 s
for cached leaf. These three scalar kernels do not support adopting the policy
over a reusable static specialization. The HIA selector, VM and integer oracle
agreed. This agreement concerns the decision rule. It cannot establish that
the input cost estimates generalize.

| Experiment | What it measures |
| --- | --- |
| [Hot scalar batches](performance) | Two new 30-round passes with fixed choices. Recompute via `python3 -I -B performance/audit_results.py`. |
| [One-shot and cached work](lifecycle/README.md) | Interleaved independent arms, three request lengths, actual build, validation, loading and retirement costs. |
| [v97 generations](generations/README.md) | A separate, source-pinned 19-stage development run with 175 native calls. Reconciled all 350 guarded backings, 20 process cleanup receipts and 72 full-buffer pairs. |
| [Primary transport](observations/transport-3f622ab.json) | Three private loopback SSH sessions, 155 MCP calls and no generated-object executions. |
| [v97 local trials](observations/v97-local-comparison.json) | Capacity boundaries and the observed local 180 s timeout. |
| [v97 second machine](observations/v97-remote.json) | Source-only cold replay, M0, core, admission and worker observations on another machine. |

[Second host observations](observations/v97-second-host.json) include the
repeated cold run, both opt-in v97 profiles over private localhost SSH and
two feature modes of the Rust provider tests. The first machine's simultaneous
transport trials went on hold. In the second machine's fresh environment,
106 calls across 19 checks and 109 calls across 23 checks completed with
zero cleanup errors, leaving emitted-object execution disabled. The
[separate reconciliation](observations/v97-second-reconciliation.json)
checks a second 175-call chain against that installation.

The receipt summaries in [observations](observations) omit private paths,
commands and raw process records. They cannot authorize installation, identify
the execution host independently or stand in for original admission records.
The generation experiment uses the pinned capacity producer from 13e4401,
never the classic M3 installation selector.

## Offline Android review

Build the [demonstration AAR](../hia_android_affine/README.md) in a separate
clean 3f622ab checkout. Write its output to this directory's
`android/hia-affine.aar`. The expected archive SHA-256 is
`beabb8b265e4594f5709911156bdcd7850d98096a06e749e12726da57e87b8a4`.
Keep local binaries outside version control. Run from this directory with
the path to the pinned Hepta source as the first argument of the static
checker. Use Python 3.12 with pyelftools 0.32, z3-solver 4.15.4.0, cvc5 1.3.1
and Unicorn 2.1.4.

```sh
python3 -I -B android/check_affine.py /absolute/path/to/3f622ab android/hia-affine.aar
python3 -I -B android/replay_cvc5.py
python3 -I -B android/emulate_affine_pages.py
python3 -I -B android/test_affine_apk.py
```

The [two emulated page layouts](android/ARM64_PAGES.md) and
[synthetic APK controls](android/APK_CHECK.md) cover a fixed arm64 JNI
function. Device installation, the final APK, signing, ART and iOS deployment
remain separate obligations.

## Matched native comparisons and follow-up checks

The [six-way comparison](compact/baselines/README.md) is a separate experiment
from the original and shortened B3 pair. On the two logical CPUs, the median
paired duration ratios of shortened B3 to the Rust mask version were 3.83
and 4.28. The C++ mask comparisons were 3.42 and 3.56. This includes the B3
external entry wrapper. Retain both the failed concurrent transport runs and
the [serial follow-up](observations/v97-serial.json). The latter completed all
106 and 109 calls with no cleanup errors. It does not establish concurrency
reliability. The [ELF writer observation](observations/elf-arena.json)
covers selected in-process callers only, on another source branch.

## Explicit register plans for the same HIA source

The [offline context and verification tool](register/README.md) takes a
bounded plan on stdin. It has no installation or execution authority. A
[separate checker](register/independent/README.md) decodes all 86 bytes of
the fixed x86-64 body and compares its result to a widened cost rule. The
[four-way benchmark](register/timing/README.md) retained all 256 batches.
On this function the median paired time fell by 77.88% and 78.87% versus
shortened B3. The comparison with Rust varied by logical CPU.

The [AArch64 register plan](register-arm/README.md) binds the same Core
and corpus, checks 19 instructions and emulates 4,096 calls. Both plans are
specific to this selector. Neither plan changes the installed backend or
establishes real mobile performance.

## A common scalar source across six object targets

[weighted.hepta](six-targets/README.md) produces the same canonical Core
under two separate clean checkouts. The five-target builder and opt-in
Windows x64 COFF emitter yield four distinct instruction images across
six targets. Each image matched the same 43 rows under emulation.
The extra Windows control swaps R8 and R9 and observes an incorrect
result. No physical device, signed deployment or LAN exercise is claimed.

## Native loading and scalar translation checks

For the same four-argument source the [Linux x86-64 loader](portable-loader/README.md)
verified the linked image and all 4,139 calls against independent unsigned arithmetic.
The [Windows DLL](windows-linked/README.md) gave the same output digest under
emulation at two image bases. Only the Linux test used a system loader.

The [scalar planner](scalar-general/README.md) accepts an explicit bounded
register plan or constructs one for single-block u64 arithmetic. It records 47
distinct programs and 49 object and linked-image pairs. The Z3 checks cover
245 obligations. The separate cvc5 decoder checked 49 return-value equivalences.
All 21 negative controls were rejected. These checks cover this scalar subset and
its stated ABI assumptions. The linked candidates in this experiment were
checked statically, so their instruction sizes imply no timing result.

The [Android arm64 check](portable-extra/README.md) linked the same source
into a 2,000-byte ELF shared object and resolved its export under simulated
4 KiB and 16 KiB mappings. The two mappings matched 8,278 calls in aggregate.
The constrained A64 model also passed two solver checks. The system loader,
a physical Android device and a LAN service remain outside this experiment.

## Reconciliation of the earlier capacity-v97 transport run

The [read-only reviewer](owner-recovery/README.md) examined the original
private files without restarting either call. The [redacted results](observations/v97-original-terminal.json)
confirm that Direct call 52 completed a 65,536-byte page at offset 589,824.
Its retained response matches the full artifact. The exit witness covers
the exit record only. Core call 25 actually timed out, with code 124 and no
stdout. Both original MCP runs retain HOLD.

A [concurrent replay](observations/v97-concurrent.json) using the same
compiler source, Runtime binary and host passed 19 Direct checks and 23 Core
checks. The prior [sequential run](observations/v97-serial.json) is retained
separately. The replay includes aggregate host pressure observations.
One successful concurrent run does not isolate the original failure cause or
establish a reliability rate. No credentials or private job paths are included.

## Same-program comparison, rewrites and hardware

The [three-way comparison](scalar-compare/README.md) verifies all 141
function bodies against the same 47 arithmetic programs. The [bounded source
rewriter](scalar-simplify/README.md) shortened 28 bodies. Eight unresolved
drafts were held back. [Three native timing runs](scalar-timing/README.md)
compare the original plan, the selected code and unchanged Rust and C++
references. The rewrites reduced paired median times, but the selected HIA
code remained slower in the aggregate on both tested logical CPUs.

The [macOS arm64 run](weighted-macos/observed.json) and Linux x86-64 native
loader produced the same packed digest across 4,139 calls. The [Android JNI
experiment](weighted-jni/README.md) has an explicit four-argument bridge and
a matching Java method. A Linux JVM and two emulated arm64 layouts agreed.
A physical Android runtime and iOS device are still untested.

## Entry points for an agent

The [discovery example](agent-discovery/README.md) starts at a clean Python
Worker, consults the public catalog and requests program revision, verification,
a v5 register plan and emission through the default direct backend. It checks
all 256 inputs. Code size fell from 246 to 148 to 134 instruction bytes, while
all shared objects remained 13,712 bytes. The original wins the tie on the
declared metric. This is a deterministic client with a known rewrite. Its
60 requests do not measure the ability of a new model to learn the language.

The [syntax experiment](syntax-trial/README.md) preserves explicit modulo
arithmetic, identifiers and definition order in a local block. The 94 source,
Core and object round trips include 75 different inputs. The 47 original
programs used 29.7% fewer text bytes in aggregate. Some short programs got
longer. The experiment leaves the official grammar unchanged.

## Hardware observations

[Seven configured runs](fleet-weighted/README.md) of one fixed package
matched 28,973 results and 14 argument-order checks on Linux x86-64 and macOS
arm64, counting the first macOS observation once. All runs repeat one
4,128-input set. Only three receipt contents are distinct. This does not
count physical devices or show phone, local network or peer discovery support.

## Current source pairs and native checks

- [Capacity v97 M0 and M3](capacity-m3) binds two independent installations
  and ten full development runs. The Rust MCP qualification totals 1,170
  calls and 238 checks, with no emitted-object execution. Earlier holds and
  incomplete attempts remain separate.
- [One bounded edit](plan-evidence) crosses two recorded Worker profiles,
  in-memory JSON/Core replay and a fresh 43-job Rust MCP session. The
  [independent object review](m3-object-review) checks all 256 inputs and
  the call and stack assumptions of the actual two emitted functions.
- [Secondary solver run](scalar-fallback) resolves the eight held proposals in
  a separate configuration. The [two additional timing runs](scalar-timing)
  place the new 47-function median near Rust and slightly behind C++.
- [Ten native HIA helpers](explicit-native-plan) check register decisions
  and emit fields for a bounded u64 subset. Python still drives the plan and
  packages output. Neither production selection nor service authority changes.
- [Android bytecode and JNI](mobile-arm-review), [iOS input platform checks](ios-weighted)
  and [Apple SDK links](ios-apple) cover different parts of the delivery path.
  The platform work uses its own [d313bc8 checkout](https://github.com/TrillionniumFoundation/Hepta/tree/d313bc8192a4c54c180339c4d7f8c880d84df745).
  No physical phone result is claimed.

## Unified source and proof experiments

- [MCP observation](ssh-observation) checks six additional sessions of the
  qualification driver against the same M3 installation using a new Rust
  binary. The original failed runs stay in the record.
- A [native plan loop](native-plan-loop) and [native ELF writer](native-object-loop)
  move the traversal and single-symbol object publication into HIA.
  The latter has 180 controlled cases on [9628db1](https://github.com/TrillionniumFoundation/Hepta/tree/9628db1b819d5b7c1d2ea5fdb2836c347795802a).
- [Agent contract](agent-contract) and [stdio preview](agent-stdio) cover
  discovery, source positions, verified repairs and closed module interfaces.
  The preview is a separate read-only service on that unified revision.
- [Supplied ARM64 objects](arm-supplied) compare Android, macOS and the
  two iOS platforms under bounded solver checks. [Signed delivery](device-delivery)
  and [different code versions](device-upgrade) exercise rollback under a test
  root. To replay delivery, first regenerate weighted-five.zip following
  [the six-target instructions](six-targets). No production keys or device
  authorization are included.

## Replaying the unified pair and agent plans

- [Unified pair](unified) records ten fresh qualifications on two Linux hosts.
  These sessions each had their own server process.
- [V2 context](agent-v2-context), [explicit machine plans](agent-machine) and
  [independent review](identity-review) cover the ten-tool read-only stdio
  experiment. The paired receipts bind exact text, Core, plan and object
  bytes. This service does not change the Rust operator's tool allowlist.
- [Multi-symbol objects](native-batch-object) and [internal call relocations](native-call-object)
  extend the HIA writer. Host-side binding and final linking are separate.
- [Six and seven target bundles](six-qual), [Linux wrapper proofs](six-linux-proof)
  and [local rollout simulation](device-loopback) distinguish container,
  machine model and scheduling evidence. No LAN discovery or physical device
  result follows from an in-process or local-pipe experiment.

## Dispatch, linking and public ABI checks

- [One Rust server at a time](single-runtime) compares three Runtime commits
  on two installations. The interrupted cases check the original durable jobs.
- [Internal text linking](native-link-loop) moves symbol resolution and rel32
  patching to the HIA controller. It checks 35 distinct objects against GNU ld.
- [Windows caller and DLL](six-windows-link) and [Apple caller and images](six-apple-proof)
  use actual links and bounded instruction models. Neither experiment executes
  a produced image. Check input platform metadata before Darwin linking.

## Rechecking Runtime changes and exact plans

- The [dispatch revision](dispatch-pair) repeats ten fresh MCP qualifications
  with the same installed workers. [Concurrent duplicates](single-runtime/DEDUP.md)
  check that repeated read calls preserve the original job. The [admission
  model](dispatch-model) tests the stated transitions and lists proof assumptions.
- [Machine syntax](machine-syntax) freezes 96 explicit layouts, then recovers
  every plan in a new client session. [Feedback timing](scalar-feedback)
  introduces one or eight dependent streams into the 47-function comparison.
- [Seven target links](six-linked-summary) collect nine real offline links
  and separate historical execution evidence. The included [Linux](six-linux-link)
  and [Android](six-android-link) drivers check the caller and final image.

## Two-module output and a held-out policy

- [HIA module pair](native-link-pair) reuses the typed module producer and static
  linker in a single HIA entry. Six accepted cases yield complete 4 KiB ELF
  images. No final image is run.
- [Nine explicit alternatives](scalar-factor) record same-round comparison,
  slower cases and prior proof timeouts. A [fixed policy](scalar-context/protocol.json)
  specifies the next input seed, contexts, fixed baseline and acceptance rule
  before the additional measurements.

## Held-out result, process entry and target selection

- [Context decision](scalar-context) reports HOLD on both new logical CPUs.
  The four differing cells regressed against the strong fixed policy.
- [Linux process entry](native-link-entry) separates six function contracts
  from an initial stack and register contract. Only one entry has no arguments.
- [Apple platform inputs](platform-contract) checks both sides of a link.
  [Device selection](device-target-selection) rechecks the selected object
  against explicit registrations on each end of a local pipe. Neither step
  demonstrates a smartphone installation.

## Source regression, typed module frames and local recovery

- [Source regression](source-regression) compares 52 commands across multiple
  runs, including prior failures. The six-target branch passed all 52 on B.
- [Frame writer](native-module-frame) adds ten HIA functions ahead of the pair
  linker. Original source bytes and a typed declaration replace prebuilt frames.
- [Approval persistence](device-persist) uses a higher authorization sequence to
  restore a previous version. The two-store rollback experiment remains recorded.

## Integration replay and remaining admission boundaries

- [Six-target pair](integrated-pair) rechecks all five M0/M3 profiles from
  clean builds on each of two hosts, with two new installation lineages.
- [Two v2 inputs](native-module-source) produce objects and images without
  caller-supplied frames. Graph agreement alone cannot authorize a full Core.
- [Zero-argument start](native-link-start) binds explicit build-time values
  before entry. No operating-system argument decoder is implied.
- [External approval sequence](device-floor) reconciles dual local rollback
  while the third history survives. Simultaneous loss of all three is retained.

## Explicit v5 plans and full module admission

- [General stdio](general-stdio) exposes four plan tools. [Corpus replay](v5-corpus)
  records the entry, capacity and plan for each of 405 sources. [ELF map](v5-byte-map)
  traces instructions back to Core positions for a ten-object sample.
- [Bootstrap](v5-bootstrap) isolates explicit placement in the initial seed
  from the actual plan used by each succeeding generation.
- [Paired recovery](paired-runtime) records cancellations before admission,
  duplicate requests and cold recovery on two Linux machines.
- [Module admission](native-module-admit) checks an entire program before
  its object phase. [Runtime argc](native-entry-argc) models a separate entry
  using the Linux initial stack. Neither experiment executes the output image.

## Context selection and externally specified decisions

- [Held-out switch](scalar-switch) retains the failed aggregate criterion even
  though five of six measurements passed. [Branch and loop timing](v5-native-compare)
  compares the direct emitter with separately optimized Rust and C++.
- [WSP decisions](v5-wsp) replays the three new Runtime gates, both linked plan
  variants, independent bit-vector rules and a separate fixed-image native test.

## Native handoff, borrowed buffers and matched specialization

- [Native handoff](native-module-handoff) replaces the host between two
  module phases and retains the original two separately checked Core programs.
- [Borrowed buffers](v5-borrow-proof) checks ten final images with the
  existing Safe Core verifier and a separate model of stack and caller memory.
- [Specialization](v5-specialized) compares source-level algorithm changes
  against matching Rust and C++ implementations, including an effect mismatch.

## Corrected pairing and component checks

- [Source pair](pair-gate) reproduces an omitted tool in the previous support
  manifest and rechecks both identities with the revised Runtime checker.
- [One controller](native-module-unified) joins parsing, complete Core
  admission and emission for a restricted two-module scalar language.
- [Aligned entries](v5-alignment) keeps default rejection while testing an
  explicit layout. [Two borrows](v5-interference) composes fixed machine traces.
- [WSP comparison](v5-wsp-timing) retains all block timings for five implementations.

## Reusable assembly units and short scalar paths

- [Controller replay](bundle-replay) exports and reads back the large controller
  without relaxing the ordinary parser or bypassing whole-program verification.
- [Leaf comparison](v5-wsp-fast) tests explicit instruction choices in three
  layouts. The apparent clock advantage over Rust changes direction.

## Fresh v97 pairing, composition and scheduling

- [Fresh pair](pf-pair) repeats five transports on each host after checking
  the dynamic source inventory, and replays all 52 source commands on B.
- [Composition](native-module-composition) checks how two verified projections
  bind to a common 310-function document. Direct whole-program admission still refuses.
- [Pair scheduling](native-borrow-schedule) verifies a fixed HIA function over
  view descriptors, with explicit allocation and lifetime assumptions.

## Revised recovery and explicit instruction plans

- [Single-server recovery](pf-runtime) rechecks all six trials on each host
  with the revised source pair. [Batch admission](native-borrow-batch) proves
  a bounded grouping rule under externally supplied permissions.
- [Composition and linking](native-module-composed-link) checks cross-page
  calls in a 310-function static image without running it.
- [Instruction plan](v5-leaf-plan) binds 53 explicit plans to actual object
  bytes and distinguishes direct assertions from indirect consumer attribution.
- [Mobile transport](device-tls) replays 24 pinned loopback TLS exchanges
  through the offline verifier with independent status reads and two lost
  responses. No physical device or LAN discovery was involved.
- [Runtime leaf MCP](https://github.com/TrillionniumFoundation/hepta-runtime/tree/d63f2221431a2dbe30f6c3b773888b77cee99ae4/experiments/hia_leaf_mcp)
  exposes diagnosis and repair with the official Python client, plus offline
  compatibility replay against all 53 instruction plans. No service was installed.
- [HIA relocation and ELF assembly](native-module-call-fixups) generates both
  merged ET_REL files and their relocated text in the Core VM. The two input
  identity lists and PLT addresses remain trusted host inputs.
- [HIA release policy](native-device-admit) checks typed version transitions
  and routing decisions against signed fixtures, without installation.
- [Arm leaf plans](v5-arm-leaf) emits six plans for five targets, including
  two clock implementations from the same Core. The 30 target records bind
  24 distinct files. This experiment checks models and bytes only.
- [Shared return contract](v5-leaf-contract) proves two explicit machine
  plans against one Core, checks nonempty preconditions and per-architecture
  budgets, and binds their object bytes on six targets.
- [Fixed Runtime Cargo checks](pf-runtime-cargo) cover two feature settings.
- [Apple execution kit](v5-arm-run) and [Apple Silicon observations](mac-arm-leaf)
  preserve two 2,112-block HIA/C++ runs and the separate iOS SDK link checks.
- [Partitioning in HIA](native-module-partition) admits 126 + 184 definitions
  under the unmodified Core limits, with a 218-function whole-program control.
- [Composed memory model](native-memory-compose) binds four actual workers to
  a 14-argument research entry and 180 interleavings. Keep this ABI isolated.
- [Arm plan changes](v5-arm-tune) and [conditional comparisons](v5-arm-ccmp)
  cover two additional balanced 16,896-block rounds on Apple Silicon.
- [Unified opt-in MCP](https://github.com/TrillionniumFoundation/hepta-runtime/tree/9021862e6c591c9e8b2637cf70df571dae6409e0/experiments/hia_leaf_mcp)
  adds contract discovery, checking and choices to the default six leaf tools.
- [Complete WSP contracts](v5-arm-complete) check quality masks and FOSD
  eligibility across explicit x86 and Arm plans on the same Core.
- [Apple Silicon reference comparison](v5-arm-rust) uses identical HIA
  objects and streams for the Rust and C++ counterparts.
- [Native module facts](native-module-facts) derives definition, type,
  effect and call metadata from canonical bytes in the HIA VM.
- [Parameter transaction replay](wsp147) rebuilds two pinned ELF variants
  and checks 2,806 synthetic calls each, including full recovery and refusals.
- [Versioned batch admission](native-memory-grant) gives the 14-argument
  selection rule its own symbol and checks a distinct 22-argument grant entry.
  Publishing the proposed state atomically remains an external obligation.
- [Four endpoint receipts](device-live) bind one signed, review-only package
  to Linux and macOS observations. The HIA selector checks 1,296 replay cases.
  No installation, unregistered discovery, or physical phone was exercised.
- [HIA stage controller](native-module-resume) checks the order of work,
  builds requests for the external digest service, validates replies and
  resumes both real module inventories from disk in a fresh interpreter.
- [Linked parameter transaction](wsp147-proof) relates Core loops to 768
  decoded instructions using two solvers and induction. It gives refusal
  and full-write guarantees under explicit caller and memory conditions.
- [Twelve-tool Runtime experiment](https://github.com/TrillionniumFoundation/hepta-runtime/tree/7edfe364f4aa7a49e76fa9629bf5cd0300548807/experiments/hia_leaf_mcp)
  adds explicit WSP budgets, single-line plan edits and per-target PC lookup
  to the optional local agent interface. No production route was changed.
- [Synthetic transaction recovery](wsp147-recovery) exercises 209 process
  interruptions and one seven-interruption sequence with the original store.
  Restoring the parent does not clean up orphaned temporary files.
- [Mobile development kit](wsp-mobile-kit) packages five checked ARM functions
  for Android and iOS with 892 test rows. Two Apple SDK link runs agree.
  The libraries have not been run on either phone platform.
- [Resumable controller image](native-resume-image) checks its full direct
  x86-64 object, the fixed shared image and the original 46 bodies plus
  a two-function four-page adapter. VM and image evidence are separate.
- [Mobile CPU replay](wsp-mobile-model) checks Android JNI under two page
  sizes and both Apple archive slices in Unicorn. It does not start ART,
  dyld, an operating-system simulator or a phone.
- [Static segmented review](segmented-review) checks 310 real bodies with
  two unit boundaries and a separately pinned 218-function control. It
  rechecks client-proposed fixes without granting execution authority.
- [Native control replay](native-resume-run) compares 59 real transitions
  on the reviewed controller to fresh VM outputs, including process restart.
- [Registered temporary files](wsp147-owned-temp) tests a forward-compatible
  recovery extension under explicit ownership assumptions in a local lab.
- [196-word transaction](wsp196-proof) checks the new 768-instruction path
  and compares its recovery protocol with the 147-word version.
- [Runtime d4c9c74](sync-runtime) repeats cold trials, all ten local MCP
  paths and both Rust test configurations on the indicated source pair.
