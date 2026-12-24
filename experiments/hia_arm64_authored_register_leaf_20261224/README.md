# Explicit compact register-direct HIA AArch64 pure leaf plan

Independent opt-in candidate on exact #1636
1b1cee0f60141feac051479ac2eb1956832fce9c/tree
5dac0600d2bb6aa219bf1df8d3b9340dffb081ab. Original HIALOW01 stack
lowerer, its output frame contract, packet author, HCFG6401–6408,
all old object/container/verifier/owner/default/installed routes unchanged.
Use the retained actual HIA original JSON source-to-HIALOW01 packet author
and exact original eleven portable scalar Core sources from #1562, not
host-built substitute packet or rewritten Core. New explicitly selected
native HIA register-direct lowering owner accepts that exact original
name-preserving packet, independently validates all names/padding, width,
record count, definition/use ordering, result presence, all even dead
operations and constants. Narrow profile: one ordinary pure unsigned
u8/u32/u64 one-block scalar function,0–6 args,<=12 const/add/sub/mul wrap
operations, one same-type result, no effects/calls/branches/select/trap/
resources. Separate output contract explicitly frame0 (old stack bridge
has intentionally different contract and cannot silently adopt it).

Native HIA resolves original name references, performs explicit selected
backward pure liveness marking from result, assigns fixed distinct
caller-saved x0–5 for arguments and x6–17 for operation indices; dead
pure operations not emitted, but malformed dead operations refused at
admission. Compact MOVZ/MOVN/MOVK chunk choice, W-register arithmetic for
u8/u32 and actual width normalization, X arithmetic for u64, direct integer
return. No spills, no machine stack memory, no calls/LR write, no x18 or
callee-save writes. No host target-code selection. This is a finite
explicit deterministic machine plan, not universal optimizer superiority.

Actual new native HIA helper8 funcs/161 blocks/553ops, direct A64
object124408B, glibc DSO132976B,10 spans/61 internal/8 abort calls,
sole f0 export and GLIBC_2.17 abort, exact object/link RX/NX/RELRO/NOW,
independent native repeat byte identical. Actual old native source author
fresh invoked11 times on exact same canonical Core bytes as prior
physical-source experiment, actual packets match unchanged prior
HIALOW01 reference and prior actual packet identities. New native
register lowerer invoked11, unchanged native ELF container11. Additional
13 genuine raw no-write refusals including malformed dead op, too many
register args/ops, duplicate/unknown names/padding/width and invalid
return.46 actual helper observations, exact original resource caps and
source readonly/ABI/guard/full HIA/glibc RX checks.

Comparison to actual retained prior native HIA stack-produced original
same-Core `.text`, independently bound to previously retained actual
object bytes (not estimation or compiler substitute):

| Original fixture | Prior instruction words | New instruction words |
| --- | ---: | ---: |
| u8 added/multiplied/subtracted |57/57/57|6/9/12|
| u32 added/multiplied/subtracted |58/58/58|5/7/9|
| u64 added/multiplied/subtracted |44/44/44|4/6/8|
| six-register u64 accumulation |99|13|
| full u64 constant |14|6|
| Total |590|85|

2360→340 actual `.text` bytes (85.6% reduction; no timing claim), prior
stack frame16/64/144B → zero for every observed body. Independent supplied
full-byte decoder interprets every85 actual machine instruction words;
11 all-input arbitrary raw argument bitpattern UNSAT obligations against
full original Core SSA, normalized full x0 and caller-save only/no
stack/memory/call/LR. Eleven deliberate actual arithmetic/constant code
mutants SAT, not executed. Not proof for general optimizer or all programs.

Actual real static Linux AArch64 QEMU ELF118264B SHA
38838ab41cf5a183e196efce67a181d5d526734eec344e3565772ffaaf3208e0.
All1681/1681 target cases: unchanged original868 typed C calls including
all-u8 exhaustive cases, plus813 actual raw narrow dirty upper-bit ABI
calls. Independently decoded actual six linked raw wrappers with exact
high masks/direct tail target. Actual full x0/x18/x19–29/SP,
34 complete whole-private RX ranges (11 original typed plus6 narrow raw
before/after),24 mapping parser controls, complete actual generated/
linked/loaded text equality. Original CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/
NOFILE32/CORE0, alarm20/wall20, exit0/stderr0. Independent persisted
readback all46 helper calls,13 no-write,11 original and new object hashes,
11 all-input proof results,1681 actual target cases and34 RX ranges,
actual code size and instruction count only. No physical ARM64,
Android/Mac performance, complete compiler selfhost, general ABI,
production or authority qualification. DENY_ALL.
