# Explicit current-source state workloads

`measure_current.py` runs the existing histogram and JSON marker workloads on a
clean, explicitly named source commit. `measure.py`, `audit.py`, the historical
`results.json`, and all six original source witnesses remain byte-for-byte
unchanged. The original historical entry still names commit
`0833b58fbced0cbeac2c45b3349ad9474f9aa81d` and its original tree.

This is a measurement entry, not a new algorithm or a performance threshold.
No result is transferred from the retained historical run to a current source.

## Complete current run

Use a clean Linux x86-64 checkout that contains this entry. Supply its actual
40-character lowercase commit ID, not `HEAD` or a short abbreviation. The output
directory must be fresh and outside the source checkout. Use the same qualified
Python environment for both commands. `-I -B` keeps imports isolated from user
configuration and prevents bytecode caches from dirtying the selected source.

```sh
python -I -B /absolute/source/experiments/hia_state_workloads/measure_current.py \
  --source /absolute/source \
  --commit FULL_40_CHARACTER_COMMIT \
  --out /absolute/fresh-state-results

python -I -B /absolute/source/experiments/hia_state_workloads/audit_current.py \
  --source /absolute/source \
  --commit FULL_40_CHARACTER_COMMIT \
  --report /absolute/fresh-state-results/results.json
```

The entry refuses a different commit, a foreign entry, dirty tracked files,
untracked or ignored files, Git replacement objects, hidden index flags, and
ambient source or HIA helper selectors. It checks the complete committed source
bytes and modes before building, and repeats the identity and byte checks after
the measurements. The audit repeats the complete source and data checks.
The retained results and complete historical auditor have fixed hashes; all six
workload witnesses must still equal those original observations. A different
source commit cannot silently admit a changed workload or weakened auditor.

The exact original compiler commands are retained: `cc -O2` for the C observer,
`clang++-18 -O3 -march=native` for C++, and `rustc -Copt-level=3
-Ctarget-cpu=native` for Rust, including all original remaining flags. These exact
executables must exist on `PATH`; no compiler substitute or silent fallback is
selected. The HIA arm uses the existing ordinary checked direct machine backend,
with the borrowed-buffer ABI and no selected machine plan. The retained build
functions do not request `u64_slp='sse2'`, so these measurements use the scalar
default and do not qualify the optional SLP producer. Neither LLVM nor a
Rust/C++ backend is selected for HIA.

## Preserved workload and acceptance domain

The original `build`, `direct_build`, `controls`, `reject_bad_references`,
`sample`, `order`, and independent `datasets` functions are reused. The entire
measured loop has the same AST as the historical entry.

There are three arms and two workloads, one warmup per arm/workload and 24
measured rounds. Each of the six arm permutations occurs four times, giving six
warmup processes and 144 measured processes. The task order alternates every
round. Every arm must pass all 1,068 ABI/value controls and both wrong-reference
controls; all six original rejection messages and exit code 71 are required.

The histogram consumes every tracked file, including binary files. Each chunk
produces all 256 `u64` frequency bins and a state return. The JSON workload
consumes every tracked `.json` file after independent decoding, compares every
output byte, and verifies quote/escape state across the original 8,191-byte
boundaries. The original regex/backslash-parity oracle is unchanged.

Original process deadlines remain 90 seconds per compilation, 45 seconds per
arm's controls, 30 seconds per negative control, and 120 seconds per native
sample. The entry does not add a speed acceptance threshold or discard failed
samples. It records the actual CPU affinity, CPU model, kernel, Python, tool
versions, compiler commands, memory high-water marks, CPU time, page faults,
context switches, chunk counts and checked output bytes.

## Evidence and current audit

`results.json` uses `hepta.workloads.direct-current.v1`. `artifacts/` retains the
actual observer, three measured shared libraries, repeated HIA build, complete
inputs, full reference outputs, copied comparator sources and negative-control
files. Failures retain the partial artifacts, all samples observed so far,
phase, exception and source identity. The original sampling function is
unchanged: per-sample stderr remains bounded to its original 512-byte record and
timeouts remain explicit timeout records; full child stderr is not added.

The current audit executes the original complete `audit()` code object with
explicitly selected source identities and current oracle receipts. Every
original observation, native-claim, control, schedule, resource and complete
output-count check remains. Its CLI independently regenerates both full oracles
from the exact current checkout, verifies the retained inputs, outputs and all
four executable artifacts, verifies the repeated HIA image, and records
`audit-current.json`. Only a successful measurement and this successful complete
replay qualify a current result.

Current source corpora can differ in both content and volume from the historical
run. Report each run's exact commit, tree, corpus bytes and hashes, hardware,
affinity and load context. Historical timings from a different machine or corpus
are not evidence of a current speedup.
