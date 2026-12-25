# Prospective HIA author-only SSA/block layout planner (HIALAY01)

Source-only audit, not compiled or executed. Wave19 original
tools/generate_hia_selfhost.py SHA256
17473729914cbfce4a1776c533c3f5dbcd773a361685d8bc79d78cf5c62e95e4
(Builder definition starts line1867). No Agent, dispatch, execution, optimizer
replacement, admission/authorization or registry/default modification.

## Exact observed source behavior
* value(t): creates ('v'+decimal pre-serial,t), increments serial by one, no
  type lookup in original. Each Builder starts serial0, fresh per author
  function; initial args allocate in AST argument order, params append.
* param(v): pure name/type projection, does not allocate/change serial. It
  appears during initial params, operation output, fresh params and final
  function signature. Resource types and scalars are not distinguished here.
* fresh(env): traverses env.items() in insertion order. Each key gets a new
  value with the old type, including resource types and duplicate *old value*
  aliases. Fresh identity allocation uses global per-function serial; block ID
  is 'b'+decimal len(blocks), appends exactly one block after ordered parameter
  construction. Empty env still appends a block, does not advance serial.
  Existing env remains untouched; no sorting, deduplication by value/type or
  liveness choice. New environment retains keys/positions.
* jump(b,env,keys): writes current block's term with actual target b['id'] and
  args env[k][0] in supplied keys order, potentially reordered, subset,
  repeated keys or repeated old values. No serial/block increment, no branch
  choice or type equality check. Missing key raises before term assignment.
* inline branch edge constructors in expr(BoolOp), statements(If/While)
  directly emit actual base/he.values() vectors in insertion order. These
  are separate from jump and must not be falsely claimed migrated by these
  four method replacements. They can reuse explicitly selected numeric edge
  operation later without deciding conditions, then/else or branch choice.
  Builder.edge/env_template are separate; don't infer active call counts from
  source presence. Host still owns all AST traversal, original caches,
  condition/branch decisions and dictionary/list materialization. Existing
  native environment join chooses ordered common keys; this planner never
  re-computes a join.

## Explicit closed-author bounds and frame
The compiler source admits v indices 0..2047 in define, b0..b255 per function.
The current native author cache frame already uses +1 slots 1..2048, block
1..256; its actual profile is a useful consistency anchor but not proof of
raw uncompact author maxima. The raw author env may contain more than 16
params before verified liveness/forwarding pruning; never apply final native
compiler's 16 formal-argument cap here. Use conservative 256 environment
entries / 256 requested edge keys (native join already supports 256 keys),
actual measured maxima to be supplied by root residual trace. Scope only
Wave19 closed-author data as verified; refuse other inputs instead of silently
changing public/ordinary Python Builder. Original Builder itself has no numeric
hard cap. Next value slot uses 1-based serial+1, may be 2049 sentinel when
exhausted. Existing block count 0..256; next block is count+1 (new b<256).
Types are exact original 16-code table, no unknown labels. Opaque local key
identity 1..256 retained by neutral relay, assigned by first encountered
spelling in complete env and requested keys (new absent keys encode distinct
identity, not host decision); union bound explicit max512 to permit completely
disjoint env/keys. Native code validates uniqueness of environment key IDs,
permits duplicates of old value IDs and repeated requested IDs.

Input fixed little-endian 8Q header: HIALAY01, version1, operation1 value /
2 param /3 fresh /4 jump; next one-based value slot, existing block count,
target one-based block (0 unless jump), env-row count, key-request count.
Then env rows (key-ID,one-based original value slot,type code) fixed 24B,
then requested key IDs fixed8B. Value uses exactly one row (key=0,slot=0,
type); param exactly one row (key=0,existing slot,type); fresh env rows all
complete in insertion order; jump complete env and exact requested keys list.
Native first validates all extents/reserved fields, type/ID bounds and
unique dictionary keys before output writes. For value/param no keys;
fresh no keys. Value capacity exhausted -> explicit bounded refusal;
fresh output count can be zero. No target typing/edge completeness inference.
For fresh and jump all old slots < next, and target existing for jump.
For param slot < next. Initial Builder.value may be called when block count0,
and initial Builder.param may run before b0 append; keep that valid.
Return fixed 6Q header HIALYO01, version1, op, next value slot, updated block
count, result row count; then 3Q result rows (opaque key id, numeric value id,
type). To expose block numeric ID on jump, add seventh Q block field:
0 value/param, new block ID fresh, exact target jump. Complete output header
7Q/56 bytes. No raw source, strings or executable output. For value and param
key0; fresh returns new IDs in input row order; jump returns exact existing
IDs in request order including duplicates. Native owns arithmetic and ordered
lookup: no Python zip selecting requested IDs, sequential counter increments,
or construction of new SSA slot IDs. Host relays complete ordered input
env, rematerializes strings using verified numeric IDs, original dict/list
shapes and updates serial/blocks only after success. Dict keys materialized
via exact local key binding, type code lookup only. Verify input unchanged,
workspace untouched and output canary on every refusal. Bounds after all
validation: input max 64+256*24+256*8=8256; output max 56+256*24=6200;
work optional 512*8 index table or bounded direct lookup, no hidden allocation.
Prefer linear bounded scan for env uniqueness and jump lookup (max65536
comparisons), no performance claim. Status protocol INVALID=0xffffffff for
malformed/reserved/type/ID/missing/duplicate-env-key; LIMIT=0xfffffffe for
valid geometric/capacity refusal; explicit rule/order in test oracle.

## Verification
Root pending actual Wave19 trace will determine exact closure, all selected
method counts and concrete raw frames. Preserve baseline and native route
raw Core, ordinary independent verify_program, compact/liveness/forward/
fold and final assembly byte identity. Compare independent complete raw method
frames and results (native caller never computes values for comparison in
production; proof observer compares externally). Preserve concrete first and
last per-function IDs, resource types, aliases, empty env, repeated keys,
reordered/subset keys, initial block0 state, exact slots2048/2049 and block
255/256, missing keys, bad type/zero/duplicate/extra/truncated frame, output cap
and late invalid canaries. Build actual HIA image twice under exact historical
admitted B3 later, no generated program execution. No compile or dynamic test
during exclusive timing. Neither selected native path nor this scoped proof
alters original ordinary method behavior or grants compiler/Agent authority.

## Frozen post-capture refinement
The actual parent #2124 raw ledger records no block count for value and no
next-serial/block count for param because these are irrelevant to the
original operations. In the implemented frame those fields are neutral
zero/reserved rather than approximated: value next is supplied, param
next=0, both block and target=0. Param requires exact slot1..2048 only,
not an unavailable next serial. Fresh/jump possess the full captured
context and require old slots strictly below next. This supersedes the
initial contextual param proposal above. Actual source generator and
frozen harness define exact status precedence and protocol.
