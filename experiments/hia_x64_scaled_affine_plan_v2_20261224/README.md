# Explicit x64 scaled affine machine plan v2

The preceding exact 64-portfolio experiment did not reliably beat GCC/Rust
on held-out workload. This independent version adds actual instruction
selection choices missing in the old closed v1 leaf decoder: displacement-free
SIB scaled LEA (scale 1/2/4/8) and exact signed immediate IMUL (8/32bit).
Only caller-clobbered register forms, fixed REX.W, one final RET admitted.
No stack/control-flow/data-memory instruction, fallback, generic optimizer or
ordinary MCP/default change. The producer emits exact agent-specified bytes.
The separate decoding/SMT checker takes only immutable Core and supplied
complete object bytes; it does not consult the plan or producer-generated text.

Actual selected six-leaf plan matches the exact earlier affine Core. Each
entry has one domain SAT and two UNSAT obligations (full logical RAX equals
Core for every input; integer callee-state/stack prior to ret preserved).
The old checker refuses v2, five malformed/wrong-source/incorrect plans
cannot publish, and a legally mutated independently decoded scale has a
real SAT result counterexample. No claim of whole ABI/ISA safety.

149,220 real full SysV ABI/value checks across the five earlier baselines
and new v2 candidate; exact new bound object bytes and loaded text verified
before/after. 13 randomized-order complete held-out six-leaf thread-CPU rounds,
fresh seeds and equal outputs:
 
| variant | median CPU ns/call |
|---|---:|
| original ordinary HIA | 6.247 |
| previous local mixed | 2.410 |
| previous uniform multiply | 2.308 |
| GCC 14.2 -O3 | 2.184 |
| Rust 1.95 -O3 | 2.169 |
| explicit scaled v2 | 2.061 |

The v2 candidate improved this finite measured run; it does not prove
universal superiority, absolute performance, statistical dominance or global
optimization. No result is adopted or automatically selected in Runtime.

Reproduce with exact source containing previous leaf-module checker and actual
initial affine preparation fixture from the #1467 experiment:
```sh
python3 -B qualify.py /absolute/Hepta /absolute/initial-affine-fixture /absolute/new-scaled-fixture
```
