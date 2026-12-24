# Actual HIA-native typed terminal merge planner

Finite opt-in native ownership increment for the exact terminal
compaction in #1814. Original #1702
5eeb378bf008d70921eef9cae3702146a9a755a6 and actual #1720-admitted
B3 b795b6c7… compile the explicit HIA planner source.
The planner itself discovers equivalent terminal representatives
and all edge target redirects in HIA, rather than receiving host
precomputed candidate labels. Original default compiler, author,
source contracts, limits and runtime authority are unchanged.

## Exact bounded frame

The explicit little-endian frame has 32-byte header (magic,
version1, block count 1–64, edge count 0–128), followed by
320-byte block rows and 176-byte edge rows. Host framing starts
from independently verified Core; function/block numeric names,
parameter SSA IDs/types, op and first opcode/arity/output/attrs/
literal/effect fields, terminator and return/condition identity,
and exact canonical body SHA256 bind the original record.
No host representative/eligibility field is supplied.

Block row offsets:

- 0 function; 8 block label; 16 entry; 24 parameter count;
  32–47 parameter type bytes; 48–175 ordered parameter IDs.
- 176 op count; 184 exact first opcode ID (sorted original Core
  opcode catalog); 192 first arg count; 200 first result count;
  208 first single-result ID; 216 its type; 224 first const literal.
- 232 terminator kind; 240 return count (0/1); 248 single return ID;
  256 first attr count; 264 operation effect mask; 272–303 exact
  canonical full body/term/parameters/function-effects SHA256;
  304 branch condition ID; 312 single return type.

Edge row offsets 0 source/8 target block index, 16 arm
(jump/then/else), 24 arg count, 32–47 arg types, 48–175 ordered IDs.
HIA checks bounds, exact framing, distinct block IDs per function,
one entry per function, parameter type/padding/ID shape, target
function/type vector, no entry-target edge, and complete unique
terminator arm inventory. Full source-side SSA typing/body
correspondence belongs to the independent verified-Core framing,
not a general native source verifier or arbitrary untrusted
body-hash authority.

Native classifies only nonentry single-u64 pure returns:
zero ops and return exact typed parameter slot, or precisely one
effect-free const u64 with 0 inputs/1 output/value attr and ret
of that result. No effects, memory accesses, checked/trapping
ops, calls, entries, other return types or nonterminals may be
merged. Equality uses function, exact ordered parameter type
vector, return class and exact full u64 literal/parameter slot;
not body hash nor host labels. Earliest equivalent representative
is found in HIA; output contains a map row for every original
block and every edge record copied byte-exact except target
ordinal. Original operations, bodies, parameter and edge vectors
remain untouched in the host materializer/readback.

Only validated bounded frames and sufficient output/map workspace
are executed. Original 1 MiB observer input/output cap retained;
explicit planner scope has 64 blocks,128 edges and 512-byte map
workspace. Invalid framing and short capacity refuse before any
output/map write. Eight independent libz3 QF_LIA/QF_BV UNSAT
lemmas plus effect-sequence induction prove frame/address bounds,
exact alpha-equivalent u64 returns, and redirect preservation;
not whole-language proof.

## Actual native evidence

The first authored planner was actually refused by original B3
with INVALID15, 17 incoming block parameters above original cap16,
output unchanged. First source/owner/receipt/diagnosis retained.
Correction splits exact validator operation/terminator fields into
separate HIA helpers, all checks retained and maximum block arity
13. No widening.

Corrected actual HIA source 46ce5bed… has 8 functions/194 blocks/
780 operations. Original admitted B3 actually generated the
native planner image 12dedac2b6b36e7bd5d591a2ce913e9ed9b07baf5fc24e072655c01541728d48.

* Exact #1802 original overcap f112/f113 verified Core graph:
  44 blocks,50 edges. Actual HIA planner discovered all 12 exact
  #1814 redirects, 9 in f112 and 3 in f113, no host candidate map
  supplied. Actual raw frame SHA143c8829… and actual output
  plan 9,184 bytes SHA6c120ef0… retained. Independent host
  native-map-only materialization reproduced the exact #1814
  compact source SHA47051c9e… byte-for-byte and reverified
  Core. No duplicate full compact source copy is needed here.
* 44 finite frame cases /88 actual VM and fresh native calls,
  independently exact full output/workspace/status. Nine
  admittances include actual graph and 8 diverse verified Core
  subjects; 31 malformed and 4 capacity transactional refusals.
* Diversity includes different parameter slots/types, full u64
  constants, cross-function/entry no-merge, effectful stores and
  checked/user traps, param-vs-const no-merge, 64-block/126-edge
  boundary, 64-block/63-edge graph with 29 merged terminals.
  176 before/after independent VM semantic calls agree exact
  return/trap and mutable-root bytes.
* Actual original 180+3 qualification owner PASS with ECHILD
  cleanup. No performance measurement or candidate matching cold.
  Actual native image and raw frame/plan retained.

## Remaining source/author ownership

Native owns only bounded terminal equivalence discovery/map/edge
output in this explicit typed frame. Host still parses and verifies
canonical Core, frames exact typed records and body hashes, and
materializes/reverifies the resulting CFG/source. The original
generator has not been replaced. No default, installed runtime,
security admission or full HIA source-author closure claimed.
DENY_ALL unchanged.

Reproduce with exact original #1702 checkout and #1720 actual cold
report/B3 image, #1802 original composed source artifact,
#1814 compact source artifact, and exact #1794 prior actual native
observation helper qualify_lookup.py (SHA pinned). Run
prove_terminal.py, author_terminal.py --root/--output fresh, then
qualify_terminal.py with root/compiler/cold/generated/overcap/
compact/native-helper/output, all exact paths. Original caps remain.
