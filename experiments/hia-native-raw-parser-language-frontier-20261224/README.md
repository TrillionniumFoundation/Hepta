# Finite raw HIA parser: equivalent language baselines and an explicit fast-path alternative

The exact prior detached complete finite raw parser is #1969, not the ordinary general parser. These experiments compare equivalent C++ and safe Rust implementations using the **same** actual immutable compressed DFA transition data (#1960), the same name/descriptor/close state conditions and the same frozen source corpus. Candidate is actual explicit HIA byte-plan target machine code. Baseline compilation: GCC 14.2 C++ -O3 -march=native and Rust 1.95 -C opt-level=3 -C target-cpu=native; both independent source implementations retain explicit bounds checks. Native C++/Rust code not claimed formally refined for arbitrary programs: actual comparison across all 432 original/heldout sources, 204,500 native step observations per arm, 432 finish observations per arm and 200,000 fresh numerical state comparisons per arm, all equal.

## Actual original optimized HIA vs equivalent C++/Rust

Eight paired, three-arm balanced CPU-time campaigns, 471,168,000 byte calls; every descriptor checked. Median reference/HIA ratios (greater than one means HIA faster):

| Workload | GCC C++ | Rust |
|---|---|---|
| Diamond original | 0.969 / 0.953 | 1.137 / 1.088 |
| Diamond heldout | 0.959 / 0.945 | 1.111 / 1.089 |
| Loop original | 0.912 / 0.932 | 1.114 / 1.117 |
| Loop heldout | 0.897 / 0.869 | 1.207 / 1.139 |

Thus the explicit HIA parser is faster than equivalent safe Rust in these paired medians, but slower than GCC C++ in every median. All raw timing and round losses preserved.

## Agent-authored alternative hot-path layout

New machine layout reduces the usual phase dispatch to one common conditional, handles special decimal phases separately, and directly returns table value in RAX, avoiding an extra move. Same exact source tables, ordinary canonical fixtures, two repeated report hashes, 483,852 actual sequential state comparisons and 200,000 arbitrary numerical diagnostics per run. Independent decoded decimal/finish and pack proofs plus explicit special-case dispatch and bounded address proofs (7/profile) pass. Earlier stale observer byte-offset assertion preserved; no authored HIA or original gate change. 584 code bytes; immutable table same. The new layout is not a change to ordinary parser.

Eight balanced four-arm paired CPU campaigns, 628,224,000 byte calls. New layout vs prior full finite parser median old/new ranged 0.874–1.138, includes actual regressions. C++/new median 0.906–1.110; safe Rust/new median 1.088–1.537. Do not claim reliable across-the-board improvement: CPU variability and losing comparisons remain. This is genuine explicit agent code-plan optimization evaluation and evidence of a finite tradeoff, not universal language superiority.

Reproduction: the baselines author derives only constant data from the actual immutable HIA table, independent C++/Rust state logic is explicit. Compile refs with above commands and run check.py and bench3.c against prior full_step.so and exact frozen corpus. The layout author emits explicit HIA machine bytes, same existing table artifact and independent GNU assembly reference. Its source/qualify/prove scripts and exact object are included. Follow prior #1969 instructions for reference assembly and native container and use layout bench.c for the four-arm timing. All paths remain detached, no ordinary dispatch, target service or full language refinement changes.
