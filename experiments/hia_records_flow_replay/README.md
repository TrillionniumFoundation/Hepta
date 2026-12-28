# Repeating the 8,928 assembly-to-workspace builds

This is a second physical Linux x86-64 run of the
[workspace comparison](../hia_records_flow/README.md) from
`8c5fbcc28ee6b714db6310f888103424b3763c65`. The original four
offline tests passed and the original analyzer reproduced the published
summary byte for byte before this run.

Fused HIA used **73.64% less elapsed time** than stock HIA by the
median paired ratio over 24 passes. All 24 passes improved. The
original trial reported 69.20%. The two trials used the same AMD
Ryzen AI MAX+ 395 CPU model with different load conditions. This
run's one-minute load averages ranged from 1.75 to 2.64 at the
block boundaries, compared with 38.80 to 46.32 in the original.

| Route | Planner ms | Reader ms | Records ms | Writer ms | Wall ms | Child CPU ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock HIA | 141.437 | 1964.493 | 903.559 | 118.914 | 3236.181 | 3068.044 |
| Replace record packer | 141.267 | 1950.739 | 75.736 | 111.277 | 2383.672 | 2223.804 |
| Recompile other stages | 60.642 | 594.727 | 58.050 | 81.375 | 892.805 | 757.655 |
| Fused HIA | 23.019 | 595.980 | 58.774 | 81.340 | 853.844 | 719.798 |
| Rust planner and packer | 23.706 | 603.609 | 64.719 | 84.344 | 873.761 | 738.749 |
| C++ planner and packer | 21.008 | 606.447 | 63.761 | 85.275 | 867.616 | 731.981 |

Every cell is a median over 24 full passes. Stage medians are
computed separately. Paired ratios compare matching block and
pass before taking the median. The first block allowed all 32
logical CPUs. The second restricted the driver and its children
to CPUs 3 and 6 on separate cores.

| Fused HIA compared with | All CPUs, ratio | Two CPUs, ratio | Pooled ratio | Faster passes |
| --- | ---: | ---: | ---: | ---: |
| Stock HIA | 0.264034 | 0.258579 | 0.263561 | 24/24 |
| Rust planner and packer | 0.977827 | 0.986049 | 0.980974 | 24/24 |
| C++ planner and packer | 0.976526 | 0.994711 | 0.989164 | 22/24 |

The reader remains the largest cost. It also illustrates the limits
of the small margins against the mixed routes. The very same reader
ran 5.201 ms faster in the fused route than in the C++ route per
paired pass, while the C++ planner itself ran 1.410 ms faster than
the HIA planner. The complete C++ comparison differed by only 4.153 ms
per paired pass on two cores. Scheduling and shared-stage variation
can explain part of these differences.

## What the two trials share

Each pass covers the same 62 HIA MCP assembly files, 8,209,909 source
bytes and 2,112 functions from `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`.
The study constructs 20,580,952 bytes of workspace output per pass.
Six routes each complete 12 passes in each of two affinity blocks.
The 8,928 measured workspace builds invoke 66,240 fresh commands.
These are repeated builds of 62 distinct sources. Each process reads
the actual bytes supplied by its predecessor. The unchanged producer
checks the graph, batch slices, record stream and final workspace.
The timed observer checks each request and every response byte against
a separately captured stock run.

The Rust and C++ routes replace the planner and record packer only.
Both still use the same optimized HIA reader and writer as fused HIA.
The wall clock includes IPC, framing, hashing and output assembly.
It excludes loading the corpus, building the commands, warm-ups and
the final comparison to the stock workspace. The figures cover the
assembly-to-workspace operation. They cannot predict complete compiler
or service throughput.

## Rebuilding the controls

The published build pins rustc 1.99.1 and its native outputs. This
host had rustc 1.100.0. [prepare.py](prepare.py) checks the three
original script hashes and creates a private build variant. The variant
keeps the source identities, HIA image checks and optimization flags.
In place of the historical native version and executable comparison,
it compiles each of the four native controls twice in separate
directories, verifies the compiler versions against the first build
and requires identical static ELF bytes. The timing driver and analyzer
remain byte-identical to their upstream versions.

The [build record](build.json) confirms that all nine HIA binaries and
both C++ controls matched the earlier build. Only the two Rust binaries
differed. Both runs used g++ 15.2.0. The [flow record](flow.json)
binds the same 62 workspace hashes, request and reply digests, route
definitions, planner and record control transcripts and writer checks.
The source inputs for this run were read from a private sparse Git
checkout verified by commit, tree, clean status and per-input digests.
The measurement covers fresh command builds and execution. It does
not rerun the separate fixed Core or controller qualification campaigns.

## Verification

From this directory in the repository, Python 3.11 or newer can check
the evidence without native tools. The two timing files are plain
base64 of complete XZ-compressed CSV streams. The verifier decodes
them under size limits, checks the raw digests and reruns the original
analyzer over the full schedules, stage order and resource counters.
It then compares all computed fields against [summary.json](summary.json).

```sh
python3 -I -S -B verify.py
python3 -I -S -B test_replay.py
```

To repeat the experiment, use a clean, separate checkout `BASE` at
the historical input revision above, a fresh output directory and
two CPU IDs on distinct physical cores within a larger allowed set.
The example uses CPUs 3 and 6. The implementation requires Linux
x86-64, the Python authoring dependencies, git, binutils, g++, rustc
and static linking support. Run outside the input checkout.

```sh
OUT=$(mktemp -d)
bash replay.sh "$BASE" "$OUT/trial" 3 6
```

[replay.sh](replay.sh) uses the published seed builder, rebuilds
three native generations and checks the resulting compiler command
against the original seed digest. It applies the existing descriptor
and SSE2 experiments only inside the new output directory. The next
three generations must reach the pinned command fixed point. It uses
the previously published short HIA input by its checked digest.
The script leaves fresh CSV files, build records and a recomputed
summary in the output directory. Keep private build directories local.
