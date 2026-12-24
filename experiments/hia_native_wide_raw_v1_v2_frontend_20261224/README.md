# Native bounded canonical HIA-asm.v1/v2 one-function raw frontend → two-word DAG descriptor

Exact independent Hepta #1616
`0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. Separate finite source-only
frontend for one exported pure primitive v8 straight-line function,
two u64 parameters, 1–8 wrapping add/sub/mul and bitwise and/or/xor,
return any prior SSA slot. Arbitrary existing ordinary ASCII
identifier production 1..128 for module/export/function/formals/
entry/block/SSA names. Exact canonical single-space and LF source
subset deliberately; v1 explicit block params, v2 explicit params or
`(*)` shorthand. Independent ordinary existing full parser remains
mandatory and unchanged, no general raw parser, ordinary admission,
default/owner/security/install/production or native B3 claim.
Existing #1707 exact lexical/pair equality bodies unchanged except
separate module/export label, other prior finite grammars/caps untouched.
Explicit separate8192 source byte cap and native identifier128/
operation8 caps; no general source permission.

Tag28 native raw DFA handles exact source tokens, dynamic lexical names,
six-way opcode trie, 1..8 operation loop and return any prior slot.
Native line-name state differentiates destination `ret:u64` from
literal `ret(...)` by full token prefix/length and next delimiter.
Native tag29 actual source name/opcode event recomputes accepted native
raw byte transition, emits complete start/exclusive-end raw spans for
dynamic name roles and actual opcode role. Native offset/length fields
are internal; original physical name bytes selected directly from
native event spans, not ordinary source-map roles. Host relays actual
raw bytes/state and native-selected role names. Header export/function,
entry/block and explicit parameter name equality directly checked by
unchanged native full-length no-hash pair-stream state. New tag30
ten-visible-slot sequential lexical lookup, explicit native requested
slot order/complete old #1707 pair state and lexical lengths;
unique match/define ordinal, unknown/duplicate/future/capacity and
incomplete/invalid controls. Actual scope table built from successful
native sequential definitions. Host pairs actual raw earlier names and
candidate per native request only; state/table caller-relayed and
unauthenticated, no source admission authority or arbitrary state
authentication. Raw parser lexical shape/name/role binding before
independent ordinary Core/source-map validation.

Tag31 native row pack receives actual native opcode and actual bound
one-based source-slot ordinals, validates prior SSA visibility, emits
row+1 (zero refusal). Native descriptor selector0/1 packs the exact
root #1705 native wide-DAG descriptor, validates active/unused rows,
return and op count. Low bits0..3 n,4..7 zero-based return; first
five 11-bit rows from bit8; high remaining three rows from bit0.
Row op1 add,2 sub,3 mul,4 and,5 or,6 xor | (lhs_zero_slot<<3) |
(rhs_zero_slot<<7). UINT64_MAX descriptor refusal, high zero valid.
No host ordinary serializer for actual descriptor input. Existing
independent ordinary map/checked Core positional serializer only
compares after actual native result. Actual unchanged #1705 native
wide planner metadata query0 accepts exact descriptor; no target code
words requested or executed in this source-only experiment.

Native frontend Core
`c45d5857c77f2d4cff6c28f73b22286fa5eb71a195bf87f37de8ea70dcc9361b`,
exact prior #1705 root actual report
`dbfa7234d28885f2966170927d6aa9cca8b8913e28e8b026a361ab98d4ac9ba7`.
Two actual independent deterministic runs:396,722 native scalar calls,
138 raw source inputs,96 complete ordinary-matching native descriptors
(48 each, every op count1..8 x six opcode classes, deterministic mixed
prior-slot graph, early return and arbitrary names incl full128 chars).
1,626 native lexical and scope lookup streams,6,778 exact raw pair
streams. 26 unsupported raw grammar refusals (12 independently
ordinary admitted outside narrow canonical LF/spacing/op-count
subset); 16 ordinary-invalid semantic header/symbol refusals
(export/function mismatch, entry/block mismatch, duplicate formal/
SSA, unknown/future/return, explicit param mismatch),34 malformed
raw tag/state/byte/cap/row/descriptor controls. All96 actual complete
native two-word descriptors accepted unchanged #1705 native metadata
query only. Source initial author block-to-function dispatch error
caught by unchanged verifier and corrected prior to native build;
independent persisted readback key typo corrected without changing
actual receipts.

13 UNSAT bounded scalar raw/event state, lookup visibility/duplicate
and all1..8 11-bit descriptor roundtrip/unused-zero arithmetic
obligations;3 SAT mutation controls. Not full emitted native parser
machine proof or authenticated byte history. 280,770 actual raw/
lexical/pair state step rows independently reconstructed,28,896
persisted identity checks including actual source/token event,
role lookup and exact ordinary Core descriptor. Report
`b55e3d9b0bbcca818203bdddb4a4b85c97cd80bf13751b7f1baf65d941624f48`,
raw trace
`fc30b0afbcbe21f3dd3afe6045f3dc3a907f0dbc9a0e8e073f483d02019e1f28`
byte-identical across runs. Full actual raw source/Core fixture bytes,
controls and original raw trace losslessly gzip/chunked, source-only
compact evidence. No target machine generation, actual target ABI
claim or physical host activity.

Reproduce author.py with exact #1707 stream.hepta; qualify.py fresh
output with exact #1705 actual native wide planner directory
(wide_dag.hepta, actual.json, planner.so), repeat output-repeat.
Run lemma.py, pack_traces.py, and readback.py with #1707 source.
Pinned ordinary Hepta #1616 and independent Z3 environment.
