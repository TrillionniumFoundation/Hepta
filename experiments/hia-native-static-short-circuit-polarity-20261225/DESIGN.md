# Static short-circuit successor polarity, source-only candidate

This leaf owns exactly the outstanding static ordered-role choice for original
authoring short-circuit BoolOp branches. It does not evaluate the condition,
execute an authored program, change runtime/default/admission/authority, or
replace existing source or verifier checks. No image has been compiled or
executed. The existing branch-layout owner's receipt remains unchanged and
continues to say that it does not determine condition or polarity.

## Observed decision and scope

The exact W41 original generator `tools/generate_hia_selfhost.py` SHA256
`9454004c21dff109b6022ac55311613dd88a8714f3bb5de8c06307dd548b404a`,
lines 1946–2014, uses the original Python And/Or conditional arm ordering.
The selected residual owner `hepta/hia_author_residual_expression_native.py`
SHA256 `89712ec1b36321486c925aa3e74fa6b44502e222cedbd0f994c4c0ea9c300c3b`,
lines 110–127, correctly obtains native action 4 and native operator type
6/7, but then Python orders calc/done based on that type. The selected
branch-layout owner `hepta/hia_author_layout_native.py` SHA256
`b0b8466901cac64f94127fd428310303be2b95cfddc3dcbc5ea33c4420ef4afe`, lines
111–161, receives already ordered targets. The selected statement owner
`hepta/hia_author_statement_action_native.py` SHA256
`23336460c19c44e38b5c8d73d05aa04a7ae4acdd49354e7eb2806a2f63c85c42`,
lines 145–155, already chooses native IF_BRANCH/WHILE actions; the 501
IF_BRANCH and 68 WHILE fixed lexical role relays are excluded.

The original 680 branch pairs/1,360 native branch-arm receipt rows are
intact. Exact original independent residual capture and selected native
replay match all 9,405 direct effects and all 13,410 expression visits
except the explicit HOST_RESIDUAL→NATIVE_RESIDUAL route metadata on 9,342
rows. For 82 short-circuit visits, the actual two preceding fresh effects
independently establish calc then done; each role has an exact actual
native fresh receipt when indexed by its original block ordinal. The
branch action and condition identity join uniquely to original branch
trace and native old branch-arm receipts. The 111 actual short pairs split
47 And (42 visits), 64 Or (40 visits). Both original branch argument vectors
are unchanged.

## Wire contract (little endian u64)

Source frame, exactly 160 bytes (20 words):

| word | field |
|---:|---|
|0|HIABRP01 magic|
|1|version 1|
|2|current source block numeric ID+1|
|3|condition SSA slot numeric ID+1|
|4|condition type code, bool=5|
|5|next SSA slot, 2..2049|
|6|allocated block count, 3..256|
|7|calc role block ID+1, earlier of the two actual fresh blocks|
|8|done role block ID+1, last allocated block|
|9|tail index, 1..operand_count−1|
|10|expected original descriptor node, 1..128|
|11|expected original totality node, 1..24576|
|12..19|actual HIAREO02 residual action output (magic,version=2,action=4,node,totality,value=0,operator=6/7,operand_count=2..16)|

For an admitted frame, source block is earlier than calc, done=block_count,
calc+1=done, condition is nonzero and precedes next SSA slot, receipt
descriptor nodes match the expected context, and all stated caps hold.
The leaf does not claim an authentic caller simply from a syntactically
valid frame; the selected developer adapter must bind the actual current
native result bytes and fresh role identities independently, as below.

The result is 64 bytes (eight words): HIABRO01 magic, version 1, descriptor
node, totality node, tail index, unchanged condition slot, true target,
false target. Operator 6 returns (calc,done); operator 7 returns
(done,calc). The HIA source makes this choice via native select, not the
host. The input is read-only, workspace remains untouched. Output cap
and workspace cap ≤256; malformed geometry/data returns UINT32_MAX,
valid source but insufficient 64-byte output returns UINT32_MAX−1.
Malformed data takes precedence over short output. All checks precede
writes; admitted output writes exactly 64 leading bytes. Whole output,
input/workspace and surrounding canaries must remain unchanged on every
refusal. No actual refusal/acceptance was yet executed.

## Scope/custody of source-only corpus

CORPUS.json includes 111 projected frames with each original descriptor,
visit/effect/branch-pair ordinal, condition and neutral live role IDs,
expected original target order, original typed environment, actual
native residual/replay result/frame digests and both actual fresh and
branch-arm receipts. Source frames are **new test projections**: the
existing native residual reports retained output digests, not original
64-byte raw receipt payloads. The projection from actual observed fields
is hash-checked against the original actual native result digest for every
visit; it is not claimed to be a recovered raw receipt. Also included are
four explicit synthetic positive boundary vectors and 31 synthetic
refusals. No fixture was executed. Source generation and corpus projection
are deterministic authoring/analysis tools only, not runtime owners.

## Later qualification (not performed)

1. Compile exact HIA source twice using the actual admitted historical
   B3 owner and source pins; independently read native image bytes.
2. Execute 111 observed-case projections plus 4 synthetic positives and
   31 malformed/cap refusals with real canaries, exact result bytes and
   unchanged input/workspace; no claims until actual.
3. Distinct explicit selected route: capture actual **fresh** native
   residual action output and pass it per expression call to this leaf.
   For each tail invoke once with its exact descriptor/tail and actual
   new calc/done role identities; no shared "last result", no Python
   operator-dependent target ordering. Native result IDs are consumed by
   mechanical lookup. Original condition-producing native expression,
   fresh layout and two existing native edge-arm calls remain unchanged.
4. Compare entire old selected native receipts (including the original
   branch-layout receipt with false polarity flag), all 111 actual
   new native results, all 680 original branch pairs and old 569 fixed
   role relays, raw selected Core byte stream
   12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95,
   original canonical Core d6cd67d02c481798f941c586a643486b2bb28f38ee574dd1f1b173ed0ed1f463,
   final Core 9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e
   and assembly 30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35.
   Full original verifier and independent old source oracle retained.
5. Separate new receipt should report static native polarity selection
   only; runtime condition evaluated false. No claim for the 569
   previously-native fixed-role statement relays, broader whole-native
   qualification, or a performance benefit.
