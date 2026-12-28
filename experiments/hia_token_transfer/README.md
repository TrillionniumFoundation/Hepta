# P1 · Corrected HIA token counting across repositories

The new HIA source achieved a **1.329× paired speedup on the historical
corpus and 1.300× on 239 held-out runtime programs**. It remained slower
than the conventional optimized Rust and C++ implementations. Porting the
same word classification and attribute shortcuts to Rust and C++ exposed
a substantially larger gap. HIA took between 2.64 and 2.71 times the
elapsed time of those implementations.

## Results

| Counter | Hepta, ms | hepta-runtime, ms |
|---|---:|---:|
| Previous direct HIA with star | 139.241 | 92.390 |
| Context HIA with star | 104.017 | 71.075 |
| Rust, conventional | 81.829 | 58.382 |
| C++, conventional | 69.253 | 48.351 |
| Rust, mixed word | 38.787 | 26.448 |
| C++, mixed word | 40.172 | 26.905 |

| Paired elapsed metric | Hepta | hepta-runtime |
|---|---:|---:|
| Direct / context | 1.3293 | 1.3000 |
| Direct / Rust | 1.7050 | 1.5909 |
| Direct / C++ | 1.9866 | 1.9190 |
| Context / Rust | 1.2710 | 1.2172 |
| Context / C++ | 1.5175 | 1.5002 |
| Context / mixed Rust | 2.6913 | 2.7134 |
| Context / mixed C++ | 2.6397 | 2.6566 |
| Context faster than direct | 34/36 | 35/36 |
| Context faster than either mixed reference | 0/36 | 0/36 |

Each timing is the median of six process medians with six balanced
Williams blocks per process. Ratios divide times within a block before
taking those medians. Comparing marginal times can yield a different
quotient. Both populations used logical CPU 8 of an Intel Xeon
Platinum 8573C. The six process-level direct/context ratios ranged from
1.324 to 1.358 historically and 1.270 to 1.331 on the runtime cohort.

| Population | All files | All bytes | Timed files | Timed bytes | Tokens timed |
|---|---:|---:|---:|---:|---:|
| [Hepta](results/historical.jsonl) | 411 | 50,109,325 | 411 | 50,109,325 | 16,664,705 |
| [hepta-runtime](results/runtime.jsonl) | 787 | 121,086,400 | 239 | 34,398,623 | 11,595,268 |

## Locked comparison

[freeze.json](freeze.json) fixes both HIA transformations, the additional
Rust and C++ loops, workload selection, runner and summary code. Development
examined every eighth file of the historical Hepta workload. Only the
runtime Git identity, byte totals, file counts and object-ID overlap were
examined before locking. No runtime source content, judgments, timing
samples or hardware counters from that repository informed the changes.
The lock is local reproducibility metadata. It carries no third-party
timestamp or independent attestation.

The pinned producer and historical sources are from Hepta
`8476a26e6890ff57d5525af0154adc89d94c57b6`. The *original* count routine
for this run is the complete prefix ending just before `fn lex_assembly(`
in `examples/hia_bootstrap/components.hepta` at
`93bea8ccc50e7114404e6299920811e754cd39bd`. This incorporates the
corrected `*` entry marker in the punctuation grammar. The comparison
rebuilds the [prior vector experiment](../hia_token_vector/README.md)
before applying that grammar change to the six measured counters and
the independent Python oracle. Both historical files formerly rejected
now pass. The old run timed 409 files. This one times all 411, so use
the direct reference in this run for the comparison.

The held-out Git tree is hepta-runtime
`307a80fbe5daf7090cdd1d656255973f863c90c6`. The protocol considers
**all** 787 tracked `.hepta` files in path order, without using the
working tree or fetching data. To separate transfer from repeated files,
the runtime timing cohort applies the following checks in order.

1. Retain only in-extent, lexically valid source.
2. Exclude exact historical bytes and repeated runtime bytes.
3. Discard the assembly header, remove whitespace and replace digit runs
   with `#` for similarity checks only. Exclude normalized bodies already
   present in Hepta or admitted earlier in this runtime cohort.
4. Exclude sources for which more than half the overlapping eight-line
   windows appear in the historical population after normalization.
   Shorter bodies have one window.
5. Require verification of the original bytes by the pinned Core
   assembler. Keep the admitted Core hash with the decision.

This conservative filter can exclude distinct programs that share a
shape. A file may also share code with other files that passed the
filter. The runtime result describes this selected cohort and does
not estimate the cost of running the entire runtime. Checks and times
always use original bytes. All in-extent files enter the differential
check, including those excluded from the timing cohort.

The exclusions were 104 historical byte matches, 112 repeated runtime
files, 10 normalized-body matches, 319 files with a majority of historical
windows, and 3 that failed standalone assembly. Each of the 239 timed
runtime programs has a distinct Core hash. Of 838,372 normalized windows
in this selected set, 337,087 (40.2%) also occur in Hepta. Only five
selected files have zero such overlap. This is a held-out repository
with shared source patterns, so it does not establish generalization
to unrelated languages or programs.

## Implementation

[attribute.py](attribute.py) emits a v9 HIA program using the previous
direct word loop and the same register allocation algorithm. Both
candidate sources include the corrected star bit in the scalar and
fast-symbol masks. The new context variant moves the left brace and
left square bracket out of the mixed-word path. After a brace, a guard
requires 24 remaining bytes. The new HIA blocks recognize only complete
lexical forms with the byte spellings `"value":`, `"function":"` and
`"mode":"`. For a value the code scans up to seven decimal digits
and hands long runs to the existing number loop. For function and mode
the code resumes string scanning after the opening quote. On a mismatch
it counts just the brace and restarts on the next byte. Whitespace,
unknown attributes, short inputs and escapes retain ordinary lexical
handling. This is syntax-specific optimization. No literal input
values, filenames, token totals or corpus hashes appear in the counter.

Both candidate sources are HIA. The toolchain remains the stock direct
x86-64 emitter. Its objects can only import the trap function `abort`.
The C runner links seven distinct native symbols, including the
corrected bootstrap counter as an untimed reference. A read-only 1 MiB
ABI with null, extent and address-overflow guards applies to each.
Lexical failure returns `0xffffffff`.

The conventional Rust and C++ references retain their earlier scalar
loops with the star grammar fix. The [mixed Rust](mixed.rs) and
[mixed C++](mixed.cpp) fragments are inserted before the same scalar
handlers. They port the packed word classification, carry, first-stop
count and the three key shortcuts to both languages. Their compilers
can choose instructions, and numeric and string handling differ from
HIA. They measure the benefit of transferring the algorithm to both
competitors. All four compile for
generic x86-64 with Rust 1.95.0 opt-level 3 or G++ 14.2 `-O3`.

## Verification and remaining cost

[transfer.py](transfer.py) verifies the seven native outputs against
a Python grammar on all 1,198 files, 107,055 controls including 87,620
lexical rejections, and six ABI guards. Both repositories had zero
lexical failures. Controls mutate every byte of each recognized
attribute, exercise length thresholds and decimal transitions, and
include all previous short-input and cross-lane controls. The
[measurement record](results/measurements.json) contains 432 raw
samples with thread and elapsed clocks, build identities, aggregate
checks and paired summaries. [plans.json](results/plans.json) contains
the exact machine plans.

[check_attributes.py](check_attributes.py) uses the earlier Core
bit-vector interpreter with the star predicate, a second eight-byte
word and independent byte predicates for attribute matches. It checks
35 blocks for direct and 38 for context, including the five-block
mixed-word fragment, all first-stop lanes, bounds and cursor progress.
Five well-typed mutants give SAT counterexamples. The [report](results/proofs.json)
contains local checks and query hashes. Whole-program equivalence and
machine-code refinement are outside that scope.

The context image increased code size from 14,079 to 15,738 text bytes
and the frame from 1,248 to 1,392 bytes. [loop.py](loop.py) rebuilds
both measured objects and uses GNU objdump to count instructions
along the clean eight-byte path returning to the next word. The
[static counts](results/loop.json) fell from 316 to 302 instructions,
including 144 remaining register copies and 61 frame references for
context. These counts do not measure cycles or dynamic frequency.
Avoiding redundant operand moves and staging block arguments through
the frame are concrete backend candidates for future measurement.

## Reproduction

Run from this directory on x86-64 Linux with Python 3.12, Z3 4.15.4,
Rust 1.95.0, GCC and G++ 14.2 and binutils 2.44. Both Git histories
must contain the named commits. Use `--hepta` to supply an alternate
Hepta checkout for the lexer fix. The previous experiments and pinned
producer must be present in the current Hepta checkout. Supply an
absolute compiler path with `--rustc` if needed. The frozen baseline
checks exact compiler and linker identities.

```sh
python -I -B attribute.py > /tmp/context_tokens.hepta
python -I -B transfer.py --runtime ../../../hepta-runtime --output results --replay
python -I -B check_attributes.py | cmp - results/proofs.json
python -I -B loop.py | cmp - results/loop.json
python -I -B transfer.py --runtime ../../../hepta-runtime --output fresh-results
```

Replay rebuilds every object, reselects the two populations, repeats
differential checks, compares both manifests and recomputes the paired
summaries from saved samples. The last command collects fresh timings.
