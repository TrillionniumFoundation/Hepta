# Complete classic compiler through an explicit native module profile

This experiment compiles, links and executes the **unchanged complete classic
compiler** in `examples/hia_bootstrap/selfhost.hepta`: 126 functions, 1,515
blocks and 8,141 operations. The new native graph, frontend, object and linker
path produces a callable `f0`. That `f0` compiles the complete original source
to B1; B1 produces B2 and B2 produces B3, with identical image bytes.

This is a finite native self-generation result on Linux x86-64. The repository
full cold qualification is still **false**, the seed is not a release-qualified
compiler, and no all-input machine-code refinement proof is claimed. Python
still constructs the partition and wire data, verifies the whole Core program,
checks custody, loads images and supervises execution. Nothing in this directory
activates a production selector or widens v4.

## What v5 changes

The v4 inventory in `../hia_compiler_modules_v4/FULL_COMPILER_GAP.md` records
48 accepted and 78 rejected original functions in real native admission probes.
The v5 producer accepts all 126 original bodies, with their actual typed imports.
It supplies the concrete missing semantics and ABI rather than raising limits:

| Area | Explicit v5 rule |
| --- | --- |
| Function resources | At most one `readbuf` and two distinct `mutbuf` formals; scalar formals may surround them. |
| Resource identity | Track each resource by its **original function formal position**, not its type or its current block slot. |
| CFG edges | Preserve the ordered resource origins at each target block. Scalar block parameters may move or disappear. In particular, the resource in `f110` remains formal origin 1 when it occupies block slot 0. |
| Ordinary calls | Allow subsets and reordered distinct resource origins. Reject duplicated resource origins, including distinct SSA spellings for the same resource. |
| Tail self calls | Require an exact immediate return of the call result. Stage all arguments before replacing entry slots, preserve the result pointer/frame, and jump to the entry. Reject other recursive call forms. The original `f45` body is retained. |
| Operations | Add the 12 actual `buffer.len` and 6 `buffer.fill_range` occurrences. Fill checks `offset <= extent` and `count <= extent - offset` before writing, including zero counts. |
| Scalar cases | Add the 12 `usize` to `u64` casts, the one `u64` to `u32` cast, and boolean equality/inequality. Ordered boolean comparisons remain rejected. |
| Public ABI | `f0(readbuf, mutbuf, mutbuf) -> u32`, with read/write/trap effects, in a separately versioned slot descriptor. |

The explicit profile is `hia.classic-compiler-slots.v5-linux-x86_64`.
The packet, JSON schema, ELF flags, namespaces and linked descriptor all have
separate v5 identities. The descriptor binds the exact original object and
13-byte public wrapper, but is not itself a proof of code semantics or pointer
ownership. The ELF OS entry intentionally traps; the experiment calls the
declared function entry through `owned_compiler_adapter.py`.

The original count limits remain 128 function records **including imports**,
1,536 blocks, 8,192 operations, 256 blocks per function, 16 block parameters,
2,048 SSA slots per function, 262,144 Core nodes, 12,000 relocations, and 1 MiB
compiler input/output/workspace. The frontend retains its existing 8 MiB JSON,
depth 128 and 1,048,576-node limits. The linker uses its separately defined
transport scratch; this does not widen the compiler's three-buffer contract.

## Actual full-source partition and products

Every original function is reachable from `f0`. The 1,805 call sites have 631
distinct edges. There are 126 SCCs of size one, including the strict self-tail
edge in `f45`. The selected dependency order is `0, 1, 2, 3`.

| Module | Local functions | Typed imports | Function records | Blocks | Operations | Observed object bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `compiler_part_0` | 38 | 0 | 38 | 307 | 2,030 | 128,624 |
| `compiler_part_1` | 42 | 27 | 69 | 456 | 2,033 | 204,616 |
| `compiler_part_2` | 21 | 60 | 81 | 400 | 2,024 | 195,856 |
| `compiler_part_3` | 25 | 35 | 60 | 352 | 2,054 | 202,888 |

The native graph resolves all 122 imports and all original call targets. The
harness compares the resolved original bodies, then runs whole-Core verification
**before** any module frontend/object call. The original admitted Core SHA-256 is
`3ae9fd46fa253ae6ce21519525688126cf52d6ce164b4ede76b921227ef13fb8`.
It does not rename functions, rewrite bodies or use a hosted code-generation
fallback. This is the specific four-module compiler fixture, not admission of
arbitrary module partitions.

The linked ELF has 679,936 bytes; the payload including its descriptor has
680,192 bytes. Its public entry is
`.hia_compiler_v5_r6m7m7_r3_e0e_p03.f0`, at image offset 676,804. Exact hashes and
raw-record identities are in `native_recovery_evidence.json`.

The `module_budgets` field in the admission report is deliberately retained from
the **earlier static inventory**. Its `not_yet_measured` flags describe that
earlier phase. The later `module_objects` and native pipeline records contain
the actual object sizes and frontend/node admission observations.

## Execution and evidence

The owned adapter has separate classic six-argument and v5 two-pointer slot
ABIs. The slot ABI observes the complete RAX status as `uint64`, requires it to
be zero, and separately requires a fully written zero-extended `u32` result.
The result slot begins with a nonzero high-word sentinel. Source, argument slots,
result guards, RX bytes and both complete mutable buffers are checked. Every
backing is disjoint, including the physical backing of zero-length regions.
After bounded owner cleanup has observed `ECHILD`, the parent verifies the
backing device/inode/mode/owner/link-count/size and the exact guarded bytes.
This is owned trusted-fixture memory, not isolation from a hostile same-UID
process or a formal proof of arbitrary pointer use.

Recovery observation `v5-recovery-r1` made 272 actual HIA native invocations:

| Stage | Calls | Observed result |
| --- | ---: | --- |
| Compile v5 producer; probe 126 functions, four modules and 13 controls | 144 | All original bodies/modules accepted; 12 invalid controls rejected and one valid independent mutable-argument swap accepted. |
| Compile native graph, frontend and linker owners | 3 | Exact source/image/native-receipt bindings admitted. |
| Native graph, four frontends, four producers, linker and five refusals | 15 | Full original compiler linked; missing/private imports, unused module cycle, old JSON schema and old ELF flags rejected. |
| Execute full compiler and generations | 110 | 50 classic-versus-linked pairs compare the full output and full workspace, then self/mutation/sample executions pass. |

The paired cases include dirty workspace, zero/short output and workspace,
readonly calls, 37 invalid sources, five bulk-operation source fixtures, and
the complete original compiler. The refusal cases check that output bytes stay
unchanged. This does not separately prove the internal `f45` phase-2 trap path
for arbitrary external arguments.

B1, B2 and B3 are each 627,843 bytes with SHA-256
`515c38463d19e40c88f136b70386902d5dfc9b6cc7ca8ddd2f18bee7a702aa3a`.
The causal source mutation changes the compiler's emitted wrapper allocation
from 64 to 80 bytes. M1 differs from B1; M1 differs from M2; M2 equals M3.
The actual wrapper bytes change from `554889e54883ec40` to
`554889e54883ec50`. M3 compiles a changed sample image which executes correctly
on three inputs, including both one-byte buffer writes checked against an
independent hash oracle.

Eight owned-ABI boundary tests and three linked-descriptor tests pass. Five of
the owned tests execute tiny deliberately malformed machine entries (counted
separately from HIA invocations), including a nonzero high RAX status, a partial
32-bit result write, argument-slot mutation and a result-guard write.

After r1, review identified one missing **indirect fixture source pin**:
`tools/hia_selfhost_cases.py`, which supplies the bulk fixture header. The pin
was added and `linked-compiler-r2` repeated the same 110 native invocations under
41 exact source pins. It passed. This is 382 new HIA invocations across the
recovery and pin-refresh runs, not 382 distinct cases. The r1 archive remains
unchanged inside the final archive.

Earlier `v5-r1` observations were lost when the temporary execution environment
disconnected. They included an initial admission harness `Path`/bytes mistake,
a pipeline pin correction, and an initial sample oracle which incorrectly
expected the two buffers to remain unchanged. The complete-source and mutation
observations preceded that last harness assertion. A corrected historical run
returned PASS, but its full final JSON was not read before the disconnect.
Those lost files are **not** presented as available evidence. The archived
recovery runs described above are new executions with new owner records.

## Reproduce the complete native backend itself

The subsequent `run_owner_reproduction.py` experiment uses the **actual linked
three-buffer `f0`** to compile each complete HIA backend source. Each newly
produced image is compared byte for byte with the earlier seed-produced owner,
saved in a fresh file, and loaded from that new file. The earlier selected
owners are checked as references and never invoked in this new experiment.
No seed receipt is rewritten to claim a different producer.

| New owner | Complete HIA source bytes | New machine image bytes | Same bytes as the seed-produced owner |
| --- | ---: | ---: | --- |
| Native module graph | 61,190 | 88,396 | Yes |
| Native module frontend | 198,372 | 264,224 | Yes |
| Native module producer | 344,403 | 444,583 | Yes |
| Native module linker | 114,671 | 150,697 | Yes |

The new owners then execute the same complete 126-function module pipeline,
including the original whole-Core gate and all five native refusal controls.
The new module objects and linked payload equal the prior actual products.
The newly linked `f0` compiles the complete original compiler and bytesum; both
complete output and workspace buffers equal the earlier observed executions.
Its freshly generated bytesum image runs on three inputs with the independent
return and two-buffer oracle.

Observation `v5-owner-reproduction-r2` passes **24 native invocations**: four
owner compilations, 15 pipeline invocations and five post-link invocations.
Four additional pure provenance controls reject changed source SHA, producer
SHA, high-word C status and output length before image loading. It binds 45
source files and retains the 20-second owner, 10-second CPU, three-second
cleanup and all existing compiler capacities.

The first owner-reproduction attempt is retained as **FAIL**: all four owners,
the pipeline and the two new `f0` cases completed, but the process received
SIGKILL while doing an additional B1 self-generation repetition. There was no
20-second wall timeout. Cumulative CPU exhaustion is consistent with the fixed
10-second CPU limit; a kernel-specific cause report was not captured. The
successful r2 omits that extra B1/B2 repetition, which was already covered by
the earlier 110-call observation. It does not claim that B1/B2/B3 were rerun in
this new batch, and does not convert the failed attempt into a pass.

`owner_reproduction_evidence.json` records this later stage and its archive.
The earlier `native_recovery_evidence.json` remains an unchanged record of the
stage before backend-owner reproduction. The new archive contains the failed
attempt, successful attempt, exact executed sources and the previous complete
recovery archive. Native backend regeneration is therefore observed; the
Python controller and whole-Core verifier remain explicit dependencies.

## Reproduce

Use an isolated Linux x86-64 checkout and explicit output directories outside
the repository. Set `HIA_COMPILER_MODULE_V4_OUTPUT` and
`HIA_COMPILER_MODULE_V5_OUTPUT` to fresh work directories. The classic seed
image must hash to
`322c895f35383a953b1bddf9f4bb233c72c63502a23143c88ef90a6efb4dc918`;
it is included in the recovery archive and remains explicitly unqualified.

Run the following entry points in this order, using fresh output directories:

1. `generate_compiler_module_v5.py` and
   `generate_compiler_module_v5_transport.py`. Generated HIA bytes must match
   the three shipped `sources/` files.
2. `run_native_admission.py --classic-image SEED --output ADMISSION`.
3. Compile the complete `examples/hia_bootstrap/core_module_graph.hepta` with
   `tools.qualify_hia_selfhost.compile_stage`. Save its image and native receipt
   paths in a graph-selection JSON. The exact invocation is preserved in the
   recovery archive's `observations/commands.json` and `observations/recover.py`.
4. `prepare_native_transport.py --classic-image SEED --object-compilation
   ADMISSION --graph-selection GRAPH_SELECTION --output TRANSPORT`.
5. `run_native_pipeline.py --selections TRANSPORT/selections.json --admission
   ADMISSION --output PIPELINE`.
6. `test_v5_boundaries.py --owned-only`; then set `HIA_V5_PIPELINE_OUTPUT` to
   `PIPELINE` and run `test_v5_boundaries.py DescriptorBoundaryTests`.
7. `run_linked_compiler.py --pipeline PIPELINE --classic-image SEED --output
   LINKED`.
8. `run_owner_reproduction.py --pipeline PIPELINE --linked-observation LINKED
   --output REPRODUCED`. This is a separate experiment and output identity.

Use a minimal environment as in the recorded recovery commands. Runners keep
the ordinary 20-second owner deadline and three-second cleanup allowance; they
do not turn timeout or partial output into a successful receipt. Absolute paths
and physical inode identities in raw records identify the observed run. They
are not portable capabilities; a reproduction creates new records.

## Remaining scope

This closes native module acceptance, three-resource public execution and
complete classic-compiler self-generation for the measured fixture. The new
compiler also rebuilds all four complete HIA backend owners and those actual
new files rebuild and execute the complete compiler. The full repository cold
gate, native replacement of the Python whole-Core gate/controller, release
qualification, arbitrary module graphs, broad semantic equivalence, ARM/phone
execution and performance dominance over other languages are not established
by this evidence. This 126-function fixture alone also does not demonstrate a
program larger than the classic monolithic 128-function/8,192-operation caps.

The separate [reachable-scale experiment](SCALE_140.md) closes that specific
size demonstration with 140 reachable functions and 10,296 operations, actual
native module execution, complete mathematical-oracle comparisons and separate
refusals at the unchanged monolithic function and operation limits. Its scope
and observation identity are distinct from this compiler fixture.
