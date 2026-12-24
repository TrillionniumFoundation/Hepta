# HIAA64L1 — native AArch64 bounded compact-call relocation lifting

Independent explicit native relocation *lifting*, not direct source
placeholder lowering. Input exact prior native compact-calls resolved
machine words and original source function extents/ranks, no host
target calculation or rewriting in producer packet. Bounded version:
two to four named original function IDs alpha/beta/gamma/zeta, first
public export, at least one local hidden callee, up to eight internal
direct BLs, contiguous aligned text <=2464, output4104/workspace8.
Eight little-endian u64 header fields magic HIAA64L1, version1, function
count, total text, alignment16/32/64, public bitmask, two reserved zero.
Then each original physical function's three u64 fields (fixed name ID,
byte length, rank), and exact resolved native machine text. Max wire
2624. All framing, unique names, ranks, full span partition, visibility,
alignment and complete BL target checks before writes. Native code
decodes signed displacement and verifies exact target function entry
with strictly descending rank; no arbitrary direct target, no already
unresolved BL placeholder. Every encountered BL counted, each emitted
as zero immediate via native code and one R_AARCH64_CALL26 row with
computed defined target symbol index and zero addend; non-BL words
copied unchanged. Native local/public partition and lexically ordered
string table, sorted relocation sites and complete section/header bytes.
Independent stock writer oracle constructs expected normalized body
from prior proven actual edges for comparison only, never a target
producer. Host relays original resolved machine words without patch.
No external imports, generic names, arbitrary instruction safety,
general linker or default/installed/production route; original
HIAA64O1/M1/M2/I1/R1 and prior caps/gates unchanged.

Exact HIA source14 functions/125 blocks/613 ops. Direct manifest-bound
A64 helper110624B SHA
789412708509e1ba929e79df2b6f5663ad71dbfa4ea87a008e2ad9cf4ad05f23,
native linked DSO133240B SHA
b7d7441f7a162bbba9964efec66ff74aa4c3aa5735bb9c719b29afb957d6958d.
Independent duplicate direct source/object and links,16 complete body
spans,89 internal BL and14 abort calls, sole f0/GLIBC_2.17 abort,
RX/NX/RELRO/NOW and unchanged original foreign1MiB ABI.
One bounded geometry/extent UNSAT obligation, not general machine
code verification; original prior all-input proof required.

Exact original authored compact-calls experiment pinned published
raw native objects, actual source/packet and target receipts. Original
alpha and zeta complete resolved native text204/300B, seven direct
BL sites bound to expected source callee in original112 all-input
obligations, complete proof replay from raw actual prior source/packet/
lowerer/container records, original prior target object identity.
No previous target rerun. New actual native outputs for each original
graph, visibility mask1 (only first public) or mask3 (first two public,
remaining local), alignment16 or64, four actual ELF objects1024/1168B.
Every byte equals independent stock writer reference; exact original
three alpha and four zeta calls,14 relocated occurrences total,
forward and backward edges, defined local or public targets only.
26 actual raw malformed/no-write controls including bad framing,
ranks/name IDs/sizes/visibility, original zero BL refusal, wrong/
mid-function/out-of-range target, truncated/trailing and cap
mismatch; every status0xfffffffd and every output/work byte unchanged.
30 actual native helper invocations, original guarded source and
loaded HIA/glibc text pre/post and ABI, exact original host+guest
caps and readiness, exit0/stderr0.

Four actual independent static final links from *native* lifted
object bytes restore the exact original resolved machine text:
actual relocation words and complete symbol extents checked
independently, all other bytes exactly unchanged, every restored BL
resolves to expected defined target. Original all-input proof
rechecked on new linked bytes, 224 obligations. Original exact
freestanding Linux ARM64 C/ASM observer and linker source pins,
only explicit denominator1 entry and 81 or243 cases, original
24 mapping-parser controls, all 648 original typed alpha/zeta
value/ABI calls across both visibility variants, complete private
RX nonwritable before/after mapping and whole loaded original
text bytes, integer x0/x18/x19–29/SP. Public secondary symbol
visibility is exercised by native table and link; no direct extra
secondary entry call. Original exact CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0 readiness/host+guest caprun unchanged,
all four actual target exits0/stderr0.

Independent persisted readback 34 exact resource receipts,4 native
objects,14 relocated occurrences,26 atomic refusals,224 source
proof obligations and648 real typed ABI calls; no new target
execution. Archive includes exact original native inputs, outputs,
workspace and gates, new native helper and output/object/target
fixtures and static link/proof receipts. Large linked static observer
binaries remain private local evidence. Distinct native reloc-lifting
only, no retry or inferred completion of HIAA64M2 original gate, no
physical Mac/Android/Windows, installed/default or production,
full self-host, speed or absolute safety claim. DENY_ALL.
