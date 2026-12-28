# HIA token counting with two adjacent words

On one Linux x86-64 host, the two-word HIA counter cut paired elapsed time
by 27.6% on the Hepta corpus and 34.4% on the runtime cohort versus the
[register profile](../hia_read_leaf/README.md). This closes the measured
gap to the earlier eight-byte Rust and C++ counters. **Moving the same
16-byte classification strategy into Rust and C++ left a 3.2% and 4.8%
gap on Hepta.** On runtime the paired gaps were 0.2% and 0.4%, with 19
losses in 36 blocks against each. Those observations support near parity
on that cohort. They do not establish a stable winner.

## Results

Each cell is the median of six process medians, in milliseconds per
complete sweep. Each process used six balanced Williams blocks on logical
CPU 8 of an Intel Xeon Platinum 8573C. Paired time ratios are formed
inside each block before taking the two medians. A quotient of table
cells can give a different result, including a reversed ordering.

| Counter | Hepta | hepta-runtime |
|---|---:|---:|
| HIA register, 8 bytes | 50.623 | 30.772 |
| HIA advanced, 16 bytes | 36.486 | 20.260 |
| Rust mixed, 8 bytes | 41.379 | 25.452 |
| C++ mixed, 8 bytes | 42.364 | 25.235 |
| Rust SSE2, 16 bytes | 34.629 | 20.532 |
| C++ SSE2, 16 bytes | 35.729 | 20.470 |

| Paired elapsed ratio | Hepta | hepta-runtime |
|---|---:|---:|
| Register HIA / advanced HIA | 1.3805 | 1.5253 |
| Register HIA / mixed Rust | 1.2217 | 1.2139 |
| Register HIA / mixed C++ | 1.1767 | 1.2140 |
| Advanced HIA / mixed Rust | 0.8678 | 0.7980 |
| Advanced HIA / mixed C++ | 0.8792 | 0.7967 |
| Advanced HIA / SSE2 Rust | 1.0321 | 1.0020 |
| Advanced HIA / SSE2 C++ | 1.0480 | 1.0039 |

[Raw measurements](results/measurements.json) contain 432 elapsed and
thread CPU samples, per-process ratios, tool versions, hashes, commands
and linked symbol addresses. On Hepta, advanced HIA lost 21 of 36 blocks
to SSE2 Rust and 24 of 36 to SSE2 C++. One host, one lexical workload
and correlated files limit any inference about other code or platforms.

## Source, lowering and controls

[source.py](source.py) generates explicit HIA assembly from the previous
corrected-grammar source. It reads two adjacent checked little-endian
64-bit words, carries the identifier state across both boundaries,
gathers stop and count bits, counts only the valid prefix, and selects
the first stop. A sentinel makes the index well-defined even when the
mask is zero. Both exits carry the advanced cursor. A slow exit recovers
the original offset. Attribute recognition, scalar tails, escapes and
lexical failure retain the prior language, including the star token.

The HIA source compiles through the ordinary direct emitter. The opt-in
experiment also runs the existing read-leaf and v5 validation before
emitting an independent object. [guard.py](guard.py) reserves two
registers for the sole immutable buffer, compares indices against the
remaining extent with a borrow check, and branches directly on terminal
comparisons whose values are dead. [wide.py](wide.py) requires an exact
verified Core prefix and an exact set of live outputs. It implements the
two loads with one guarded unaligned 16-byte read, classifies signed
seven-bit projections with SSE2, preserves high-byte rejection, and
extracts masks with PMOVMSKB. [bounded.py](bounded.py) recognizes the
total index idiom and uses BSF with a guaranteed set bit.
[schedule.py](schedule.py) reserves loop-state registers in a separate
[plan](results/plan.json). The caller supplies data, never code bytes.
The only undefined symbol in the HIA object is the trap function abort.

| Static observation | Register HIA | Advanced HIA |
|---|---:|---:|
| Text bytes | 6,903 | 4,498 |
| Reserved frame bytes | 1,392 | 2,464 |
| Clean word width | 8 | 16 |
| Instructions on clean back edge | 117 | 96 |
| Frame operands on clean back edge | 11 | 0 |

These counts describe one full word followed by another with sufficient
space. They exclude the prologue, partial words and slow paths. Reserving
the ordinary frame increases stack usage despite zero frame operands in
the clean loop. This is an experimental, structure-specific profile.
The default backend, verifier, installed owners and publication path
are unchanged. There is no device deployment or release approval.

The independent [Rust](lane.rs) and [C++](lane.cpp) fragments use SSE2
intrinsics for the same masks, carry, thresholds and three attribute
spellings. The surrounding scalar logic comes from the corrected controls.
Rust uses count_ones and C++ uses parallel bit sums. The language
implementations retain their own string and numeric handling. Rust
1.95.0 opt-level 3 and G++ 14.2 -O3 both target generic x86-64.
No counter requires POPCNT, AVX or a native-CPU target.

## Checks and boundaries

Both corpora reuse the exact [earlier population rules](../hia_token_transfer/README.md).
The runtime set has already served as a comparison and is not a fresh
holdout. All 1,198 inputs passed lexical checks. The timed subset excludes
overlap, duplicates and three runtime files rejected by pinned Core.

| Manifest | Files checked | Bytes checked | Timed files | Timed bytes | Timed tokens |
|---|---:|---:|---:|---:|---:|
| [Hepta](../hia_token_transfer/results/historical.jsonl) | 411 | 50,109,325 | 411 | 50,109,325 | 16,664,705 |
| [Runtime](../hia_token_transfer/results/runtime.jsonl) | 787 | 121,086,400 | 239 | 34,398,623 | 11,595,268 |

The runner links seven distinct symbols including the corrected bootstrap
lexer as an untimed reference. A second executable substitutes the ordinary
direct build of the exact new source. Each is checked against the independent
Python grammar on all files, 107,055 previous controls and 13,507 additional
lane, boundary and random cases. Lexical rejections number 87,620 and
10,997 respectively. Six ABI guards test empty, null, over-extent and
address-overflow handling. Each accepted nonempty buffer must remain
readable and unchanged for the duration of the call. The capacity is
1 MiB. Another 1,545 calls to the new object check the System V saved
registers, read-only input, protected pages and both boundaries.

[check_next.py](check_next.py) rebuilds the measured object and checks
76 satisfiable-premise bit-vector queries. The [record](results/obligations.json)
includes 33 scalar Core contracts plus mask, guard, prefix, cursor,
exit and selected decoded-instruction checks for the five word blocks.
It interprets GNU objdump operands for the classifier and clean loop,
checks all sixteen first-stop positions plus completion, and compares
the total index with bounded BSF semantics. Five semantic mutations give
SAT counterexamples. Four structural changes fail admission, including
two of those semantic mutants. These local results assume the decoder,
modeled instructions and ABI. Whole-program equivalence, complete machine
refinement, compiler correctness and absolute safety remain open.

## Exploratory record

Each training run timed every eighth historical file, 52 files, after
checking all prior controls. These are unpaired exploratory thread-clock
medians from the small sample. The full results above use the locked
multi-process runner. Unsuccessful variants remain in the record.

| Trial | Observation on the sample |
|---|---|
| [Source](training_source.json) | Predicate reordering alone regressed from 6.006 to 6.121 ms. |
| [Guards](training_guard.json) | Combined ordering and guards reached 5.376 ms. |
| [Two scalar loads](training_pair.json) | A second scalar word took 6.091 ms versus 5.561 for one. |
| [Eight-byte SSE2](training_packed.json) | The short SIMD region took 5.893 ms versus 5.656 for its scalar form. |
| [Sixteen-byte SSE2](training_wide.json) | The wide region took 4.984 ms versus 7.083 for its scalar form. |
| [Bounded index](training_bsf.json) | The guarded BSF version reached 4.248 ms. |
| [Placement](training_schedule.json) | Carrying the advanced cursor reached 4.174 ms. |
| [Additional placement](training_coalescing.json) | After the full run, two more edge assignments shrank code but took 4.249 and 4.170 ms versus 4.156. Neither was adopted. |

## Reproduction

Use Linux x86-64, Python 3.12, Z3 4.15.4, binutils 2.44 and the compiler
versions above. Run in this directory with the preceding experiments
present. The current Hepta Git history must include 8476a26. Supply
a Hepta checkout containing 93bea8c for the corrected bootstrap lexer
through --hepta if needed. The runtime checkout must contain 307a80f.
Use an absolute --rustc path if the compiler is outside PATH.
[freeze.json](freeze.json) binds the measurement and lowering files,
including the prior experiment identities.

```sh
python -B -c 'import source; print(source.advanced(), end="")' > /tmp/advanced.hepta
python -I -B measure_next.py --runtime ../../../hepta-runtime --output results --replay
python -I -B check_next.py | cmp - results/obligations.json
python -I -B measure_next.py --runtime ../../../hepta-runtime --output fresh-results
python -I -B trials.py --output fresh-trials
```

Replay rebuilds both executables, repeats the population, ABI and output
checks, and recomputes saved paired statistics. The last commands collect
new samples and reproduce exploratory source and object identities.
