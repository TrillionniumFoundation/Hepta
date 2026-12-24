# Explicit compact register-direct HIA AArch64 internal calls

Independent experimental candidate on exact #1646
53fc497af81bf3909b2bb4e74d0b62555d5c388e/tree
b44d6cb79e2ff8ce992abc42c5066f59098090fd. No change to original
HCFG6402 profile/ABI/verifier, existing register leaf or original HCFG6409
blocked proof. Default/owner/production/install paths unchanged.

Consumes existing native canonical HCFG6402 packet on exact original
ordinary scalar call fixture Core (alpha and zeta closures; beta/gamma
internal helpers). Explicit subset: at most4 reachable functions, one
block each, ≤4 u64 args and ≤4 const/add/sub/mul/call ops, one u64 return,
ranks strictly descending at calls, no recursion, no other effects.
Native lowerer validates old full packet shape and stricter pure-op,
reachable single-block constraints before any output/workspace writes.

Leaf uses x0–3 arguments and x9–12 results, no machine stack. Nonleaf
SSA values live in x19–26, saving/restoring exactly assigned registers
and LR in one aligned frame; argument moves are safe from callee-saved
registers. Native HIA sizes complete function body, resolves fixed BL
addresses, emits actual AArch64 integer instruction words. No per-SSA
stack loads/stores or target instruction selection by a host compiler.
Original target container wraps full native text. Independent decoder
finds all function boundaries from actual RET; every actual BL must
match the exact Core callee, argument equivalence and previously proven
arbitrary-input callee summary. Actual caller-clobber, SP, full x0,
x18–30 preserved where required, no unsupported instruction. 112 direct
all-input UNSAT across 7 complete function ranges/7 BL calls; six
negative actual machine controls (two arithmetic SAT, two wrong BL
refusals, two wrong LR restoration structural refusals). None executed.

New native HIA helper21 functions/231 blocks/785 ops, exact A64 direct
object138408B, closed sole-f0/GLIBC_2.17 abort DSO199248B, duplicate
object and link byte identical; full independent relocation and RX/NX/
RELRO/NOW audit29 spans/129 internal/21 abort calls. Fresh 17 actual
native helper calls (6 positive, 11 malformed raw exact no-write),
original source packet not substituted, original generated target
object identities exact. First new object observer incorrectly rejected
any SHT_RELA section presence. Retained actual refusal; independent
comparison with immutable old original alpha/zeta showed exact sole
empty `.rela.text` stock section (zero relocation entries, type4/link3/
info1/alignment8/entsize24). Fresh independent observer verifies that
exact historical section topology, sole empty relocation section,
zero entries/no additional relocation section and byte identity with
first actual output. Old object/ABI validators untouched.

Actual exact same-source whole generated text:

| Fixture | Prior HCFG6402 bytes | compact bytes | prior/max new frame |
| --- | ---: | ---: | ---: |
| alpha |864|204|80/48|
| zeta |1152|300|80/48|
| Total |2016|504| |

75% reduction in actual complete text (504→126 instruction words);
no emulator timing or physical performance superiority claim.
Actual original Linux AArch64 static observer ELF28680B hash
1c2a74e746d78831255183215b3298b7d862ccbb3d8d4500bc51de49d4411b09,
all324/324 original typed calls and independent Core oracle cases, x0,
x18/x19–29/SP, 4 complete private RX nonwritable before/after ranges,
24 mapping parser controls. Exact generated→linked→loaded bytes,
all original CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0 host
limits and guest readiness, exit0/stderr0. Independent persisted evidence
readback all17 helpers/11 no-write,112 direct proofs,324 target and4 RX.
No physical ARM64, Mac/Android/Windows execution, broad ABI, whole
compiler selfhost, production or absolute safety claim. DENY_ALL.
