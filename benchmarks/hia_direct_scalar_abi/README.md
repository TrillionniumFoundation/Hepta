# Current-source direct scalar ABI comparison

This fixed experiment measures `uint8_t affine(uint8_t) = (3*x+1) mod 256` on
Linux x86-64. Three hosted HIA controls retain the original add, mul and explicit
v3 plans. The fourth, predeclared slot is now `hia_mul_native_leaf`, a separately
identified successor of the previously selected explicit v4 candidate. The
existing HIA-owned leaf producer emits its actual object bytes with an explicit
v1 leaf plan. Optimized C++ and Rust occupy the same two comparison slots. All
six candidates, compiler options and input hashes are recorded before building.
Failed attempts remain in the create-only output directory.

The original C driver and C++/Core/plan inputs were copied byte for byte from
`docs/evidence/hia-audit-20261206/affine-abi-benchmark/`. That historical campaign
found its four HIA arms roughly 1.95–2.06 times slower than its C++ reference.
Its original files and conclusion are preserved. A later fixed campaign at
`ae53bdf84e37a0bcd09f2686c1251719668db4e1` measured the selected HIA v4 arm at
2.670017 ns/call, with paired median ratios 1.86109165 against C++ and 1.86143534
against Rust: HIA was slower in that campaign. Its complete original archive
SHA256 is recorded in `PROTOCOL.json`. The earlier bounded-output failure also
remains retained. The old collector's exit code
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
The two hosted Core inputs retain the original archived bytes. The native leaf
input has a separate primitive Core v8 identity with explicit `exports`. Its
verified affine function body matches the old v1 body, and both are tested on
all 256 inputs against `(3*x+1) & 255`. This finite projection leaves their Core
version, interface and resource-report identities distinct. The original v4
plan is retained as historical input; the new leaf uses the existing
`hepta.hia.scalar-leaf-plan.v1` profile with `r8`, `r9` and `rdx`.

Before timing, a separate C/assembly observer checks all six typed C entries and
6,144 raw register calls: 256 low-byte inputs with four fixed argument high-word
patterns per arm. It checks nonvolatile registers, return stack/alignment, DF,
MXCSR control bits and the x87 control word. The common contract is the low-byte
u8 result. All four HIA arms additionally promise a normalized full RAX; high
return bits of C++ and Rust are observed without requiring them to be zero.
Observer controls include an actual machine-code counterexample that preserves
the low-byte result while violating the HIA full-RAX promise. This observer is
outside the unchanged timed driver and does not estimate call overhead.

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
is rejected. The original 180-second plus 3-second-cleanup cold replay must have
passed for the complete current source contract. Pass its actual B3 compiler
and outer report explicitly. The campaign retains those exact input bytes,
re-admits them with the existing public cold gate, and builds the HIA leaf
producer through `tools/build_hia_scalar_leaf_native.py`. Historical compiler
images or reports from another source contract are rejected.

```sh
python -I -B tools/qualify_hia_direct_scalar_abi.py run \
  --expected-commit ACTUAL_COMMIT_SHA --directory /absolute/new-campaign \
  --compiler /absolute/current-cold/B3.image.bin \
  --cold-report /absolute/current-cold/report.json
python -I -B tools/qualify_hia_direct_scalar_abi.py verify \
  --expected-commit ACTUAL_COMMIT_SHA --directory /absolute/new-campaign
```

Optional `--cxx`, `--rustc`, `--cc`, `--ld`, `--objdump` and `--cpu` select actual
available tools/CPU. They do not change workload counts, proof limits or the six
registered candidates. Each external command has its original 60-second owner;
the supplied-artifact proof retains its 15,000-ms checker budget. The native
shared-library builder keeps its mandatory five independent proof obligations
before publication. After measurement, a fresh child
process independently reads the measured raw Core, object and final-image pins,
rejects producer imports, checks all five required solver obligations, binds
every retained SMT query/result, and verifies unchanged inputs and source, for
each of the four HIA arms. There are 5 builder obligations plus 20 independent
post-measurement obligations. The native arm uses the existing whole-leaf
`LEAF_LAYOUT`, separate from the hosted wrapper/body proof profile. Producer
imports are forbidden in all four post-measurement proof children.

`RESULT.json`, `REGISTRATION.json`, `SUBJECTS.json`, full source manifests,
command streams, the original cold inputs, native producer HIA/image/executable
and public build receipts, all machine objects/images, entry disassemblies,
ABI observations, timing CSV rows and original proof queries/results are
retained. `SEALED.json` binds
the complete evidence inventory. The `verify` command checks custody and the
original complete proof records; it does not claim to rerun the solver.

Every displayed disassembly selects the exported `affine` symbol with the same
`objdump --disassemble=affine` option. A full Rust cdylib listing can exceed the
fixed 4 MiB command-output limit because it includes unrelated runtime code.
The bounded listing changes no machine code or workload. Complete object and
final-image bytes remain retained and supplied to the independent HIA checker;
the entry listing alone is not a whole-image semantic proof.

Automated wall and parent/child CPU costs include the native producer build,
mandatory builder proof, ABI observer and all other attempted campaign phases.
The preceding cold replay and source-control costs are retained separately;
the campaign does not rerun or include their wall time in its own timer. Nested
phase times must not be added to the outer time. Prior agent/model preparation,
acquisition, deployment, money and energy
are recorded as unknown. This experiment establishes neither NDU net benefit
nor compiler/ISA/checker soundness, cross-platform performance, ordinary MCP
ownership, or a Rust/C++ language-wide ranking. Rust and C++ get exhaustive
finite input checks, not the HIA Safe Core proof profile.
