# HCFG6407 — signed/unsigned mixed-width native AArch64 CFG

Independent explicit candidate on exact #1629
260f6e8dcc3da92fbf5db2686897cfdf97040561/tree
2858d55f8cb4783a3f1e0827f4202cbafa53c916. Existing unsigned HCFG6406,
HCFG6401–6405, HIALOW01, earlier native module/linker profiles and all
original semantic verifier/default/installed/owner routes unchanged.
Explicit ordinary v8 one exported pure function,1–8 blocks, <=4 public
u8/u32/u64/i8/i32/i64 arguments and block parameters, one integer result,
<=4 operations per block. Internal bool from typed comparisons can cross
edges. Exact typed constants including signed minimum and maximum bounds,
wrapping add/sub/mul on same integer type, signed-vs-unsigned compare.lt,
wrap casts between signed and unsigned widths with source value extension
then destination normalization. No public bool, bool constant/operator,
checked/trapping division/casts, calls/resources/loans/owner/authority.
Host independent canonical whole Core admission and framing retained.
Native HIA source packet author resolves signed types, strict constant
range using decimal magnitude, result/operand/edge slots and types,
not a host packet substitute. Header4 words, block40 (same geometry as
HCFG6406 with distinct magic and extended type codes i8=5/i32=6/i64=7).
Wire signed narrow constants canonical full sign-extended 64-bit words.
Native machine owner validates entire raw packet including sign-canonical
constants, exact input/output types, all unused fields and edges. Real
SBFM signed normalization (i8/i32), UBFM unsigned, signed/unsigned
condition code, wrap casts and parallel slots, fixed64B frame and48B
prologue; full x0 normalized to declared type (signed narrow sign-extended),
no calls/LR mutation. Unchanged actual native ELF container.

Actual source helper42 funcs/756 blocks/2980ops, direct A64 object379968B,
DSO396616B,44 spans/465 internal/42 abort. Native machine helper15 funcs/
208 blocks/787ops, object132600B, DSO133392B,21 spans/117 internal/15 abort.
Both independently repeated byte exact objects and DSOs, sole f0 export,
GLIBC_2.17 abort, exact linked RX/RELRO/NOW/NX audit. Three ordinary sources:
* i8/i32/u64→i32 signed branch and bool edge, signed comparison, negative
  i32 minimum constant, wrapping narrow arithmetic/widen, unsigned cast;
  180 oracle cases.
* u8/i8/i64→i64 loop with signed64 minimum constant, mixed-width carried
  slots and signed extension/overflow;120 cases.
* i8/u32/i32→u64 signed-to-unsigned extension and unsigned-to-signed64
  then unsigned conversion;48 cases.
Actual native source packets1312/1312/352B, text1072/1072/304B,
three complete actual native ELF objects.34 actual helper calls:9 successful
stages,16 malformed source/decoder and9 raw no-write lowerer refusals
including signed i8 ±range, i32 and i64 below minimum, malformed signed
canonical wire constant, typed cross-sign/width edges and checked cast
refusal. Parser scratch may change on refused source, no downstream
emission. Unchanged original host/guest and read-only/guard/ABI bounds.
Independent supplied-machine decoder proof:9 typed blocks,44 UNSAT
including9 raw argument normalization queries;3 entry sign-loss mutant SAT,
1 signed-vs-unsigned comparison and1 signed wrap-normalization mutant SAT,
not executed. No universal termination/whole-ABI proof claim.

Actual static Linux AArch64 QEMU final ELF57104B SHA
4b22e0b51febe4f4bb454d126cb93bf18eb9337f438b831a022b57c1d25be656.
696/696 actual results:348 signed/unsigned typed C calls plus348 actual
adversarial raw narrow ABI calls. Independently decoded three actual
linked 56/64/72-byte raw wrappers: input upper bits first cleared, then
nonzero upper masks injected at seven declared narrow arg positions,
`fedc56781234ab00` and `fedc567800000000`, exact direct tail target;
no return adapter on raw call, actual full x0 observed. Twelve whole RX
range records (three actual bodies each observed via two ABI callers),
x0/x18/x19–29/SP,24 actual map-parser controls, complete original
object/link/loaded bytes equal, original CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0, alarm20/wall20 and exit0/stderr0.
Independent persisted readback all34 helper calls,16/9 refusals,
three complete source→packet→machine→container chains,44 UNSAT,
3 actual raw wrappers and696 actual target calls. No physical ARM64,
Mac/Android, whole compiler selfhost, production or authority claim.
DENY_ALL.
