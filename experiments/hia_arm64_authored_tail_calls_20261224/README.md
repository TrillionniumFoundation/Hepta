# Explicit HIA terminal-tail AArch64 B plan

Independent non-default candidate on exact #1649
 a480f418d37f0356f52819698f86782d0434ae85/tree
6e6b3c8c452aafb48ee6015272cdc20ffae12e99. Original HCFG6402 source
transport, previous compact CALL and all prior verifiers and original
HCFG6409 proof HOLD unchanged. No default, owner, production or install.

New ordinary v8 pure scalar fixture source: `hia_tail_swap` exercises
reordered and repeated inputs through a two-function chain;
`hia_tail_chain` exercises three functions, both forward and backward
resolved branch targets and same source return. Exact old HCFG6402
native source packet authored fresh. At most4 reachable ranked
nonrecursive functions, one block each, ≤4 u64 args/≤4 ops, same u64
return. A nonleaf must be a sole terminal call with identical arity and
return type, unchanged argument values from original params (permutation/
repetition permitted), no retained local state or effect. Leafs limited
to pure const/add/sub/mul. Full original raw packet validity/rank and
new domain checked before any output or workspace write.

Native HIA stages incoming arguments to x9–12, copies into x0–3,
computes exact compact complete function starts and emits unconditional
`B` with fixed displacement instead of `BL`; no SP change, stack loads/
stores, LR change, calls or callee-saved writes. A leaf returns normally
using unchanged incoming LR. No recursion, no general tail conversion.
Independent supplied-byte decoder discovers complete functions at B/RET,
checks actual argument permutation, exact mapped target and previously
proven callee, all-input original Core equivalence and preserved x18–30.
79 direct UNSAT for new tail and 79 independently rerun using immutable
old verifier for actual prior compact BL on the same exact new source;
5 complete functions and 3 transfer destinations each, all widths u64.
Six actual wrong B target, B→BL and staged-argument controls refused
(2 SAT, 2 target refusal, 2 structural refusal), not executed.

New native HIA helper18 funcs/216 blocks/681 ops, direct exact object
125208B / closed glibc DSO133520B, duplicates byte identical (repeat
final pinned helper included); independent full 24 spans/108 internal/
18 abort relocation, f0 sole export, abort GLIBC_2.17 only, RX/NX/
RELRO/NOW audit. Actual20 helpers: 2 source packets,4 old/new raw
machine lowerer calls,4 unchanged container calls,10 exact raw no-write
refusals (including valid original nonterminal alpha). Exact original
sole empty `.rela.text` container topology and zero entries. Four actual
same-source object identities retained. No host compiler selects target
machine words.

| New ordinary fixture | Actual prior compact BL bytes | Actual new B bytes |
| --- | ---: | ---: |
| hia_tail_swap |104|44|
| hia_tail_chain |192|72|
| Total |296|116|

60.8% reduction of actual complete text (74→29 instructions), max
frame48→0, no timing or speed claim. The prior BL objects are proven
same-source comparison bytes, not newly executed targets in this campaign.
Actual new static Linux AArch64 QEMU observer ELF34856B hash
79307880bd891eea4606b72fba0dc749f04a4e61372102fbf420c54a0e7465b1,
432/432 new tail typed calls, independent Core oracle, x0/x18/x19–29/SP,
4 whole private RX nonwritable before/after ranges,24 mapping controls.
Exact generated→linked→loaded bytes, original CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0 plus guest readiness, exit0/stderr0; independent
persisted readback all20 helpers/10 no-write,79 old+79 new direct proofs,
432 new target calls and4 RX ranges. No physical ARM64/Mac/Android/Windows
execution, complete ABI, compiler selfhost, production or absolute safety
qualification. DENY_ALL.
