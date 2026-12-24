# Compact ordered HIA internal tuple/void ARM64 calls

Independent explicit non-default candidate on exact #1653
1a929ec179d43380ed7841918ce9da125ee125b0/tree
fb1d6cf4aec5aa6ec151d57efb2a9007e5a765ae. Original HCFG6403 source,
raw profile, original machine verifiers, compact CALL/tail and blocked
HCFG6409 proof unchanged. No production, owner, install or default.

Actual unchanged original ordinary stock `tuple_call` and
`hia_pair_recombine` sources and their original `pair`/`no_result`
helpers. Host original semantic verifier plus original native HCFG6403
JSON packet source author. New explicit restricted profile one block per
function, reachable ranked acyclic ≤4 funcs and ≤4 u64 params/ops,
≤8 dense local slots incl actual 0/1/2 call results; only pure
const/add/sub/mul/call, public one u64 return, internal void/one/two
ordered u64. Full original raw packet validator plus narrower scope
and reachability before any output/workspace write. Native HIA resolves
full compact function starts and direct BL, leaf stack-free and
nonleaf SSA x19–26 with exact aligned saved-register + LR frame.
Void returns no result assumption and no reserved result slot; ordered
2-word leaf uses x13/x14 parallel stage before x0/x1 (original pair
returns swapped b,a). Nonleaf collects x0/x1 into independent dense
callee-saved slots, no per-SSA stack loads/stores. No host target code
selection or generic ABI extension.

New exact source22 funcs/262 blocks/925ops, direct helper171800B and
closed glibc DSO199288B duplicate object/link and final repeat exact;
independent full30 spans/159 internal/22 abort calls, sole f0 export,
GLIBC_2.17 abort only, exact RX/NX/RELRO/NOW controls. Actual16
source/manually observed helper calls (6 positive,10 raw exact no-write
refusals), exact original packets. Stock unchanged container emits one
exact empty `.rela.text` topology and zero relocation entries. Actual
independent supplied machine decoder finds all complete RET ranges and
exact BL target, arguments, all previously proven callee summaries;
checks caller-clobbers and both ordered words.75 direct UNSAT across5
functions /3 calls, incl6 ordered return obligations; void no return
assumption, x18/x19–29/LR/SP restored. Six actual machine controls (2
wrong ordered value SAT,2 wrong BL target refusals,2 wrong LR structural
refusals), no mutant execution.

| Exact original Core fixture | Prior native HCFG6403 bytes | Compact bytes | frame prior/max new |
| --- | ---: | ---: | ---: |
| tuple_call |864|124|80/48|
| hia_pair_recombine |576|128|80/64|
| Total |1440|252| |

82.5% actual same-source complete text reduction (360→63 instructions),
no emulator timing or physical performance claim. Actual new static
Linux AArch64 QEMU ELF17808B SHA
0435fc9245c8c25e0f6745e517aacfd5b842d02c1b25a933a11be1313d38385f,
162/162 unchanged original typed calls and independent Core oracle,
x0/x18/x19–29/SP observer,4 complete private RX nonwritable before/after
ranges,24 mapping controls. Exact generated→linked→loaded bytes and
original CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 host
limits + guest readiness, exit0/stderr0. Independent persisted readback
all16 helpers/10 no-write,75 direct proofs incl6 ordered return,162
actual target calls/4 RX. No actual direct public two-return ABI,
physical ARM64/Mac/Android/Windows, complete compiler selfhost,
production or absolute safety qualification. DENY_ALL.
