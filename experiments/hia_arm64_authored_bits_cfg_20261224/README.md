# HCFG6408 — native AArch64 typed bitwise, Boolean/select and literal shifts

Independent explicit experimental candidate on exact #1632
44be38a730ec34ea032a82835f263b371084421c/tree
66da0371fe53176498b4fca33f35ec14437b0756. Prior HCFG6401–6407,
HIAA64O1, HIAL64R1, ordinary verified Core, original owner/default/installed
routes unchanged. One exported pure v8 function,1–8 blocks, <=4 integer
public arguments/single integer result, <=4 block params/ops, all signed/
unsigned u8/u32/u64/i8/i32/i64 widths and internal bool as before. New
bit.and/or/xor/not, bool.not/and/or, typed scalar select (including local
Boolean select), int.shl.checked/int.shr.checked only when same-block
prior literal SSA operand proves integer shift count >=0 and strictly less
than its declared width. Original Core `trap` declaration remains in
admitted source and native packet, not erased; dynamic counts, negative
or out-of-width values and wrong/missing trap effects refused. No dynamic
trap elimination or other checked arithmetic. Native source parser resolves
exact type/local SSA name and literal proof; independent hosted whole Core
admission and transport framing remain. Native packet header retains
return type and exact trap flag; block40 words typed slots, select third
slot in operation record and literal count independently rechecked by native
machine owner before writing. All prior bounds and external owner untouched.
Actual A64 AND/ORR/EOR/MVN, CSEL and Boolean normalization, LSLV/LSRV/ASRV
with typed result normalization, existing typed ABI local 64B frame and
48B prologue. No calls/LR mutation. Unchanged native ELF container.

Actual packet helper43 funcs/818 blocks/3202ops, direct A64 object423624B,
glibc DSO462192B,45 spans/512 internal/43 abort. Actual machine helper15
funcs/265 blocks/1005ops, object209560B, DSO264464B,21 spans/158 internal/
15 abort. Both exact independently repeated native objects and glibc DSOs;
sole f0 export and GLIBC_2.17 abort, exact linked RX/NX/RELRO/NOW audit.
Five real ordinary v8 sources: u8 bitwise+Boolean/select with Boolean
carrying edges (108 data cases); signed i32 shifts31/1 (63); u8 shifts7
(108); u64 shifts63 (108); signed i64 shifts63/1 (63). Actual native
packet992/672/352/352/672B, actual native text816/560/304/304/560B,
five actual ELF objects, exact source→native packet→native machine→native
container joins.43 actual helper calls:15 positive,16 refused source/
decoder and12 raw no-write controls, exact malformed width/type/select and
literal dynamic/negative/8/32/64 count/refused trap declaration. Source
parser scratch may change on malformed source, no target generation follows.
Original host and guest resource caps/readonly/guard/ABI/full linked helper
mapping preserved. Initial actual QEMU JIT allocation 134217728B refused
under unchanged AS256MiB, before accepted observer output; retained raw
failure and no target launch. A further new distinguishing fixture was
rejected by original Core for duplicate SSA names, corrected fixture only.
Fresh full unchanged-caps five-fixture campaign actually passed. No cap
relaxation, no failed result credited as successful.

Independent actual machine decoder48 UNSAT including15 raw-arg prologue
normalization and8 actual shift-instruction all-input in-range count
obligations. Five actual incorrect semantic mutations SAT (bit-not,
select polarity, two wrong shift directions, full signed i64 arithmetic
right shift replaced by logical); mutants never executed. One separate
i32 arithmetic→logical right shift mutation proved genuinely equivalent
for these sign-extended slots and subsequent i32 normalization; do not
misreport as SAT. Actual original source unchanged. One initial local
proof implementation's variable shadowing corrected without relaxing proof;
no target until complete all-source actual proof.

Genuine Linux AArch64 QEMU static ELF71088B SHA
681db8982d6008a63a7eee67990c8f7b3da1c28d0af74174ac34d0029d0ffbf3.
900/900 actual expected results:450 standard typed C calls and450 actual
raw dirty signed/unsigned AAPCS64 calls; five actual linked raw wrappers
80/72/64/40/56B independently decoded, actual masks on eleven narrow
parameter positions and exact direct tail target. Original entire HIA
object/link/loaded text equal,20 complete private RX observations
(five bodies via two independent caller routes, before/after), x0/x18/
x19–29/SP,24 map parser controls. Original CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0, guest alarm20 and host wall20, exit0/stderr0.
Independent persisted readback all43 actual helper calls,16 source and12
raw refusals, all five source→packet→machine→object joins,48 UNSAT,
five actual dirty-mask wrappers,900 actual target and20 RX ranges.
No physical ARM64, Mac/Android, whole compiler selfhost, production,
security authority or generic checked-shift trap qualification. DENY_ALL.
