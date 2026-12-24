# Explicit bounded HIA-native packed identifier lexer and symbol binder

Exact independent #1616 parent `0af7a975d998181bc655f9894766007a959dafed`,
tree `66bc07ab69ce3603e3169a3a990239963f96ae95`. Ordinary existing
identifier grammar `[A-Za-z_][A-Za-z_0-9]{0,127}` is unchanged.
Separate native subset length1..7 ASCII, with actual native lexical
acceptance and exact packed identity, then finite sequential definition/
resolution and typed record/body construction. No general source
parser/identifier grammar broadening, mapper, default admission,
owner/security/installed/production/native B3 claim. #1696 full
finite source-map experiment remains untouched.

Native tag17 `symbol_start/step/finish` directly checks ASCII and
lexical position on every raw byte. Packed state uses marker bit63,
actual three-bit length56..58, 49-bit base128 payload, other bits
reserved zero. Validates every active lexical char, leading char
vs continuation, inactive padding, marker, reserved bits, length cap.
Empty marker is start only; zero refusal. Actual accepted/invalid
packed-state shape is independent of ordinary parser. Native tag18
`bind_action(mode,count,p0..p4,candidate)` checks entire visible
scope prefix1..5 (0 for empty, inactive slots zero), every packed
symbol valid/nonempty, pairwise active distinct; mode0 defines next
ordinal iff fresh and capacity, mode1 resolves exact equality to visible
ordinal1..5. Unknown/future/duplicate or invalid scope refuses zero.
Caller relays scalar table and native ordinals, not an owner or source
admission authority. Native tag19 typed record pack from actual source
op kind and native dest/arg ordinal, including return and missing
fields; tag20 ordered 3/4 body records -> packed body. Original unchanged
#1650 native source parser/planner independently checks exact supported
whole positional Core descriptor before actual machine output.

Actual pure HIA source 22 functions/69 blocks/1,066 operations, Core
SHA256 `a71e560ff1e3b758a67500a055c0938408c37203509d0e03252b96f7f0cab268`.
Author initially had two duplicate local SSA names; unchanged ordinary
verifier refused both before native build, corrected names only.
Entire prior #1650 parser/machine planner source bodies unchanged
except experimental module/export label. Existing unchanged ordinary
source validation supplies exact raw source map slices for lexical names
and source Core schema/metadata/op kinds (not general raw source parsing
by new binder). Actual HIA computes all lexical symbols, equality,
definition/visible use ordinals, target-independent typed records/body
words, and actual native machine bytes; host simply relays actual
source bytes/roles and results; existing independent ordinary positional
Core serializer compares all native body words; exact prior #1665
native width decimal lexer directly validates actual raw factor bytes.
No host name equality or target instruction selection on actual binding
path.

Two complete deterministic actual runs, 7,472 native lexical/binder/
source-plan calls +156 exact prior native decimal calls. 1,050 actual
lexical probes (every leading and continuation byte0..255 plus exact
length, boundary and UTF8 examples), 804 lexical refusals (8 are
independently ordinary-admitted beyond this native subset), 168 actual
scope controls (88 refused), 104 explicit malformed tag/state/byte/
scope/record/body refusals. Six ordinary-admitted unsupported sources:
swapped call args and wrong return produce actual different native
typed body words and existing planner refuses; ordinary-admitted
eight-character variable name refuses bounded lexer. Six additional
ordinary-invalid duplicate/unknown/future source controls where native
scope operation refuses the actual raw symptom. These are finite scope
checks, not new general source acceptance.

16 actual source variants (12 distinct renamed Core identities and
four original), four variants/factor17/128/run: original, short,
mixed underscore/digit/case, exact seven-character names, reused
names across separate scopes. Actual raw source name positions retained.
Explicit independent alpha comparison renames all formal/block/SSA
definitions and uses positionally in full independently admitted
canonical Core, preserving all other fields, exactly matches original.
Actual native binder output exact original positional body descriptor,
actual original machine objects byte exact. Renamed source/Core SHA
retained distinct; projected original Core is explicit machine-proof
subject **not** renamed source identity. No hidden alpha substitution
or generic alpha equivalence claim.

Independent Z3 7 UNSAT arithmetic obligations (base128 injective append,
bounded payload, unique visible scope match, lookup/definition bounds,
record roundtrip),3 SAT mutations (wrong base64, inactive zero lookup,
duplicate active scope). Not whole emitted binder-machine proof.
64 actual finite source/layout objects with same prior complete machine
bytes; 480 fresh unchanged independent supplied-machine queries
(416 UNSAT,64 SAT domains) on explicit projected original subject after
independent alpha check. 131,072 full RAX/six callee-save/RSP actual ABI
calls, correct exact loaded RX bytes before/after. 3,189 persisted
readback checks. Exact repeat generate
`94fec7fb7073b6169f791f9977ed09f36240b47be37be57e8e25224946a9579f`,
qualification
`174e721a11ea4eb007b7366b6eac2910bcdbda22b91ad42717628078bcb10485`.
Compact losslessly compressed raw controls, actual per-source binding
trace and distinct original/projected Core/source bytes, canonical SMT
bodies deduplicated to original eight exact proof subjects. No physical
host activity.

Reproduce author_symbols.py with exact #1650 source_desc.hepta;
generate.py fresh output with exact #1654/#1650/#1665 actual results;
qualify.py exact #1654 proof receipts, repeat output-repeat. Run
symbol_lemma.py, compress_controls.py, readback.py with #1654/#1650
result paths. Pinned #1616 ordinary Hepta and original independent Z3.
