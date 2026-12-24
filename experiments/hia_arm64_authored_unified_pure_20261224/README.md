# HCFG6405 — unified bounded pure AArch64 native source author

Independent explicit experimental profile on exact #1613
be8e124fc4135e6bceec60650142d9f5b1a17a48, tree
23ee5b086e44b12407c5f3fbffbcf82cea347abd. Existing HCFG6401–6404,
HIALOW01, default/installed paths and semantic/owner authority unchanged.
Host independent canonical Core admission and buffer transport/framing remain;
native HIA packet author resolves local source operands, rank/reachability,
function table, two return slots and ninth arguments from canonical JSON.
Native HIA lowerer consumes that actual packet; unchanged native HIA
container consumes its actual machine bytes. Independent reference is
comparison only, never substituted at any stage.

One to four reachable acyclic functions, no recursion; one public u64
return, internal zero/one/two ordered u64 results. Total one to five blocks,
0–9 u64 arguments/edge parameters, <=4 ops per block, <=17 local SSA slots.
Pure u64 wrapping const/add/sub/mul, local bool comparisons, jump/branch/ret
and internal ranked BL only. No resources, owner/loan/foreign access,
other widths/types, floating point or general semantic authority. Fixed
wire header 4 words, function table 6 words each (first/count/arity/rank/
return count/reserved), block 90 words (8 header, two 9-slot edge vectors,
four 16-word op records), unused fields strictly checked. Separate 64-byte
function prologues and 416-byte block regions, 56-byte operation slots.
AAPCS64 disjoint aligned 160-byte frames: outgoing ninth at SP[0], padding,
local words SP[2..18], LR SP[19], incoming ninth at SP+160; x9–17 parallel
edge moves keep x18 and x19–29 unchanged. Ordered x0/x1 internal tuple.

Both native helper builds exactly independently repeated. Packet source
46 functions/804 blocks/3129 ops, direct ARM64 object420600B, DSO462328B;
48 audited symbol spans/510 internal calls/46 abort calls. Lowerer19
functions/239 blocks/927 ops, object158184B, DSO199160B, 27 spans/160
internal calls/19 abort calls. Genuine Linux AArch64 glibc links, sole
f0 export and GLIBC_2.17 abort import, all ranges/NX/RELRO/NOW checked.

Two new coherent mixed ordinary v8 Core inputs, not four unrelated tests:
* hia_unified_branch: 9-way conditional edge, actual void9 and pair9 calls,
  ordered tuple recombination and intentional ninth/register permutation;
  3776B native packet,2272B native text,2968B actual ELF,38 target cases.
* hia_unified_loop: internal pair9 call in body, nine-way carrying backedge
  including both ordered return values;3728B packet,2208B text,2904B ELF,
  60 actual target cases.
Actual native packets byte-match independent representation oracle and
actual complete machine text matches independently assembled GNU reference
mnemonics (reference never used as output). All actual object bodies and
canonical source/stage hashes retained. 26 actual helper observations:
six successful stage calls, fourteen source malformed/structure refusals,
six raw lowerer wire no-write refusals. Parser scratch may change on source
refusal, but no machine generation follows; raw wire refusal leaves output
and workspace unchanged. Original host and guest hard/soft resource limits,
source read-only, guard, ABI and complete linked helper RX checks retained.

Independent actual supplied-object proof 10 block summaries,110 UNSAT
queries including45 callee argument/5 ninth/7 ordered result obligations.
Two arithmetic, two wrong ninth and two wrong tuple-order code mutants SAT;
two invalid BL targets refused. Mutants not executed. Ranked compositional
summary obligations use arbitrary ordered symbolic callee results with exact
call target and argument/trace ordering; no universal loop termination claim.
Genuine Linux AArch64 QEMU target ELF24744B SHA
aa2ef0a181c71f0ced30dd27e8d4742a0ef606494724fc7a1ac604460d8c91d8:
98/98 independent expected results, real caller ninth stack value and
neighbor canary, integer GPR/SP/LR, four complete private RX module mappings,
24 parser controls; terminal exit0/stderr0. Original CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0 and guest alarm20/host wall20 unchanged. Exact
persisted independent readback rechecked every stage, 26 actual helpers,
source and wire refusals, supplied machine proof and all98 actual target
calls. No physical ARM64, Android/Mac runtime, production or whole compiler
selfhost qualification. DENY_ALL.
