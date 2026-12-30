# Short JSON structural marking on Linux x86-64

This is a hosted, off-by-default code generation experiment for one
verified HIA Core and borrowed-buffer ABI. The [lowering](lower.py)
emits x86-64 bytes directly with the HIA backend. Python drives emission
and the C driver makes identical indirect calls to each resident image.
There is no HIA source change, automatic optimizer, online code synthesis,
production registration, general speed guarantee or qualification for
another CPU. The work performed is structural marking with state carried
between chunks. A full JSON parser would perform additional work.

## Change and equivalence argument

The frozen Core is the [existing source](../hia_state_workloads/tasks.hepta)
with SHA-256 `fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3`
after assembly. The experiment inserts 424 bytes at the entry of the
`json_marks` export on top of [store16](../hia_leaf_store16/store16.py).
Including alignment and tables, text grows from 72,224 to 72,672 bytes.
The new object SHA-256 is
`c2ffa35fd1e3a775da106de9b6df9469386e8e6beae32f8e8a41db9d76c87448`.

The fast path has no private frame. It checks equal lengths at most 15,
an incoming state at most two, non-null pointers, address addition without
wrap and disjoint ranges. All other inputs take the existing wrapper with
the original arguments, including any unspecified high seed bits. Numeric
checks assume live, readable and writable ordinary buffers as appropriate,
no races, no device memory and no observation of intermediate stores.
They cannot establish pointer provenance.

For `n = 2k + r` with `r` either zero or one, consume one leading byte
through the original scalar transition if `r = 1`. A branch tree enters
the last `k` of seven unrolled pair steps. Each step reads two bytes
at `input_end - 2j` and stores two marks at `output_end - 2j` for
`j = k, ..., 1`. These disjoint pairs cover exactly `[r,n)` in order.
The little-endian key selects a byte class below 81 and the row address
is `base + 32*class + 8*state`. The low word contains both marks in order.
Shifting the loaded dword right by 16 yields the next state, at most
two. The table hashes match store16. Carrying the state therefore composes
adjacent scalar transitions for every length in range. No length or data
pattern encodes an expected answer. This argument and the tests below do
not amount to a machine-checked proof of this new entry.

## Frozen kernel trial

The [manifest](frozen.sha256) fixes the candidate, four control
implementations per language, driver, inputs and schedule. It has
SHA-256 `9d436a1057cb22f89d83e7406abe23ca93f44f15fdd4265a5ed97bc21d6efa5b`.
The original HIA table, pair and store16 images compete against the new
image. C++ and Rust each get the matched scalar table, original paired
loop, odd-byte-first pair loop and a short specialization using the same
end-relative suffix. The latter two are [generated here](controls_short.py).
G++ 14.2 uses `-O3 -march=native -flto` and Rust 1.90 uses native CPU,
optimization level 3, one codegen unit, fat LTO and panic abort.

[The record](results.json) retains all 5,760 timed batches with
413,043,552 calls across the 12 arms. The ratios below divide new HIA
time by the fastest fixed implementation in each column for the group.
The first group repeats known inputs. The rest use new content including
continuations starting inside a string or just after an escape.

| Chunk bytes | Best of three previous HIA | G++ | Rust |
|---|---:|---:|---:|
| Prior 7, 11, 13 | 0.6426 | 0.8225 | 0.9056 |
| New content at 7, 11, 13 | 0.5531 | 0.8321 | 0.9297 |
| All 12 other widths from 1 to 15 | 0.4801 | 0.8347 | 0.8334 |
| 16 and 31 outside the new path | 1.0198 | 1.0260 | 0.9703 |

For new content at the original widths the ratios span 0.5025 to 0.7146
against existing HIA, 0.7021 to 1.1461 against G++ and 0.7972 to 1.0605
against Rust by the order statistics described below. Two-byte chunks
lost to G++ at 1.0785, and 31-byte chunks lost to G++ and Rust at
1.0923 and 1.0808 respectively. The original seven-byte case tied G++
within noise at 0.9991. New HIA assembly, emission and link took 170.2 ms
in this run. Loading and resolving its entry took another 162 µs.

## Selection with costs included

The independently [frozen second stage](confirm.sha256) binds the first
trial and [selector](confirm.py) under SHA-256
`8387eda8d6e132b0b397fb471edc1c0f345783be5aeffb92811a0a7941d2bc8b`.
It tests both the [previous proposal](../hia_leaf_context_warm/frozen.py)
and one new policy over the same registered HIA builds. Rebuilt HIA object
and shared image hashes must match the first trial before selection.
The prior policy uses its original training receipts. Registration here
uses the current shared image hashes, which can differ from the historical
links. Each policy can select only its named HIA functions. Four additional
Clang++ 20.1.8 controls compile the identical C++ sources with native CPU,
`-O3`, LTO and LLD.

On this registered Core, AMD EPYC 9V74, 4 KiB pages and compatible context,
choose the new image for chunks up to 15 bytes and store16 otherwise.
Selection uses metadata only once per batch. It never inspects input
content. It requires the baseline plus a 44-page allowance for two optional
images, a 48-byte private body frame allowance, residency and explicit
opt-in. The frame excludes wrapper and caller space. Cold, disabled or
mapping-limited contexts retain HIA tables. Incompatible requests are
blocked. Boundary and rejection probes run before timing.

The five previous resident JSON inputs are reused with the new resource
allowances. Ten additional held-out inputs use independent sensor data,
escaped strings and all three possible initial states across the set.
The [second record](confirmed.json) contains all 4,860 timed batches with
219,741,336 calls across 16 static builds and two selectors.

| Dispatch divided by control | Prior policy | Best previous HIA | Best HIA including new | Best C++ of eight | Best Rust of four |
|---|---:|---:|---:|---:|---:|
| Five repeated batches | 0.6361 | 0.9534 | 1.0795 | 0.9334 | 0.9315 |
| Six fresh short batches | 0.3417 | 0.4530 | 1.0630 | 0.9194 | 0.8232 |
| Four fresh longer batches | 0.4847 | 0.9771 | 0.9771 | 1.0285 | 1.0259 |
| All ten fresh batches | 0.4270 | 0.5913 | 1.0016 | 1.0075 | 0.9022 |

Over all ten new batches dispatch beat the previous selector in 17 of
18 rounds, with a median ratio interval of 0.3340 to 0.5197. It beat
the best fixed arm, G++ short, in nine rounds with a ratio interval
of 0.8643 to 1.3388. Against static new HIA it also won nine rounds
with an interval of 0.7737 to 1.1638. The median sum of new decisions
and function lookups for ten batches was 105.6 µs. The median total
for those ten batches was 14.14 ms. The fresh eleven-byte case lost
to Rust at 1.0339 and 63-byte chunks lost to G++ at 1.2715. On the
fresh 13-byte batch dispatch took 1.2684 times the static new HIA
time despite invoking the same function. Timing noise and the selector
both contribute. The selector alone cannot be credited with the gain
over the old policy because the available implementations also changed.
There is no demonstrated gain over the strongest resident static image.
Keep automatic selection disabled.

## Measurement and replay

[The driver](batch.c) preflights every static arm with 246,608 calls,
including every pair of bytes in each legal state, unaligned buffers
of lengths 0 through 64 and 80 rejection probes. Every timed batch uses
the same chunk ABI, stores every return word and passes each state to
the next call. After each batch the harness checks the complete output,
all returns and both 64-byte canaries against an independently generated
reference. It rechecks input and library digests after timing.

Clocks cover one host call into the native batch. The second stage also
charges decision, lookup and an intermediate clock reading to each arm.
Both exclude builds, model fitting, registration, loading, two warmups
per arm per case, resetting buffers and checking results. Compilation
and loading observations are recorded separately. The first stage ran
on logical CPU 5 and the second on CPU 3 of a shared Linux x86-64 host.
There were 189 and 413 involuntary switches respectively around measured
calls including buffer preparation and checking. All observations remain.

The randomized Williams orders balance position and predecessor within a
case twice across 24 rounds in stage one and once across 18 in stage two.
For each group and round sum one batch of each included case. Choose a
single fixed control per family by lowest median sum over the rounds.
Report the median of same-round ratios. The hindsight selection favors
the controls and the fastest median sum can differ from the smallest
median ratio. Individual comparisons are also printed. Median intervals
use ranks 7 and 18 of 24 or ranks 5 and 14 of 18. Under independent
continuous observations with a fixed comparison these have nominal
coverage of 97.73% and 96.91%. Treat them as descriptive here given
shared hardware, correlated rounds, multiple comparisons and selection.

From the repository root, the audits can run without loading native
images. The second regenerates both input matrices and checks registration,
case hashes, decisions, schedule and sample coverage.

```sh
d=experiments/hia_short_inputs
python3 -IB "$d/audit.py"
python3 -IB "$d/check_confirm.py" .
```

For a fresh run use the recorded toolchain, Python 3.11 or later, Linux
x86-64 and one allowed CPU. Set `CLANGXX` if the default `clang++` and
its adjacent LLD are not on the path. The second trial requires the
recorded CPU model, 4 KiB pages and exact HIA build digests. The
commands preserve both retained observations.

```sh
taskset -c 5 python3 -IB "$d/measure.py" . > trial-local.json
python3 -IB "$d/audit.py" trial-local.json
taskset -c 3 python3 -IB "$d/confirm.py" . > confirm-local.json
python3 -IB "$d/check_confirm.py" . confirm-local.json
```
