# Scalar forwarding in the HIA workspace commands

The four HIA commands shrank from 382,945 to 345,726 bytes, a reduction of 9.72%. Their complete workspace workload took 1.12% longer on the median paired pass. The reader alone accounted for most of the remaining gap to Rust and C++. Keep the previous compiler as the speed baseline.

## Paired experiment

The [manifest](slots.json) binds both HIA compilers to the same four inputs, the same 62 source files at Hepta `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`, and the [previous trial](../hia_records_thread/README.md). All four baseline HIA commands were rebuilt and matched byte for byte. Rust and C++ retain their own four optimized static executables from the [independent control](../hia_records_native/README.md). Their assembly readers implement the earlier scan algorithm.

A pass includes process startup, standard I/O and host assembly of workspace results. Each child consumes the preceding stage's actual bytes. Every response is checked in full, with empty stderr and the expected status. Each route converts 2,112 functions through 62 planner requests, 71 reader requests, 71 record batches and 256 writer calls. The original 20,580,952 final bytes per pass must match. The timer excludes source file reads, compilation of the commands, networking and final verification. A Python host producer remains common to all routes.

Each route ran 12 rounds across the available 32 logical CPUs and 12 rounds restricted to CPUs 3 and 6 on separate cores of one shared AMD Ryzen AI MAX+ 395. Order balances each launch position and each ordered predecessor pair per file. [Block zero](flow-0.csv) and [block one](flow-1.csv) retain all 66,240 child observations across 8,928 workspace conversions. The [analysis](summary.json) reports marginal medians and paired differences separately.

| Route | All CPUs, ms | Two CPUs, ms | Pooled wall, ms | Child CPU, ms | Reader wall, ms |
|---|---:|---:|---:|---:|---:|
| Prior HIA compiler | 366.076 | 363.526 | 363.566 | 223.755 | 108.251 |
| Forwarding in reader only | 370.820 | 359.552 | 370.111 | 222.903 | 108.071 |
| Forwarding in the other three | 369.609 | 367.454 | 369.073 | 227.094 | 108.017 |
| Forwarding in all four | 369.746 | 374.893 | 371.462 | 225.955 | 107.817 |
| Rust | 336.068 | 335.141 | 335.141 | 193.044 | 56.728 |
| C++ | 321.355 | 309.819 | 316.352 | 171.249 | 55.129 |

The all-four change won eight of the 24 paired passes against prior HIA. It trailed Rust by 11.65% and C++ by 16.67%. The reader-only change won 12 of 24 passes and switched direction across the blocks. Smaller command images did not produce a reliable time saving. These measurements do not identify a specific CPU bottleneck or establish a general speed ranking.

## Qualification

[build.py](build.py) modifies a private checkout of the [experimental SSE2 emitter](../hia_records_tight/README.md). The compiler counts incoming syntactic edges, saturating at two. A single forward edge can pass an immutable scalar argument by sharing a stack slot. Descriptor arguments and constant operands retain their old handling. Multi-input joins still copy their arguments. All backward jumps including self loops use staged copies to preserve simultaneous argument transfer.

The [first candidate](hold.json) failed 12 fixed Core checks on the three multi-pair loops in both flat and executable formats for both original and modified generations. A backward transfer could overwrite the aliased source for another argument. The corrected backend stages every backward transfer. The first generated source also exceeded the 8,192-operation ceiling with 8,227 operations. [pool.py](pool.py) passes matching immutable literals from a sole forward predecessor through bounded block parameters. The resulting compiler has 7,909 operations, 1,449 blocks and 128 functions. The Core verifier checks the program before and after pooling.

The [corrected compiler](qualification.json) passed the 11 cold checks and all 5,157 fixed Core checks in 92.770 seconds under the unchanged 180-second bound. Three flat generations matched. Command generations two and three matched at 336,661 bytes. All 26 controller tests passed, seven filters matched the reference on 1,206 input and output pairs and three schema filters remained pending.

[Reader controls](reader.json) compared both executables on 6,350 syntax cases, 80 resource boundaries, 1,365 instruction and attribute cases and 5,862 token and delimiter cases. All four input, output and exit-status transcripts match their pinned references. Planner, record and writer controls also match, including 243 planner cases, 75 record vectors and 16 writer cases with 646 segments and 27 refusal probes. These checks qualify this workload without proving equivalence on arbitrary programs.

## Offline replay

Keep the previous experiments as siblings. From this directory run

```bash
python3 -I -S -B test_slots.py
python3 -I -S -B analyze.py | cmp - summary.json
```

## Fresh run

Follow [the compiler setup](../hia_records_tight/README.md#fresh-reproduction) to create the lanes checkout, commands, stock controller evidence and seed. Follow [the reader setup](../hia_records_thread/README.md#reproduce) through the measurement of RESULT. Keep the original frozen manifest in place for comparison. Use a private scratch directory outside both checkouts, absolute paths, the same Python environment and a fresh output for each run. Here EXP contains the experiment directories and T holds the compiler study. ROOT is the clean pinned source. Use the matching host affinity pair for a repeat.

```bash
set -euo pipefail
umask 077
HERE=$PWD
S="$OUT/slot-compiler"
STUDY="$OUT/slot-measurement"
mkdir -m 700 "$S"
(
  umask 022
  git clone --local --no-hardlinks "$ROOT" "$S/isolated"
  cd "$S/isolated"
  cp "$T/lanes/isolated/tools/"{generate_hia_selfhost,hia_selfhost_word_memory}.py tools/
  python3 -I -S -B "$HERE/build.py" --root "$PWD" --thread "$EXP/hia_records_thread/thread.py"
  python3 -I -S -B tools/generate_hia_selfhost.py > "$S/generate.json"
  python3 -I -S -B tools/generate_hia_selfhost_contract.py
  python3 -I -S -B tools/generate_hia_selfhost_contract.py --check
  umask 077
  python3 -I -B tools/replay_hia_selfhost_cold.py --output "$S/cold.json"
  python3 -I -B tools/qualify_hia_controller_stdio.py --directory "$S/stdio"
)
sed '1s/ selfhost$/ selfhost_exec/' "$S/isolated/examples/hia_bootstrap/selfhost.hepta" > "$S/cli.hepta"
exe="$SEED"
for i in 1 2 3; do
  "$exe" < "$S/cli.hepta" > "$S/cmd$i"
  exe="$S/cmd$i"
  chmod 500 "$exe"
done
cmp "$S/cmd2" "$S/cmd3"
python3 -I -B qualify.py --root "$S" --stock "$T/stock" --borrow "$BORROW" \
  --seed "$SEED" --output "$S/qualification.json"
BASELINE="$OUT/slot-baseline"
mkdir -m 700 "$BASELINE"
cp -r "$RESULT/bin" "$RESULT/regular.hepta" "$BASELINE/"
cp "$EXP/hia_records_thread/fast.json" "$BASELINE/"
python3 -I -B measure.py --root "$ROOT" --native "$N" --baseline "$BASELINE" \
  --compiler "$S/cmd3" --short "$T/runs/build-0/lanes_short.hepta" \
  --flow "$EXP/hia_records_flow" --originals "$FLOW/bin" --compare "$COMPARE" \
  --driver "$DRIVER" --output "$STUDY" --cpus 3 6
python3 -I -B check.py --experiments "$EXP" --results "$STUDY" --output "$STUDY/reader.json"
cp "$S/qualification.json" "$STUDY/"
python3 -I -S -B analyze.py --records "$STUDY" > "$STUDY/summary.json"
```

The prior manifest pins the expected command bytes, source inventory and controls. The fresh measurement writes a separate manifest with new request checks and elapsed times. It does not replace the earlier measurement.
