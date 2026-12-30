# A fixed scalar word store for two HIA marks

The [experiment](store16.py) changes the final stores in the original
[two-byte lowering](../hia_leaf_pairs/paired.py). At each checked offset
0, 2, 4 and 6, the old output sequence stored the low byte of `r8`, copied
it to `rax`, shifted by eight and stored the next byte. The replacement
encodes `mov word ptr [r13+r15+disp8], r8w` as `66 47 89 44 3d disp8`.
The existing shift of `r8` by 16 still supplies the successor state.
The next pair overwrites the scratch register. No vector ISA is required.

This applies only to ordinary live disjoint buffers with unaligned access
available. The incoming guard establishes equal lengths and eight remaining
bytes. The original scalar path handles tails. Two consecutive ordinary
little-endian output bytes have the same final contents as the word store.
The experiment assumes no concurrent access, visible intermediate stores,
volatile memory or device semantics. It leaves production dispatch and
all existing backend profiles unchanged.

## Measurements

One fixed HIA shared library with SHA-256
`50eb6d48adb65d852023f7e854f05fc247524fd22da5cc9a29951c923f16b1e8`
ran all 17 JSON structural marking inputs. The other three libraries match
the [earlier measurements](../hia_leaf_pairs/results.json) by digest. Rust
and C++ already used two-byte stores and the same pair tables. All four
arms have the same ABI, output and state granularity. They do not perform
full JSON parsing. The two HIA images share the same verified Core,
ordinary reference object and table hashes. The private JSON function
shrinks from 205 to 193 static instructions. The eight-byte loop shrinks
by 44 bytes and total text including aligned tables from 72,288 to 72,224
bytes. The new hosted assembly, emission, linking and repeated emission
together took 188.7 ms in one observation outside the timed batches.

[The first record](results.json) includes all 12 JSON batches from the
[first](../hia_leaf_context/README.md) and [second](../hia_leaf_context_warm/README.md)
experiments. Their budget labels serve only to identify the original
batches. All comparisons here force preloaded images, including cases
where a resource policy would abstain. The three new [input generators](cases16.py)
and emitter were frozen before this run. [The second record](corpus.json)
uses the same four images on the original 979 JSON files and CI report.
Reused inputs supply regression comparisons. Only the three new inputs
were held out from earlier tuning.

Each group sums one complete batch per input within a round. Each column
is the median ratio of that sum for the new HIA image to the corresponding
control over 12 rounds. Parentheses count lower elapsed times out of 12.
Groups overlap. The audit prints each individual input as well.

| Group | / previous HIA | / paired C++ | / paired Rust |
|---|---:|---:|---:|
| Five resident and affordable JSON cases from round two | 0.9468 (7) | 0.9086 (9) | 0.8896 (10) |
| All 12 previous synthetic inputs | 0.8979 (10) | 0.9230 (9) | 0.8928 (10) |
| All three new inputs | 0.9131 (9) | 0.8703 (9) | 0.9595 (8) |
| Two original repository inputs | 0.9168 (9) | 0.8009 (10) | 0.8632 (10) |

### Losses and limits

| Input | Chunk bytes | / previous HIA | / paired Rust |
|---|---:|---:|---:|
| new-events | 4,099 | 0.9419 (7) | 0.9124 (8) |
| new-mixed | 2,051 | 0.9065 (9) | 0.8436 (12) |
| new-tiny | 11 | 0.9042 (11) | 1.4452 (2) |
| tiny | 7 | 0.7890 (11) | 1.4392 (1) |
| small | 13 | 0.9166 (10) | 1.3780 (0) |

Seven-byte chunks never enter the changed loop. Their observed difference
from old HIA cannot be attributed to the store itself. Code placement,
timing order and shared host activity can also affect results. For the 979
JSON files the new and old marginal medians were 36.493 and 36.343 ms,
while the within-round median ratio favored the new image at 0.8906.
The three new cases provide limited evidence, with a clear short-input
loss. There is no general ranking or end-to-end speedup claim.

## Scope and replay

Both runs used CPU 5 of the same shared AMD EPYC 9V74 Linux x86-64 host,
G++ 14.2, Rust 1.90 and the exact [resident timing harness](../hia_leaf_context_warm/warm.py).
Direct timed calls include the registry lookup, Python-to-C call, chunk
loop, state transfer and writes. They exclude compilation, loading, output
initialization and validation. Every output byte, return word and both
canaries were checked. Each input has four warmups and 48 measured calls.
Each arm occupied each position three times and each ordered pair of
different arms was adjacent three times. The measured calls recorded 61
involuntary context switches on synthetic inputs and 114 on original inputs.
No observations were filtered.

[Native tests](test_store16.py) cover all 262,144 byte-pair and incoming
state combinations under an expanded test entry guard. The actual image
is also checked at every tail length with unaligned buffers and invalid
arguments. Tests independently reconstruct the old and new loop bytes in
both objects and shared libraries and check all 65,536 packed values. The
older paired-image proof does not transfer to this new binary. Machine
refinement and production qualification remain open.

Run from the project root with the same toolchain. The retained corpus run
used `--cache` with digest-checked original inputs and oracles. The command
below regenerates them from the pinned corpus checkout.

```sh
python3 -IB experiments/hia_leaf_store16/test_store16.py -v
python3 -IB experiments/hia_leaf_store16/audit16.py

out=$(mktemp -d)
git clone --no-tags --depth 1 --revision=0833b58fbced0cbeac2c45b3349ad9474f9aa81d \
    https://github.com/TrillionniumFoundation/Hepta.git "$out/corpus"
taskset -c 5 python3 -IB experiments/hia_leaf_store16/measure16.py "$out/new"
taskset -c 5 python3 -IB experiments/hia_leaf_store16/corpus16.py \
    --corpus "$out/corpus" --out "$out/repo"
python3 -IB experiments/hia_leaf_store16/audit16.py \
    "$out/new/results.json" "$out/repo/corpus.json"
```
