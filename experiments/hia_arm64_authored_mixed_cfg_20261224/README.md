# HCFG6406 — native HIA mixed-width unsigned AArch64 CFG

Independent explicit candidate on exact #1627
cf0381e14531ac11899aa6c012681a12b736e5c2/tree
f6ed2f329929ac54040ceb5eb793df573c8586a7. Existing HCFG6401–6405,
HIALOW01, module profiles, original semantic owner/default/installed
routes unchanged. Explicit ordinary v8 one exported pure function, 1–8
blocks, <=4 public u8/u32/u64 arguments, one unsigned u8/u32/u64 result,
<=4 params/ops per block; internal bool from unsigned comparisons can
be carried through typed edges and branches. Constants and modular
add/sub/mul require same exact operand/result width, explicit `int.cast`
`wrap` permits unsigned cross-width truncation/zero-extension; no signed,
public bool, bool constant/operator, call, resource/owner/loan or effect.
Host independent canonical semantic Core admission and buffer framing
retained. New native HIA packet author resolves exact Core types and slot
names, result types, edge destinations and differently typed slot vectors.
Actual native machine owner validates full raw packet itself. Header4
words (magic/count/arity/return type); blocks40 words: block header8,
edge vectors8, parameter types4, four 5-word operation records. Unused
fields zero, types codes1/2/3/4 for u8/u32/u64/internal bool. No source
body or packet substitute. Native emits actual A64 machine bytes, fixed
64-byte disjoint stack frame, 48-byte prologue with actual unsigned
normalization of public narrow args using UBFM, typed arithmetic wraps,
explicit wrap casts and width-matched parallel edge copies. Each block
256 bytes, return full x0 normalized; no calls/LR mutation. Unchanged
native ELF container receives actual machine bytes only.

Actual source packet helper40 funcs/717 blocks/2842ops, direct A64
object364864B DSO396528B,42 spans/455 internal/40 abort. Corrected native
machine helper14 funcs/194 blocks/722ops, object121088B DSO133344B,
20 spans/113 internal/14 abort. Both independently repeated exact objects
and DSOs: sole f0 export, GLIBC_2.17 abort, exact RX/RELRO/NOW/NX checks.
Two genuine ordinary mixed-width fixtures:
* hia_mixed_branch: u8/u32/u64→u8, mixed explicit casts, overflowed wrap,
  bool condition carried through a typed four-value edge, branch and
  multiplication/subtraction;180 finite independent cases.
* hia_mixed_counter: u32/u8/u64→u32, cast seed, bounded observed loop
  with mixed-width carried backedge and accumulator;120 finite cases.
Both actual native packet1312B, text1072B and final ELF1768B, exact
actual source→packet→lowerer→container joins; no reference substitution.
27 recorded native helper calls:6 successes,13 malformed source/decoder
refusals and8 raw lowerer no-write refusals. Parser scratch may change
on source refusal, no downstream generation. All original caps and
actual read-only source/guard/ABI/full HIA/glibc linked observations.

First actual native machine helper emitted wrong narrow arithmetic wrap
because a source transformation missed a spacing variant. Independent
supplied-byte proof returned SAT on actual u8 edge semantics before
any target execution. Actual rejected source/helper/object identities
and failure retained. Corrected native HIA arithmetic emitter itself,
not proof or source semantics; recreated both actual native chains and
all negative observations, unchanged independent decoder passed. Actual
8-block typed width induction including arbitrary raw argument high
bits at AAPCS64 entry:39 UNSAT (6 independent prologue queries, four
narrow and two u64 identities); two removed-wrap semantic mutants and
two dirty-entry-high-bit mutants SAT, not executed. No universal
termination or whole-language machine refinement claimed.

Genuine static Linux A64 QEMU target ELF49960B SHA
3f4fef53377f375fa8d9d608f652ec7504c310b2573909b9cde855106f62aa3e.
Actual two unchanged native objects and full linked/loaded body bytes.
300 actual standard typed C calls plus300 actual independent raw AAPCS64
calls with deliberate nonzero upper bits (`fedc56781234ab00` for u8,
`fedc567800000000` for u32). Independently decoded actual two linked
48-byte raw wrappers and direct tail target, not source-only assumption.
600/600 expected results, x0/x18/x19–29/SP,8 complete whole-function
RX private range observations and24 mapping parser controls. Fresh
repeat same exact ELF after linked raw observer decoding. Original
CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 and alarm20/wall20
preserved, exit0/stderr0. Independent persisted readback all27 actual
helper calls,13/8 refusals,2 complete objects,39 UNSAT,2 actual linked
raw mask wrappers and600 actual target observations. No physical ARM64,
Android/Mac, whole compiler selfhost, general semantic owner or production
claim. DENY_ALL.
