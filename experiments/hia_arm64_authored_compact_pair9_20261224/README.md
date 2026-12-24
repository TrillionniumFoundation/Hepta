# Compact exact nine-word AArch64 internal pair9 path

Independent non-default selected candidate on exact #1657
 d0a4e658d9f9820cb7b65247864b0004cb07cb03/tree
83115a54a7f14aef8530c38ac889dc68868ea140. Original #1617 HCFG6405
full source fixtures, original source-native packet, raw validator,
object container and prior verifier unchanged. Original HCFG6409 proof
HOLD retained, no production, default, authority or installation.

Two exact original full `hia_unified_branch` and `hia_unified_loop`
Core identities retained, including their original 9-arg internal
pair9 (ordered two-u64 result) and the original caller CFG, ranked
internal calls/void/loop. No source extraction/rewrite. New native HIA
lowerer requires the exact singular pair9 body shape (nine u64 args,
leaf four exact wrapping add/sub ops, exact operands and ordered return)
in addition to complete existing raw packet validation before writing.
A valid source outside that selected raw shape is refused even if the
original broad HCFG6405 admitted it. New compact machine path has
actual incoming ninth `LDR x9,[SP+0]`; four register ALU instruction
words from verified raw SSA operands, ordered MOV x0/x1 and RET.
No SP write/local frame, no stores/calls/LR changes in selected leaf.

Whole original images remain fixed geometry (2272/2208 text bytes,
original pair9 reserved spans480B at [1312,1792) and [1728,2208)). All
nonselected bytes exactly identical to immutable previous native HIA
object; all remaining bytes in new selected span exact NOP. No total
object/image code-size reduction claimed. The prior actual leaf
executes76 words (including padding, 34 non-NOP), new leaf8; selected
local aligned frame160→0, surrounding original caller frame160 remains.
This is a finite instruction count/frame comparison, not timing or
physical performance. Existing full original actual-byte proof rerun
unchanged and matched original receipt:110 UNSAT, including 5 actual
ninth outgoing argument joins and original caller CFG/ABI. Independent
new complete selected-byte decoder checks exact incoming stack word,
all-input ordered x0/x1 semantics (4 UNSAT) and x18–30 preservation (26
UNSAT); no SP/LR write, no other memory read or store. Strict exact outer
byte equality + same selected entry/response contract, not a rerun of
original decoder on modified text. Six actual mutant controls (2 wrong
ALU SAT,2 wrong SP offset structural refusal,2 changed outer byte
structural refusal); none executed.

Native selected helper22 funcs/294 blocks/1155 ops; actual direct
object180744B and glibc DSO199320B duplicate object/link exact and final
pinned repeat. Full independent31 spans/204 internal/22 abort calls,
sole f0 / GLIBC_2.17 abort import, exact RX/NX/RELRO/NOW. Actual16
native helpers (6 positive,10 no-write refusal) under original caps,
exact original packet/native target words/stock container. Exact sole
empty `.rela.text`, no reloc entries. Two same complete size actual
ELF objects retained. No host target instruction selection.

Actual real Linux AArch64 QEMU ELF24744B SHA
 d3c6c15a64cb86eb5bffdf470a7fd90cd03de20d1aabb3b538a56d2879ebde65,
98/98 exact original full typed cases, including original caller ninth
stack argument and neighboring canary; exact original nine-word C
observer and assembly source hashes unchanged. x0/x18/x19–29/SP;
4 whole private RX nonwritable loaded ranges before/after;24 mapping
controls; exact generated→linked→loaded bytes; original CPU10/AS256MiB/
STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 host limits and guest readiness,
exit0/stderr0. Independent persisted all16 helpers/10 no-write,110 old
full direct UNSAT,30 new selected direct UNSAT,98 actual target/4 RX.
No physical ARM64/Mac/Android/Windows, generic external ABI, general
optimizer, compiler selfhost, absolute safety or production. DENY_ALL.
