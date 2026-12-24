# Explicit experimental typed f64 HIA source and adapter

A closed intermediate step toward a typed floating-point HIA Core. It uses the
existing HIA assembly surface shape with **a new experimental schema and
explicit separate parser selection**, not a new unrelated syntax and not
general Core v10. Ordinary v1-v9 parser, verifier, registry, default backend,
MCP tools and production routes remain unchanged and refuse this schema.

Example source, accepted only through assemble_typed(profile=PROFILE):

    hia-asm.v2 hepta.hia.experimental.fp-scalar-program.v1 fp_arithmetic
    exports(add_binary64)
    fn add_binary64(lhs:f64,rhs:f64) -> (u64,f64) effects() entry(entry)
    block entry(*)
      status:u64,result:f64 = f64.add.rne.finite.status(lhs,rhs)
      ret(status,result)
    end

The explicit profile is hepta.hia.experimental.fp-scalar.finite-rne-add-status.v1.
Its entire typed semantics is one single-block operation on exactly two f64
values, returning u64 status and f64 value. No other operation, effects, extra
functions/blocks, arbitrary SSA mapping or unsupported type are admitted. All
inputs/outputs carry exact binary64 encodings, not implicit host float
conversions. Finite+finite rounds to nearest ties-even, preserves signed zero
and gradual subnormals, allows IEEE overflow to signed infinity; any
nonfinite input refuses with status 1 and +0 bits. Exceptions are private,
masked and caller FP environment restored by the explicit physical adapter.
The canonical typed Core includes all these explicit operation attributes.

The dedicated bounded ASCII source parser accepts LF/CRLF and preserves
original exact half-open byte spans, including header/version, module/export,
parameter/result type declarations, operation, SSA uses and return values.
Canonical typed JSON normalizes LF/CRLF and preserves exact semantic Core
identity; the separate experimental source-map identity retains original
source bytes and byte positions. No ordinary HIA source-map promotion.

The reference typed VM uses exact rational arithmetic and quantum rounding,
independent of the existing fixed-scale integer oracle. The explicit native
adapter maps f64 semantic input encodings to the reviewed prior u64/u64
bitpattern physical leaf and returns status/binary64 bits in RAX/RDX. This is
**not standard f64 XMM ABI**. Logical export and semantic Core/source/map
identities are distinct from physical export/ELF. Compile requires an
explicit typed profile *and* physical adapter selection. Consumption
re-admits exact source/Core/map/receipt, original SMT query bytes and physical
object binding; independently decodes and freshly re-proves actual linked
text before sealed execution. Historic proof metadata does not grant
authority. Identical native bytes alone cannot substitute another typed
source or logical receipt.

## Actual source-to-native qualification

Requires prior Linux x64 binary64 experiment source, GNU ld, C observer
compiler and pinned z3-solver 4.15.4:

    python -B experiments/hia_typed_binary64_20261224/qualify_typed.py /tmp/hia-typed-fp-new

Actual canonical run parsed and compiled two distinct typed source modules,
one LF and one CRLF, producing different logical Core hashes and exact source
maps, identical previously proved physical leaf bytes and distinct sealed
descriptors. Also checked a CRLF spelling of identical semantic source gives
the same canonical Core but different source/map identity. Two typed exports
each used 4,109 input cases ×10 host MXCSR controls = **82,180 actual sealed
machine calls**. Every typed VM result matched the independent integer oracle,
and every actual physical native result/status matched the typed VM while
restoring every observed mode/flag. All 22 negative controls passed, including
ordinary assembly/Core refusal, wrong type/op/SSA/return/rounding/status,
missing explicit adapter, forged Core digest, stale source and wrong logical
receipt despite identical machine bytes, mutated archived SMT query and
fabricated proof scope.

source-examples.json contains the exact two original source strings, canonical
Core, source maps, adapter receipts and actual SMT queries; local-observation.json
retains exact source and measured native observation identities. Large raw
per-call observations and binaries stay local. The experiment is not a generic
typed FP compiler, normal ABI, whole-program safety proof, optimization benefit
or production activation. Broader f64 instructions, scalar/native typed ABI,
general CFG/modules, semantics/proof registry, real native installed producer
and release qualification still require review.
