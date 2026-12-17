# Cold master: reuse the reachable wait decision

The cold master now avoids repeating its complete scheduling scan after it has
already decided to sleep and the next nonblocking wait4 call returns exactly
zero. A fixed native component experiment exercised this path and the original
nonzero-child refusal on Linux x86-64. This is a bounded scheduler improvement;
the complete 60-phase cold qualification remains open.

## Source change

The original 302/303 handlers are unchanged. State 304 continues to new
305/306/307 states. These retain the original monotonic-clock call, backwards-time
and absolute-deadline checks, wait4 call and 1 ms sleep. If wait4 returns zero,
the master repeats the already reached sleep decision. Any nonzero return,
including an interrupt, ECHILD, another error or a child PID, returns to the
complete original 302 handler. State-changing preparation and collection paths
still enter the original full scan.

This argument applies to the fixed shim starting with its private anonymous zero
workspace and reaching the original sleep decision. Forked children do not share
the parent's workspace. The relevant kernel-written scratch fields do not
overlap the scheduling rows or cached counts. The reachable invariant that
status 2 has no archive PID is required for the promotion fixed point. No
equivalence is claimed for arbitrary externally forged workspace states.

Pure source generation preserved all 45 other complete functions. Only
schedule/f15 changed. The candidate contains 46 functions, 894 blocks and 3,943
operations, within the unchanged 128-function, 1536-block and 8192-operation
component bounds.

| Source | Bytes | SHA256 |
| --- | ---: | --- |
| Candidate author | 34,152 | 6c86ebdb78ea66abaf2d54771570b69f58de7d11ee97129a5981e77a9e2ed6fd |
| Candidate HIA | 263,277 | d6e9c554599cc3cef440b86cb8309a87794dedc31c94367a9430bc061ab6d295 |
| Candidate canonical Core | 644,728 | 6aa1a7cfb0187801680e291f8a4c6569f7dd4cb9af7c3754b57515493fef42ab |

The author is [generate_hia_cold_master.py](../tools/generate_hia_cold_master.py);
the generated source is [cold_master.hepta](../examples/hia_bootstrap/cold_master.hepta).

## Actual native construction

The original constructor run 49933541345 / attempt 1 supplied the exact baseline
master, original master packer, backend, projector and assembly components.
A separate complete data read recovered the original master policy and checked
all 1,198 stage-1 result bodies, 111 native envelopes and the full 60,162,442-byte
logical journal against its retained strict readback.

The experiment used four construction calls: candidate HIA to Core, Core to
reference wire, wire to policy, and policy plus the unchanged SHA capsule to the
complete master ELF. The newly emitted Core equalled the independently generated
candidate Core byte for byte. The complete ELF equalled an independently rebuilt
827-byte original carrier plus the new policy plus the original 97,423-byte SHA
capsule. The carrier changed only its two extent words and SHA call displacement.
No external assembler or C/Rust compiler rebuilt the carrier.

| Actual emitted artifact | Bytes | SHA256 |
| --- | ---: | --- |
| Reference wire | 419,080 | ab11b528ef61b177da4345187b3cc0178ad06f88dfdcaad1572723e23037d7f5 |
| Candidate policy | 162,018 | 981c577beb573bd75e7acefaef50132ee57154f37e03d4df653e5541a3857531 |
| Candidate master | 260,268 | 53b7eb46471b2b7637bf2ffd5f3ca2ec516aeb5641ae02f4bc7c29a3b00367c9 |
| Original baseline master | 257,909 | d06b54c3a4c47c16c56b0f97a27d5ea7f2c8b0f1d6b872064778b2190cd2af5b |

The 2,359-byte policy increase is retained explicitly; the improvement does not
depend on claiming a smaller executable.

## The two-second refusal experiment

One baseline master and one candidate master each received valid sealed metadata
for 60 phases, four root roles and 158 bindings. Dependencies made only the first
reference phase ready. A fixed private test child read the actual 512-byte
request and 48-byte test plan, slept once for two requested seconds, wrote a
complete 688-byte private journal and reached its source-defined exit-42 path.

This was a scheduler fixture. Three unused roles contained explicit test data,
and the test plan was not a production qualification-driver plan. No production
phase completed and no archive ran. Its purpose was to reach the real private
scheduler sleep state and then require the original refusal when the child
finished unsuccessfully.

Both master calls directly produced kernel wait4 status 256, meaning master
exit 1. The fixture journal's value 42 is a fixed report and source-defined exit
value; its own kernel wait4 status was not separately retained. The test did not
add ptrace or another process probe to manufacture that observation.

Exactly four construction commands and two master commands ran. Each master
produced one complete fixed-child journal. The unchanged process owner enclosed
the worker and descendants under one shared 180-second deadline plus the
original 3-second cleanup. Each top-level command also had a 20-second cap.
Target ceilings remained CPU 10 seconds, 256 MiB address space and 8 MiB stack.

The owner reported ECHILD, leader reaping, complete cleanup and no rescue kill.
Complete source/product and sealed-descriptor readbacks were unchanged. The
driver checked 158 frozen input files totaling 112,536,145 bytes. All 68 original
actual files totaling 7,278,798 bytes were retained privately. The combined
private evidence ZIP contains 109 original file payloads plus one manifest,
for 110 ZIP members. The payloads total 9,928,666 bytes and the manifest adds
44,837 bytes. This record does not publish raw logs or physical identity maps.

Root and a separate data reader independently verified all 68 actual files,
all 158 frozen inputs, both complete metadata/journal sets, the four construction
steps, the full carrier reconstruction and the original owner result. Both
independent actual readbacks passed.

## Observed timing and its limit

The experiment contained one baseline-first pair; it was not a repeated or
order-balanced benchmark.

| Measurement | Baseline | Candidate |
| --- | ---: | ---: |
| Top-level wall interval | 2.013749732 s | 2.010582135 s |
| wait4 user plus system CPU | 0.058253 s | 0.043232 s |
| Fixed-child reported timed interval | 2.000123701 s | 2.000129538 s |

The observed cumulative CPU difference was 0.015021 seconds in this pair.
The wait4 CPU values include the master's reaped child. The child's self-rusage
sample precedes its final pwrite and exit, so it cannot be subtracted as an exact
complete child lifecycle measurement. Functional success does not depend on
seeing a smaller CPU sample.

These samples support the narrow claim that the new emitted path ran with the
expected behavior and showed lower cumulative CPU in this one experiment.
They do not assign all historical master CPU time to repeated scans, establish
a general speedup, compare HIA with Rust or C++, or show that the complete cold
workflow fits its deadline.

## Remaining qualification

The original full cold attempt remains 25 of 60 phases sealed within its
180-second window. The complete gate still requires 60 of 60 with the same
180-second limit and 3-second cleanup. The old archive003 experiment remains
UNKNOWN and was not rerun or used as passing evidence.

Further bottleneck work must use the original measured per-role costs and
separately bounded new source changes. Full cold qualification, broad semantic
refinement and a whole-program machine-code proof remain separate obligations.

The [data-only actual summary](../evidence/hia/cold-master-waitzero-v1/actual-summary.json)
records these boundaries and complete artifact identities. Raw native logs,
machine-code artifacts and physical identity maps are retained privately.
