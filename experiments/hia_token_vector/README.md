# P1 · Mixed-token HIA word loop

The new HIA counter reduced paired elapsed time by **1.654×** relative
to the [previous combined candidate](../hia_token_followup/README.md)
on the 409 accepted historical files. It still took **1.680× the Rust
time and 2.092× the C++ time** on those inputs. It beat both counters
on the narrower generated arithmetic workload. All three populations
were available during development, so these are in-sample results.

## Same-run timing

Median elapsed milliseconds per complete sweep. Each cell takes the
median of the six process medians. Each process times six blocks with
the [earlier six-counter runner](../hia_token_optimized/runner.c) and
a balanced Williams order on one logical CPU.

| Counter | Historical HIA | Generated HIA | JSON bytes |
|---|---:|---:|---:|
| Prior HIA word loop | 264.745 | 61.403 | 85.557 |
| Combined HIA, previous best | 234.625 | 25.374 | 56.361 |
| Compact HIA | 144.104 | 14.160 | 42.216 |
| Direct HIA | 143.365 | 13.804 | 42.370 |
| Rust 1.95.0, opt-level 3 | 84.986 | 25.499 | 15.424 |
| G++ 14.2, -O3 | 69.286 | 15.403 | 13.717 |

Ratios below divide elapsed times within each block before taking the
two medians. Independent column medians above can give different
quotients and rankings for close results.

| Paired metric | Historical HIA | Generated HIA | JSON bytes |
|---|---:|---:|---:|
| Combined / Rust | 2.795 | 0.985 | 3.684 |
| Combined / C++ | 3.407 | 1.667 | 4.204 |
| Combined / compact | 1.652 | 1.835 | 1.327 |
| Combined / direct | 1.654 | 1.856 | 1.365 |
| Compact / direct | 1.018 | 1.024 | 1.024 |
| Direct / Rust | 1.680 | 0.539 | 2.756 |
| Direct / C++ | 2.092 | 0.887 | 3.105 |
| Direct faster than combined | 35/36 | 34/36 | 35/36 |
| Direct faster than Rust | 0/36 | 35/36 | 0/36 |
| Direct faster than C++ | 0/36 | 34/36 | 0/36 |

On generated HIA the six process-level direct/C++ ratios ranged from
0.876 to 0.949. The historical ratios ranged from 1.984 to 2.112.
The extra quote shortcuts were a smaller change than mixed-token
processing. Direct beat compact in just 22/36 historical blocks.

## Implementation

[compact.hepta](compact.hepta) is a standalone v9 HIA program.
It scans up to eight bytes with a single guarded little-endian word
load. It can consume multiple identifiers, spaces, line feeds and
punctuation in the same iteration. The high bit of each byte records a
predicate. The remaining bits may contain unrelated intermediate data.

- ASCII initials are letters or underscore. Flipping bit zero maps dot
  and the ten digits exactly onto the inclusive range 47 through 57.
  These may continue an identifier. A leading digit or dot falls back
  to scalar handling, preserving the distinction between `9a` and `a9`.
- A shifted name mask and one byte carried across words suppress a
  second count for continuation lanes. The next word sees the top byte
  of the previous mask. Only its bit 7 affects classification.
- Masked punctuation comparisons group parentheses, comma, hyphen,
  colon, equals, braces and left square bracket. The first comparison
  also matches a few ASCII letters. The independent name mask handles
  those letters. The original high bit always forces a stop, even for
  non-ASCII bytes with a valid-looking low seven bits.
- Isolate the first stop bit and subtract one to retain the countable
  prefix. With no stop, wrapping subtraction keeps all eight lanes.
  A multiply sums their low bits. The first slow byte then goes to
  the string or symbol logic. The original scalar code handles tabs,
  carriage returns, right square brackets, greater-than signs, numeric
  runs, escapes and invalid tokens. The short tail resumes an open
  identifier when needed.

[vector.py](vector.py) emits the direct variant with two additional
edges. An opening quote can enter the string word loop directly.
A closing quote can resume the mixed-token loop with a cleared carry.
Both edges require at least eight remaining bytes.

Both HIA sources use the unchanged direct x86-64 backend and the
[previous register plan algorithm](../hia_token_followup/placement.py).
The only undefined symbol of either HIA object is `abort`. The mixed
loop trades code size and stack space for speed. Text grew from 10,941
bytes for combined to 13,928 for compact and 14,079 for direct. Frames
grew from 1,008 to 1,232 and 1,248 bytes respectively. No new opcode,
compiler optimization or external lexer is involved.

## Coverage and evidence

[benchmark.py](benchmark.py) streams Git revision
`8476a26e6890ff57d5525af0154adc89d94c57b6` and rebuilds the earlier
experiments before linking the six distinct native symbols. The
[original source and independent grammar](../hia_token_corpus/run.py),
Rust and C++ objects, previous HIA objects, ABI guards, input streams,
per-file decisions and token totals must reproduce. The HIA ABI is a
read-only buffer with a 1 MiB ceiling. A lexical failure returns
`0xffffffff`. Only accepted inputs are timed. JSON is a byte workload
for the same HIA token grammar.

| Population | Files | All bytes | Over limit | Rejected | Timed | Timed bytes | Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| Historical | 411 | 50,109,325 | 0 | 2 | 409 | 50,108,838 | 16,664,569 |
| Generated | 160 | 6,421,246 | 0 | 0 | 160 | 6,421,246 | 866,996 |
| JSON | 975 | 24,726,130 | 3 | 258 | 714 | 15,102,283 | 1,072,312 |

The [historical manifest](../hia_token_corpus/results/files.jsonl)
and [other populations](../hia_token_followup/results/fresh.jsonl)
remain unchanged. Development used samples of all three, including
exploratory variants that handled full decimal runs or propagated
string state within the mixed word. Those variants cost more on the
historical sample. The six-counter measurements cover the selected
compact and direct sources only.

The differential pass repeats 86,374 existing controls and six ABI
guards, then checks 11,712 additional cases, including 7,256 lexical
failures. These cover every byte at each lane following an open or
closed identifier, quoted spans, escapes, truncation and short tails.
The [recorded data](results/measurements.json) contain all 648
elapsed and thread CPU measurements, tool identities, image hashes,
population hashes and paired summaries. [plans.json](results/plans.json)
contains the two new machine plans.

[check_vector.py](check_vector.py) uses Z3 4.15.4 on each measured
Core. It checks 30 individual blocks, then symbolically executes
five connected word blocks until the next word or scalar exit.
It compares against a sequential reference for the first unsupported
byte in each lane and for a complete word, and checks that these cases
cover every input. The position and length are bounded by the ABI.
The counter is a 64-bit bit-vector and all 256 incoming carry bytes
are considered. Taken arguments, bounds, checked shifts and cursor
progress are included. Five well-typed mutations must produce SAT
counterexamples. [proofs.json](results/proofs.json) records the
queries by hash and the outcomes. These are local transition checks.
End-to-end lexical equivalence, machine-code refinement, timing and
whole-system safety remain outside the proof.

## Reproduction

Use Linux x86-64, Python 3.12, Z3 4.15.4, Rust 1.95.0, GCC and G++ 14.2,
GNU binutils 2.44 and the Git history containing the pinned commit.
The frozen rebuild checks exact tool hashes from the preceding
experiments. Both compiled baselines target generic x86-64.
From this directory run the following commands with `rustc` on PATH
or substitute an absolute compiler path.

```sh
python -I -B vector.py --direct > /tmp/direct_tokens.hepta
python -I -B benchmark.py --rustc rustc --output results --replay
python -I -B check_vector.py | cmp - results/proofs.json
python -I -B benchmark.py --rustc rustc --output fresh-results
```

Replay reconstructs the images, repeats correctness checks and
recomputes statistics from the saved samples. Only the last command
runs new timings. The recorded host was an Intel Xeon Platinum 8573C
on logical CPU 8. Use `--cpu` to choose another available CPU.
