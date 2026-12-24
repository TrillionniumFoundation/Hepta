# Explicit HCFG6401: HIA-authored pure multi-block A64 CFG lowering

Exact base #1570 bae00083c675d6a61e38ff0d7ceb23251eef0b52,
tree ef291eb86fe83361536dc4c6c1e675734b5866a8.
Separate experimental source, no default/installed selection, no changes
to original HIALOW01 packet or lowering profile, no new resource/owner/loan
operation, no authority or runtime install change. Old five actual
profile refusals remain true. The HCFG6401 representation-only host adapter
semantically admits exact Core through existing verifier then selects
this closed subdomain; it does not emit machine words, and it is not
a native JSON/Core verifier. The authored .hepta source computes and
outputs every A64 instruction word, branch displacement and frame.

## Domain and encoding contract

One defined and exported function, u64 return, no effects, 1–8 ordered
blocks with entry first; 0–4 u64 entry/block parameters, 0–4 operations
per block, block-local SSA positional slots, no nonlocal uses. U64
constant/add/sub/mul wrapping, compare.eq/ne/lt to local bool; ret(u64),
jump(typed u64 block args), branch(local bool, independently typed u64
edge args). No calls, division, signed types, bool function/edge type,
ownership, memory, FFI, arbitrary ABI, or optimization claim.

Fixed little-endian wire: four u64 words magic HCFG6401, block count,
entry arity, reserved0; per-block exactly 32 u64 words: arity, op count,
terminator (ret1/jump2/branch3), return/condition slot, first target/count,
second target/count; four first and four second positional edge slots;
four 4-word operation records (op, left, right, immediate).
Operation output is the dense next local slot; opcode1 const, 2 add,
3 sub, 4 mul, 5 eq, 6 ne, 7 lt; unused fields and trailing records are
zero. Native HIA validates every bound, record, active slot-before-use,
word-vs-bool slot type, edge target/arity/type, and padding before
any output write. On malformed wire returns 0xfffffffd and output/workspace
unchanged. This validates the closed wire domain, not full Core semantics.

64-byte aligned leaf stack frame, 32-byte prologue, 256-byte machine
block slots, 24-byte operation slots, NOP deterministic padding.
Parallel edge values loaded into caller-clobbered x9–x12 before stores
to destination parameter slots, safe overlapping permutation.
Direct branch deltas, conditional CBZ to second edge, no address imports
or relocations, no calls/LR writes. Exit restores frame and returns x0.
Only independent target oracle uses GNU assembler for corresponding
mnemonics; generated target ELF consumes actual HIA lowerer bytes direct.
No speed superiority claim; padding/stack layout are deliberately
simple to make refinement inspectable.

## Actual native generation and execution

The authored reproducible HIA source (not runtime Python target emitter)
c33c8827… Core ded1c123… 14 functions,153 blocks,578 ops.
Existing stock Linux AArch64 direct emitter built actual79,144B object
1426613c… and genuine glibc DSO133,344B 7a5689e0…,
20 complete native helper spans,95 private calls +14 abort calls,
sole f0 export, sole GLIBC_2.17 abort import, RELRO/NOW/no RWX/NX.
Original stock all-six exact guest+host numeric limits and dumpability
readback before actual helper calls; 20sec outer wall and guest alarm.
Actual prior HIA-authored container retained unchanged.

Two distinct exact Core fixtures: existing stock edge_swap loop with
backedge/parallel edge permutation (36 finite cases) and typed
unsigned diamond with both branch paths and join (144 finite cases).
Both actual HIA guest lowerer calls produced exactly1056 complete
machine bytes (SHA3166588c… and a67e6979…) and 64B frame, independently
equal genuine GNU mnemonic assembler reference bytes.
Existing HIA container consumed actual emitted text (not reference)
and produced two actual1744B ELF objects
e5b0b23199fd356a6daa7adc1563e2fa42372c6b28d075200434c69f69f5721c
and 540b08192adf82c402fe9d70abfcd2e0c21b2faf2fd2135537952bada02bb449.
Actual13 malformed packet controls all refused 0xfffffffd before writes,
all output/workspace canaries, source readonly and actual full original
helper register/stack/loaded text guards. 17 real helper calls total.

Independent supplied-byte symbolic decoder proves each of eight blocks
over arbitrary local u64 parameter bitvectors; full condition/edge and
return relation 29 UNSAT counterexample queries. Inductive block-state
simulation with exact prologue/frame and per-edge transfer under live
ABI/stack preconditions. Two actual MUL→ADD evidence mutants give SAT
counterexamples and are not executed. Whole complete text independently
matches GNU mnemonic reference; no claims beyond these proof subjects,
not whole-language/absolute safety, FP/SIMD, or general native selfhost.

Both exact proven guest-generated ELF objects linked directly into
genuine Linux AArch64 QEMU freestanding ELF22,664B SHA
ad72b10fd0246c6c5a234e9e7e8497cebe557ee770bb3b13e8c9db9cfe4b2646.
Separate stock-derived independent observer only changes compile-time
fixture denominator 11/868→2/180; original checker remains immutable,
GNU macro terminator spelling only as previously documented.
180/180 actual returns and normalized x0/x18/x19–x29/SP records;
four complete RX private nonwritable mapping/text before/after checks,
all original exact six soft/hard guest and host bounds, exit0/stderr0.
Stock24 proc-maps control tests. Independent retained readback reruns
all proof obligations, checks17 actual helper calls, 13 unchanged
refusals, exact produced bytes,180 actual target calls. Physical
Android/Mac, installation, production, full ABI and whole backend
selfhost not qualified. DENY_ALL.
