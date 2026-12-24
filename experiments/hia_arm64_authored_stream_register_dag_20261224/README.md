# Native HIA streamed AArch64 pure SSA caller-register planner

Independent explicit experiment on the #1706 detached-feature-descriptor
descendant source. No ordinary Core/plan/default/owner/loader/effect changes.
Same exact #1712 source corpus
beb1fcb6898db8ddb7627ab3ce01d1e5e31ebb0b (1114 graphs, tracked gzip blob
bf54342a2828ab94c4f2145f2683987314e32ca7) and #1715
87cfd1366aaf13127898133010f4fb62444a8e60 (tree
0b6c7bcfa30817347c402fdfebdc00840a08187b, tracked gzip blob
ca91b24f2e7edd55877733830e8bb468efb0135c) containing the same 1114 and
eight genuine x64 register pressure refusals. Original compressed report
bytes independently fetched by GitHub and exactly compared with retained
gzip; raw reports re-read by original SHA; all 1122 canonical ordinary
v8 Core SHA and input graph order exactly matched. No fixture rewritten.

Native HIA planner `stream_register_a64.hepta` source SHA
f5c830094e990aeff17ed325b9ff630da640aeb5183ab10eed007c40c5fd5c7d,
Core SHA2d579a706b3d08e2471021b300cb24fdcd63b32b767dbd429925e433877216be,
9 functions/93 blocks/315 ops. Native backwards frontier over up to32
ordinary pure scalar SSA operations (add/sub/mul/and/or/xor), no
caller-trusted liveness. Two 54-bit maps (nine 6-bit value IDs each;
empty63), exact ordered forward state and 3-operand word selection,
X0–X17 caller registers only, no X18, stack, memory, spill, calls or
implicit fallback in generated subject. X0/X1 raw u64 arguments and X0
result, original 3-operand semantics with no commutative swapping.
Source IDs, widths, row/ctrl/mask/map bounds and duplicate/missing
values checked before generating any word/map. Dead rows emit zero
words and leave both maps unchanged; invalid q/row/map/pressure
returns sentinel, not partial output. Return directly or actual ORR
MOV alias followed by RET. Host independently verifies ordinary source
and frames corpus; actual **guest HIA machine producer** supplies every
frontier/word/map, not Python machine-code selection. Stock ELF
container packing is hosted, not claimed native container code.

Actual direct source planner emitted duplicate exact ELF object27752B
SHAce1ea14053b7ce4ce9dbf6a15f46fd6bcfc5af2a694c838c2383d9663207c4e1;
25980B planner text,13 linked spans,15 internal and9 named abort BL
relocations, full exact nonreloc comparison. Authentic static Linux
AArch64 guest ELF SHA
c12dd9c7e54b4920e8cae2e89b4cdd1416bbd88b83ba4762672d83873ea716fe.
Actual fresh 12 QEMU planner batches use unchanged original host/guest
CPU10/AS256MiB/STACK8MiB/FSIZE16MiB/NOFILE32/CORE0/dumpability0
and readiness/release/20s wall gate, exact entire linked text before
and after, genuine original cross GCC/libc/ld only independent caller
and native link.99,287 actual native queries (9259 frontier,2245 initial,
83292 step,4491 finish);57,140 actual atomic negative-query sentinel
returns including both map bounds, malformed row and selector, missing
/duplicate input map, and synthetic full-18-register pressure (three
word/map queries all refuse). All1122 ordinary graphs admitted,
including all eight exact x64 pressure cases, A64 frontier max17 and
actual highest X16. Those eight actual A64 successes do not convert
the prior x64 explicit pressure refusals to successes.

Independent supplied word/field decoder and ordered per-live-value
bitvector structure at every row, full complete machine decode and
actual all-input final BV proof:1122 UNSAT, zero UNKNOWN. 22 actual
supplied-op mutation SAT witnesses, never executed. 12 independent
hosted ELF container outputs from exact **guest output words**, not
reference/re-emission, all complete live bytes, symbols and no
relocations checked. Total subject text19416B (same original1114
subset18584B; eight extra832B); no cross-ISA timing inference.
Actual prior unchanged stock wide-DAG C/ABI assembly/link auditor
sources from #1702
`experiments/hia_a64_native_wide_pure_dag_20261224/{observe.c,abi.S,verify_link.py}`
are explicitly SHA-pinned and used without behavioral alterations.
12 actual capped QEMU target observer processes,63954 actual subject
calls (57 per exact program), all X0 expected values and actual
GPR/x18/LR/SP integer ABI observed with complete actual generated
object→linked→loaded text before/after, exit0/stderr0. Static images
no RWX and nonexec stack; no claim that actual mapping permissions or
FP/vector state were separately measured by this integer-only caller.

Independent persisted readback:1122 proof/99287 planner queries/
57140 refusals/22 SAT witness counterexamples/12 generated actual
ELF objects/63954 actual ABI rows/24 original cap receipts. Initial
persisted readback-only failure due new Python tuple vs restored JSON
list comparison retained: independent canonical comparison showed all
rows exactly equal; only new replay comparison corrected to exact
canonical JSON byte equality, no target run or gate/proof changes.
Retained actual guest binary transcripts and exact object bytes in
evidence archive; private retained original target fixture binaries
and linked executable bodies are not republished; their exact
deterministic fixture hashes/link/terminal receipts retained.

Reproduce with explicit pinned stock source and prior stock wide
harness directory, exact two historical gzip reports, existing
authenticated isolated Debian cross toolcache, a new output directory:
`python -B run_actual.py --tool-root ... --prior-harness ... --stream-report ... --register-report ... --out ...`.
`readback.py` rereads persisted target bytes and proof without execution.
No physical ARM64/Mac/Android/Windows, general register allocation/ABI,
full native selfhost, installable runtime, performance dominance or
production. DENY_ALL.
