# Explicit experimental HIA hex authoring literal → ordinary decimal source projection

Exact independent #1616 parent `0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. Separate experimental author tool
only, after #1665 canonical decimal lexer and #1660 token grammar. **Not
ordinary HIA v1/v2 hexadecimal syntax, not a new source admission or default
route.** Existing ordinary v1 strict JSON and v2 decimal short-const rules
remain unchanged; raw hex source still refuses. No owner/loan/effect/security/
installation/production, B3 or physical activity. This native pure scalar
helper has no machine-plan export. Host author tool outputs only ordinary
decimal text; unchanged ordinary HIA parser/semantic admission is mandatory.

## Explicit author lexeme and native rendering

`hex-author.v1 u<width> <lexeme>` is a separate experimental author record,
not a HIA source header. Only widths8/32/64 and canonical `0x[0-9A-Fa-f]+`
(lowercase exact `0x`, case-insensitive digit letters). Leading zero except
single `0`, `0X`, signs, spaces, separators, empty, binary/fractions,
non-ASCII refuse. Native HIA source `hex_projection.hepta`,13 functions/26
blocks/643 ops, canonical Core SHA256
`af1db8d56885227881ef8bdfd1e72841f37f373f7b0e093a9f64cccb0650e968`, built
and actually run by existing ordinary Direct HIA pure scalar x64.
`hex_start(tag=10,width)` returns width*256+1 metadata (byte count+1).
`hex_step` accepts raw lexeme byte and prior native returned metadata+full
u64 value; selector0 returns new metadata, selector1 exact new value on
same prior state; zero metadata refusal, zero value legal iff accepted.
Native prefix `0`,`x`; native digit class 0–9,A–F,a–f, width-specific
max/16 pre-multiply gate before exact bounded multiply16/add; cap2/8/16 hex
digits, magnitude-consistent state, canonical leading-zero rule. No trusted
state or ordinary source admission authority. `hex_finish` explicit complete
prefix+nonempty digits. Actual max0xff/0xffffffff/0xffffffffffffffff and
exact full64 value accept, max+1 refuses prior to arithmetic. Native
`decimal_render(tag,width,value,selector)` returns actual decimal digit
count+1 at metadata selector32 and ASCII digits at in-range indices, using
bounded repeated subtraction per power of ten (up to nine), exact integer
remaining value, no host formatting or floating-point. Other queries refuse.

`project.py` separate author tool consumes lexeme, uses actual native
hex lexer state and exact native decimal digit bytes to render **only**
ordinary v1/v2 decimal source. Host independently computes `str(value)` as
comparison only, not projected source producer. Exact original author literal
byte range (after explicit author header) and projected decimal literal
source range retained, unchanged ordinary source map attribute region and
ordinary validated Core exact value required. For each supported explicit
hex lexeme, independently try raw unprojected v1/v2 HIA source: both still
refuse. No implicit syntax change. No generic projected constant target
codegen; ordinary decimal source/semantic validation only.

Actual two complete local runs,882 native hex author lexemes/run including
798 accepted canonical (448 u8 spellings covering every256 distinct u8
values,157 u32,193 u64; independent edge and seeded random including mixed
digit letters),84 refused. All1,596 raw ordinary HIA forms of valid
experimental hex lexemes actually reject per run; all1,596 corresponding
**native-decimal projected** ordinary forms independently admit exact value
per run. Invalid author lexemes `0` and `1` remain ordinarily decimal
accepted; explicit hex author grammar refuses as missing prefix, no
projection. 5,912 other actual native refusals/run (exhaustive invalid
prefix/digit bytes at four real reachable states, invalid meta/tag/selector,
renderer invalid scope, projected out-of-existing-factor scope). Exact byte
refusal and projection source offsets, native raw digit bytes and actual
ordinary source-map ranges retained. Total55,214 actual native author
lexer/renderer calls +392 unchanged prior decimal lexer/planner calls,
1,764 lexical cases,168 author lexeme refusals,11,824 other controls,3,192
ordinary raw-hex refusals and3,192 ordinary projected-decimal validations.

## Arithmetic proof and exact original source target only

Independent actual arithmetic guard queries per width: integer iff exact
bound, widened BV iff width bound, accepted wrap equals exact wide (3
UNSAT); wrong quotient+1 SAT overflow witness. Separate actual exact integer
decimal digit repeated-subtraction invariant under `0<=v<10p`, `p>0`: nine
subtractions yield digit0..9, remainder0..p−1, exact value decomposition
(UNSAT invariant violation), eight iterations concrete SAT failure. Total14
queries/run,28 across both (20 UNSAT/8 SAT). Independent arithmetic lemma,
not machine-level refinement of arbitrary parser/renderer, no whole ISA
safety claim.

Only exact supported original factor17 and128 machine scope: explicit
`0x11` and `0x80` author projection actual native decimal bytes `17`/`128`
used as original two-function source literal. Ordinary independent actual
source admission and exact source map/canonical identity first. Then actual
**unchanged previous #1665 native decimal lexer executable** parses the
native projected decimal bytes and invokes unchanged existing native typed
plan to produce actual original machine code. This new hex module has no
direct target codegen export or route. Actual valid experimental author
`0x80000000` projects ordinary canonical decimal2147483648; unchanged prior
native decimal lexer accepts, unchanged existing signed imm32 factor planner
explicitly refuses: no target output and no cap raised. Exact factor17/128
×2 layouts ×2 call/tail strategies:8 original exact previous source/Core/
object machine bytes reproduced/run. Fresh unchanged independent original
supplied-machine checker and ELF binder source byte identical from #1665;
120 fresh original exact solver queries across runs,104 UNSAT/16 SAT domain,
prior proof/query bytes exact. Actual freshly projected ordinary source
native planner objects linked only after proof, complete RX text/hidden
helper/sole public outer/no relocs/NX stack checked before/after.32,768 actual
full RAX+callee-save/RSP ABI observations across two runs. All actual native
projection/output/arithmetic lemma/target proof/ABI receipts byte-identical
between runs,26,869 independent persisted checks. No benchmark, broader
ordinary syntax, generic numeric target or universal safety/performance claim.

Initial native author source rejected duplicate SSA name ASCII digit base
before machine output. Corrected identifier name only, then complete actual
runs. No old source/parser checks relaxed. Full raw actual lexical controls
and origin/projected source map receipts compact lossless deterministic gzip
under `control-compressed`, exact raw SHA/size + gzip SHA/size manifest;
independent re-read decompress exact. Actual two factor source projection
traces and all independent solver query bytes included. Raw native ABI rows
remain local hash-bound and reproducible. Reproduce at exact #1616 parent
checkout, original ordinary parser, Direct HIA, Z3 4.15.4, GNU ld, exact prior
#1665 actual output. Run `author_native.py`, `generate.py output
<prior-decimal-output>`, `lemma.py output`, `qualify.py output
<prior-decimal-output>`, repeat into `output-repeat`; `compress_controls.py
output/hex-controls.json control-compressed`, `readback.py <prior-output>`.
New destinations only. No ordinary syntax/admission/production changes.
DENY_ALL.
