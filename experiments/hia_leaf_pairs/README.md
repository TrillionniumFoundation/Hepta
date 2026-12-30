# Two-byte transitions for an HIA leaf loop

The [experimental lowering](paired.py) reduces serial state dependencies in a
byte-by-byte scanner. It runs on Linux x86-64 and leaves all default paths
unchanged. It uses the original [HIA program](../hia_state_workloads/tasks.hepta),
verified Core, ordinary machine object, borrowed-buffer ABI and [input
digests](../hia_leaf_portable/results.json). The two JSON inputs measure
structural marks and quote state, without full JSON validation.

## Observed effect

[Raw timings](results.json) are from 24 rounds on CPU 5 of a shared AMD EPYC
9V74 Linux host. Each cell below is median elapsed milliseconds for one full
input. G++ 14.2 and Rust 1.90 used optimization level 3 and the native CPU.
The original matched implementations and new [controls](controls.py) use the
same transition widths as the respective HIA arms.

| Implementation | Histogram | JSON files | CI record |
|---|---:|---:|---:|
| HIA tables | 94.365 | 75.813 | 166.773 |
| HIA paired | 112.522 | 29.344 | 66.561 |
| C++ matched | 97.898 | 60.731 | 134.172 |
| C++ paired | 89.993 | 33.457 | 73.988 |
| Rust matched | 109.724 | 57.985 | 161.092 |
| Rust paired | 98.599 | 33.466 | 92.051 |

For each pair of implementations, divide elapsed times in the same round
and take the median of those 24 ratios. A ratio under one favors paired HIA.
Parentheses count rounds where paired HIA took less time.

| Paired HIA divided by | Histogram | JSON files | CI record |
|---|---:|---:|---:|
| HIA tables | 1.0189 (8) | 0.4606 (24) | 0.4617 (24) |
| C++ matched | 1.0768 (7) | 0.4987 (24) | 0.4937 (24) |
| C++ paired | 1.0831 (7) | 0.9199 (16) | 0.9589 (15) |
| Rust matched | 1.0125 (12) | 0.5362 (23) | 0.5430 (24) |
| Rust paired | 1.0280 (11) | 0.9519 (16) | 0.8844 (18) |

The gain over single-step HIA held across both JSON inputs in every round.
The other languages also benefit from processing two bytes at a time. Margins
between the paired implementations are less conclusive. On the CI record,
P95 elapsed time was 148.456 ms for paired HIA and 130.318 ms for paired C++.
The unchanged histogram kernel shows how much the timings can vary.
This shared host had concurrent jobs and uncontrolled CPU service. These
measurements cannot establish a language ranking or predict another CPU.

## Scope of the transformation

The matcher requires a proved input load, a pure branch with two paths, a
single output byte store at the same offset, a checked increment by one and
the original scan test. It uses the existing one-byte evaluator to derive
the mark and next state for every byte and four incoming states. It groups
bytes by identical effects across those states. It rejects transitions out
of the four states and more than 16 byte classes.

For this HIA program nine classes suffice. A 65,536-byte map turns each
little-endian byte pair into one of 81 classes of pairs. A second 2,592-byte
table supplies two marks and a successor state. Each group of eight bytes
executes four such transitions in order. The guard requires equal input and
output lengths, at least eight bytes remaining and state below four. The
original path handles other cases and tails. The wrapper checks disjoint
ranges. Callers still provide live, accessible buffers.

The HIA shared library grows from 19,296 to 84,840 bytes. The Python-based
experimental emitter generates x86-64 instructions and ELF objects directly
and uses the system linker for shared libraries. Machine-code refinement,
production qualification and profitability on other inputs remain open.

## Checks and reproduction

The independent JSON oracle checks 262,144 byte-pair and state combinations.
[Native tests](test_pairs.py) exercise every combination with an expanded
initial-state guard, changed source constants, scalar fallbacks, boundary
lengths and output prefixes on traps. Each measured build passes 1,068 ABI
calls and two deliberately incorrect references. The driver checks inputs
and oracles before and after measurement and rebuilds each artifact byte
for byte.

Each of 18 warmups and 432 measurements uses a fresh process. Each arm
appears in every position four times and each ordered pair of different arms
appears consecutively four times within rounds for each input. Input order
rotates. The [observer](../hia_state_workloads/observe.c) times all chunks,
state transfer and output writes. It excludes compilation, startup, loading,
prefaulting and reference checks. Each run checks every output byte, chunk
return word and the trailing canary. The histogram covers 135,051,864 bytes
from 4,644 files. The JSON sets cover 24,884,893 bytes from 979 files and
53,015,541 bytes from one CI record.

Run from the project root. The audit checks the recorded digest, matching
sources, sample coverage, order and pair tables and recalculates all statistics.
A new measurement needs Linux x86-64, Python 3.11 or newer, recent Git, GNU
binutils, cc, g++, rustc and one available logical CPU. Change CPU 5 if needed.
The recorded run used the optional `--cache` path for byte-identical datasets
and oracles regenerated from this exact checkout. Omitting it rebuilds them.

```sh
python3 -IB experiments/hia_leaf_pairs/test_pairs.py -v
python3 -IB experiments/hia_leaf_pairs/audit_pairs.py

out=$(mktemp -d)
git clone --no-tags --depth 1 --revision=0833b58fbced0cbeac2c45b3349ad9474f9aa81d \
    https://github.com/TrillionniumFoundation/Hepta.git "$out/corpus"
taskset -c 5 python3 -IB experiments/hia_leaf_pairs/measure_pairs.py \
    --corpus "$out/corpus" --out "$out/fresh"
python3 -IB experiments/hia_leaf_pairs/audit_pairs.py "$out/fresh/results.json"
```
