# Agent-authored native machine plan performance frontier: one real contextual ranking function

The exact standalone HIA context-ranking source and calibration evidence are #1938. This packet is a concrete example of contextual agent-native optimization: explicit independent alternatives, exact source/target semantics, matched native correctness and CPU timing against tuned C++ and Rust. Each variant is a detached candidate, never a default or compiler-wide performance claim.

## Native implementations and independent checking

- The original HIA Direct source and an agent-authored inline ordinary HIA source compare equal on all inputs via independent Core SMT. 20,000 actual native checks in each of four original/inline/C++/Rust arms (80,000 actual checks). Exact 2,384→2,168 HIA object bytes.
- An explicit HIA-authored SysV leaf machine plan produces 116 native target text bytes, 36 instructions, and a 784-byte native ELF object. Actual native HIA container emission equals the independent reference ELF. Independent x86 decoder models every operation and control transfer, exact whole-input UNSAT. Two identical complete reports with 20,000 native scalar/callee-save GPR/SP/DF observations each. Corrupt branch target decoder refusal not executed.
- An agent-authored branchless plan (161 bytes/46 instructions) and independent register-allocation plan (141 bytes/38 instructions) use original pure function semantics. Each original monolithic SMT query timed out (recorded, not called a pass); separate independent decoded cutpoint proofs of actual arithmetic, feasibility operands, bounded scores and complete composition passed. Two identical actual 20,000-case ABI canary reports for each. Corrupt instruction refuses without execution. Native HIA byte and ELF emission, independent GNU assembler bytes exact. No target changes outside this fixed SysV leaf.
- Register plan fresh 20,000 exact independent mixed distribution rows, two actual 20,000 GPR/SP/DF canary passes, and timed results fully checked. Source model and declared scalar ABI only; no arbitrary loader/hardware safety proof.

## Real comparative performance

Matched same-input process CPU time with balanced order, all results checked; host = Linux x86-64, compiler references GNU C++ 14.2.0 -O3 -march=native and Rust 1.95.0 opt-level3 target-cpu=native. Timings are scoped to this function and campaigns, not cross-process absolute latency guarantees.

| Actual campaign | Repeats | Timed calls | Observed result |
|---|---:|---:|---|
| Inline vs original Direct/C++/Rust | 2 | 122,880,000 | Inline HIA 1.65/1.67x over original Direct, still about five times slower than tuned references. |
| Explicit branchy leaf | 2 | 64,000,000 | 6.32/6.12x over original HIA, 3.70/3.69x over inline; still slower than both references. |
| Explicit branchless leaf | 2 | 92,160,000 | Original HIA/branchless 8.34/8.78x, branchy/branchless 1.75/1.67x; C++/branchless 1.30/1.01, Rust/branchless 0.81/0.80. |
| Register-reallocated leaf | 2 | 122,880,000 | Branchless/register 1.32/1.18, C++/register 1.45/1.33, Rust/register 1.09/1.25 paired median. Not every round wins. |
| Fresh heldout register min-cost inputs | 2 | 122,880,000 | C++/register 1.45/1.33 paired median; Rust/register 0.97/0.89, so prior Rust improvement does not robustly generalize. |

All negative rounds retained. Even this exact verified pure arithmetic routine does not establish universal superiority over tuned Rust/C++ or a compiler-wide optimizer. The latest registered plan is a useful explicit option for an agent under measured context, not an activation of any policy.

## Reproduction

At a checked candidate containing original profile #1938 and the earlier native ELF-alias emitter (experiments/hia-native-win64-elf-alias-20261224), compile the original and inline HIA source by stock Direct and link their exact objects; compile the C++/Rust reference sources with the flags above. Inline qualify.py regenerates exact INPUTS.bin by fixed seed. For each explicit native machine plan, run its author.py, link plan.o to plan.so, compile reference.S with GNU as via cc and extract only .text to reference.bin, assemble/link observer.S, rebuild the earlier native ELF container and invoke its qualify.py with the original and inline directories. The exact generated leaf.o and reference.bin are retained here. Benchmark scripts reproduce the balanced measurements; heldout.py regenerates the independently frozen new register corpus. The independent source/machine proof scripts are included. Monolithic timeout receipts are explicitly retained, not overwritten by the compositional proofs.
