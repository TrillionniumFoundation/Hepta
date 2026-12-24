# Detached typed binary64 nonfused arithmetic source profile

This is a distinct versioned `hia-numeric-binary64.v1` experiment, building on the detached source architecture of #1708/#1711, not a change to ordinary HIA grammar, Core types, verifier, VM, backend, installed MCP, or public ABI. It supports scalar `f64` and fixed `vec2f64` (two independent lanes) for explicit round-to-nearest ties-even `fp.add.rne`, `fp.sub.rne`, `fp.mul.rne`, `fp.div.rne`, and `fp.sqrt.rne`. Each operation rounds independently. `fp.fma.rne` is deliberately refused here; the earlier separate FMA profile remains unchanged. No implicit contraction, fast-math reassociation, other rounding mode, floating exception flag/payload propagation, arbitrary vector width, resource access, branching, or foreign call is admitted. A NaN result is positive canonical quiet `0x7ff8000000000000`; previous raw arithmetic signed-zero, subnormal, overflow, divide-by-zero and invalid-sqrt semantics are preserved, including negative zero square root. A finite source grammar is not a restriction to finite-valued inputs.

A source is at most 4096 ASCII LF bytes/16 lines; one entry, up to three same-carrier inputs, one to five actual arithmetic operations, exact fixed-width hexadecimal lane constants, identity from/to bits, fully defined/live acyclic SSA and exactly one final `to_bits` from an arithmetic result are required. Example:

```text
hia-numeric-binary64.v1 f64
fn entry(a:bits64,b:bits64,c:bits64) -> bits64
  x:f64 = fp.from_bits(a)
  y:f64 = fp.from_bits(b)
  z:f64 = fp.from_bits(c)
  p:f64 = fp.mul.rne(x,y)
  r:f64 = fp.add.rne(p,z)
  bits:bits64 = fp.to_bits(r)
  ret(bits)
end
```

`f64` lowers to one private raw GPR carrier, `vec2f64` to two `u64` words per argument in fixed lane0/lane1 order and two independent single-result exports. There is no atomic vector call or typed physical FP-register ABI. The byte span map records every actual lowered constant/call/return and each alias. The literal syntax accepts exact lower-case sixteen-hex-digit words, never host decimal-to-float conversion.

The stock checkout is exact `50fa70272c8f5528172b644b21d3d5630890e451` / tree `7525e5bbc2edd81efe5c127950244954aa06df04`. The exact #1633 coalesced raw HIA module (`d5bb880f08a168c916cda32fc13ca75b53c87d59`, source SHA `f97774b16b2d2f56424748ce29130ebdd702f1acb622ebf6daac5c878bf37aef`, Core SHA `020fa5977e44e4b60ce8abab0d7fcb716adee2d5d003e1af24c2772302c815da`) retains all sixteen canonical function dictionaries exactly; fifteen original arithmetic bodies are independently checked against the four immutable original sources and prior actual qualification reports. The old mixed wrapper remains unchanged and unused by the new profiles. New wrappers call the five original operation-specific raw kernels, in the exact explicitly ordered source graph. The historical 1,447,002 prior scalar calls are previous evidence, not counted as newly executed. Exact independent integer dyadic references are reloaded by immutable Git path and receipt byte hash. Independent symbolic checking evaluates actual canonical Core wrapper operations against the separately described graph, conditional on those exact kernel semantics: it is not an all-input arithmetic or general parser proof.

## Actual new verification

- 18 source fixtures, covering each operation for scalar/two-lane, all-five-operation dependency chain, explicit nonfused multiply-add, literal-only/mixed operands.
- 6,148 actual logical input rows checked against independent mathematical references; 9,222 actual x64 raw-wrapper calls and 699 actual stock VM calls.
- 27 actual canonical-wrapper DAG/constant/lane UNSAT obligations; 43 SAT omission and wrong-lane mutants; 18 detached grammar/type refusal controls and five exact unchanged ordinary stock `E_HIA_TYPE` refusals.
- Actual separate rounding differs from the independent exact fused oracle for both profiles. For example raw inputs `0x3ff0000000000001`, `0x3feffffffffffffe`, `0xbff0000000000000` yield zero when multiply and add are independently rounded; genuine fused operation does not yield zero. The report retains actual witnesses, not an optimization claim.
- Each of 18 AArch64 stock objects was re-emitted with exact SHA/extent, source/Core/map and reference trace preserved, then actually executed under QEMU user mode. 9,222 baseline native calls plus 3,066 alternate FP-environment calls, total **12,288 actual guest raw ABI calls**. 342 function spans, 861 exact CALL26 targets (546 internal, 315 `abort`), full linked/mapped HIA text pre/post, 36 altered-image binder refusals without execution. The prior #1711 C observer is immutable, retains all original caps and checks complete X0, X30/SP/X18/X19–29/D8–15 and FPCR/FPSR. Actual observed mode refusals and effective mode limitations are preserved. No physical ARM64, new typed ABI, full language soundness, broad performance improvement, or production route is claimed.

The two genuine terminal reports (`actual/PUBLIC_REPORT.json.gz`, `actual-a64/PUBLIC_REPORT.json.gz`) preserve per-source exact receipts and trace hashes; bulk binaries and private paths are not published. Reproduce using exact stock history, pinned solver, and prior verified ARM64 toolcache, with the exact immutable #1711 observer (SHA `dbcdc040f00b882bde83ce3ad293f2710c06e5008a2663c9b6776b443ea141af`):

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --z3-package /path/to/z3-4.15.4 --output ./actual
PYTHONDONTWRITEBYTECODE=1 python -B qualify_a64.py --hepta /path/to/stock --prior . --observer /path/to/exact-1711/observer.c --toolcache /path/to/official-toolcache --output ./actual-a64
```

For replication use a fresh private copy of the source directory without archived output folders; the second command verifies the new `actual/PUBLIC_REPORT.json.gz` is the exact first terminal report. The exact previous report and solver/image output hashes are not replaced with approximated inputs. A newly generated shared artifact may vary if the system toolchain differs; no relaxed acceptance is substituted for an exact replay.
