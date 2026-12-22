# Current-source direct scalar ABI comparison

This fixed experiment measures `uint8_t affine(uint8_t) = (3*x+1) mod 256` on
Linux x86-64. It compares the existing direct HIA producer's add, mul, explicit
v3 and explicit v4 plans with optimized C++ and Rust shared libraries. The v4
arm is declared in advance; the tool does not choose a winner after looking at
measurements. All six candidates, compiler options and input hashes are recorded
before building. Failed attempts remain in the create-only output directory.

The original C driver and C++/Core/plan inputs were copied byte for byte from
`docs/evidence/hia-audit-20261206/affine-abi-benchmark/`. That historical campaign
found its four HIA arms roughly 1.95–2.06 times slower than its C++ reference.
Its original files and conclusion are preserved. The old collector's exit code
did not reject every caught proof failure; this new tool requires successful,
complete supplied-byte proofs for all four measured HIA objects and images.

## Fixed protocol

Every library exports the same SysV AMD64 scalar C ABI and is loaded through
the same `dlopen`/`dlsym` function-pointer driver. All 256 visible inputs are
checked before timing. Each of 31 shuffled rounds has 200,000 warmup calls and
2,000,000 dependent measured calls for each arm. The original workload and
driver bytes are unchanged; adding Rust gives 186 complete rows instead of the
historical five-arm 155 rows. C++ uses O3, LTO and generic x86-64. Rust uses O3,
fat LTO, one codegen unit, panic=abort and the same generic x86-64 target. Actual
tool paths, versions, target triples, executable hashes and full argv are saved.
The two active Core inputs use the repository's `.hepta` suffix; their contents
are identical to the archived `.core.json` inputs named in the protocol.

The timer observes the indirect call, loop and kernel together. It does **not**
identify standalone call overhead or net kernel time. No guessed overhead is
subtracted. CPU affinity is recorded, but the host is not reserved and frequency
is not controlled. A negative performance result is a valid retained observation;
semantic, proof or custody failures are failed qualifications with nonzero exit.

## Run on a complete, committed checkout

Use a private environment with the repository's existing dependencies, including
`z3-solver==4.15.4.0`, native GNU ld, C/C++ tools, Rust and objdump. No toolchain is
downloaded or installed by the runner. The output must be a new directory outside
the source tree. An incomplete sparse checkout or uncommitted benchmark runner
is rejected. No current-cold qualification is inferred or inherited.

```sh
python -I -B tools/qualify_hia_direct_scalar_abi.py run \
  --expected-commit ACTUAL_COMMIT_SHA --directory /absolute/new-campaign
python -I -B tools/qualify_hia_direct_scalar_abi.py verify \
  --expected-commit ACTUAL_COMMIT_SHA --directory /absolute/new-campaign
```

Optional `--cxx`, `--rustc`, `--cc`, `--ld`, `--objdump` and `--cpu` select actual
available tools/CPU. They do not change workload counts, proof limits or the six
registered candidates. Each external command has its original 60-second owner;
the supplied-artifact proof retains its 15,000-ms checker budget. A fresh child
process independently reads the measured raw Core, object and final-image pins,
rejects producer imports, checks all five required solver obligations, binds
every retained SMT query/result, and verifies unchanged inputs and source.

`RESULT.json`, `REGISTRATION.json`, `SUBJECTS.json`, full source manifests,
command streams, all machine objects/images, build receipts, entry disassemblies,
CSV rows and original proof queries/results are retained. `SEALED.json` binds
the complete evidence inventory. The `verify` command checks custody and the
original complete proof records; it does not claim to rerun the solver.

Every displayed disassembly selects the exported `affine` symbol with the same
`objdump --disassemble=affine` option. A full Rust cdylib listing can exceed the
fixed 4 MiB command-output limit because it includes unrelated runtime code.
The bounded listing changes no machine code or workload. Complete object and
final-image bytes remain retained and supplied to the independent HIA checker;
the entry listing alone is not a whole-image semantic proof.

Automated wall and parent/child CPU costs include all attempted phases, not just
the chosen arm or timed loop. Nested phase times must not be added to the outer
time. Prior agent/model preparation, acquisition, deployment, money and energy
are recorded as unknown. This experiment establishes neither NDU net benefit
nor compiler/ISA/checker soundness, cross-platform performance, ordinary MCP
ownership, or a Rust/C++ language-wide ranking. Rust and C++ get exhaustive
finite input checks, not the HIA Safe Core proof profile.
