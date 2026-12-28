# HIA SSE2 tokenizer loop with indexed reads

On the pinned Hepta corpus the tuned HIA object took **10.4% less
elapsed time than SSE2 Rust and 9.0% less than SSE2 C++** in paired
measurements. On the reused hepta-runtime cohort the savings were 11.6%
against both. The HIA source, verified Core, machine plan, ordinary object
and native comparison objects all matched the
[previous experiment](../hia_read_leaf_next/README.md). Only the
experimental HIA lowering changed.

These are observations on token counting with one CPU model. The code
recognizes a specific verified loop. It does not provide a general HIA
performance guarantee or enable a production backend.

## Comparison with unchanged controls

All timings are medians of 18 process medians, in milliseconds per sweep.
Paired ratios use the times measured in the same block. The medians of
ratios can differ from quotients of the separate timing medians.

| Counter | Hepta | hepta-runtime |
|---|---:|---:|
| Prior 16-byte HIA | 32.061 | 20.477 |
| Tuned 16-byte HIA | 28.482 | 18.360 |
| Rust SSE2 | 31.503 | 20.504 |
| C++ SSE2 | 31.859 | 20.699 |
| Rust mixed 8-byte | 38.230 | 25.944 |
| C++ mixed 8-byte | 38.467 | 25.942 |

| Paired elapsed ratio | Hepta and sign interval | Runtime and sign interval |
|---|---:|---:|
| Prior HIA / tuned HIA | 1.1194 [1.0957, 1.1358] | 1.1265 [1.0939, 1.1497] |
| Tuned HIA / Rust SSE2 | 0.8956 [0.8750, 0.9243] | 0.8841 [0.8649, 0.8960] |
| Tuned HIA / C++ SSE2 | 0.9095 [0.8972, 0.9168] | 0.8844 [0.8680, 0.9166] |

The new HIA object was slower in 13 of 108 Hepta blocks against Rust
and 8 against C++. On runtime the counts were 13 and 10. The earlier
HIA object had ratios of 0.9988 and 1.0098 against these two controls
on Hepta in this run. Both of those earlier-profile intervals included
one. [Raw data](results/measurements.json) include all 1,296 wall and
thread CPU samples, per-process ratios, counts, hashes, link commands
and entry addresses.

## Transferring the optimization to the controls

[ports.py](ports.py) separately transfers signed byte-range tests, the
SSE2 carry register and the 32-bit prefix population sum to **both**
native controls. The two previous SSE2 controls and HIA profiles remain
in the schedule. The two new functions occupy the old mixed-word slots
in this additional [comparison](matched/measurements.json).

The additional controls narrowed the observed HIA advantage. On Hepta,
tuned HIA used 4.9% less paired time than the new Rust port and 4.1%
less than the new C++ port. On runtime those figures were 8.4% and
8.3%. On Hepta the new ports won 20 and 21 blocks out of 108. On
runtime they won 16 and 14.

| Counter in the second schedule | Hepta, ms | Runtime, ms |
|---|---:|---:|
| Tuned HIA | 28.602 | 18.222 |
| Rust with the transferred optimizations | 30.328 | 20.070 |
| C++ with the transferred optimizations | 29.955 | 19.664 |
| Prior 16-byte HIA | 31.489 | 20.644 |
| Original Rust SSE2 | 31.221 | 20.512 |
| Original C++ SSE2 | 31.380 | 20.822 |

| Paired elapsed ratio | Hepta and sign interval | Runtime and sign interval |
|---|---:|---:|
| Tuned HIA / Rust port | 0.9507 [0.9389, 0.9742] | 0.9165 [0.8907, 0.9414] |
| Tuned HIA / C++ port | 0.9589 [0.9466, 0.9711] | 0.9171 [0.9059, 0.9357] |

The native ports use their original scalar string and numeric handlers.
The comparisons share the grammar, input contract, 16-byte strategy
and three key shortcuts. They allow each implementation to choose
its own scalar control flow.

## Pairing and uncertainty

Both schedules used CPU 8 on an Intel Xeon Platinum 8573C. Generic
x86-64 targets were retained with Rust 1.95.0 opt-level 3 and GCC/G++
14.2 -O3. Three rounds each started six processes. Each process swept
six counters in each of six balanced Williams blocks. There is one
within-block ratio per pair and one median of those six ratios per
process. The table reports the median of the 18 process values. There
is no trimming.

The sign intervals use ranks 5 and 14 of the 18 process values. Their
nominal coverage is 96.91% under a common continuous population median
and independent processes. [Simultaneous bounds](results/intervals.json)
also report a conservative Bonferroni calculation over eight comparisons
covering both languages, both corpora and each pair of SSE2 controls.
The simultaneous intervals use ranks 3 and 16. All eight upper bounds
fell below one, with a maximum of 0.9808 rounded upward. These
calculations treat the process as the unit. Repeated runs on one
host can share load and frequency effects. Neither interval describes
unseen workloads, other processors or general language performance.

[compare_tuned.py](compare_tuned.py) reproduces the complete frozen
build. Objcopy changes just the reference to the first slot in the C
runner object. The old register object remains linked and dormant so
all seven existing entry addresses and sizes must stay identical. The
runner's first slot is recorded as tuned. [match.py](match.py) appends
the two additional ports and redirects the two mixed-word slots.
It again checks all prior entry addresses. The linker uses distinct
symbols and a non-executable stack. No counter calls another language's
implementation.

## Implementation and cost

[tuned.py](tuned.py) runs the ordinary v5 producer and the previous
read-only leaf validation. It checks the entire verified word block,
its back edge and the physical registers used at the boundary. The
unmodified [HIA source generator](../hia_read_leaf_next/source.py)
and [register plan](../hia_read_leaf_next/results/plan.json) remain the
inputs. No external instruction bytes or corpus-dependent outputs enter
the plan.

- The first guard establishes that length is at least 16 and the
  unsigned position is at most length minus 16. RDX keeps that bound
  through the word path. The back edge tests the new position against
  it and requires a zero stop mask. The edge returns directly to the
  checked read. External entries still execute the initial guard.
- A single indexed MOVDQU reads the immutable byte loan. Nine scalar
  byte loads and seven 64-bit scalar loads also use base plus index.
  The scalar trap checks remain. The encoder respects both legal
  physical assignments of R10 and R11.
- Adding 63 to the folded alphabet byte maps letters to signed bytes
  from −128 through −103. Adding 81 to the transformed digit candidate
  maps the accepted interval to −128 through −118. Two signed compares
  replace four. A separate high-bit mask rejects non-ASCII input.
- XMM4 retains the last identifier lane. The next iteration uses only
  its high bit. On exit the machine restores the Core carry value of
  zero or 128. The counted prefix has at most sixteen bits. Its
  population count uses 32-bit operations and a low product to combine
  byte totals. The accumulated cursor and token count stay 64-bit.
- The body starts at a 32-byte offset boundary in the object, and a
  conditional back edge lets the slow path fall through.

| Static observation | Prior HIA | Tuned HIA |
|---|---:|---:|
| Text bytes | 4,498 | 4,284 |
| Reserved frame bytes | 2,464 | 2,464 |
| Instructions in a full clean iteration | 96 | 73 |
| Frame operands in that path | 0 | 0 |

The tuned profile has a 12-instruction preheader including four padding
NOPs. The 73-instruction loop excludes the preheader and partial-word
exit. These counts are static. The frame still reserves the earlier
spill slots. The receipt does not establish cycle cost on another host.

The [warm producer measurement](results/cost.json) alternated 14 pairs
of calls starting with a verified program and prepared plan. The Python
thread CPU medians for emitting the object were 176.19 ms for the prior
profile and 199.58 ms for tuned. The paired cost ratio was 1.1263.
The validation and pattern assembly add work. As a rough amortization
estimate, the difference of those medians divided by the corresponding
per-sweep thread CPU savings gives about 6.5 Hepta sweeps or 11.0 runtime
sweeps. Front-end parsing, Agent planning, linking and cold startup
are outside that estimate.

## Correctness and limits

Both schedules check the 411 historical Hepta files and all 787 runtime
files against the independent Python grammar and corrected bootstrap
lexer. The ordinary direct object is checked via a second executable.
The scheduled native outputs must agree for 107,055 existing controls,
13,507 additional lane and boundary inputs, and six ABI guards. The
tuned object also completes 1,545 protected-page, read-only and
callee-saved register checks. A nonempty valid buffer must be readable
and immutable for the call. The ABI extent remains 1 MiB.

| Population | Checked bytes | Timed files | Timed bytes | Timed tokens |
|---|---:|---:|---:|---:|
| [Hepta](../hia_token_transfer/results/historical.jsonl) | 50,109,325 | 411 | 50,109,325 | 16,664,705 |
| [Runtime](../hia_token_transfer/results/runtime.jsonl) | 121,086,400 | 239 | 34,398,623 | 11,595,268 |

The previous cohort and duplicate filters are unchanged. The runtime cohort
was measured in earlier rounds and shares structure with Hepta. This
limits its independence as a cross-repository recheck.

[check_tuned.py](check_tuned.py) verifies that the Core hash equals
the prior local proof input. It decodes the measured object and checks
the new masks, carry relationship, narrow count, extent, condition
and back-edge invariant. The [record](results/checks.json) contains
11 satisfiable-premise queries whose disagreement is UNSAT. It also
compares the surrounding decoded instructions to the prior object after
normalizing the scalar indexed reads and branch targets. It follows
each removed address ADD to a full flag overwrite or return. The other
legal scratch assignment must give the same 957 decoded rows after
register renaming. An independent disassembly test checks 420 indexed
read encodings over both bases and every admitted index and destination,
including R12. Four changed instructions produce SAT counterexamples.
Two further decoder mutations and three invalid profile applications
are rejected. This evidence depends on the decoder and local instruction
semantics. It is not a complete whole-program or object-code proof.

## Development history

[explore.py](explore.py) used only every eighth historical file for
timing after the control checks. [Addressing](address.json),
[branches](branch.json) and [layout](layout.json) record the raw
training samples and rejected alternatives. The winning layout used
81 repeats. [An earlier run](rejected_alias.json) was discarded because
a reused instance field silently disabled indexing, yielding duplicate
objects under different labels. Training now requires distinct images.

The first full [exploratory run](exploratory/measurements.json) is kept
separate. A review found that a renamed classifier could reach an older
pattern and that a non-default scratch register assignment required
explicit handling in the indexed encoder. The current implementation
requires the intended block and uses the physical base. Both cases have
regression checks. These corrections left the measured object unchanged.
The complete official series was rebuilt and rerun, without combining
the exploratory samples or reusing their implementation identity.

## Reproduction

Run in this directory on Linux x86-64 with Python 3.12, Z3 4.15.4,
binutils 2.44, GCC/G++ 14.2 and Rust 1.95.0. The upstream experiments
pin tool and object identities. The current checkout needs the Hepta
history including 8476a26. The corrected lexer uses 93bea8c. Pass
`--hepta` with another checkout containing that commit if needed.
The runtime checkout must contain 307a80f. Pass `--rustc` with an
absolute compiler path if needed. Use CPU 8 for the recorded trials.

```sh
python -I -B compare_tuned.py --runtime ../../../hepta-runtime --output results --replay
python -I -B match.py --runtime ../../../hepta-runtime --output matched --replay
python -I -B intervals.py | cmp - results/intervals.json
python -I -B check_tuned.py | cmp - results/checks.json
python -I -B cost.py
python -I -B compare_tuned.py --runtime ../../../hepta-runtime --output fresh
python -I -B match.py --runtime ../../../hepta-runtime --output fresh-matched
python -I -B explore.py layout --repeats 81
```

Replay rebuilds the images, checks all outputs and recomputes the
statistics. The fresh runs collect new timings. The supplemental
comparison pins the recorded primary build and source identities.
The separate [primary](freeze.json) and [supplemental](matched-freeze.json)
locks prevent silent changes to their protocols.
