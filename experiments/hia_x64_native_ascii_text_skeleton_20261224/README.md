# Pure HIA native exact ASCII textual source skeleton → packed typed Core → machine bytes

Exact independent #1616 parent `0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`. Follows #1650 actual native finite
packed typed source-description parser and #1647 native recipe/layout planner.
This separate finite textual lane accepts the exact original `internal.hepta`
ASCII source skeleton and bounded decimal literal, end-to-end actual HIA
native text transition → HIA packed typed source parser → HIA-native layout
and recipe → direct HIA-produced machine bytes. Host supplies actual raw
source bytes (not parsed factor, packed source descriptor, machine recipe,
register assignments or offsets), relays native returned scalar state, and
queries final machine metadata/words. Existing ordinary Core source admission
and external unchanged supplied-machine semantics validation **remain
mandatory**, including precise canonical source identity. No generic HIA
text parser, source-grammar change, owner/loan/effect/admission/default,
installation, production, B3 or physical qualification claim.

Parser is deliberately a finite exact byte DFA, not a general frontend:
186 original literal prefix bytes, then one canonical decimal factor in
0..2147483647, then exactly300 original suffix bytes (including delimiter
`}` and trailing newline). No alternate whitespace, CRLF, comments,
renamed module or SSA, altered type/opcode/call graph, non-ASCII, extra
trailing or missing final byte; no plus/minus, leading zero except `0`,
fraction, quotes, hex or over-cap decimal. The original `internal.hepta` is
488 bytes with literal17. The only supported source variation is bounded
canonical decimal factor. `author.py` authors the pure HIA source table of
exact immutable ASCII positions and explicit DFA/decimal transitions, never
writes target machine bytes. The generated HIA source `text_skeleton.hepta`
contains inherited #1650 native packed source parser, #1647 planner and
encoder bodies byte-identical apart from module name and new three exports.
Native HIA source is18 functions/72 blocks/2825 operations; canonical Core
SHA256 `c826304b3e79db1351c02d703e563e4671dbc824f2dc858545c01ffb6714ed59`.
Actual native parser/encoder built by existing ordinary Direct HIA. Exact
fixed ASCII lookup table positions independently compared against every
original skeleton byte (485 table positions, delimiter separately parsed).

## Scalar relay protocol (explicitly no trusted admission state)

`text_start(tag=7)` returns scalar initial state1, any other tag zero. Each
`text_step(tag=7,state,byte)` checks the byte and current position, returns
actual next packed scalar state or zero refusal. Low16 bits are progress
code; high factor bits hold parsed decimal value scaled by 65536, bounded
before returning. Prefix1..186; decimal187..197 state code (zero to ten
digits); suffix257..555; final556. Decimal first zero rule and nonzero
leading-digit rule, ten-digit limit and exact numerical cap; delimiter
accepted only after at least one canonical digit. ASCII `}` consumed at
transition; every suffix byte matched. No extra step accepted after terminal
position. `text_finish(tag=7,state,query)` only checks terminal state shape
and then pure HIA extracts decimal factor from state by actual bit tests,
invokes unchanged `native_source_plan` using the recognized exact typed
source skeleton fields (no host packed descriptor inputs). Actual subsequent
native planner computes all selected native code/layout/relative targets.
Query remains strategy, layout and selector per #1650. Return zero for
invalid terminal/tag/query. Host does not choose source factor or instruction
records; host only relays actual returned scalar state from start to finish.

Scalar state is **unauthenticated ordinary data held by the caller**, not
proof of text custody if invoked out of this actual recorded chain. This
finite advisory parser does not add any trust or execution authority. Actual
publication path here independently verifies ordinary checked source/Core,
feeds every raw source byte without skipping/replacing state, binds exact
source and native output object, re-verifies unchanged supplied-machine
proof before any target execution. No claim forged state is prevented by
this stateless pure scalar API. General source parsing and integrity/owner
admission not changed.

## Actual independent byte controls and machine target qualification

Two full independent actual local runs. Each has38 native start,14,435
native step and962 native finish calls,15,435 total; exhaustive actual
single-bit substitution of each of the486 fixed source bytes from its
*real reachable original prefix state* (3888 actual refusals), extra
decimal-invalid bytes, wrong tags/invalid state/terminal/query yielding3949
fixed/state refusal observations. Twenty actual full unsupported source
streams per run (leading/additional whitespace, CRLF, extra/missing newline,
module and SSA rename, comment, changed call, width, invalid numeric forms,
overflow, non-ASCII, whitespace at literal); actual ordinary-Core admission
result separately recorded. Many ordinary source alternatives are valid
in original frontend and intentionally refuse this exact narrower DFA.
No target emission for unsupported text. Each parse uses native returned
state; raw actual byte traces included and independently checked for exact
source bytes and contiguous native state transitions. Twelve valid actual
complete source variants/run (decimal boundaries, signed positive maximum
and seeded random), 48 machine-layout/strategy comparisons; all machine
output compared with previous actual packed native parser **only as oracle**.
No host substituted target creation; extra factor variants not executed.

All eight original exact source/layout/strategy subjects factor17/128,
forward/backward and normal/tail, actual new textual HIA-native emitted
machine words/metadata and **full ELF bytes** exactly reproduce previous
#1650 original source identities. Unchanged external original finite
supplied-object proof source from #1641/#1644 via #1650 byte-identical;
actual fresh 60 proof executed queries/run, identical prior source/machine
proof results and query bytes (104 UNSAT/16 SAT domain across both runs).
Four/tail original source-body semantic, typed call/return and private
stack/relative target invariants preserved. Only proof-checked original
actual new textual HIA machine output linked; exact complete loaded RX text,
sole outer export/hidden helper, no reloc/extra text/RWX, NX stack.
Fresh full RAX plus6 callee-save and RSP canaries on 16,384 actual calls/run,
total32,768 full ABI. Actual complete repeated native output/proof and raw
ABI rows byte-identical. Total30,870 native scalar queries,7,898 fixed/state
native refusal observations,+40 complete unsupported streams,120 fresh
unchanged external proof queries,331 independent persisted identity checks.
No new performance, general text parser or whole-language proof claim.

Raw actual byte controls split reversibly (`control-chunks/manifest.json`)
into eight negative chunks + other full controls; reconstructed original
byte-controls.json matches exact canonical bytes/hash. Original factor17
and factor128 raw actual input/state traces included (same trace shared by
layout/strategy), all first-run fresh SMT queries retained, exact actual
binary/ABI receipts reproducible from source/control fixture. Reproduce
with exact #1616 checkout, unchanged ordinary source admission, pinned Z3
4.15.4, prior #1650 actual source/output custody, GNU ld. `author.py
<prior-source-desc.hepta>` regenerates exact source; `generate.py output
<prior-output>`, `qualify.py output <prior-output>`, repeat into
`output-repeat`, `split_controls.py output/byte-controls.json control-chunks`,
then `readback.py <prior-output>` verifies all. No default/production install
or ownership change. DENY_ALL.
