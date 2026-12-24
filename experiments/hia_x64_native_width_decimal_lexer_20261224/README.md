# Pure HIA native width-aware canonical unsigned decimal literal lexer

Exact independent #1616 parent `0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. Separate finite lexical numeric
experiment after #1660 token grammar; no existing grammar, ordinary source
admission, default, ownership/effect/security/install, production or physical
activity. No B3 or general compiler backend claim. Ordinary current HIA v1
constant attributes use strict JSON, and v2 typed short constants admit
`-?[0-9]+` (plus true/false/null not this unsigned integer scope). **Hex
spelling is not admitted by ordinary v1/v2 here**: actual `0x1`, `0XFF`,
`0xFFFFFFFFFFFFFFFF` rejected in both forms for all u8/u32/u64 widths (18
ordinary actual checks/run), native lexer rejects x/X at literal offset1.
Binary `0b`, signs, fractions, exponents, underscores, leading zeros, empty,
non-ASCII/whitespace are outside this canonical unsigned decimal lexical
profile. Ordinary `-0` and v1 JSON surrounding whitespace can independently
be valid; native narrow lexer refuses these, not an ordinary grammar change.

## Actual pure HIA width-aware lexical state

New `numeric_lexer.hepta` pure HIA source,24 functions/67 blocks/937 ops,
canonical Core SHA256 `55b298d15144ce768e9e3d07aac56969b73cf96b2905a45756e27030bc5598bc`,
actual built by existing ordinary Direct native x64 HIA and run locally. It
contains the exact inherited #1650 packed typed source parser/#1647 recipe
and instruction encoder bodies unchanged except module/export line.
`literal_start(tag=9,width=8/32/64)` returns metadata `width*256+1` (zero
consumed digits). Full u64 value requires separate scalar accumulator;
caller relays both returned scalars. `literal_step(tag,meta,acc,byte,
selector=0 or1)` evaluates a pure transition: selector0 returns new metadata
(`width*256+count+1`), selector1 returns new accumulated value, both queried
with the identical previous returned pair. Zero metadata means refusal;
zero value is legal only if metadata accepted. `literal_finish` requires
canonical nonempty count and valid width/value state; same selectors.
No hidden state or source admission authority. Metadata includes actual
consumed digit count, checked against literal byte offset; malformed
width/tag/meta/count/value/selector and non-digit bytes refuse. Canonical
single zero only; further digits after zero refuse. Bounds u8/u32/u64
exactly255/4294967295/18446744073709551615. Width-specific pre-multiply guard
`acc < floor(max/10)` or `acc == floor(max/10) && digit <= max%10` before
actual wrapping multiply10/add; count cap3/10/20 and independent canonical
magnitude bounds. No integer overflow permitted. Actual width max accepted,
max+1 refused at literal offset2/9/19 respectively. Full U64 exact value,
not floating-point representation. Hex prefixes explicitly refuse rather
than introduce alternate ordinary syntax.

Host creates independent ordinary v1/v2 constant-return source probes and
records exact literal raw byte start/end and ordinary returned source map
attribute extent; native lexer consumes only raw literal bytes, actual
relative digit/refusal offset preserved, absolute byte offset derived from
actual raw source. Ordinary admission checked for each native canonical
accepted number. No machine code generated for these general width probes;
user goal here is finite lexical numeric source boundary, not a new constant
backend. Actual native independent integer lexical model compares every case.

## Actual controls and independent arithmetic lemma

Per actual run554 lexical cases: exhaustive 256 canonical u8 literals,97
u32 and117 u64 edge/seeded-random canonical accepted cases,84 malformed/
overflow refusals; 1,108 corresponding actual ordinary v1 and v2 independent
source probes. Actual 2,977 other native refusal controls (all 246 nondigit
bytes in two reachable initial/one-digit states ×3 widths ×2 selectors,
2,952 calls, +25 invalid meta/acc/width/tag/selector/finish controls). Eight
native unchanged exact typed-planner scope refusals (u8 and u32 generic values,
U64 max and signed-imm32+1). No target output on these controls. All actual
native state/byte transitions and source-map offsets retained. Two actual
complete independently repeated runs:23,340 native calls,1,108 lexical
cases total,2,216 ordinary source form probes,168 lexical refusals,5,954
other native refusal observations,16 exact existing planner refusals.

Separate actual independent SMT arithmetic lemma, not machine refinement of
the lexical parser: for each width, integer guard iff exact arithmetic bound
(UNSAT), 68-bit widened BV arithmetic guard equivalence (UNSAT), admitted
wrapped result equals wide result/no carry-out (UNSAT), wrong remainder+1
concrete overflow counterexample (SAT). 12 actual solver queries/run,24
across repeats,18 UNSAT/6 SAT. Actual source implementation's pre-multiply
branch is explicit; lemma plus actual lexical controls, not general backend
or whole ISA proof.

## Only exact existing original factor source machine output

Actual original `internal.hepta` exact factor17/128 two-function sources
independently ordinary Core-admitted with exact actual source-map literal
span; host feeds only those raw decimal bytes, relays native metadata/value
returned through literal_finish, then `literal_plan(tag,meta,acc,query)`
natively checks width64, valid complete canonical value and unchanged
existing signed imm32 factor limit<=2147483647, calls unchanged #1650 native
packed typed source grammar and planner with actual parsed factor. Native
lex valid U64 max and signed imm32+1 intentionally refused at machine plan
rather than widening any existing gate. Only eight exact already supported
factor17/128 × forward/backward × normal/tail target objects/run, no general
u8/u32/u64 numeric source target path. Actual machine words and complete
ELF bytes identical prior #1650 object identities. The original external
supplied-machine checker and ELF binder unchanged byte-identical and run
fresh on these actual outputs (60 original exact queries/run,120 total,
104 UNSAT/16 SAT domains, exact previous proof and query bytes). Actual
fresh link/no external relocs, hidden helper and public outer, RX/NX and
complete loaded text checked before/after, full RAX plus6 callee-save and
RSP canary on16,384 real native calls/run,32,768 total. All actual repeated
native lexical controls, outputs, independent lemma, source/machine proof
and raw ABI byte-identical. 12,852 independent persisted identity checks.
No universal language/ISA safety or performance assertion.

Reproduce with exact #1616 parent ordinary source admission, Direct HIA,
Z3 4.15.4, GNU ld, exact #1650 source/actual output custody. `author.py
<prior-source-desc.hepta>` generates pure HIA lexical author source only;
`generate.py output <prior-output>`; `lemma.py output`; `qualify.py output
<prior-output>`; repeat into `output-repeat`; `split_controls.py
output/numeric-controls.json control-chunks`, `readback.py <prior-output>`.
New destination directories. Complete actual raw lexical controls split
reversibly with exact canonical byte hash; exact original factor traces and
all original fresh proof/guard queries included. Raw ABI local artifacts
hash-bound and reproducible. No general hex syntax, default, ownership or
production activation. DENY_ALL.
