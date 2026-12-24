# Explicit integer classification and hardware IEEE partial order packets

Exact stock Hepta #1549 source
`50fa70272c8f5528172b644b21d3d5630890e451` tree
`7525e5bbc2edd81efe5c127950244954aa06df04`. Original previous pure
classification/partial-order experiment #1587 tree
`452807ef5013df89eccb1672aaa6de34cc153ebb` (the exact experiment subtree
`ead230b609fcc83a96070a9e2f8b077c424fb4a9` also appears unchanged on
#1664). Additive only; no ordinary typed/profile/default/runtime/owner
changes or installed production claim.

Class codes u32: zero=0, subnormal=1, normal=2, infinity=3, NaN=4.
Order codes u32: less=0, equal=1, greater=2, unordered=3. Raw u64
integer-register arguments. Any NaN, including signaling NaN, is unordered,
even with identical input payloads. Positive and negative zero compare
equal. This is **partial order**, not total order, IEEE minNum/maxNum or
a min/max tie/sign selection policy. The pure classification and order
exports and all previous numerical conversion APIs remain unchanged.

The class packet is an integer magnitude threshold only (no FP needed).
Its exact conditional branches target the single ret. The order packet
uses UCOMISD or FCMP with saved original FP state, private selected RNE,
masked traps/default control/no flush, then exact original MXCSR or FPCR/
FPSR restoration. x64 LEA restores private stack while preserving condition
flags; CF then ZF then PF unordered override. A64 CSEL uses MI then EQ then VS
unordered override. Integer condition flags/NZCV are caller-clobbered per
ordinary ABI, not promised preserved; all saved FP control/status bits
and nonvolatile ABI state are observed restored.

3 fresh UNSAT queries compare exact previous canonical pure source to
class thresholds and selected UCOMISD/FCMP flags. Three actual SAT negative
counterexamples reject unordered override omission, raw signed-zero equality,
and reversed A64 unordered predicate. Prior seven source proofs retained.
These obligations assume selected ISA condition flag semantics, not complete
silicon/ISA or whole backend refinement.

Actual 221 stock VM/x64/A64 packet producer calls each, 306 independent
one-byte and extent decoder rejections plus mutated linked image controls,
exact loaded text before/after. 77,870 class and 100,466 order rows
(24,622 and 22,642 original exact independent native rows reconstructed
and compared by SHA; additional exponent/sign, random, near-neighbor,
NaN payloads with independent precise integer and Rust references).
The expanded run adds 16,384 distinct generated signed subnormal and
signaling/quiet NaN class payloads. Actual 187,920 x64 and 186,722 A64 guest
calls with mode/ABI checks. Original A64 30s CPU/256MiB address space/
8MiB stack/16MiB file/32FD/core0 hard caps observed inside/outside guest.
No physical ARM execution. Ordinary typed f32/f64/vector refusals unchanged.

Reproduce `qualify.py --hepta <exact stock> --prior <#1587 actual-bound
output> --toolcache <original pinned ARM64 toolcache> --z3-package
<Z3 4.15.4> --rustc <same Rust 1.95 executable> --output <fresh external
dir>` with Python `-I -B`. Actual report uncompressed 72,746 bytes SHA256
`19031bbc32fe8cf8d8a1456f2265f03b90d97fa609800688e380a72bb96cb165`.
The initial smaller 98-nonnormal-row qualification/benchmark remain
separately labeled, same exact machine archive. Before the initial report
was finalized an isolated report variable shadowing error was corrected
and the entire qualification rerun; an isolated benchmark cleanup import
error was also corrected and benchmark rerun. Neither affected admission
or selected machine bytes.

## Actual matched performance

Same raw u64 inputs/u32 results, correct unary/binary caller arity.
Prior pure HIA, packet HIA, Rust/C++ unscoped and independently scoped
comparators. Scoped references save/restore caller FP state; classification
itself needs no FP scope, so unscoped comparison is also retained and should
be preferred for comparing integer class paths. All 178,336 rows × six
arms (1,070,016 correctness calls), plus 5,292 and 5,490 additional mode/ABI
checks per scoped compiler (class/order). Up to 8,192 evenly spaced rows
in each expanded stratum (normal population 61,388; nonnormal 16,482;
ordered 91,223; unordered 9,243), six balanced rotations; 144 timing rows.
Exact sealed images and packet loaded bytes pre/post checked.

Expanded paired median process CPU packet/pure .234–.562 (1.8–4.3x
faster), but classification near parity with unscoped C++/Rust except
nonnormal Rust .75 ratio. Hardware comparator is slower than unscoped Rust
(4.00–4.50x) and C++ (~2.50x) due to environment obligations, near parity
with scoped C++ (.90–1.00) and ~1.12–1.13x slower than scoped Rust. These
negative measurements are explicitly preserved. Neither an unconditional
hardware win nor a universal C++/Rust performance claim. Shared virtual
host clock noise (CPU and wall measured separately); all original samples
and ratio calculations provided. Expanded report uncompressed 46,924 bytes
SHA256 `db2f5d1edeee201e1559a6d28e509c71bf3fb3351ee42729d2654fcc7e29504f`.
Initial smaller corpus report (e8d9a4b6…) and initial benchmark
(fbfe262f…) are retained for comparison, not silently discarded.
