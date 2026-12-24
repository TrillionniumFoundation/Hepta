# Detached typed numeric FMA source profile (not ordinary HIA Core)

`hia-numeric-fma.v1` is an explicitly bounded, detached parser/lowering experiment. It describes one fused multiply-add only: one RNE rounding of the exact product plus addend, with positive canonical quiet NaN (`0x7fc00000`/`0x7ff8000000000000`), original finite overflow, signed zeros, subnormal values and special-value semantics. FP exception flags, NaN payload propagation, alternative rounding modes, ordinary typed calling conventions, generic/vector-width polymorphism, multiple FMA operations, resource effects, and external calls are outside this profile. This experiment does not alter the stock parser, verifier, VM, opcodes, direct emitters, native source, language registry, public tools or policy gates.

The source grammar accepts at most 4096 ASCII LF bytes, 5–16 lines, a single entry and 0–3 same-carrier parameters, fully specified SSA, one explicit `fp.fma.rne`, exactly one `fp.to_bits` of its result, and a final raw-carrier return. Dead/unknown/redefined values and mismatched types are refused. Bit literals require exactly 8/16 lower-case hex digits per lane with a `0x` prefix; no decimal-to-float interpretation. Example:

```text
hia-numeric-fma.v1 f32
fn entry(a:bits32,c:bits32) -> bits32
  x:f32 = fp.from_bits(a)
  y:f32 = fp.const_bits(0x3f800001)
  z:f32 = fp.from_bits(c)
  result:f32 = fp.fma.rne(x,y,z)
  bits:bits32 = fp.to_bits(result)
  ret(bits)
end
```

`f32` maps to private raw `u32` (widening/narrowing around the previously authored `fma32` function), `f64` maps to raw `u64`, `vec2f32` maps to one packed `u64`, with independent lane 0 occupying bits 0–31 and lane 1 bits 32–63. `vec2f64` maps to two independent `u64` words per argument, in lane0/lane1 order, and two independent single-result exports `typed_entry0/1`; **no atomic two-result call or hardware vector ABI** is claimed. `fp.from_bits`/`fp.to_bits` preserve the exact carrier and do not convert numerical values. A source-span map includes the precise ASCII byte ranges for actual generated wrapper statements and erased aliases. The kernel functions remain exact at canonical Core representation; only the export list and new wrappers differ.

## Reproduction and scope

The exact stock source is Hepta `50fa70272c8f5528172b644b21d3d5630890e451` / tree `7525e5bbc2edd81efe5c127950244954aa06df04`. The detached script requires clean stock HEAD and original checked source scope. The exact immutable prior kernels are [#1698](https://github.com/TrillionniumFoundation/Hepta/pull/1698) and [#1685](https://github.com/TrillionniumFoundation/Hepta/pull/1685) (full commit, path, hash in `numeric.py`; those Git objects must be available in the supplied checkout). The independent exact signed-dyadic references and archived original source-proof reports are loaded by immutable Git object identifiers and byte checks. Prior proofs covered finite internal block/dyadic obligations, not a theorem of total FP language soundness.

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/exact-stock --z3-package /path/to/z3-4.15.4 --output /fresh/private/output
```

Stock VM and direct x86-64 native objects/shared artifacts are actually executed, not replaced with simulated results. The object-only path records no assembler or linker invocation; the shared artifact uses `ld`. Actual AArch64 ELF objects are generated and structurally identified; this qualification does **not** execute them. The independent symbolic checker consumes actual canonical Core wrapper instructions, treats exact raw FMA kernel calls as abstract typed lane functions and proves the routing, constants, casts and result placement for the twelve specific fixture wrappers (not the parser in general or the FP kernel from scratch). Operand/lane-mutant SAT controls distinguish genuine dispatch obligations. The archived original raw FMA qualification and physical A64 guest runs are distinct historical scopes.

Actual qualification: **12 detached source fixtures**, 4,100 logical rows against the independent integer dyadic oracle, 5,125 actual x64 private-wrapper calls, 395 actual VM calls, 15 wrapper UNSAT obligations, seven SAT symbolic mutants, 19 detached syntax/type refusals and five unchanged stock `E_HIA_TYPE` refusals (`f32`, `f64`, `vec2f32`, `vec2f64`, `vec4f32`). Ten original functions are canonical-byte-equivalent per kernel family. `actual/PUBLIC_REPORT.json.gz` records the fixture source, exact hashes, scopes, source maps, refusal details, symbolic query hashes and actual object/trace hashes; no bulky binaries are stored here. There is no ordinary typed admission, installed feature, service owner, authorization effect, or broad platform/performance claim. A future versioned production numeric contract needs its own synchronized native/host verifier, VM, selfhost, ABI, proof and deployment qualification.
