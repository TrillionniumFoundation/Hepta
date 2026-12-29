# HIA: current implementation and acceptance

## Verified paths and remaining host dependencies

| Path | Reproduced result | Remaining boundary |
| --- | --- | --- |
| [M3 installation and Agent reconstruction](../experiments/hia_m3_agent/README.md) | 38 verified 14-step installations including [7c10082](evidence/hia-native-7c10082/m3.json). Each rebuilt the compiler and Agent across three generations. | The private compiler produced the executable successors. The three Worker objects were inspected as data. |
| [M3 through Store recovery](../experiments/hia_m3_store/README.md) | Rebuilt the service, controller and Store from the Agent's executable compiler. Each trial covered both journal backends, three crash windows, five rollback checks and three acquisition races. | The host supplies admission, transport and a fixed compatibility checkout. The v4 Worker uses host framing. |
| [Native Worker builders](../experiments/hia_native_worker_build/67e4f77/README.md) | Eleven selected builders reproduced 25 products via 119 sealed commands. Each qualified run includes 372 original tests, 199 selected replays and 42 joint ledger tests. | Host authorization and publication. Qualification depends on the tested Python and SQLite versions. |
| [Rust MCP to Linux Worker](evidence/hia-mcp-67e4f77/README.md) | A macOS controller and a Linux control each exercised both kinds of lease through rollback. [Readback](evidence/hia-mcp-67e4f77/readback/README.md) matched 11 retained artifacts across 36 pages. | The [local Rust adapter](../rust/hia-local-f0/README.md) is opt-in and relies on an existing local owner. |
| [Interrupted SSH observations](evidence/hia-mcp-67e4f77/interruptions/README.md) | Eight controller restarts recovered four running observations and four withheld answers. Both runs ended with zero active leases. | The operation ID was already known. Cancelled and expired observations were left unresolved. |
| [Complete pipeline over SSH](evidence/hia-mcp-67e4f77/pipeline-v5/README.md) | On each route the controller read the four-page manifest and 39 resources. Both emitted the same 936-byte ELF object as the native reference. | The complete pipeline and the three-helper lease selection are separate. The object was never executed. |
| [Dedicated encoder installation](../experiments/hia_installed_encoding/README.md) | 12 installations, 2,052 Worker requests, 276 native children and 1,000 borrowed-buffer solver replays. The paired release compares six products and checks rollback. | The host admits sources, controls the qualification and transports Worker calls. The release uses explicit selection. |
| [Flat compiler entry](HIA_SELFHOST_FLAT.md) and [callee bodies](HIA_SELFHOST_FLAT_BODIES.md) | 52 entry blocks and 1,468 other blocks. All 1,814 direct call sites meet callee input conditions. The computed stack bound is 69,784 bytes. | Local correspondence for finite executions on the specified machine model. The [progress checks](HIA_SELFHOST_FILL.md) use specific bootstrap profiles. |
| [Installed source scans](../experiments/hia_scan_installed/README.md) | Four hosts scanned 507 HIA files and 5,220 other files. HIA median time ranged from 2.82% faster to 6.14% slower than the fastest explicit SIMD control for each input and count. | In-memory counting, with UTF-8 validation outside timing. See the separate workspace reader comparison below. |
| [Android encoder queue](../experiments/hia_a64_tool_delivery/README.md) and [linking](../experiments/hia_a64_relocation_delivery/README.md) | The phone built four encoder executables. Eleven link jobs applied 99 CALL26 relocations to a fixed caller and matched 868 integer cases in each of two modes. | Android API 36. The scalar objects have no relocations. General ELF linking remains outside this test. |
| [Private Android installation](../experiments/hia_a64_private_install/README.md) | Two versions with 18 executables apiece. Installation, upgrade and rollback together reproduced 5,208 returns. Interrupted activation was tested on each side of rename. | Private directory and process restart. System installation and physical power loss remain untested. |
| [Mach-O from Android](../experiments/hia_a64_darwin_delivery/README.md) | Linux reproduced all 11 phone-generated objects. Apple Silicon ran both 868-case trials successfully. | Linking used macOS tools. Device execution on iOS remains open. |
| [HIA lease transition checks](../experiments/hia_owner_transition/README.md) | Both hosts ran all nine changes before journal mutation. The native program refused 564 of 579 test inputs as expected. Five refused transactions preserved both projections. | Host identity checks, serialization and native lease binding remain. Private integration only. |
| [Managed lease transactions](../experiments/hia_store_owners/README.md) | Two hosts ran the native u8 test, the three crash windows, three six-process races and unfinished calls. Each passed 15 extra controls. | One private 256 KiB projection. Host ownership logic and test-only constructor selection remain. |
| [Current Agent with an HIA journal](../experiments/hia_store_current/README.md) | Three ordinary Agent cases, eleven controls and sixteen fresh local Worker processes checked the v4 bundle, journal restart and interrupted calls. | Private Store constructor fixture. The Worker uses host transport framing. The v4 selector does not authorize a different database. Managed leases remain unsupported here. |
| [HIA journal client](../experiments/hia_store_journal/README.md) | Across four trials the same 125 requests and decisions covered 56 SSH records, rollback, duplicates and conflicting data. | A private Store reopened for each request. Two opaque receipt fields varied by run. |
| [Typed Store release](../experiments/hia_store_typed/README.md) | Two native builds of ten read-only members passed ten historical Store tests each and rejected 186 malformed frames. | Historical Python compatibility host with transient test state on tmpfs. |
| [Artifact publication, capture and Worker request admission](../experiments/hia_direct_artifacts/README.md) | Two hosts installed and repacked the same ten files. Both passed the nine original Store and Worker tests plus 265 refusals. | The compatibility host uses historical Python. The current Agent still defaults to SQLite. |
| [Single-seed Store installation](../experiments/hia_direct_companions/README.md) | Two hosts built, installed and activated an eight-file Store release. Each passed 33 installed calls and reconstructed the package before and after testing. | Private native CLI. The typed Agent and public Worker remain separate. |
| [HIA Store engine and modules](../experiments/hia_direct_store/README.md) | Both builds reproduced 25 units, all four modules and the 1,025,895-byte Store executable. The original suite passed 33 calls on one host. | The separate replay below rebuilds all three companion programs. The SQLite default is unchanged. |
| [Store companions](../experiments/hia_store_companions/README.md) | Both HIA builds reproduced 55 files, including three executables. Each passed 33 original Store calls with the rebuilt companions. | One Linux host. Bash supervises the native commands. Original reference products are used for comparison. |
| [Seed to service and v26 controller](../experiments/hia_direct_controller/README.md) | Two hosts rebuilt the service and a 20-file controller package. Each recovered the package using the installed tools and checked 681 stdio calls, 362 schema cases and seven service launches. | Trusted compiler seed, catalog and shell transport. The complete Worker and Store are separate. |
| [Seed to installed release](../experiments/hia_seed_release/README.md) | Two Linux hosts rebuilt the compiler, Agent, direct service and all eight release members from one compiler seed and text. Flat and executable packages each contained 11,803,057 bytes. Each run verified three selections. | Private Linux x86-64 trial with shell transport and a trusted compiler seed. The controller is checked in the combined build above. |
| [Cold replay before M0](evidence/hia-native-c3c4409/README.md) | The driver and independent audit now both reject a recorded 190.396 s replay. The child succeeded within its separate time limit. | This attempt is excluded from accepted installations. |
| [Managed process calls across two machines](../experiments/hia_managed_worker/README.md) | A macOS ARM64 client and Linux x86-64 M3 Worker completed 38 distinct jobs. The 7,496-byte object matched the SSH trial and both proof checks passed. | Existing process API. The separate Rust MCP trials above exercise cross-host routing and restart. |
| [Rust MCP and OpenSSH on 439ec91](evidence/hia-mcp-439ec91/README.md) | Nine profiles with Runtime ea03612 passed 287 checks. The audit reconciled 512 distinct terminal jobs, 585 calls and 3,257 pairs of journal entries. It rejected 108 altered records. | Private OpenSSH sessions on one Linux host. Separate observations of the registered Worker cover a different implementation. |
| [SSH matrix on 4a93725](evidence/hia-mcp-4a93725/MATRIX_4A.md) | All nine selections passed across 56 private Linux SSH sessions. Every one of 1,534 terminal jobs matched the controller. | Loopback OpenSSH. Cross-host validation below includes two distinct 46-job lease runs. |
| [Rust MCP and OpenSSH](evidence/hia-mcp-9874cb6/README.md) | Nine profiles, 56 sessions, 287 checks and 512 distinct terminal jobs on 9874cb6 with Runtime ea03612 | Single-host matrix. See the separate trials below for two-machine results. |
| [Runtime resource preflight](evidence/hia-mcp-e61e613/preflight/README.md) | 126 tools and 217 discovery pages across four Linux profiles. | The ordinary selection used the original CLI. Checked discovery used a separate adapter. |
| [Checked release over OpenSSH](evidence/hia-mcp-e61e613/checked/README.md) | Two controllers and four workloads each. All 176 original jobs, 64 restart replays and 400 solver replays matched. | Explicit Runtime 38390c14 profile on development hosts. |
| [Compiler f0 over Rust MCP](evidence/hia-mcp-e61e613/compiler/README.md) | macOS to Linux and Linux loopback completed 56 distinct SSH jobs, 18 restart replays and 12 cold consumers. Both produced the same 361-byte program. | Private stdio controllers. The identical-Core trials returned unchanged and whole-compiler refinement stayed unsupported. |
| [Two-machine Rust MCP](evidence/hia-mcp-4a93725/MODULE_SSH.md) | macOS to Linux on 4a93725. The ordinary Worker recorded 42 terminal jobs including a stale adoption refusal. The M3, Core and JSON profiles returned 123 terminal jobs with six replays. | The ordinary trial exercised adoption and rollback. Module profiles emitted objects only. |
| [Remote consumer during rollback](evidence/hia-mcp-4a93725/NATIVE_LEASE.md) | A second SSH client used its lease across rollback. Four snapshots replayed and all 46 terminal reports matched. | The retained and restored implementations returned the same value on the selected input. The artifact and generation distinguish them. |
| [Native slot journal over SSH](evidence/hia-mcp-4a93725/NATIVE_SLOTS.md) | The Mac controller matched all 42 responses on a separate Linux Worker and reopened the restored slot. | Development state only. The outer cold job reported an unexplained failure despite a successful inner status and independent rechecks. |
| [Loaded word and range releases](../experiments/hia_borrowed_release/README.md) | The pinned encoder passed two release profiles with 54 Worker requests, six native children and 100 independent solver replays. | One acyclic primitive, identical Core and one or two borrowed regions. Local Workers. |
| [Compiler pass checks](HIA_SELFHOST_PASSES.md) | The checker extends the scanner analysis to 12 additional direct calls and 22 cyclic components. | The remaining call from b31 to f1 still conditions the progress argument. No full compiler proof. |
| [Scanner contracts](../experiments/hia_compiler_scanner/README.md) | Four scanner loops have a decreasing bound. Eleven more direct caller sites match under the stated contracts. | The subsequent pass checks above address 12 of the 13 outstanding sites. |
| [Caller checks in f0](HIA_SELFHOST_F0_CALLS.md) | 52 block transfers, three backedges and 26 discharged helper sites. | The subsequent flat body check covers the remaining 24 interfaces under its stack and memory assumptions. |
| [Compiler buffer helpers](../experiments/hia_compiler_buffer_proof/README.md) | Ten contracts and three fill sites checked across four inputs including both SSH originals. | Static checks on the original image. No execution authorization. |
| [Scalar compiler entries](HIA_SELFHOST_SCALAR_FRAGMENTS.md) | Checked eight scalar exports in the complete object and linked library, including the original nested call. | The proof covers 151 distinct operations. Cycles, recursion and the full f0 entry remain open. |
| [Multiple borrowed ranges](../experiments/hia_pinned_ranges/README.md) | All 12 read/write layouts passed 60 obligations and 60 replays on 699955c. Two scalar release trials used 46 Worker calls. | A single acyclic primitive is required. Both release decisions were unchanged. |
| [Dedicated encoder and word proofs](../experiments/hia_pinned_word/README.md) | Four single-buffer proofs, 20 solver obligations and two separate scalar releases on 3d7719f. | Both scalar decisions were unchanged. The multi-function compiler is outside the theorem. |
| [Explicit f0 compiler](../experiments/hia_seed_backend/buffers/README.md) | Three isolated Agent runs compared VM and native behavior and exercised activation, rollback, retained leases, release and refusal. | Fresh borrowed-buffer builds. Lowering refinement remains unsupported for the compiler. |
| [Keyword compiler recovery](../experiments/hia_seed_keyword/README.md) | Three original, changed and restored generations recovered the seed, then regenerated 128 images and 133 manifests. [The recovered compiler](../experiments/hia_seed_keyword/release/README.md) built the v26 controller and six continuation transports. | The direct Linux path still uses shell process and file handling. |
| [Workspace readers and writers](../experiments/hia_workspace_paren/README.md) | 62 real sources over 16 rounds. HIA with batched writes took 14.22% less time than its single-module route. | 18.29% longer than Rust and 22.30% longer than C++ with the same batching. |
| [Four independent workspace commands per language](../experiments/hia_reader_native/README.md) | In 24 paired passes on the AMD host the new HIA reader reduced reader time by 13.59% and total time by 7.32% over the full HIA scan. | HIA took 1.479 times as long as Rust and 1.527 times as long as C++ overall. See the [separate guest run](../experiments/hia_reader_fast/README.md) for the other host. |
| [Direct record scans](../experiments/hia_reader_direct/README.md) | In 24 matched passes, total time fell 5.33% against the fused HIA reader. The test covered 8,928 workspaces across six routes. | HIA took 14.57% longer than Rust and 18.73% longer than C++ overall. The threaded reader was measured separately. |
| [Dedicated encoder and native manifests](../experiments/hia_runtime_manifest/README.md) | 195 tests and 93,605 native encoder entries in each measured trial | Explicit selection. The host admits and checks inputs. |
| [Artifact publisher](../experiments/hia_native_publisher/README.md) and [ledger](../experiments/hia_native_ledger/README.md) | HIA produced identical publisher and ledger images on selected builder routes | The host retains publication control, independent checking and journal orchestration. |
| [Shared candidate builder](../experiments/hia_native_candidates/README.md) | 54 candidate images and manifests matched the original route in two runs. Each used 486 sealed HIA commands. | Explicit v3 builder. Host admission, publication, diagnostic handling and independent checks remain. |
| [SQLite budget concurrency](../experiments/hia_budget_connection/README.md) | Both tested Python and SQLite combinations passed 59 original tests and 47 native replays apiece. The previous write contention case passed 32 more runs. | The two selected suites initially exceeded nested deadlines when run concurrently. Their independent reruns used the same limits. |
| [Store cost sequence in HIA](../experiments/hia_native_store_cost_build/README.md) | Four native compilations and four component invocations reproduced eight products and the link receipt. Three configurations passed 33 original requests each. | The Store engine, admission and publishing still include host code. |
| [Transaction tools via HIA](../experiments/hia_native_agent_transaction_build/README.md) | Three selectable builds matched 14 products and exercised 166 tests, 190 refusals and 833 boundaries. Both direct Store routes retained 33 calls. | Python still admits inputs and supervises publication. Selection covers only initialization and batch work in the Store gate. |
| [Core loan object and linker](../experiments/hia_native_core_loan_build/README.md) | Selected HIA construction passed ten post-cold checks. Evidence covers 151 tests, 31 replays, 125 refusals and 289 boundary cases. | Host admission, supervision and publication remain. |
| [Controller installation tools](../experiments/hia_native_controller_tools/README.md) | The selected HIA observer rebuilt two compiler generations, seven components and three packers. All twelve files matched. The tests covered 117 distinct cases, 11 replays, 81 refusals and 104 boundary cases. | Host validation, adapter generation with 20 tool invocations and publication remain. |
| [Agent stdio builder](../experiments/hia_native_agent_stdio_build/README.md) | The selected route used 96 sealed commands across three profiles. All 18 outputs matched. Tests covered 121 distinct cases, 19 replays, 207 refusals and 153 boundary cases. | The host verifies inputs, selects the builder and publishes the files. |
| [Worker and Agent builders](../experiments/hia_native_worker_build/README.md) | Ten explicit builders produced 23 matching files. The installed Worker used 11 helper roles. The trials covered 347 distinct cases and 175 native replays. | Host publication and operator pins remain. The original SQLite 3.54.1 timeout is covered by the separate budget correction above. |
| [Scalar leaf producers](../experiments/hia_native_leaf_build/README.md) | Two HIA routes used 54 commands and matched 51 objects and 51 final images. Each installed wheel completed 1,024 calls. | Host admission, publication and independent proof checks remain. |
| [Core patch and workspace commands](../experiments/hia_native_core_pair_build/README.md) | Three selected builders reproduced 16 files with 107 sealed commands. All 148 tests and 214 rejection cases passed. | Host verification, supervision and final publication remain. |
| [Keyword compiler](../experiments/hia_native_keyword_build/README.md) | Selected HIA packing matched three formats. The installed executable reproduced original and edited fixed points. Independent qualification checked 5 outer and 5,171 inner cases. | Host verification and publication remain. Successor qualification stays separate. |
| [Core JSON CLI](../experiments/hia_native_core_cli/README.md) | The selected v3 builder matched flat, ELF and executable classic products. The keyword path passed 5,171 inner checks. | The keyword compiler retains separate admission. Host checks and file publication remain. |
| [Six single-image filters](../experiments/hia_native_filters/README.md) | The v3 builder matched all six executables and eight manifests in 150 sealed HIA calls. The test suite passed 164 tests, 78 refusals and 121 boundary cases. | Explicit selection. Host admission and final publication remain. |
| [Four-stage workspace compiler](../experiments/hia_native_workspace_build/README.md) | Three routes matched the 1,729,325-byte product. The selected route used 53 sealed HIA commands. In 13 local Worker processes the initial emit compiled once and three restart replays compiled nothing. | Host checks and publication remain. The local Worker trial does not measure SSH. |
| [Three composite builders](../experiments/hia_native_composite_build/README.md) | Nine kernels, nine runtime manifests and three group manifests matched on both selected entry points, with 103 sealed HIA commands per build. | Explicit v3 route with host verification and final publication. |
| [Continuation builders](../experiments/hia_native_continuation_build/README.md) | Five families reproduced six transport images and six manifests with 548 sealed commands and six guard processes. Both installed wheel tests passed. | The host retains guard scheduling, independent validation, publication and diagnostics. |
| [Core backend builders](../experiments/hia_native_backend_build/README.md) | The explicit HIA route reproduced 51 images and 54 manifests in 324 sealed commands. Three wheels passed installation tests. | Independent host validation and final publication remain. |
| [Machine backend builders](../experiments/hia_native_machine_build/README.md) | All 23 images and 25 manifests matched. Four wheels were built, installed and exercised. | Source verification, scheduling and publication remain on the host. |
| [Direct x86-64 compilation](../experiments/hia_wide_direct/README.md) | All 62 MCP sources produced matching flat and ELF object results from assembly alone with a native seed. The rebuilt direct MCP service passed 21 private launches across selection and rollback. | Three sources require explicit stack metering. The installed compiler retains its original limits. Worker state migration was not exercised. |
| [Standalone application packaging](../experiments/hia_direct_bundle/README.md) | Two Linux hosts produced identical bridge, audit and MCP service ELF files with HIA. Each ran 35 packer cases. The second host repeated the private release and rollback. | A native G3 seed, host file transport, independent comparison and process control remain. |
| [Workspace frontend](../experiments/hia_workspace_frontend/README.md) and [HIA framing](../experiments/hia_workspace_stream/README.md) | Two physical 62-source admissions each passed 2,205 native calls. All three products matched after all 256 segments were reproduced. | Semantic verification and resource policy remain independent. |
| [MCP release](../experiments/hia_mcp_release/README.md) | Three private selections including rollback and 21 direct service launches | Local discovery and empty-state readbacks. No live migration. |
| [Streaming reads up to 64 MiB](../experiments/hia_a64_bulk/README.md) | Two Android ARM64 and one Linux x86-64 run passed local RPC, audit and recovery checks. Two Apple M5 runs exercised the same four ARM64 modules. | Separate audit writers and a shared file directory. The Mac exercised the read path only. iOS remains unverified. |
| [Fresh physical Android reads](evidence/hia-storage-c3c4409/README.md) | On c3c4409 the two traces produced 31 fresh sessions and 19 new audit IDs. | Local storage on Android ARM64. No Worker or iOS result. |
| [Paged reads and cursor recovery](../experiments/hia_a64_store/README.md) | Four runs across Android ARM64 and two Linux x86-64 machines checked 84 processes. Each refused an unpublished cursor after interruption and recovered by reissuing the first page. | Private references up to 1 MiB. That earlier trial was sequential. See the streaming tests above. |
| [Durable read requests](../experiments/hia_a64_read/README.md) | Two Android and one Linux trials each read three times, rejected one changed file and reopened two audit scopes across six queries. | Two registered sources and synthetic callers. Remote Worker admission remains separate. |
| [Request-driven audit sessions](../experiments/hia_a64_live/README.md) | Two Android trials and one Linux trial recorded real request IDs and clocks across ten processes each. Interrupted requests remained unknown on restart. | Synthetic identity. Successful business execution through a remote Worker remains open. |
| [Linux and Android persistent JSON-RPC](../experiments/hia_rpc_x86/README.md) | Three x86-64 and two Android runs each used 21 processes. Matching the directory depth gave 469,973 identical output bytes. | Synthetic caller and sequential writes. Five x86 write steps used a longer outer wait after a timeout. |
| [Android persistent JSON-RPC](../experiments/hia_a64_rpc/README.md) | Two device trials each ran 13 JSON-RPC batches and eight direct operations in separate processes. Both snapshots of eight records matched. | Synthetic caller and direct setup. Remote execution and crash recovery remain open. |
| [Android-exported Linux compiler](../experiments/hia_phone_backend/README.md) | Two backend inventories matched across selection and rollback with 128 images and 133 manifests. | Android produced the seed. Linux x86-64 ran the builds. |
| [ARM64 Worker configuration](../experiments/hia_a64_worker_json/README.md) | Android ran 112 calls across eight modes, including 60 handoffs. Linux replayed 138 calls. | Configuration reading only. |
| [Physical ARM64 service images](../experiments/hia_a64_payloads/README.md) | 62 service images with 496 matched probes. Eleven linked scalar objects passed 868 examples. | The probes cover private buffer entries, including refusals and guard events. |
| [Android audit persistence](../experiments/hia_a64_persistence/README.md) | Two device runs used 24 processes each to check actual archive writes, reopening, pagination and session isolation. | Isolated audit entry point with rename-based publication. Service integration remains open. |
| [Android service](../experiments/hia_a64_service/README.md) | Two device runs built a 479-function service and checked two sessions and restart. Each batch returned 15 replies and one notification without a reply. | In-memory dispatch, a replacement query entry, synthetic metadata and host-planned layouts. Persistent storage and SSH remain open. |
| [All ARM64 service entry points](../experiments/hia_a64_roles/README.md) | Two phone trials ran the other 58 service entry points with 79 calls and 13 cross-process transfers per trial. Across both studies all 62 roles ran. | Isolated component calls. Returned action plans were left unexecuted. |
| [Installed ARM64 programs on Android](../experiments/hia_a64_exec/README.md) | Four private installations on a physical phone ran eleven scalar programs and four original services. Each checked 8,036 results and 29 service requests. Two additional trials covered 181,152 division and remainder pairs each. | Host admission and reference checks remain. The other 58 were exercised in a separate trial. There is no APK, system deployment or iOS result. |
| [Standalone ARM64 compiler on Android](../experiments/hia_a64_cli/README.md) | Two phone trials regenerated the 327,680-byte compiler from text. Linux reproduced all 74 builds with the phone-produced x86-64 compiler. Four scalar tools produced eleven complete objects. | The host checks Core semantics. This build trial checked bytes. The installation trial above executes a subset. |
| [Android text-only startup](../experiments/hia_a64_awk/README.md) | Two physical device trials made all four compiler images locally from text using system awk and shell. Each ran [93 additional products](../experiments/hia_a64_resident/README.md) in a suite with 689 calls in 212 processes. | Restricted first interpreter. No iOS qualification. |
| [Android ARM64 cold bootstrap](../experiments/hia_a64_cold/README.md) | Two physical Android runs produced identical compiler generations from HIA. Each used 144 processes and 968 calls. HIA emits the caller and ELF without prebuilt objects. | Linux executes the first HIA pass in a restricted interpreter and relays the products. Service qualification remains open. |
| [Single-call ARM64 compiler](../experiments/hia_a64_native/README.md) | All 62 programs compiled, linked and launched. [All 28 workspace guard cases](../experiments/hia_a64_arena/README.md) returned with larger sparse memory. | The earlier trial used a restart kit. |
| [Planner and backend qualification](../experiments/hia_partition_qualify/README.md) | Two snapshots passed 5,157 fixed Core checks each. Median times per pass were 27.702 ms for full + fused, 23.545 ms for Rust and 20.144 ms for C++. | The earlier compact variant failed qualification. The full variant remains experimental. |
| [Matched assembly readers](../experiments/hia_records_matched/README.md) | Two 24-pass comparisons used the same 81 parser functions. HIA saved 34.30% and 36.05% against its earlier reader on 62-file workspaces. | With the same algorithm HIA still took 16.27% and 11.78% longer than Rust, 21.57% and 18.20% longer than C++. |
| [Indexed name and line scans](../experiments/hia_records_index/README.md) | The two-word probe combined with inlining increased paired isolated time by 6.40% and complete time by 2.78%. | The existing reader remains selected. These Rust and C++ controls used an earlier algorithm. |
| [Type recognition in the assembly reader](../experiments/hia_records_lists/README.md) | The reader saved 3.88% against paired scans. The full route saved 0.97% and won 18 of 24 passes. | Paired times still exceeded Rust by 9.11% and C++ by 15.18% on this host. |
| [Four modules per writer](../experiments/hia_workspace_wave/README.md) | Batching reduced HIA wall time by 14.34% and 14.61% on two CPUs across 32 matched passes. All 15 HIA executables were byte-identical between hosts. | Rust and C++ used the same protocol and remained faster. The producer still constructs 256 logical requests. |
| [Word scanning in the assembly reader](../experiments/hia_records_pairs/README.md) | The new reader saved 7.82% in isolation and 2.48% in the full paired comparison. It won 23 of 24 full passes against the previous reader. | HIA still took 10.67% longer than Rust and 17.28% longer than C++ in paired timings on this machine. |
| [Scalar forwarding](../experiments/hia_records_slot/README.md) | The four commands shrank 9.72% but the paired workload took 1.12% longer. The corrected compiler passed 5,157 fixed checks. | Experimental result. The previous compiler remains the speed baseline. |
| [Branch optimization in the reader](../experiments/hia_records_thread/README.md) | On 62 sources HIA took 376.453 ms, Rust 344.899 ms and C++ 323.942 ms. The HIA time fell 9.66% in a paired comparison. | Experimental reader, one Linux host. HIA lost all 24 paired passes against both comparators. |
| [Fused reader and independent commands](../experiments/hia_records_fast/README.md) | The HIA route saved 27.08% in a fresh paired comparison. It still took 21.86% longer than Rust and 29.17% longer than C++. | Experimental reader measured on a shared Linux host. |
| [Independent four-stage workloads](../experiments/hia_records_native/README.md) | Median pass times over 62 sources were 557.004 ms for optimized HIA, 320.218 ms for Rust and 310.478 ms for C++. HIA lost all 24 paired passes against both. | One Linux host, distinct static commands and common Python orchestration. The largest remaining cost is the assembly reader. |
| [Assembly reader](../experiments/hia_records_reader/README.md) and [word scanning](../experiments/hia_records_scan/README.md) | Paired elapsed time fell 26.16% in the first comparison and 12.49% in a separate follow-up. The latter measured 576.679 ms per 62-source pass. | Native combinations share the HIA reader and writer. The small paired margins over Rust and C++ apply only to this host and workload. |
| [End-to-end workspace production](../experiments/hia_records_flow/README.md) | A 62-source pass fell from 2,871.7 to 886.1 ms. All 8,928 workspaces matched the reference across 66,240 timed processes. | The Rust and C++ routes substitute the planner and record packer. They share the HIA assembly reader and writer. |
| [Short record scan and SSE2 copy](../experiments/hia_records_tight/README.md) | Two trials with 81,792 and 28,400 timed processes reduced paired time by 10.71% and 6.57% versus Rust, 5.79% and 2.94% versus C++. | One shared Linux host and the compact record language. No deployment change. |
| [Direct record packing](../experiments/hia_records_pack/README.md) | Four independent builds, 46,008 timed processes. Median elapsed times per 71 batches were 56.586 ms for HIA, 54.144 ms for Rust and 52.274 ms for C++. | Single-output specialization on one Linux machine. HIA remained 3.99% and 8.37% slower in paired comparisons. |
| [Word scan and descriptor reuse](../experiments/hia_records_words/README.md) | 20,448 interleaved processes. The measured HIA variant took 66.823 ms per 71-batch pass against 54.548 ms for Rust and 52.689 ms for C++. | One host and the compact reader dialect. [Backend qualification](../experiments/hia_records_borrow/README.md) applies to an isolated compiler. |

These measurements use different frozen revisions. Each linked report
identifies its inputs and replay requirements. The default compiler, runtime
and active Worker remain unchanged.

## Native compiler and transport verification

The [sealed source builder](../experiments/hia_encoder_source_builder/README.md)
compiled the dedicated byte encoder in one HIA child. The runtime manifest
and image matched the original compiler route. The selected-caller trial
passed 79 tests with the pinned solver, including checked release.
[iOS device objects](../experiments/hia_ios_scan/README.md) linked against
the iPhoneOS SDK. All 18 linked functions matched their HIA code. Signing,
installation and device execution remain open.

On [8fb0a07](evidence/hia-native-8fb0a07/m3.json), the optional leaf
optimizer coexisted with all 14 original M3 steps. The three Worker
builds again emitted identical compiler objects. The [HIA partitioner](../experiments/hia_native_partition/README.md)
derived the call graphs and component assignments for all 62 MCP sources.
The resulting workspaces matched the earlier build byte for byte.

Two concurrent AgentStore initialization trials returned a database lock
during schema creation. Both failures occurred in the four-thread test
after enabling WAL. The log digests are
`bd0ca9583e6938b39befb0145ea83e4a38ccfff7519f9dbc98c6e81818ed4068`
and `c69e73665fe42b05cc1261fe98a85357340a2210ad18252b1c73b3a1b70655c9`.
The [startup code](../hepta/hia_agent_store.py) now reads the table names
first and takes one immediate transaction only if a table is missing.
[Regression tests](../tests/test_hia_agent_store_wal_startup.py) cover a
concurrent writer, partial databases, rollback and constructor cleanup.
The [stress runs](../experiments/hia_mcp_recovery/schema/README.md) passed
25,920 concurrent opens across ext4 and tmpfs.
The ten-second wait for a writer remains finite. A slow filesystem can
still exceed it.

[Three concurrency trials](../experiments/hia_mcp_parallel/README.md)
used four independent Rust controllers sharing one Worker state directory.
Of 12 simultaneous first-use responses for shared keys, four completed
and eight remained uncertain. Precise retries and controller restarts
preserved those results without starting replacement jobs.

The [stream optimization](../experiments/hia_leaf_stream/README.md)
adds indexed addressing and finite state tables to optional x86 leaf
lowering. On one Intel host, median times for a histogram and two JSON
structural index inputs were 89.95, 49.07 and 104.55 ms, compared with
90.91, 49.94 and 114.02 ms for the original optimized Rust controls.
The measurements exclude full grammar validation and object construction.
They do not establish a speed advantage across workloads or processors.

The [c462f37 installation](evidence/hia-native-c462f37/README.md) passed
all 14 local steps. The three Worker outputs were byte-identical to the
compiler object from [0833b58](evidence/hia-native-0833b58/README.md).
[Both installed M3 compilers](../experiments/hia_m3_agent/README.md)
rebuilt an executable compiler and the stdio Agent from source. Three
compiler generations, three Agent generations and private release
switches agreed in each run. The six Worker objects were inspected only.
The [0833b58 transport trial](evidence/hia-mcp-0833b58/README.md)
completed all nine private SSH profiles with Runtime ea03612.

[The explicit Word64 compiler](../experiments/hia_word64_consumers/README.md)
supports unsigned comparisons of equal-width u8, u32 and usize operands.
Its v9 frontend and object stages agree on two additional borrowed helper
signatures. The installed module producer retains its prior source and
image pins. The word-memory fixture forwards all borrowed buffers through
its command dispatch. In [two independent Word64 trials](evidence/hia-word64-15953e5/README.md),
19 fixed-point products and seven target images agreed byte for byte.
Each host ran 1,183 target invocations including 74 expected signals.

The [second MCP run](evidence/hia-mcp-15953e5/README.md) pairs Hepta
15953e5 with hepta-runtime ea03612. It passed all nine profiles and 287
checks over real loopback SSH. The [encoder release trial](../experiments/hia_encoder_release/README.md)
exercised the native installer and selector, selected the dedicated encoder
and rolled back through 240 Worker invocations. The
[0833b58 wheel tests](evidence/hia-native-0833b58/README.md) independently
verified installed encoder and machine-plan behavior. A separate
[installed release test](../experiments/hia_encoder_scan_isolation/README.md)
ran 276 vector calls across three ISAs. Fifteen incompatible operations
were refused when the dedicated byte encoder was selected.

The [ordinary x86-64 compiler](../experiments/hia_state_workloads/README.md)
produced the reference outputs on 135 MB of tracked files and 24.9 MB
of JSON. Its median histogram time was 24.88 times the Rust time and
its structural index took 14.60 times the Rust time. The optimized scan
results below cover narrower kernels.

The [optional x86-64 leaf optimizer](../experiments/hia_leaf_opt/README.md)
uses register allocation, verified bounds and shorter instruction sequences.
On a second run it reduced median time by factors of 9.92 and 5.02 relative
to ordinary HIA on these two workloads. It still used 2.28 to 2.90 times
as much time as Rust or C++. This profile accepts bounded unsigned leaf
functions with borrowed buffers and leaves the default compiler unchanged.

An [installed CLI trial](../experiments/hia_encoder_cli_pin/README.md)
built 12 identical objects with the two option parsers. A [manifest and
SHA-256](HIA_MACHINE_ENCODING_NATIVE.md#pinning-an-ordinary-native-object-build)
select the HIA byte encoder for ordinary native object builds. The CLI
refused all 24 negative requests. An independent caller linked the objects
and checked 168 exported results.

The [ARM64 scan release](../experiments/hia_scan_mobile/README.md)
compares 18 functions on Android 16 and macOS. Its Android measurements
include explicit Rust and C++ NEON controls. A [signed Android application](../experiments/hia_android_lifecycle/README.md)
ran 1,872 checks across two processes, exercising Activity and Service
lifecycles and persistent state. A general ARM64 compiler remains open.

The [MCP qualification](evidence/hia-mcp-20261228/README.md) pairs Hepta
f94386a with hepta-runtime da8f1cf. It includes a private OpenSSH loopback,
five separate module profiles, keyed retries across restarts, typed
workspace checks and scalar execution with lease rollback and release.
The [Android JNI checks](../benchmarks/hia_source_scan_android/README.md)
and [AArch64 comparisons](../benchmarks/hia_source_scan_arm64/README.md)
cover fixed programs on physical hardware. They leave general AArch64
v9 admission and full service deployment open.

The [direct x86 SIMD comparison](../benchmarks/hia_source_scan_x86_simd/README.md)
adds explicit AVX2 and SSE2 controls on the same two scans. It measures
a fixed verified Core. The [optional scan backend](../experiments/hia_scan_release/README.md)
accepts one to sixteen verified read-only v9 scan functions. An explicit
ISA selection enables direct emission, byte inspection, private installation
and independent relinking. The ordinary compiler still uses its original
selection rules. The MCP scalar proof domain remains unchanged.

## Native qualification at f94386a

[Controller installation](../experiments/hia_controller_components/README.md)
reproduced the same private v26 package twice from 19 roles. Each assembly
passed 36 refusal cases. The three schema filters were checked against the
[original adapter](../experiments/hia_schema_controller/README.md).

The [local M3 chain and encoder observations](evidence/hia-native-f94386a/README.md)
cover interrupted installation and recovery, native Core and JSON, and
three fresh Worker replays. All three produced the same compiler object.
The private Agent replay installed two packages, selected each and
rolled back. The [installed encoder comparison](../experiments/hia_encoder_comparison/README.md)
checks different programs, including failures found beyond the finite examples.

[Scalar execution](evidence/hia-portable-scalar-f94386a/README.md) was repeated
on Linux x86-64, macOS arm64 and physical Android arm64. The
[AMD](../benchmarks/hia_source_scan_plan/README.md) and
[Intel](../benchmarks/hia_source_scan_plan/ivy_bridge/README.md)
whole-source comparisons retain generic and CPU-specific Rust and C++
controls. The fastest HIA plan still took longer on both processors.

The [MCP role comparison](evidence/hia-native-f94386a/roles.json) retains
four single-module refusals. All four original sources compiled through
the modular path. [The uniform package build](../experiments/hia_mcp_native_rebuild/README.md)
requires fresh compilation and ABI bridging for every source before the
three service packages can be assembled.

## Native rebuild and qualification — 2026-12-28

The [Agent rebuild](../experiments/hia_agent_rebuild/README.md) uses a single
reviewed Linux x86-64 exec Agent to produce its compiler, framer, packer and
all four component images. The HIA framer selects the two executable source
headers, checks length-prefixed records and emits HIAAGNT2. In the observation
against `e8e4620`, three generations reproduced all three Agent profiles
byte for byte. The standalone shell replay reproduced the same nine outputs
and refused a changed seed. Filesystem coordination and the original cold seed
remain external to the Agent.

[Checked scalar release](HIA_MACHINE_ENCODING_NATIVE.md#checked-scalar-release)
now supports an explicit administrator-pinned HIA instruction encoder. Default
selection stays unchanged. The independent final-byte checker and loaded
execution observations still apply.

For the Linux development chain run the following command in a clean,
non-promisor Git checkout with jsonschema available. Use an absolute fresh
output path outside the source and keep the entire original output tree.

```sh
python3 -I -B tools/qualify_hia_m3_chain.py --root "$PWD" \
  --expected-head "$(git rev-parse HEAD)" --output /absolute/new-m3-chain
```

The driver joins source-only cold, 38-call M0 installation, 19 generation
stages with 175 calls, and three interruption/recovery pairs for M3, native
Core and private JSON. A controlled interruption requires HOLD with reconciled
storage and no selectable manifest. Local Core and JSON functional controls
and the three Worker observers retain separate results. The final report
binds each receipt. Rust MCP over SSH and default service activation require
their own evidence.

The [three-platform observation](evidence/hia-portable-scalar-e8e4620/README.md)
covered 868 scalar calls per target on Linux x86-64, macOS arm64 and a physical
Android arm64 device. [Source scans](../benchmarks/hia_source_scan/README.md)
covered 105,816,380 input bytes. The batched HIA implementation took
3.95–4.37 times the Rust or C++ median on the measured host. These numbers
belong to the recorded source and workloads.

## Language and contract integration — 2026-12-23

Current source adds an explicit `hia_describe.observation_key`: identical retries
retain the original observation, new keys request a new observation, and changed
arguments under the same key conflict. The hosted service and HIA journal keep
this namespace separate from effectful request keys. Runtime retains the prior
catalog for original-owner recovery; a discovery result still needs its returned
installation identities checked against the intended source pair.

[Local module packages](HIA_MODULE_PACKAGES.md) now bind declared v1/v2 assembly
or Core files, typed interfaces and their linked Core in a deterministic lock.
The existing native graph resolves imports, complete Core admission is retained,
and the package API/CLI produces actual direct objects and shared libraries.
The filesystem/syntax adapter is hosted and does not grant a new MCP import
format or select an executable graph on behalf of the operator.

[Explicit machine-plan v5](HIA_AGENT_MACHINE_PLANS.md) removes unused stack slots
only for independently checked register-assigned scalars. Auxiliary staging,
callee saves, stack probing and ABI alignment remain in the frame. Default and
v1-v4 object bytes are preserved; smaller frames do not establish a timing win.

Package refusals now follow checked workspace origins to original module files,
with UTF-8 byte offsets, Unicode columns, CRLF and related borrow locations from
the same parse. Core JSON retains structural paths. The package guide is shipped
and exposed through ordinary Agent discovery.

The first integration pair is Hepta `e0e9ee7109d73a438ac5d7e6865546dadefe2041`
and Runtime `7dc805529577451f5fee190e068b6e9a7e3151ee`. That Hepta source
completed fresh source-only cold replay in 66.33 seconds under the unchanged
180-second limit: eleven checks passed and three generation hashes agreed.
The native machine-plan, Core-lowering and journal owners passed 28 tests with
no skips. Joint native-plan/native-lowering selection matched 462 calls across
nine functions against the independent Core VM. The paired Runtime passed 170
source-contract tests and actual default Worker identity observation. The
subsequent module diagnostics and CI wiring passed 93 strict tests.

The observations above belong to the exact source pair named there. Later
revisions require their own source pair, cold report and execution evidence.
Acceptance joins installed package resources, current-source cold and
keyed-discovery/restart through actual Rust MCP. Full Rust, native platform and
MCP outcomes remain separate recorded gates. Further work includes loaded-address
source maps, broader nominal/target domains, complete native service ownership
and measured NDU net benefit. Historical evidence below retains its source pins.

## Integrated source and remaining migration — 2026-12-22

The current integration joins the complete module-compiler development with the
v9 language and twelve-tool Runtime adapter. The published `cc9c4ec` Hepta /
`529d2c1` Runtime pair has retained source, cold, installed-compiler, Worker and
actual Rust MCP/SSH outcomes described below. The later `d0be133` source has
separate local M3 native-Core construction and ordinary Worker outcomes. The
next fifth selection adds private M3 JSON owners to that composition; its final
source and joint qualification remain required. Whole-product HIA ownership
remains an active migration.

The current acceptance surface now exposes `hia-checked-release-v1` through
ordinary discovery and objective artifacts. It requires Core admission, exact
baseline equivalence and independent final-byte refinement under an installed
checked execution owner; adoption retains the original proof, process and
loaded-byte observations. See [bounded checked release](HIA_CHECKED_RELEASE.md).
The v2 qualification client separately exercises all twelve tools with explicit
`hia-asm.v2` source, including rollback and the keyed slot snapshot.

Source-contract recovery was published in
[`10a5caa`](https://github.com/TrillionniumFoundation/Hepta/commit/10a5caa6190cdc7022d2d337bbb3ef03f2027004).
Its independent local source-only cold run passed source admission but reached
the unchanged 180-second deadline under CPython 3.13.5 before completing all
phases. The generated B/M images from that incomplete run are not qualified
seeds. Current source, native, cold and joint MCP outcomes remain separate gates.

The default JSON preflight now avoids repeated object-field scan states. A local
CPython 3.12.16 A/B/B/A diagnostic of the complete exports reference measured
about 15% lower mean process CPU time. Both versions retained 403 full Core
verifications, all 281 scalar calls, 27 refusals and 28 compiler-word cases, with
identical complete 520,109-byte JSON output. No verifier authority or owner
budget changed; this diagnostic does not establish a cold or MCP pass.

| Layer | Implemented and observed | Remaining acceptance |
| --- | --- | --- |
| Core and direct backends | Typed assembly/Core, explicit effects and resource rules, direct x86-64 ELF emission, and separately declared ARM64 object profiles | Complete target-specific calling, resource, OS and device semantics |
| Native compiler | Bounded classic/keyword compiler sources; complete modular backend owners; actual fresh M0→M3 and separate M3 installation at the retained `cc9c4ec` source; three development profiles passed their Worker and Rust MCP/SSH gates; the fourth M3 native-Core composition has separate local construction and Worker results at `d0be133` | Fresh qualification of the fifth private JSON/Core composition and the final source pair; broader compiler/target domains and retirement of host admission/custody duties |
| Explicit module workspace | Caller-supplied Typed modules; HIA graph/frontend/object/linker chain; complete Core admission and native-output publication bindings; complete-pipeline source objects through API, CLI and Agent selection | General complete-compiler workspace ingress, automatic partitioning and retirement of host admission/custody duties; the complete-pipeline source selector currently frames one closed primitive-v8 module |
| Agent service | Current source catalog has twelve tools including coherent slot status; selected native journal, ledger, helper and byte-proof paths | Complete HIA request service, durable storage, transport and deployment ownership |
| Runtime | Rust adapter, native helper contracts, exact Hepta pairing, launch-unknown preservation and dynamic descriptor preparation; the published pair passed the default twelve-tool cycle and three explicit module-profile MCP/SSH scenarios, including their declared restart/replay checks | Fourth and fifth composition qualification against their exact paired Runtime; replacement of remaining Rust/Python owners and product-wide installation/restart/upgrade qualification |

### Service-owned execution scratch

Disposable reference, native and checked execution now create their temporary
files under the existing service store, including calls through reopened leases.
The private parent must be a canonical directory owned by the service account and
not writable by other users. This fixes Worker failures caused by an unavailable
ambient temporary directory while retaining the original deadline, process cleanup,
resource limits, proof queries and loaded-byte checks. No public path selector is
introduced. Exact-source cold, selected-proof and paired MCP outcomes remain
separate acceptance gates for this source change.

### Latest retained qualification pair

The published pair is Hepta
[`cc9c4ec0951037cf42123b6fa5330b38af5534c4`](https://github.com/TrillionniumFoundation/Hepta/commit/cc9c4ec0951037cf42123b6fa5330b38af5534c4)
and Runtime
[`529d2c1d53226b6670feed6e841ea777924a68cb`](https://github.com/TrillionniumFoundation/hepta-runtime/commit/529d2c1d53226b6670feed6e841ea777924a68cb).
Their Hepta tree is `b13d111e44dbb60ce51dfbef68ec8a9246a2d3ce` and Runtime
tree is `51312ddbd9379b400030df8b20738f6d89162603`.

The exact Hepta source passed the unchanged source/cold/selected-proof gates
and the native machine/module-map gates. Its separate fresh M3 chain completed
38 M0 calls, 175 generation calls, a controlled 16-call installation interruption
with complete cleanup and no publication, and a fresh 16-call recovery and
atomic installation. The ordinary M3 Worker then processed the complete
126-function compiler subject. The retained M3 closure is
`cc9c4ec-closure-v1/closure-summary.json`, SHA-256
`0a6356bb4119366393421c4f16f29b7940ae37b678cfcde05436e420c7128802`.

The actual Rust stdio MCP → SSH-owned Worker runs on the same pair completed:

| Scenario | Outcome | Checks passed | Observed wall seconds |
| --- | --- | ---: | ---: |
| Default twelve-tool cycle | PASS | 18 | 166.389 |
| Current M0 module compiler | PASS | 14 | 138.367 |
| Current M0 compiler with native Core | PASS | 17 | 327.482 |
| Installed M3 compiler | PASS | 16 | 201.517 |

All four owners returned normally with complete cleanup. Their retained index is
`joint-529d-cc9-closure-v1/closure-summary.json`, SHA-256
`844f50a8e06fcd06824003abab47d9b72ae6ac6e1db27f512a01f67e9f955b12`.
The default success is the separate `final-mcp-529d-cc9-default-retry01`
observation; the earlier default HOLD remains retained. The module-profile
runs preserve object-only authority, the original resource-export refusal,
and zero invocations of the generated complete-compiler object.

These outcomes qualify their declared source pair, profiles and owned
development environment. They do not qualify a later source or a new selection.

The later Hepta
[`d0be133fa5ba249fcf48f7793f8cda4b7cbd6bb8`](https://github.com/TrillionniumFoundation/Hepta/commit/d0be133fa5ba249fcf48f7793f8cda4b7cbd6bb8)
recorded exact source/cold/selected-proof acceptance, 77 machine/module-map
controls, the original twelve-stage M0/native-Core local chain, and a fresh
fourteen-stage M3 native-Core chain. The latter retains actual M3 compilation
of the complete Core admission source, a controlled one-call interruption,
fresh one-call recovery, three native functional cases and the ordinary Worker
complete-compiler object case. Its local index is
`d0be133-core-closure-v1/closure-summary.json`, SHA-256
`2835aa65d06435519cc9ed4d9fe788c05dfa3d1c465624c5a336a66cada88f08`.
Those are separate local outcomes, not a fourth-profile Rust MCP pass.

This candidate adds the fifth private JSON/Core selection. Its new source
requires fresh construction, failure/recovery, ordinary Worker and joint MCP
outcomes. It inherits neither prior native/MCP successes nor product-wide HIA
ownership, deployment, upgrade or rollback qualification.

### Integrated histories

Hepta main `dc7c2d68440cc030426054e19665b6f20a85290a` preserves both the
`8e31166` main history and `ac535570` module/install/worker/workspace history.
Its tree is identical to `ac535570`'s `4d61e95c141b8bfe27dc668a64954e0be8e26a41`.
The latter's [Core source/native run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50136235766)
and [formal/final-byte run](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50136235751)
completed successfully. Their original source identities and environments remain
part of those results.

Runtime main `2df89bbe46897e5de35e67a1c95d46047f260afc` merges
[#476](https://github.com/TrillionniumFoundation/hepta-runtime/pull/476), retaining
current main research and the v9/twelve-tool adapter. The exact `07dcd4f3` head
passed [complete Runtime CI](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375681),
[Audited](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375830),
[Common](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375677),
[helper-contract](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375644)
and [hygiene](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/50129375622)
workflows before integration. This is source integration; installed services have
their own retained versions.

The later exact Hepta main `8d2c2a8cbc6f92454ccab160e86574404c23b9a6`
passed [Core source/native CI](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654517)
and [formal/final-byte CI](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50199654521).
The Core native job `154817467945` records the actual cold replay, source-matched
workspace-owner reconstruction, all three modular-owner generations and G3
behavior. These observations qualify their declared source/profile and CI
environment; they do not qualify a later source tree or activate an installed
service.

### Compiler capacity and actual module behavior

<!-- BEGIN GENERATED HIA COMPILER CAPACITY -->
This source inventory is generated from the current checked-in assembly; it is separate from the pinned historical execution observations below.

| Source | Functions / limit | Blocks / limit | Operations / limit | Source SHA-256 |
| --- | --- | --- | --- | --- |
| [Classic compiler](../examples/hia_bootstrap/selfhost.hepta) | 126 / 128 | 1,520 / 1,536 | 8,057 / 8,192 | `30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35` |
| [Keyword semantic compiler](../examples/hia_bootstrap/selfhost_keyword_core.hepta) | 126 / 128 | 1,509 / 1,536 | 7,615 / 8,192 | `d11de980c66837a99f2fd8328b7ba4ad505c31d08f0cab6a035e9b79cfd9a942` |

Limits are per compiler image. Counts describe source capacity, not self-generation, compiler correctness or current installed qualification. Run `python tools/generate_hia_language_registry.py --check` to detect source/statistic drift.
<!-- END GENERATED HIA COMPILER CAPACITY -->

Both current compiler sources declare primitive Core v9. The generated source counts above are separate from the older module experiments, which retain their own original source counts and identities.

The [complete v5 compiler](../experiments/hia_compiler_modules_v5/README.md)
retains all 126 original function bodies across four modules and reproduces the
graph, frontend, object producer and linker. The
[scale experiment](../experiments/hia_compiler_modules_v5/SCALE_140.md) separately
executes a program with 140 reachable functions and 10,296 operations.
These completed observations supersede the older ten-function v4 closure as the
largest demonstrated module scope.

The separate [complete-owner modular reproduction](../experiments/hia_compiler_owners_modular/README.md)
partitions all four backend owners into sixteen modules: 172 functions, 2,424
blocks and 12,058 operations. The exact-main CI job above rebuilt G1, G2 and G3
through their own module graphs in 124 native calls. Each owner's linked payload
and ELF bytes were equal across all three generations; G1 and G2 actually
compiled their successors. The following behavior phase executed all four G3
owners in 92 entries, with 86 normal returns and six expected checked-arithmetic
traps. It also retained the four-module and 140-function output comparisons.
The complete-owner object producer is the separately versioned
`object_complete_ops.hepta`; it adds the required u32 widening and checked u64
division/remainder while preserving the original v5 producer and ordinary
profile. Host partitioning, whole-Core admission, process ownership and ELF/ABI
inspection remain explicit dependencies. The modular reports retain their own
development scope and do not inherit a whole-product qualification from the
separate cold pass.

The [explicit workspace](../experiments/hia_compiler_modules_v5_workspace/README.md)
accepts user-supplied module boundaries. Its new
[publication observations](../experiments/hia_compiler_modules_v5_workspace/OBSERVATIONS.md)
record five owned attempts at `a09fdd3944f9049208c34a5dbe02e8f1eeae8a42`:
a four-function workspace and a 140-function/10,296-operation workspace compile;
missing SSA, private imports and exclusive-resource aliasing reject. The batch
contains 23 actual HIA owner calls and zero target execution. Each attempt keeps
the original 20-second owner, 10-second CPU and 3-second cleanup bounds.

Every retained graph result, frontend packet, object and linked payload is now
compared with its original guarded native output. The parent reconstructs the
actual graph/Core binding and checks each next-stage input. Fourteen protocol
controls and eight publication controls accompany the real runs. The prior
consistent-hash target-byte substitution is retained as a failing old-check
counterexample. Compile-only acceptance and executed-target acceptance remain
distinct states.

The existing [Typed workspace Agent profile](HIA_AGENT_TYPED_WORKSPACE_ELF_V1.md)
accepts `core-workspace-json.v1` and explicit `module-workspace-json.v1` under
an explicit three-owner operator selection. The declared module form checks exact
interfaces and uses the same selected native graph; it retains the original wrapper
and deterministic legacy workspace projection separately. The ordinary service/worker
produces an unexecuted ELF; the installed API and worker paths have explicit gates
in the exact-main CI job.
This finite scalar-module profile is distinct from the complete v5 compiler
workspace: it requires a zero-argument scalar public entry and enables neither
evaluation/adoption/slot use nor a final-machine proof.

### Current explicit compiler entry points

The ordinary `build_core` API and hosted `hia build` command expose six backend
selections through the [live language registry](HIA_LANGUAGE_REGISTRY.md).
The existing `selfhost` selection accepts classic v1 or explicitly selected
keyword-module v2 manifests for bounded primitive-v8/v9 ELF objects. The
[complete-pipeline source object](HIA_COMPLETE_PIPELINE_SOURCE_OBJECT_V1.md)
selection uses the four native graph/frontend/object/linker stages. It accepts
one closed primitive-v8 Core module with scalar exports and publishes an
unexecuted object and its original workspace receipt. The separately configured
[complete-pipeline Agent source route](HIA_COMPLETE_PIPELINE_AGENT_SOURCE_V1.md)
uses the same public object API through the existing twelve tools and a closed
six-field administrator selection. This source-export route does not expose
user module partitioning or grant evaluation, adoption, rollback or slot use.

The ordinary worker implements five explicit
[current-v9 module compiler development selections](../experiments/hia_compiler_modules_v9_worker/README.md):

| Worker profile | Compiler and admission owners |
| --- | --- |
| `module-built-classic-v9-object-development-v1` | Four HIA owners construct the complete current compiler from the current M0 installation. |
| `module-built-classic-v9-native-core-object-development-v1` | The same compiler installation is paired with the HIA whole primitive-Core admission owner. |
| `module-built-classic-v9-generational-object-development-v1` | The installed M3 compiler comes from the original current-source M0→M3 generation chain and a separate atomic installation. |
| `module-built-classic-v9-generational-native-core-object-development-v1` | The selected actual M3 compiler constructs a new whole primitive-Core admission image; a separate outer manifest binds this call and the original M3 lineage. Local construction and Worker results are retained at `d0be133`; a changed source and joint MCP pair need their own qualification. |
| `module-built-classic-v9-generational-native-json-core-object-development-v1` | Two new actual M3 compilations construct private JSON decoder/canonicalizer owners over the original M3 Core composition. Construction, private five-stage raw-artifact intake and selection are implemented; final-source native and MCP qualification are pending. |

The [M3 installation](../experiments/hia_compiler_modules_v9_generations/README.md)
binds its original baseline, all 19 generation records and 175 native calls,
then separately observes the installation's 16 native calls and owned-process
completion. Its ordinary Worker selection accepts the published
`installation-files/module-generation-manifest.json` and exact digest.
Interrupted installation and fresh recovery have separate retained outcomes.
The original MCP observer has an explicit M3 branch that checks the complete
selected lineage and rejects mixed producer/helper/execution selections.

All five profiles keep the complete 126-function compiler as an
object-production subject with its eight existing scalar exports; an explicit
borrowed `f0` export is refused. The original native-Core profile keeps its own
original helper. The separate [M3 native-Core composition](HIA_M3_NATIVE_CORE_COMPOSITION.md)
requires one actual M3 compilation of the complete admission source, retained
full output/workspace and guards, owned-process completion and atomic
publication. A controlled interruption and fresh recovery have independent
outcomes. Its manifest binds the actual M3 compiler image and the original
nine-field file custody; the original three selections are not upgraded
implicitly. The fresh composition then requires native admission controls,
ordinary Worker and Rust MCP/SSH evidence for its exact final source pair.
The earlier three-profile qualification does not supply these new results.

The fifth [private JSON/Core composition](HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md)
binds the original M3 Core installation and two new actual M3-built JSON images.
It limits private routing to original Core-JSON artifact import and retained
program admission. A successful primitive call binds three decoder completions,
one canonicalizer completion and one Core completion in the original five-stage
order. JSON owners never become Worker-wide environment selectors; retained
observations, replay and failed calls cannot manufacture a new completion.

The original native-Core profiles retain hosted decoding and normalization.
The fifth profile migrates those raw-artifact parsing/canonicalization calls;
RPC/metadata JSON, foreign integer/object materialization, bounded snapshots,
structure limits, `VerifiedProgram` custody, scratch allocation, process
ownership, publication and the Worker journal remain hosted. General
complete-compiler workspace input, native service ownership and product-wide
installation/restart/upgrade remain separate completion gates.

### Cold startup and source identity

Cold acceptance remains **180 seconds plus 3 seconds cleanup**, with a fresh
source export, no inherited compiler images, complete B/M generation chains,
independent references and every declared qualification phase. The current
loader preflight checks actual memfd sealing and procfd readback before costly
reference or seed work; it maps and executes no candidate code.

At audited main `329f2fa161091262ae6f24bff91256a66047e4f5`, the
[source job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50969160990/job/157350020374)
failed on language-registry drift, and the
[native job](https://github.com/TrillionniumFoundation/Hepta/actions/runs/50969160990/job/157350020951)
failed at the initial cold source-authority check. The checked-in support
inventory retained the previous `hia_safe_core.py` digest and omitted the new
`hia_safe_core_partitions.py` member. The cold failure preceded B0 and any native
self-generation. The source repair regenerates the language/MCP projections
first and the complete support identity second, using the original generators
and their unchanged `--check` gates. Restored metadata consistency is admission
to the next qualification, not a recorded cold or installed-service pass.

The `6bff9280` source tree passed 16 targeted host/contract controls and the
Core-only inventory. Its local CPython 3.12.16 cold attempt failed at 180.245
seconds while other compilation work was active. Ten of 38 phases completed;
cleanup completed in 58.7 ms with ECHILD and no remaining direct children.
That failed observation is retained as
`HIA_Cold_Preflight_Failure_20261217.zip` (SHA-256
`d91e7186ae26e7029711a07a6a76fa53dc97592d9cb614e03b60d98029cee980`).
The archive declares its report/log/image subset. Later source trees and host
conditions require their own outcomes; no timeout is accepted as a late pass.

The later exact-main CI job `154817467945`, running CPython 3.14.10 on Linux
x86-64, records `COLD_SELFHOST_REPLAY_PASS` with all 11 outer checks passed.
B1, B2 and B3 share SHA-256
`515c38463d19e40c88f136b70386902d5dfc9b6cc7ca8ddd2f18bee7a702aa3a`;
the changed-source sequence records M1 different from M2 and M2 equal to M3.
The next CI stage rebuilt current-source workspace owners from that cold result
and exercised all five declared workspace cases before modular-owner generation.
This successful observation is independent of the retained CPython 3.12 failure;
neither observation changes the original 180-second plus three-second bounds.
Installed-device restart/upgrade qualification and complete native product
ownership remain open.

### Ownership that still prevents old-stack removal

Ordinary `native` emission is a Python-hosted direct encoder. Explicit
`selfhost` and selected native helpers execute HIA implementations in their
published domains. Python generators, source admission/custody, process control,
SQLite-backed state and Runtime transport still own material product behavior.

Runtime's frozen compact native route registered 39 of its original 136 declared
handlers. These are historical snapshot counts, not a denominator for today's
Rust public surface. Read the installed Runtime's tool discovery and its
`hia/scripts/hia_native_compact_dispatch_registry.py --source .` registration
report in that same Runtime checkout; source declarations, enabled tools and
the frozen native subset are distinct inventories. The frozen native public HIA
service remains an eleven-tool service; its existing ordinal 12 is resource
reading. Adding a twelfth frontend route requires a coordinated service,
SDK, schema, catalog and actual slot-observation owner upgrade. Source
registration alone cannot activate that replacement.

The common Mac/Android scalar fixtures, direct ARM objects and finite native
checks retain their specific target domains. Complete ARM compiler selfhosting,
mobile application lifecycle, Windows and GPU/NPU execution are separate work.

## Completion gates

1. Check the live language projections and complete support identity against each
   final source tree. Qualify the new private M3 JSON/Core composition from a fresh M0
   in that exact source root, retaining the actual generation, installation,
   controlled-interruption and recovery records. Repeat cold and selected-proof
   gates for the combined source; earlier successful source identities remain
   separate observations.
2. Qualify all selected ordinary Worker and Rust MCP/SSH paths for the next exact
   Hepta/Runtime pair, preserving the published pair's completed outcomes. Then
   extend general complete-compiler workspace ingress. Preserve the finite Typed
   route and the single-module source-object route as distinct compile-only
   profiles. A cold rebuild or object receipt does not grant target execution
   authority or establish product-wide deployment.
3. Complete HIA ownership of Runtime request/state/transport paths, then run
   native slot leases, adoption, rollback and restart recovery end to end.
4. Validate clean installation, upgrade and rollback on every declared device
   profile before removing the replaced owner.
5. Preserve every unique branch change in the selected main history, test the
   integrated behavior, and delete only branches whose exact heads are accounted
   for. Keep concurrent updates protected by explicit expected-head checks.

The contract, source identities and qualifications below are the technical
reference points. Historical CURRENT snapshots remain available in Git history;
this file presents one current state rather than appending competing snapshots.

## Technical references

- [Language and assembly](HIA_AGENT_ASSEMBLY.md)
- [Live language and target registry](HIA_LANGUAGE_REGISTRY.md)
- [Selfhost support and source inventory](HIA_SELFHOST_CORE_SUPPORT.json)
- [Selfhost program construction](HIA_PROGRAM_SELFHOST_BUILD.md)
- [Complete-pipeline source objects](HIA_COMPLETE_PIPELINE_SOURCE_OBJECT_V1.md)
- [Complete-pipeline Agent source selection](HIA_COMPLETE_PIPELINE_AGENT_SOURCE_V1.md)
- [Current-v9 module compiler and native-Core composition](../experiments/hia_compiler_modules_v9_worker/README.md)
- [Private M3 JSON and Core composition](HIA_M3_NATIVE_JSON_CORE_COMPOSITION.md)
- [Agent tool catalog](HIA_AGENT_NATIVE_TOOL_CATALOG.json)
- [Agent runtime contract](HIA_AGENT_NATIVE_RUNTIME_CONTRACT.md)
- [Explicit scalar-call machine-byte checks](HIA_SAFE_CORE_SCALAR_CALLS_V1.md)
- [Formal models](../formal/README.md)
