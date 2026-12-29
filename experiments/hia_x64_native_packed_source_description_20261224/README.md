# Pure HIA native packed typed source-description → actual x64 machine output

Exact independent #1616 parent `0af7a975d998181bc655f9894766007a959dafed`, tree
`66bc07ab69ce3603e3169a3a990239963f96ae95`, following #1647 finite wholly HIA
native descriptor/recipe/layout planner. The prior native planner accepted a
host already selected factor/layout/strategy. This separate step actually
**parses a bounded packed typed source description in HIA itself**, checks
source shape/typed positional SSA dataflow and then calls the unchanged
HIA-native recipe/layout and machine-byte planner. Host still performs
ordinary existing Core source admission and serializes checked Core source
fields, not machine opcodes/registers/offsets or target recipe. This is **not**
a general textual HIA source parser, arbitrary Core admission, new default
compiler, owner/loan/install/security route, B3 or production qualification.
No physical host activity.

## Explicit six-u64 source packet/query

`native_source_plan(magic,header,helper,outer,factor,query)` pure scalar HIA
export. Magic little-endian `HSPW0001`. Header low56 bits exactly: Core
schema version (4 bits), function count/helper params/outer params/helper
returns/outer returns (2 bits each), both function effect counts (3 each),
export role mask (2), helper/outer block counts (2 each), helper/outer
operation counts (3 each), then 12 source type codes (2 bits each): five
parameter types, two return types, five result types. Codes u8=0, u32=1,
u64=2, other=3. High eight header bits must be zero; host codec sets a
reserved overflow bit for any source field not representable in its packed
width, rather than silently saturating to an accepted count. Native parser
checks exact fieldwise expected types/arity/counts/effects/export boundary.

Both function body words are four 16-bit source records. Record low nibble
semantic opcode (const=1, wrap mul=2, wrap add=3, ret=4, call hidden
helper=5; other opcode refuses), followed by destination SSA slot nibble and
arg0/arg1 slot nibbles. Slot IDs are positional checked-source parameters and
preceding operation results, 15 absent sentinel. Helper records exactly
const factor, multiply, add, return; outer exactly call helper with source
arguments, call helper with preceding result and n, return second, fourth
record unused zero. No unchecked body bits. Factor is the actual checked
Core literal word, bounded signed positive imm32 inclusive zero through
2147483647. Query low8 selector, bit8 layout order, bit9 strategy (two-CALL
or proper tail), high bits refuse. Native source field parsing uses pure HIA
`field_eq` bit masks, separate `parse_header`/`parse_helper`/`parse_outer`
checks; no native planner invoked until all fields valid. Each field of the
finite positional source representation independently checked, reserved
bits refuse. Exact original factor17 example packed source words:

```
magic  3130303057505348
header 00aaaaaa4d6017a8
helper f4f413432032ff21
outer  0000f4f423451035
factor 0000000000000011
```

Host `source_words` serializes actual admitted Core opcode/type/arity and
semantic argument slot fields, no target plan fields. Unrepresentable
outside-wire source shapes explicitly refuse or set reserved bit before
native check. Native this finite parse is name-independent positional
shape: actual valid renamed first/second SSA source maps identical
representation but distinct canonical Core/source identity, recorded as
separate control, not relabeled original source or executed as it. This is
not general source syntax/semantic verification; external ordinary admission
and independent supplied-machine checker remain mandatory.

Native inherited planner and tag4 encoder source bodies exactly unchanged
from #1647, except module name/export, private native_plan called only by
new parser. Source parser canonical Core
`e731842b2e5c99f84a3e4c54ea7fae71da9298a9c49a9c6766bceb4201d22274`, actual
built using ordinary Direct HIA and executed. Native query returns exact
prior planner metadata+1 or actual instruction word; zero refusal. Host uses
native actual layout and code words for existing ELF packaging only.

## Actual native controls, independent proof and target execution

Two full independent local runs, 64 actual admitted source descriptions
per run × factors (16 edge/random values) and both orders/strategies. Every
actual native parser/planner code word and metadata compared against actual
prior native HIA planner only as differential control. No target execution
of extra factors. 525 native invalid queries/run: each individual bit of
all four source words (magic, header, helper, outer) toggled independently at
both code and metadata queries (512 actual refusals), plus out-of-range
literal and invalid selector/query high-bit controls. Seven genuinely
ordinary Core-admitted but incompatible source inputs serialized and natively
refused: changed call dataflow, helper arithmetic, wrong returned result,
changed export visibility, extra outer or helper parameter, out-of-range
literal. No target bytes published for negative source. Detected prequalification
host saturation overflow ambiguity and explicitly set reserved overflow bit;
added actual extra outer/helper parameter negative controls. No claim prior
codec actual bypass, no prior target execution. Initial generated exact
positive machine output unchanged. No source checker or native parser rules
relaxed.

Eight exact source/layout/strategy artifacts (factor17/128, normal two-CALL
and proper tail, both orders) reproduced by actual native packed source parse
and native layout all machine words, metadata and complete prior object
bytes from #1647. Two complete actual final runs:3,562 native scalar queries,
1,064 real invalid source/query refusals,8 exact actual original native
objects per run. Actual unchanged external supplied-machine semantic proof
implementations and ELF binder copied byte-identically from #1647; all prior
canonical source/object subjects and all original proof result/query bytes
reproduced through **fresh solver execution** (120 total original queries,
104 UNSAT/16 SAT domains). Existing negative proof controls and all old
profile refusals remain immutable; no general executable verifier authority.
Actual freshly parsed-source native output freshly linked and mapped RX
(no relocations/imports, hidden helper, sole public outer, no RWX, NX stack),
32,768 actual full RAX/six callee-save/RSP canary checks across both runs
using same independent integer oracle. Complete fresh output/proof/raw ABI
records byte-identical and 302 persisted independent hash/identity checks.
No new benchmark or prior physical evidence claim, exact machine identity
preserved only finite experiments. No whole language/ISA/OS safety claim.

Reproduce at exact #1616 parent with ordinary existing Direct HIA,
Z3 4.15.4 and GNU ld. Supply exact #1647 generated/qualified output as
`<prior>`. Run `generate.py output-final <prior>`, `qualify.py output-final
<prior>`, repeat into `output-repeat`; `readback.py <prior>` verifies both
and the preserved initial prequalification output (`output`). All output
destinations new. Actual native source-packet stage remains pure scalar,
no buffers/owner/loans. Full canonical HIA text parser and general Core
source-to-machine ownership remain outside this intentionally bounded packed
source description. DENY_ALL.
