# From a connected MCP request to measured code

This experiment used the connected HIA tools and waited for each actual
Worker report. Nothing was installed or adopted. [The observation](observation.json)
retains the three source texts, their Core identities, immutable test
objects, shared-image and section digests, measured values, solver query
and decisions. It omits host identifiers, artifact handles and job
identifiers. It is a reduced observation, not a signed reproduction of
the Worker, an installation or a release qualification.

## Discovery and control

The client read the manifest, language, examples, backend, plan and
diagnostic sections, followed the issued resource cursors and checked
the first resource of each section against its advertised digest. It
also reassembled the 451,950-byte catalog in 47 pages and checked its
SHA-256. The discovered catalog listed twelve HIA tools. Eleven were
exposed to this client. `hia_slot_status` was missing. The directly
exposed candidate import schema allowed v1 text or Core JSON. The
Worker manifest advertised v2 as well. The discovery index referenced
a v8 catalog while the full language and backend documents listed v9,
which the Worker actually admitted here.

The selected frontend was hosted Python, with the direct Linux x86-64
backend. The live service identifies itself as non-self-hosted. The
separate [M3 chain](../../hia_worker_chain_replay/README.md) did not
produce these objects. No source revision is inferred from a matching
tool name. The connected installation digests are recorded separately.

For completed calls the client checked job identity, successful exit,
complete durable output, matching stdout bytes, a complete Worker report
and the two request identifiers. On this installed profile, with H denoting
SHA-256 of recursively sorted compact UTF-8 JSON, the inner response ID
is `r-` plus H of the tool and arguments object. The outer digest includes
the request schema, tool, arguments, profile and catalog digests. The
accepted request ID is `hia_` plus this outer digest. An accepted job
alone was insufficient. The first 120-second context expired before
verification. The measured requests used a distinct 3,600-second context
with the actual admitted baseline and fresh candidate and build receipts.

## The decision

For u32 inputs, `select(x != y, x, y)` always returns x. The first
candidate returns x directly. The control computes `result = bit.or(x,x)`
and retains the return operand name. Both return the same numeric value.

| Artifact or observation | Baseline | Direct return | Same-name control |
| --- | ---: | ---: | ---: |
| Frame bytes | 112 | 96 | 96 |
| Relocatable ELF bytes | 1,048 | 960 | 992 |
| .text bytes | 267 | 180 | 212 |
| Live shared ELF bytes | 13,720 | 13,720 | 13,720 |
| VM steps | 4 | 2 | 3 |
| Worker behavior equivalence | baseline | unknown | proved |
| Worker encoding check | proved | proved | proved |
| Independent native refinement | unsupported | unsupported | unsupported |

The structural checker retained the return operand even after removing
pure instructions. The direct return reached no solver query. A separate
[order partition](../order_classes/README.md) establishes equivalence
for that exact pair. The same-name control produced one unsatisfiable
query on Z3 4.15.4. Its proof applies only to that control. A successful
encoding check compares deterministic code generation. Independent
refinement remains outside the selected profile for all three images.

The client separately inspected lowering, emitted objects and shared
images, read their actual bytes, verified file hashes and parsed the ELF
sections. Object emission used no external assembler, LLVM codegen or
linker. Shared output used the selected linker. Relocations change the
.text hashes across that step. The declared objective was shared
artifact size with Core admission and encoding checks required. All
eight specified cases returned x on both VMs and both native variants
in each evaluation. Both decisions were unchanged. A smaller code
section gave no improvement under the frozen metric. The external
cost policy was incomplete and no end-to-end optimization benefit or
latency gain follows from those Worker evaluations.

## Equal-ABI microbenchmark on a second host

The experiment on another Linux x86-64 host used the original three
MCP relocatable objects. The harness linked all inputs again using
the same GNU ld flags. These new containers have their own hashes
and file sizes. The .text hashes for the three relinked objects match
the live ones. All timed functions use the same C ABI and return the
first u32. No inlining across the call is possible.

The HIA Core VM also built the [eight-byte encoder](../../../examples/hia_bootstrap/pair_select8.hepta)
and an [experimental three-byte encoder](equality3.hepta). The
[derived ELF writer](leaves.py) shortens both text and symbol sizes
and restricts the three-byte body to a move from EDI or ESI followed
by RET. Both emitters return the original 664-byte ET_REL format.
The shorter profile accepts only eq and ne in either argument order.
The order-class check must confirm the exact choice of argument.
It cannot replace a sequence inline if the caller consumes comparison
flags. The two specialized leaves are experimental implementations,
separate from the installed canonical producer.

The C++ and Rust controls use the original conditional expression and
O3. G++ 15.2 emitted ENDBR64 followed by MOV and RET. The initial
byte precheck required MOV and RET alone and stopped before timing.
The final check admits both reviewed bodies with the distribution
default preserved. Clang 21.1.8 and Rust 1.100.0 emitted the exact
same three bytes as the HIA projection. The HIA variants differ in
wrapper and checking overhead.

| Implementation | .text bytes | Median ns/call | Process median range |
| --- | ---: | ---: | ---: |
| MCP baseline | 267 | 2.66983 | 2.39641–4.02942 |
| MCP direct return | 180 | 2.40631 | 2.20017–3.50390 |
| MCP same-name control | 212 | 2.41430 | 2.19728–3.58412 |
| HIA eight-byte leaf | 8 | 1.30188 | 1.19790–1.55561 |
| HIA three-byte projection | 3 | 1.31421 | 1.20087–1.55650 |
| G++ | 7 | 1.33126 | 1.19801–1.55849 |
| Clang++ | 3 | 1.31011 | 1.20187–1.55693 |
| Rust | 3 | 1.33854 | 1.19577–1.55602 |

**Correction.** The original v1 driver closed descriptors between seeds
while the dynamic loader could retain the old library by pathname.
Its timing attribution was withdrawn in 34f246f. A separate
[regression](test_loader.py) observed that reuse on this host and
rejected the wrong mapping before calling through the symbol. The table
and raw observations here are entirely new v3 runs. No historical timing
sample is reused or relabelled.

Each process keeps all 27 memfds and library handles alive until every
seed finishes. For the driver and all eight subjects the checks resolve
each function in .dynsym, bind its address to the sealed fd by device,
inode and file offset, confirm RX permissions and compare the complete
mapped .text with the file before and after timing. Every seed also
rejects 56 off-diagonal pairings of addresses and libraries, including
identical text in distinct files. The 15 batches rejected all 840 such
pairings. The summarizer checks fresh nonces, mappings, exact load
and call orders and sampling balance. Eight changed reports were rejected.

The CPU was an AMD Ryzen AI Max+ 395. The unit is an indirect call including the surrounding array and sum
loop. Each of five fresh processes used three fixed input seeds,
65,536 pairs and 16 repetitions per sample. Every function was checked
element by element before and after timing. Each timed sample checked
the 64-bit sum. Each seed used 24 rounds, balanced in blocks of eight
positions with a shuffled initial order. The table reports the median
of the five process medians and their observed range. Raw timings are
[retained here](timing.jsonl). Repeated rounds within a process are
not independent machines. Identical code shows timing variation.
These observations support no general advantage over Rust or C++.

## Reproduce offline

Use a trusted checkout with Linux x86-64, CPython 3.14, GCC/G++, Clang++,
Rust and GNU ld. Review the test sources and pinned input digests
before native execution. The first two commands only inspect or
recompute retained data. The final loop builds and runs the tests.
It uses one CPU allowed by the parent. The original host had CPU 0
available. Exact timings vary with the machine and load.

```sh
set -eu
d=experiments/hia_pair_select8/live_mcp
python3 -I -B "$d/check_observation.py"
python3 -I -B "$d/summarize.py" | cmp - "$d/summary.json"
python3 -I -B "$d/test_loader.py"
out=$(mktemp -d)
for i in 1 2 3 4 5
do
    python3 -I -B "$d/benchmark.py" >> "$out/timing.jsonl"
done
python3 -I -B "$d/summarize.py" "$out/timing.jsonl"
```

The offline consistency check assembles each source, verifies the
retained object identity and text section, replays the eight VM inputs
and checks the associated decisions. It does not contact the service,
independently authenticate an operator, reconstruct private receipts
or certify the native implementation.
