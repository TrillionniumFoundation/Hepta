# P1 · Bootstrap lexer over the tracked HIA corpus

For the measured workload, the original HIA implementation took **12.47 times
the Rust time and 16.71 times the C++ time**. HIA was slower in every one of
the 36 paired blocks. These are measurements of one existing implementation,
on one shared Linux x86-64 host. They do not establish a language-wide ratio,
a lower bound on HIA throughput, or a performance guarantee.

## Corpus and correctness

The experiment reads regular files from a Git archive of
`8476a26e6890ff57d5525af0154adc89d94c57b6`. It obtains the complete
`.hepta` path list from that Git tree and orders it lexicographically.

| Population | Files | Bytes | Successful token count |
|---|---:|---:|---:|
| All checked | 411 | 50,109,325 | 16,664,569 |
| Lexically rejected, excluded from timing | 2 | 487 | — |
| One timed sweep | 409 | 50,108,838 | 16,664,569 |

Every file fit the 1,048,576-byte extent. The largest was 569,966 bytes.
All three native implementations matched a separate Python byte-regex oracle
on each file, including both lexical refusals. The 32-bit lexical failure
sentinel is 4,294,967,295. A refusal contributes no partial token count.
The following offsets are zero-based.

| File | Bytes | Offset | Token |
|---|---:|---:|---|
| `benchmarks/hia_checked_plan/minimum.hepta` | 211 | 132 | `*` in `block start(*)` |
| `examples/hia_ndu_root_coin/root_coin.hepta` | 276 | 131 | `*` in `block entry(*)` |

The frozen bootstrap lexer omits the wildcard from its punctuation set.
The same revision's Agent assembler accepted both v2 programs on replay.
Their Core hashes are in [replay.json](results/replay.json). This exposes
a bootstrap lexer coverage gap. Token counting itself does not check syntax
or type correctness.

The untimed check also ran 1,301 controls. These include all 256 bytes as
a single token, after a name, after a digit, within quotes and after a
backslash inside quotes, plus 21 hand-labeled inputs. The hand-labeled
cases include exact-limit buffers, invalid escapes and an illegal final byte.
Six further ABI cases check empty null input, nonempty null input, extent
failure, extent-before-null precedence and two address-overflow boundaries.
The numerical guards do not prove that arbitrary pointers reference live
allocations. The runner supplies live, readable buffers for all source bytes.

## Measurement

The first 18,903 bytes of `examples/hia_bootstrap/components.hepta` end just
before `fn lex_assembly(`. The harness feeds that unmodified prefix to
`assemble_program` and then to `emit_program_machine` with
`foreign_buffer_exports=(("count_tokens", 1 << 20),)`. The direct backend
emits a relocatable x86-64 object. The harness uses the default instruction
selection without a machine plan. The prefix includes other functions that
the timed entry never calls.

The Rust and C++ implementations perform the same token count in a single
pass with the same ASCII categories, string rules, refusal sentinel and
guard order. They use natural language-specific loop structures. Neither
stores a token array. Each implementation accepts a byte pointer and a
64-bit length, returning a 64-bit word with ABI status in the high half and
the Core result in the low half. GCC links the C runner and all three objects
into one executable with three distinct symbols. There is no dynamic
lookup or link-time optimization. The C loop calls each implementation
through the same function-pointer interface.

The host reported an Intel Xeon Platinum 8573C and Linux 6.18.64. Six
fresh sequential processes pinned themselves to logical CPU 8. Each warmed
all three implementations on the valid corpus, then ran all six permutations
of the three counters. The starting permutation rotated per process.
Each timed call sequence visits the complete accepted corpus once, in the
same order. The runner checks every sweep total. Timings exclude building,
file I/O, validation, warming and reporting. All 108 recorded sweeps are
retained, including interruptions. There was no dedicated host or CPU
frequency control.

| Counter | Wall time per sweep, ms | Decimal MB/s | Paired HIA time / counter time | Range across process ratios |
|---|---:|---:|---:|---:|
| HIA direct | 1,045.212 | 47.94 | 1.00 | 1.00–1.00 |
| Rust 1.95.0, opt-level 3 | 84.008 | 596.48 | 12.47 | 12.41–12.61 |
| G++ 14.2.0, -O3 | 62.335 | 803.86 | 16.71 | 16.51–17.06 |

Wall time is the median of six per-process medians using
`CLOCK_MONOTONIC_RAW`. Each ratio first divides the two times within
the same permutation, then takes the process median and the median across
processes. This differs from dividing the displayed wall times. The ranges
are descriptive. The corresponding paired `CLOCK_THREAD_CPUTIME_ID`
ratios were 12.47 and 16.71. All targets use generic x86-64.

## What to investigate next

The linked HIA wrapper and the local functions reached by direct calls
occupy 10,280 bytes. The Rust and C++ entries occupy 465 and 509 bytes and
contain no calls. The HIA `next_token` function alone contains 851 static
instructions, seven calls to character classifiers and 668 disassembly
lines containing an `(%rbp)` operand. These static counts include address
calculations and cold branches. They do not measure dynamic traffic or
attribute time to particular instructions.

A useful follow-up is to test an Agent-written HIA single-loop counter
against the same oracle and byte set, then measure the effect of changes
to register placement separately. Test wildcard support in a separate
language-coverage revision so that the two historical refusals remain
visible in this baseline.

## Reproduction and evidence

Run from a checkout with the pinned Git object available locally. The
measurement used Python 3.12.16, rustc 1.95.0 with the x86-64 Linux target,
GCC/G++ 14.2.0 and GNU binutils 2.44. Put the tools on `PATH` or supply
`--rustc` with an absolute path. The default CPU is the highest allowed CPU.
Use a fresh output directory outside the source tree.

```sh
set -eu
bench=experiments/hia_token_corpus
out=$(mktemp -d)
python3 -I -B "$bench/run.py" --output "$bench/results" --check-report
python3 -I -B "$bench/replay.py" > "$out/replay.json"
cmp "$bench/results/replay.json" "$out/replay.json"
python3 -I -B "$bench/run.py" --output "$out/fresh"
```

- [files.jsonl](results/files.jsonl) contains all 411 input hashes, lengths,
  oracle results, three native outputs and rejection offsets where applicable.
- [measurements.json](results/measurements.json) retains all 108 individual
  timings, pairing keys, compiler commands and identities, binary digests,
  totals and derived statistics. The short report check recomputes these
  timing summaries and checks source and manifest hashes.
- [replay.py](replay.py) rebuilds all three counters. It requires the exact
  recorded build identities, repeats the corpus, guard and control checks,
  checks the two refused files with the Agent assembler and inventories the
  linked functions using GNU nm and objdump. For a different toolchain
  use a fresh measurement directory. Replay does not attest historical
  clock readings.

## Follow-up on the two rejected files

[check_star.py](check_star.py) rebuilds the counter from the revised
bootstrap source and replays the same 411 historical inputs by Git path
and digest. It links with GNU ld and libc for the native trap handler.
[The replay](results/star.json) counted 64 and 72 tokens on the two
additional files. All 409 previous counts stayed equal. The new total was
16,664,705 tokens. Of 1,301 controls, exactly three changed their result,
the strings `*`, `a*` and `1*`. The separate native byte tests exercise
the real output records, rejection without partial output, and the boundary
between lexical acceptance and admission. The timing baseline and its
original lexer remain frozen.

```sh
python3 -I -B experiments/hia_token_corpus/check_star.py > "$out/star.json"
cmp "$out/star.json" experiments/hia_token_corpus/results/star.json
python3 -B -m unittest tests.test_hia_bootstrap_components
```
