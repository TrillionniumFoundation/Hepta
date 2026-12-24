# Explicit acyclic scalar HIA branch versus conditional move

An independently verified straight-line plan alone cannot capture the
profitability of branches under different workloads. This separate selected
experiment preserves one exact canonical primitive HIA v8 conditional
function: unsigned x<y returns wrapping x+y, otherwise wrapping x-y.
An agent chooses physical instructions for either a forward conditional jump
or CMOVAE. No implicit branch layout, optimizer, call, memory/stack access
or unreviewed opcode. Both alternatives are explicitly supplied and proof
gated before create-only publication.

The independent supplied-byte decoder walks every instruction (including
forward rel8 target exact instruction boundaries); only an acyclic complete
return graph is admitted, all structural instructions reachable. The checker
symbolically evaluates the original bounded Core CFG and independent machine
branches/CF/CMOV, proving source/machine equivalence for all u64 pairs, caller
SP and integer preserved registers, conditional paths cover the source domain,
are non-overlapping and individually satisfiable. This is not whole ISA/ABI
safety or arbitrary code control-flow proof.

Actual independent proof: branch two machine paths/9 queries, cmov one
machine path/5 queries (5 SAT premises and 9 UNSAT obligations in total).
Both legitimate wrong predicate variants are actually refuted (SAT
counterexamples) before publication. Original closed scalar-leaf v1 checker
refuses these CFG objects. Actual loaded complete object text checked before
and after; 41,205 independent real full-SysV-ABI/values across branch, cmov,
ordinary HIA, GCC and Rust, zero difference.

## Real workload-dependent performance

Each pattern has 11 randomized-order rounds on independent seeded corpora,
1,048,576 calls per round, equal full result checksums and thread CPU ns/call:

| Pattern | branch | cmov | GCC | Rust | ordinary HIA |
| --- | ---: | ---: | ---: | ---: | ---: |
| predictable x<y | 2.802 | 2.386 | 2.855 | 2.521 | 7.151 |
| predictable x>=y | 2.351 | 2.610 | 2.857 | 2.524 | 6.293 |
| alternating | 3.185 | 2.396 | 2.899 | 2.859 | 8.078 |
| random | 3.564 | 2.830 | 2.793 | 2.838 | 7.478 |

The preferred explicit plan changes across workload patterns; neither
candidate is globally optimal. This is a finite measured host workload and
not proof of generalized superiority. Previous actual independent NDU
portfolio experiment #1467 established train-versus-heldout selection risk;
this new comparison further identifies the need for contextual, measured,
independently proven plans rather than automatic unconditional adoption.
No default, native execution authority or ordinary Runtime catalog change.

```sh
python3 -B prepare.py /absolute/Hepta /absolute/new-fixture /absolute/rustc
python3 -B measure.py /absolute/Hepta /absolute/new-fixture
```
