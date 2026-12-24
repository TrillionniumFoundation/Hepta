# Unified detached numeric SSA candidate

`hia-numeric-unified.v1` unifies the prior isolated integer-bit-pattern numeric semantics under **one detached source grammar and explicit deterministic lowering**. Stock source is exact `50fa70272c8f5528172b644b21d3d5630890e451` / `7525e5bbc2edd81efe5c127950244954aa06df04`. This is a concrete future typed-language candidate, **not an ordinary HIA schema, parser, type system, verifier, VM, backend, MCP, installed feature, owner, physical target, or default authority change**.

Eight immutable numeric source modules are individually source SHA-256/Core SHA-256 pinned in `PINS`, with original remote commit/path: FP32 full (including exact FMA), FP64 add/sub/mul/div/sqrt, FP64 FMA, FP32/64 ordered and raw total compare, exact width conversion, FP32 integer/Q32, FP64 complementary integer/Q32, and earlier FP64 signed-i64 reverse. All are loaded separately by exact stock verification. Their same-name helper collisions are not resolved by replacement or informal merge. Instead, each typed program chooses exact original callee roots, selects transitive dependencies from actual canonical call graphs, and applies deterministic `k<module>__<name>` namespace alpha-renaming to definitions and intra-module calls only. Each selected body is inverse-transformed to the **exact original source bytes and original canonical Core function dictionary**, and exact closure and original module identity are independently checked. No cross-module call insertion into kernel bodies or implicit selection/fallback is allowed. Previous evidence remains attached to the original functions; namespace preservation is not a blanket machine-code identity or previous proof transfer claim.

## Semantic and ABI boundary

| Source category | Explicit operations |
|---|---|
| Scalar `f32`, `f64`, fixed `vec2f32`, `vec2f64` | exact `fp.const_bits`, identity `fp.from_bits` / `fp.to_bits`, `fp.add.rne`, `fp.sub.rne`, `fp.mul.rne`, `fp.div.rne`, `fp.sqrt.rne`, distinct `fp.fma.rne` |
| Ordered and raw total comparison | `fp.eq/lt/le/gt/ge/unordered`; `fp.raw_total_cmp` preserving signed zero and raw NaN sign/payload/signaling order, distinct from arithmetic canonical-NaN policy; Boolean/mask2 and order/order2 outputs |
| Width conversion | `fp.widen.exact` and `fp.narrow.rne`, scalar or paired, exact widening and one RNE narrowing |
| Integers / Q32 | `u64`, `i64`, `uq32`, `iq32`, exact raw integer bit constants/from/to bits; explicit `fp.from_integer.rne`, `fp.from_q32.rne`, `fp.to_integer.rne.status`, `fp.to_q32.rne.status` on scalar FP |
| Reverse status | `int.status_bits` returns status/value carrier; `int.status` and explicit `int.value_or_zero_bits` allow a follow-on chain **only if its status is also returned** (one reverse conversion per bounded program). No implicit discard of failure status or fabricated success. |

All arithmetic operators round as the named prior semantic operation; canonical NaN is positive quiet, ordered comparison marks NaN unordered and both zero signs equal, and explicit raw total comparison does not canonicalize the inputs. Status0 success,1 NaN,2 infinity,3 finite range; any refusal value zero, negative unsigned only accepted on rounded zero. No exception flags/payload arithmetic propagation, arbitrary SIMD widths, implicit conversions, contraction, alternate rounding, resource operations, branches, unknown external call or hidden fallback. Source grammar is bounded ASCII LF (8192 bytes, 32 lines, at most 28 typed statements), one straight-line fully live SSA entry, ≤3 raw parameters/≤6 argument words, ≤2 raw result words and selected function budget ≤128. Constants require exact fixed-width lowercase hex bits. Scalar f32 raw input is u32, widened explicitly to internal clean u64; raw u64 covers integer/FP64 and packed FP32; pair FP64 is two raw u64 words. All public **private experiment** result exports use raw u64 (FP32/status value bits kept clean). Two result words are **two independent single-result calls recomputing the same explicit graph**, not an atomic pair or typed FP/vector ABI.

Example mixed status-preserving source:

```text
hia-numeric-unified.v1
fn entry(a:u64bits,b:bits64) -> (bits32,status)
  i:u64 = int.from_bits(a)
  x:f32 = fp.from_integer.rne(i)
  w:f64 = fp.widen.exact(x)
  y:f64 = fp.from_bits(b)
  z:f64 = fp.add.rne(w,y)
  st:i64_status = fp.to_integer.rne.status(z)
  code:status = int.status(st)
  raw:i64bits = int.value_or_zero_bits(st)
  j:i64 = int.from_bits(raw)
  out:f32 = fp.from_integer.rne(j)
  bits:bits32 = fp.to_bits(out)
  ret(bits,code)
end
```

## Actual integrated fixture and proof scope

34 manually described fixture graphs (full arithmetic/FMA for four types, six predicates and raw total, scalar/pair mixed widths, eight integer/Q32 scalar round trips, status-preserving follow-on chains and explicit fused-vs-separated rounding). All eight pinned modules are selected across cases, **55 original callee roots /106 distinct original functions**, max 27 selected original functions per program plus result wrappers: exact inverse original source/Core body checks and mapped source byte spans per generated program. Independent rational/bitpattern reference computes exact FP add/sub/mul/div/FMA, integer `isqrt` midpoint, direct width rounding, special values, comparison and status conversions, not the existing raw kernel interpreter. All **6,530 logical rows** match: **13,060 actual stock x64 raw export calls**, 544 VM calls. Explicit fused and separated graphs produce different actual bits for both FP32 and FP64, proving contraction is not an implicit semantic choice here.

68 actual conditional mixed-SSA UNSAT wrapper refinement obligations consume canonical wrapper operations and express the separately described expected logical graph with the **previously specified exact kernel semantics abstracted** (not a new all-input proof of every FP kernel). The comparison abstract result range exactly reflects prior proved six-bit mask/two-bit code. Eight SAT live-call routing mutants distinguish operand swaps. Prior independent kernel source proofs retain their original statuses, including the earlier full FP arithmetic UNKNOWN cases: nothing here turns those into universal kernel proof. Initial proof-only abstraction omission (unbounded compare mask) and a mutation of a dead lane in an independent result export were corrected in the independent proof harness, without changing actual generated semantics; complete final qualification reran. 20 detached syntax/type/rounding/implicit-coercion/contraction/status-discard/ABI budget refusals, and five exact earlier ordinary FP/SIMD `E_HIA_TYPE` refusals.

Actual AArch64 guest: **all 34** stock emitted prior objects reproduced byte-identically, source/Core/namespace inverse/source-map and independent logical trace all matched. 13,060 baseline native raw export calls +8,092 alternate FP environment calls +112 dirty scalar u32 controls = **21,264 actual unchanged-capped QEMU AArch64 calls**; 448 exact function spans, 1,045 actual CALL26 targets (665 internal/380 original abort), complete mapped HIA text pre/post, 68 changed-image linkage refusals not executed. Prior exact #1711 C observer checks complete X0, X30/SP/X18/X19–29/D8–15, FPCR/FPSR and original host/guest limits. Initial guest harness local AST variable shadow and after-first-guest metadata reporting key mismatch were corrected; those incomplete attempts not counted, full exact replay passed. This is not physical A64 or machine completeness/production authority.

Reproduce using exact stock history, Z3 4.15.4, official prior verified Debian A64 toolcache, exact #1711 observer, and either `--kernel-root` naming checkout containing the immutable `PINS` relative paths, or `--kernel-map` JSON mapping all eight module keys to explicit authorized source file paths. All source/Core hashes checked even if paths differ. Use fresh private output locations; guest stage pins first actual report exactly.

```sh
PYTHONDONTWRITEBYTECODE=1 python -B qualify.py --hepta /path/to/stock --kernel-root /path/to/pinned-kernel-sources --z3-package /path/to/z3 --output ./actual
PYTHONDONTWRITEBYTECODE=1 python -B qualify_a64.py --hepta /path/to/stock --prior . --kernel-root /path/to/pinned-kernel-sources --observer /path/to/1711/observer.c --toolcache /path/to/toolcache --output ./actual-a64
```

The two compact genuine reports preserve all fixture source, exact kernel provenance, selected function records, generated maps, actual reference/proof/ABI/target receipts; no private paths or bulk binary outputs. The detached next-generation source/semantic unification is real, but ordinary HIA canonical FP types, native compiler/selfhost grammar/VM/ABI, public MCP integration, physical per-platform and full formal refinement remain separately gated.
