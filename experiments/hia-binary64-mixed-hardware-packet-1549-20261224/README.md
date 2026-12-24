# Finite HIA-authored mixed hardware FP packet: same exact workload

Explicit additive bounded experiment after #1638's five scalar raw-u64
hardware packets. No ordinary typed f64 syntax, default backend,
general FP compiler, installed MCP/authority/owner/release change.
Pinned unchanged stock Hepta source
50fa70272c8f5528172b644b21d3d5630890e451 tree
7525e5bbc2edd81efe5c127950244954aa06df04.

## Exact arithmetic and environment semantics

Same #1633 mixed five-operation source workload:
`sqrt(abs(((a*b+c)-a)/b))`, with one distinct rounding for each
operation, no FMA. Three raw binary64 u64 integer arguments, one raw
u64 result. Existing pure HIA and hardware reference semantics
canonicalize any intermediate NaN to positive quiet NaN. The fixed
new packet omits intermediate canonicalization (only an unobservable
NaN payload/sign distinction), clears sign by exact integer shift
pair at abs, and canonicalizes the final NaN to 0x7ff8000000000000.
All five FP operations run inside *one* private RNE scope; original
FP environment/status restored exactly. No exception flag, signaling
state or NaN payload propagation. Signed zero and gradual subnormal
semantics, raw-bit validation, same input/output comparator.

x64 uses RDI/RSI/RDX -> RAX, private owned16-byte stack frame, STMXCSR,
private 0x1f80, four scalar MOVQ input transfers, MULSD/ADDSD/SUBSD/
DIVSD, raw sign clear, SQRTSD, exact LDMXCSR and stack restore,
integer final canonical NaN, RET. No imports, branches, arbitrary
instructions or machine-code data input, no x87. A64 uses X0/X1/X2
-> X0, save FPCR/FPSR and private zero FPCR/ISB, four FMOV input
transfers, FMUL/FADD/FSUB/FDIV, raw sign clear, FSQRT, exact restore
and ISB, integer final canonical NaN, RET; no stack, imports or
modified LR. The remainder of caller state is preserved per integer ABI.

The fixed ordinary HIA emitter `mixed_emit.hepta` has 4 functions/
197 verified ops. `mixed_units(target:u64)->u64` gives count,
`mixed_unit(target:u64,index:u64)->u64 effects(trap)` gives one
byte (x64) or word (A64), all-ones invalid sentinel.
Target0 x64 (124 bytes),1 A64 (27 words/108 bytes); all other targets
invalid. Every unit is actually produced by stock HIA VM and direct
machine producer, not a host assembly/codegen shortcut. HIA source
9909 SHA256 750f298d75a4fc33b6248d03bfa4ee9814d821384aebf96673473c03090efe78,
verified Core21304 SHA256 9f0caa8ff7f0c9ed8927ea35f576a8bd5c300b67d93fb800488f277179c268b3.
Exact x64 packet SHA256 cb4d3b78384ec29e5f4299f4a091fc8c88f0b367d4eb2b257d71d1d63df376a2;
A64 7f3f73e2dbaa231a8f30e52e35877046969fa0ebc12a89ed681c03ca13e8e4e7.

## Actual proof and dual-target qualification

* 163 actual stock VM calls and 163 actual x64 producer calls, including
  all 151 valid units,2 counts,6 invalid indices and4 invalid target
  controls. Independently decoded exact finite instruction stream,
  five FP operations and one scope. 34 changed packet negative controls
  reject (wrong op/register, FP environment or stack, restore/sync,
  sign clear/canonicalization, truncation/trailing); no mutant executed.
* 12 new actual Z3 4.15.4 UNSAT source/interface obligations:
  all-u64 selector count and range, raw canonical NaN test,
  intermediate canonicalization preserves abstract FP value, exact
  sign-clear transport and abstract FP abs, per IEEE arithmetic
  NaN absorption, final raw transport/canonical output. Exact decoded
  instruction/operand sequence matches prior five-operation
  source dataflow. This is conditional compositional proof, not a
  complete x86/A64 ISA, silicon, exception, side-channel or
  whole-program refinement theorem.
* Same regenerateable #1633 independent exact integer/rational/Rust
  fixture, whole-file and each group hash verified, **88,061** mixed
  inputs (71,677 standalone plus two 8,192 timing corpora). The new
  hardware packet and both new scoped references each execute all
  88,061 base rows and10,746 extra MXCSR canary calls (10 actual
  supported modes), total98,807 each. All three exact result/ABI/FP
  observation digests identical. Nonvolatile RBX/RBP/R12–15, SP,
  full incoming/restored MXCSR and original observer state verified.
  Actual stock producer full6606B loaded pre/post and9 original
  relocations; actual zero-import/zero-relocation single-leaf packet
  bound through existing original layout binder for byte custody,
  sealed and RX124B pre/post. Changed linked consumer refused.
* Actual QEMU10.0.13 AArch64 producer stock re-emitted archive bytes
  unchanged, linked6584B/9 original CALL26, **163** guest producer
  calls. Whole raw mixed packet108B exact loaded text, no relocation.
  **88,061** base and8,358 additional canary rows, total **96,419**
  actual A64 guest calls, every result exact. X0 result, X1/X2
  unchanged, X30/SP/X18/X19–29/D8–15, complete FPCR/FPSR and original
  observer state restored. Existing actual scalar ABI observer
  original bytes retained; only two instructions transfer/read X2
  in appended context and one GNU macro terminator adaptation
  (exact inverse verified). Eight requested canary modes, mode6
  unsupported trap-enable bits read back0, seven distinct effective
  mode contexts. Three changed linked producer/consumer byte controls
  refused before execution; host/guest limits CPU30s,
  AS256MiB/stack8MiB/FS16MiB/FD32/core0, actual exit0 stderr0.
  A64 guest is not physical ARM, macOS/Android or installed runtime.

## Actual same-workload performance evidence

Prior #1633 was a correct pure-bit arithmetic implementation but actual
negative CPU time vs hardware references was ~349/443x slower ordinary
and ~115/152x slower wide. Retain it exactly. This separate candidate
is a fixed fused-**scope** (not FMA) hardware lowering for the same
workload, not a generalized optimizer.

Exactly same prior verified pure HIA/Rust/C++ images (actual binary
SHA-256 matched) reused. New scoped Rust/C++ comparators additionally
provide same one MXCSR save/private RNE/restore behavior and canonical
NaN semantics; actual disassembly verifies exactly STMXCSR, LDMXCSR,
MULSD, ADDSD, SUBSD, DIVSD, SQRTSD, LDMXCSR, no FMA, and full actual
mode-canary result/ABI equality. Original unscoped Rust/C++ references
remain as different environment-contract baselines. The benchmark
verifies all 88,061 inputs per six arms; same exact row order and outer
raw triple ABI. Native x86-64 process on Dot executor (not QEMU,
no bare-metal identity claim), one own CPU affinity, RNE/FTZ0/DAZ0.
Six balanced Latin rotations including every arm once in every slot
and all ordered neighboring pairs. Prior coarse process CPU clock
granularity already established: pure32 vs all hardware2048 repeats
of each corpus, exact per-call normalization and all FNV checksums.
Two corpora, 72 actual raw timed samples, each corpus 1,572,864 pure
calls and100,663,296 each hardware arm.

Median native process CPU ns per mixed call:

| Corpus | Pure HIA | HIA HW packet | Rust | C++ | Scoped Rust | Scoped C++ |
|---|---:|---:|---:|---:|---:|---:|
| Normal | 2488.17 | 8.345 | 6.675 | 5.483 | 9.178 | 9.774 |
| Wide signed/raw/subnormal | 1884.13 | 13.112 | 12.395 | 9.894 | 15.497 | 15.020 |

Median **paired normalized** Packet/Pure ratios0.003391/0.006955
(~295x/~144x faster). Packet/unscoped Rust1.232/1.057,
Packet/unscoped C++1.522/1.306 (slower with stronger private env).
Packet/scoped Rust0.896/0.840 and Packet/scoped C++0.854/0.858
(~10–16% lower CPU time than matched env-preservation references
in this finite workload), not a universal claim. All negative
unscoped results retained. Ratios are medians of six paired per-call
ratios, not ratios of unrelated medians.

For contextual source choice, pure integer fallback remains a useful
portable correctness reference; hardware packet is appropriate only for
the explicitly reviewed exact five-op shape and supported target
conditions. Agent runtime should discover the distinction and select
with evidence; no automatic selection, public catalog or default
promotion is made here. A typed/general FP lowering and full semantic/
machine validation remain separate blockers.

## Reproduce

Use exact clean stock Core source and immutable ancestors, existing
Z3 4.15.4, Rust1.95, GCC/G++14.2, official Debian toolcache.
Regenerate original #1633 fixture and x64 images with its prior qualifier;
this experiment verifies exact report and actual image SHA. Fresh outputs
outside stock checkout.

```sh
python3 -I -B EXP/qualify_mixed.py --hepta CORE --z3-package Z3 --rustc RUSTC --prior-dir COALESCED --output NEW_X64
python3 -I -B EXP/qualify_a64.py --hepta CORE --full-experiment NEW_X64 --fixture COALESCED/fixture.bin --toolcache AARCH64_CACHE --output NEW_A64
```

Actual report47,613 SHA256
6913231da62218b9945fdea57e5a60829f9d86ed0a3e0169fd8770acb3962078
and A64 guest report9,140 SHA256
05035c06125e1b13870050cc7df40cb9c2fd5296ef7779d8fca3ce37fba554dc,
proof queries, exact six-machine-artifact archive, source/observers,
two scoped reference sources and raw timed samples are preserved.
No bulky private fixture, private paths, ordinary typed FP or
production/owner/default change.
