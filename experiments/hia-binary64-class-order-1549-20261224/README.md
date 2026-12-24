# HIA-authored binary64 bitpattern classification and partial order

Explicit experimental **integer-only** HIA source on exact Hepta #1549
commit `50fa70272c8f5528172b644b21d3d5630890e451`, tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. This is distinct from the
existing finite SSE2 addition leaf. The new v8 source has two public
functions, 49 primitive operations total, no declared effects, borrowed
objects, resources, host imports or FP operations in the actual Core.
Arguments are IEEE binary64 encodings passed as unsigned **u64 integer
registers**, results are u32 enumerations. No f64 native ABI, floating
registers, implicit rounding mode, FP exception, vector semantics, typed
FP grammar, production registry, package or default profile is added.

| Classification code | Meaning |
|---:|---|
| 0 | signed zero (both encodings) |
| 1 | subnormal |
| 2 | finite normal |
| 3 | infinity (either sign) |
| 4 | NaN (any sign, payload or signaling bit) |

Partial order code 0=less, 1=equal, 2=greater, 3=unordered. NaN always
produces unordered, including with itself; +0 and -0 compare equal;
both infinities order as mathematical infinities. This is IEEE partial
order, not totalOrder, and does not classify quiet/signaling NaNs separately
or expose their payloads as ordering keys.

## Actual source proof and finite machine checks

- Original stock parser admits the exact new v8 program. A closed
  independently implemented symbolic interpreter reads its actual verified
  Core, interprets every explicit result of every operation, and refuses
  any unsupported syntax, type or CFG. Z3 4.15.4 actually returned
  **7 UNSAT** counterexample queries: all 64-bit classification input
  patterns against independent extracted fields and IEEE FPA predicates;
  all pairs against independent signed-magnitude order and IEEE FPA
  comparisons; reversal, unordered iff NaN, signed-zero equality.
- Four deliberately stock-admitted source mutations produce actual SAT
  counterexamples, independently compared to exact integer reference, and
  never machine executed. The proof is conditional on this bounded
  symbolic Core interpretation, independent field/FPA formulas and solver,
  not a formal whole-backend or silicon refinement theorem.
- The reference evaluator uses exact arbitrary-precision signed integer
  units of 2^-1074 for finite values and separate infinities/NaNs, never
  host FP arithmetic. Actual public source VM: **174 classification +
  2,372 partial-order calls**, all match.
- Actual stock direct Linux x86-64: **24,622 classification calls +
  22,642 order calls = 47,264 actual native scalar calls**, in a resource-
  bounded disposable child. Deterministic vectors include both signs and
  all 2,048 exponent fields at four fraction strata, 46 boundary values,
  2,116 full boundary pairs, adjacent same-exponent cases, reflexive NaNs,
  and seeded random patterns. Every machine result is compared against
  the independent exact integer oracle. Canonical packed row hashes and
  actual complete edge results are preserved; all categories are exercised.
- The stock object is 2,656 bytes; machine text 1,733 bytes. Independent
  exact ELF parsing binds 4 original PLT32 relocations: two local private
  callee calls and two ordinary abort failure-stub relocations. The initial
  naive substring comparison refused due to the original linker
  relocations; the same unchanged actual object/shared bytes subsequently
  pass exact relocation-aware binding (all non-relocation bytes equal).
  Two malformed linked-byte binding controls refuse without execution.
  Both loaded public symbols are read-only executable, and the *entire*
  linked 1,733-byte text matches before/after the finite calls. The abort
  failure-stub paths are not invoked. Supplemental GNU objdump observations
  enumerate the linked text's integer/control/failure-stub mnemonics; this
  disassembly is not a complete ISA proof.
- Linux AArch64 original stock direct ET_REL object, 2,760 bytes, 1,804 text
  bytes, independently checked and **not executed**. No device loading,
  Mac/Android widening or target runtime qualification.
- Original f32/f64/vec4f32 identity probes each still refuse
  `E_HIA_TYPE`. No grammar or backend/default gate is altered.

The compressed exact raw report includes actual SMT2 queries, actual SAT
counterexamples, data-domain counts and exact artifact/digest bindings. The
small archive contains the three original actual machine artifact data
streams, not an installation or release. The packaging script independently
verifies their actual hashes, preserves the initial withheld-execution
artifact identity, reads back every byte and records supplemental
disassembly. No packaging-stage execution occurs.

## Reproduction

Run with the pinned clean Hepta source and independently supplied Z3 4.15.4
Python package/library. The source test records actual solver library digest.

```sh
python3 -I -B qualify_binary64.py --hepta <exact-clean-Hepta-1549> \
  --z3-package <Z3-4.15.4-package-root> --output <fresh-external-output>
```

This finite witness establishes HIA-authored integer bitpattern operations
with bounded stock source proof and actual native comparison; it does not
implement typed f32/f64/SIMD, FP arithmetic/rounding, full FP ABI, universal
backend refinement, self-hosting, whole-device compatibility, universal
performance or absolute safety. No installation, native owner, or production
admission changed.
