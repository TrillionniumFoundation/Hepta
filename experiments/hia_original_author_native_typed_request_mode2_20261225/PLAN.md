# Stage D mode2: original compiler typed expression request projection

Source-only feasibility. No native compilation or execution or W62 changes.
Fixed original author only. Mode1 #2294 actual route vectors and mode0 #2295
actual all126 native signatures are prerequisites, not generated expectations.
The old HIAEXP01 semantic kernel including existing v2 image and HIARET02
adaptation stays byte-exact. Original AST witnesses, default, lazy residual
control, Agent/security/runtime, public APIs and original verifier unchanged.

## Wire
16Q LE header: HIAEXI01, version1, mode2, original function slot, statement
row, descriptor ordinal, parser-request bytes, parser-result bytes,
source-slice start and length, route bytes192, table bytes28288,
returned child count, child bytes (=24*n), two zeros.
Payload: original actual parser request; native parser result; exact original
source slice; actual mode1 route bytes; actual W65 table bytes; actual
returned typed rows (descriptor ordinal, one-based SSA slot, type code).
No host kind/operator/callee spelling/signature/flags or old expected frame.
Mechanical count only. Worst input175658 under original1MiB, output456
exact, output capacities456..1MiB, workspace16..64 untouched, disjoint
immutable input vs writable output/workspace throughout. Detached old visits
lack actual per-event Builder serial; not fabricated. Native slot1..2048,
actual max1437. Future live must bind actual serial and ownership.
Repeated SSA alias allowed (64 actual events), distinct descriptor rows.

## Native source-only design (not yet implemented)
Reuse exact accepted W64 parser geometry/tree/path/token helpers; change
only mode header/extent. Bound all lengths before offsets; validate full
original tree, mixed ordinals, root/path, depth, spans, references/padding.
Selected descriptor kind BinOp, Compare, Call only; reject callee-only Name
and all residual kinds. Recompute mode1 exact native route fields against
same validated descriptor, compare ALL supplied 192B incl unused slots.
Validate actual returned child rows in supplied order against native vector:
distinct child ordinals, same count, slot range, type vocabulary; SSA alias
allowed. All reads bounded and validate prior to any write.

Validate mode0 exact full table header/count/stride/reserved and 126 rows.
Every row ordinal1..126; ASCII identifier name1..64 and zero padding;
arity0..16, return/formal types1..16, formal zero tail. Native uniqueness
using bounded pairwise comparison, no workspace writes. Native match actual
callee lexical leaf bytes after original token validation, no host spelling.
Exactly one formal row yields native slot and signature; no match only exact
seven original builtin names (byte, choose, fill_range, length, load_word,
store, store_word), absent signature all zeros. Unknown/duplicate/builtin-shadow
table input refuses. External raw source, table and image identity checked
separately; do not claim native cryptographic authentication or independently
reparsing raw upstream lexer/parser. Native full table structure checked each
packet despite exact external pin. Full table pairwise bounded; no wall speed
claim, actual timing not declared until real run.

Map only native parser kinds/subtypes: Bin(3,6/7/8/9/10/11/19/20) -> old kind1,
selector1..8; Compare(4,15/16/12/17/13/18) -> old kind2 selector1..6,
flags1; Call(6) -> kind3 selector0 flags0, actual name and native formal match.
No semantic cast/optimization decisions. Materialize old HIAEXP01 392B layout
9Q header +64 raw padded name +16 actual type Q +16 formal type Q.
Output64B header [magic,ver,slot,stmt,descriptor,target_slot_or_zero,392,0]
plus exact old392B. Complete dry validation before first write; commit456
only, tail and workspace unchanged. Host independent output decoder only.
No host-selected output or fallback. Compare prior original frame/target
AFTER actual native projection only. Old semantic kernel runs new actual
frame, returns exact184B old receipt. Structurally valid type or arity with
semantic incompatibility remains old kernel's refusal, not a misleading
new structural refusal. Actual authenticated original formal arity matches;
synthetic semantic refusal probes separate. Native slot maps mechanically
to existing f(slot-1) without host-selected AST callee lookup.

## Authentic corpus and detached proof
Exact retained W64 mode1 actual, fresh native parser/lexer/header/source,
W65 actual complete native table. Original W64 frozen visit ledger contains
actual child return slots/types and old independent actual frame/receipt.
Join by zero-based visit id, old native semantic postorder index, native
parser root and descriptor, native actual route child vectors and actual
child visit result refs. Selected input contains only native raw request,
result, route, actual native signature table, raw source and actual typed
child rows; old expected frame and receipt separate. All4068 selected:
884 Bin,1105 Compare,2079 Call,1772 formal,307 builtin; 124 used signatures,
two uncalled compile/guard_failure. 9969 child rows, max name21, max slot1437,
64 SSA aliases. Original parser2782 roots/15575 nodes and no extra2079
callee-only Name or86 other unvisited descriptors. Actual proposed packet
max41341B, sum128601226B; stream packet, retain exact raw hash and
reconstructible input coordinates from immutable actual provenance, not
duplicate table bytes4068 times. Prereg counts in SOURCE-ONLY-PREREG.json.

Before actual: exact source-only native implementation and concrete frozen
control packets reviewed, then two historical admitted B3 development builds;
not matching-current cold. All4068 native456B projected output and previous
unchanged semantic184B receipt exact, independent old frame witness ONLY
after selected result. All original full input/output/workspace guards and
tail retained. No generated program execution. No old default or runtime
change. No live claim from detached replay; later separate live proof requires
actual pre-recursion routing, current child typed results and Builder serial,
actual mode0 table, exact original final graph/Core and lazy effects.

Control prereg labels in CONTROLS-PROPOSED.json; concrete synthetic packets,
source-only proof and control expected results to freeze pre-actual.
Malformed inputs refuse with no write. Semantic refusal via old image
separate. Prior accepted original source W64/W65 exact and unchanged.
