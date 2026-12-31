# A smaller reader that ran slower

**Negative result: do not integrate this candidate as a performance optimization.**
Coalescing three equal-prefix opcode probes reduced the historical HIA reader by
546 bytes and passed all retained functional controls. In the fixed, limited
native comparison, however, the candidate used more CPU and wall time in all
eight paired rounds. CPU increased by a median **+484 µs** per round of seven
real reader requests (**+3.788%** within those pairs); wall time increased by
**+470,483 ns** (**+3.521%**). This does not close the reader's Rust or C++ CPU gap.

This directory records an opt-in research candidate and its negative result. It
does not change the historical reader, compiler, syntax, existing pins, C++ or
Rust flags, measurements, or production selection.

## Exact scope

[probe.py](probe.py) transforms only the pinned `opcode_end` function in the
81-function `types` reader retained by
[hia_records_matched](../hia_records_matched/README.md). It shares the tail-word
load of `compare.eq`, `compare.ne`, and `compare.lt` under their common full-word
prefix and bound guard. The first guard and load remain at the same point. The
intervening buffer probes have distinct prefixes and no `else` paths in this
specific input. Return order, wrapping arithmetic, fallback parsing, and the
first bounds refusal remain intact for that pinned function and stable readonly
input. This is not a generic AST optimization pass.

Original and candidate function text SHA-256:

```
98535ec08e358c0a7826a462ec73cc61e5c29d27503b20f16cbabf030a3c0970
2b8dcb7d6f14a4ad0c9eb7d9faa0cde5744a83490ff737d7689f83a87c2179a9
```

The frozen author maps source functions to Core names in source order;
`opcode_end` is `f14`. Core top-level fields and the other 80 functions are
identical; `f14` retains its signature and effects. Both documents passed the
original verifier and canonical assembly round trip before native compilation.

| Property | Original | Candidate |
|---|---:|---:|
| Functions | 81 | 81 |
| Core blocks | 1,159 | 1,157 |
| Core operations | 5,680 | 5,660 |
| Static x86-64 ELF bytes | 215,979 | 215,433 |

HIA source SHA-256:

```
original  76011b1b5fab7a014737f68f567c5d137f40f056af154b78e5308cb6d205561d
candidate d7344f554f0b146a065669c3feaa908e4dae329a87da2f0acba6d8cfd4559c2f
```

ELF SHA-256:

```
original  5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5
candidate c73034788910a77fc5e218c320b32b7cb9166ead47368a6effadb99202dc6568
```

Fewer Core operations, fewer loads in a function-level trace, and a smaller
executable are not evidence of lower whole-reader CPU time. These ELF files have
no symbol or section table. Machine addresses must be mapped from actual
compiler function/relocation records before attributing instructions to `f14`.
This result does not establish why the candidate is slower; it has no PC-level
performance profile.

## Freeze and original reproduction

The authoring/compiler checkout is commit
`d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`, tree
`0d12ea4ccf46c7c3034001ca0c506814333580db` (5,002 tracked files).
The historical experimental source/reference checkout is commit
`bc2d9beef63b957dff2ad3ebc0f4997cb814fb85`, tree
`a6d3670d17b02ac176bd4a8715d98108ca2563a1` (6,305 tracked files).
The old `borrow.patch` and `lanes` template were applied only to an isolated
compiler checkout; current production builder changes were not mixed in.

Before constructing the candidate, the recorded run reproduced these identities:

| Artifact | SHA-256 | Reproduction |
|---|---|---|
| Stock CLI | `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60` | Two equal native generations |
| `lanes` CLI | `4e2ab7cebb7e34e7b74d70f3e3ac4472dcad80772c22e0f2dc002cfe08efc73d` | Last two of three equal; first differs |
| `lanes` flat image | `cca9748257eab99ad23cb2e8aebbf2ca2196d989a9558dd4d0a6f3c2501ecf7e` | Exact historical bytes |
| Original reader | `5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5` | Exact historical bytes and length |

A previously qualified compiler image supplied the initial bootstrap bridge;
the final historical images were independently pinned as above. This reproduces
the specified experimental backend, not the current default compiler binary.
Full tracked-file bytes and Git modes were checked against Git blobs before and
after; both source checkouts remained clean.

## Functional evidence

Both ELF files ran every input from the four original
[matched reader control groups](../hia_records_matched/verify.py):

| Group | Inputs | Original transcript SHA-256 |
|---|---:|---|
| Syntax | 6,350 | `77790ba4599c4ec4d7732b7e67b0e45382826688cd37dffd9dabb08e7156772e` |
| Limits | 80 | `dd8dbb87e31358eaed9cfb73246b3bab232761a9f28e2f0965a1aedef37894a8` |
| Extra | 1,365 | `6691307a0b6500da63f2517e99ad597f6b422f25c339bff8a2dab963c7e8d467` |
| Edges | 12,256 | `09d522c8de88ff5a7777b54c045764032537f4f264165156e769a1db57daf324` |

All **20,051 inputs / 40,102 native invocations** passed. Every invocation kept
the original 10-second limit, empty stderr, permitted exit statuses,
output-presence rule, and any specified expected status. Both complete response
byte strings and exit codes agreed. All counts and four original transcript
digests matched. This was a two-HIA-image execution of the original corpus,
not a fresh execution of the old six-language `verify.py`.

The original `plan_fused` ELF was also reproduced byte for byte
(`47eeb1653a9bb507efd0ec5679aaaf446deafecb2b952c092dcdccea7ffa1d16`).
The unchanged producer's `slices` function reconstructed seven historical reader
requests from `agent_response_schema`, `mcp_input_diagnostic`, and
`mcp_service_setup` (three, two, and two requests). All original source, request,
and response lengths and SHA-256 values matched `matched.json`; both complete
reader outputs matched. [evidence.json](evidence.json) lists every request.

An independent offline review decoded all 20,051 raw control records, verified
all 40,102 responses and gzip EOF/CRC, and recomputed the four transcripts. It
also reconstructed the 112 timing records, declared order, round totals, and
medians. No native execution was repeated for that review.

## Predeclared limited CPU comparison

[plan.json](plan.json) fixes eight rounds, those three sources/seven requests,
one unmeasured warm-up pass of both readers (14 invocations), and exactly 112
timed invocations. Each request is paired original/candidate in even rounds and
candidate/original in odd rounds. No samples were discarded or added in response
to results. The original `flow.trace` timed window and `flow.delta` accounting
were retained: `RUSAGE_CHILDREN`, rounded user/system microseconds, and
`perf_counter_ns` around `subprocess.run`, with the original 15-second wall bound.
Hashing and full output comparisons occur outside that timed window.

The byte-pinned ELF copies shared one working directory and empty `PATH` /
`LANG=C`. The host was AMD RYZEN AI MAX+ 395, Linux x86-64, Python 3.14.4, with
historical two-physical-core affinity `{3,6}` and siblings `3,19` / `6,22`.
Both governors were already `performance`; no governor or kernel permission was
changed. Load averages were approximately 0.58 / 1.34 / 2.37.

| Round | Original CPU µs | Candidate CPU µs | Candidate − original CPU µs | Candidate − original wall ns |
|---:|---:|---:|---:|---:|
| 0 | 12,837 | 13,328 | +491 | +458,093 |
| 1 | 12,777 | 13,246 | +469 | +473,342 |
| 2 | 12,794 | 13,263 | +469 | +467,624 |
| 3 | 12,757 | 13,302 | +545 | +568,991 |
| 4 | 12,882 | 13,266 | +384 | +356,647 |
| 5 | 12,763 | 13,323 | +560 | +589,920 |
| 6 | 12,773 | 13,285 | +512 | +449,922 |
| 7 | 12,718 | 13,195 | +477 | +510,607 |

[pairs.csv](pairs.csv) retains every individual user, system, wall, context-switch
and fault counter with input/output digests. These are eight paired observations
of seven requests on one host and one affinity, not the full 62-source, 24-pass,
multiple-language benchmark. They justify rejecting promotion of this candidate
on the claimed CPU benefit; they do not establish a universal ordering or cause.

## Reproduce or audit

Check the recorded CSV without executing native code:

```sh
python3 -I -B experiments/hia_records_probe/reproduce.py --check-recorded
```

Native reproduction requires Linux Python **3.14.4**, complete clean checkouts at
the two exact revisions above, and the byte-pinned `lanes` CLI. Build that CLI
using the existing [hia_records_tight](../hia_records_tight/README.md) workflow;
this experiment does not replace its prerequisites or mint a bootstrap receipt.
Use private checkouts with normal Git file modes and no group/world write bits.
The output directory must be new and outside either checkout.

```sh
python3.14 -I -B experiments/hia_records_probe/reproduce.py \
  --frozen /path/to/Hepta-d4d84c54 \
  --reference /path/to/Hepta-bc2d9bee \
  --compiler /path/to/verified-lanes-2 \
  --output /path/to/new-private-reader-study
```

This first recompiles and pins the original reader, regenerates the original
source through the frozen builder, builds only the pinned candidate change, and
runs all original controls. Add `--measure` to check the seven historical
requests and execute the fixed eight-round comparison. The original 10/15/20/30
second per-native-call limits are retained. Measurement refuses a different CPU
model or unavailable historical two-core configuration; it does not silently
substitute an environment or increase the sample count.
The initial process CPU affinity must be a strict superset of `{3,6}`: it must
include both of those CPUs and at least one other CPU. If the process starts
with exactly `{3,6}`, the retained original strict-subset check also refuses it.

The portable scripts package the recorded work but are not the scripts named by
its original process receipts. All 22 stage function bodies match the actual
runner ASTs. Path configuration was parameterized, and the portable build entry
uses a provided compiler hard pin plus an actual original-reader rebuild rather
than importing a previous process receipt. Portable owner files explicitly
describe subprocess completion, not live MCP ownership proof. The package was
checked for Python syntax, stage-function AST equality, and offline CSV
reconciliation; **this portable wrapper was not used for another native run**.
[evidence.json](evidence.json) distinguishes actual and portable script hashes.

## Cost and retained evidence

Original and candidate native reader compilations took approximately 109.5 and
109.0 ms in their recorded commands. The candidate build process was observed
over 12.822 s, the 40,102-call controls process over 7.597 s, and the historical
input plus paired process over 1.634 s. These process observations include
wrapper/publication overhead; they do not estimate optimization CPU cost or
general compiler throughput.

The private selected evidence archive is 7,467,320 bytes, SHA-256
`530bb85332c7ebc223649f74a19e0a784ab8246458ac4564b90817c79a880dc7`.
It contains 214 verified files (33,642,974 bytes before its manifest): original
and corrected runners, actual stdout and terminal records, generated HIA/Core/ELF,
raw controls, all seven historical requests/outputs, the plan/environment, and
all 112 measured calls. Full source manifests identify publicly reconstructible
Git revisions; whole Git checkouts are excluded. Extracting the archive preserves
evidence bytes, not original inode identity, live descriptors, or process ownership.

The original compiler-reproduction runner assigned a success word before its
final source checks. Its authoritative process exited zero, all final checks
passed, and no error was present. The original file and result remain preserved.
The separately retained, unexecuted v2 moves success to the end and sets `HOLD`
on exceptions. Recorded success uses the full conjunction, not that early status
word alone.
