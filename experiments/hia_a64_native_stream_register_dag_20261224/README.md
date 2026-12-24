# Explicit native HIA streaming nine-register AArch64 pure word planner

A separate exact source experiment on Hepta #1702
5eeb378bf008d70921eef9cae3702146a9a755a6, tree
ac8903994ea8e0fb5646b56dea26416c9cecf88b, complete source SUPPORT
44adb9b08d025712a4a17048790dd91bfde4b32c753c00b89dcd3e6847d555f2
(3724 members independently read before/after). It does not inherit
#1702's separate cold acceptance. No default/installed/owner change.

## Domain and custody

#1710's actual A64 wide pure two-word descriptor remains 1–8 operations.
This independent explicit streaming profile admits the exact original
two-parameter 1–32-op pure u64 DAG source graphs of #1715, all six
wrapping add/sub/mul/and/or/xor operations, no memory, calls, effect,
signed/FP/SIMD or broader ABI. The backwards live-frontier interface
accepts a single original 15-bit typed descriptor row; forward step
uses a 54-bit packed register map with nine entries of six bits,
63 sentinel empty, x0/x1/x9–x15 only. Native HIA calculates the
frontier, validity and all actual A64 instruction words. Three-address
form allows dead right operand reuse even for subtraction without
operand swap. Malformed inputs or actual full pressure return UINT64_MAX,
no fallback or partial target execution. The original 32-op x64
register profile remains separate; no performance claim across ISA.

The exact #1715 public ACTUAL.json.gz artifact at
87cfd1366aaf13127898133010f4fb62444a8e60, path
experiments/hia_x64_native_stream_register_dag_20261224/ACTUAL.json.gz,
Git blob ca91b24f2e7edd55877733830e8bb468efb0135c and SHA256
d16b7b83ae75775de4ad25342b62daaa6cddaf2ee461326afbaabb4be20cba13
provides the 1114 originally accepted source graphs and independent
eight pressure control graphs. Every canonical Core SHA is checked
against that exact public source; no new graph selected after observing
results.

## Independent actual qualification

Native HIA generated source SHA3cde4da708a407187f2a3b0aa008225e52dea53459fb25e55e4499f6ebd423d5
and Core869ae21812a4d95a156ef1885e5470b62a528a8decd26389289d3579c9f9d5a7;
two author regenerations exact. Actual x86-64-host native planner
90,434 queries, 55,990 malformed row/state/extent controls. All 1,114
original source graphs accepted, all eight explicit pressure graphs
refused with independent absence of any available/dead slot,
60 actual dead-right SUB register reuse events. The actual supplied A64
words are independently decoded (allowed opcode, exact ordered operand
registers, physical register set, RET and terminal move). Every live
value after each emitted word equals its independently interned
ordered source expression DAG; full final byte decode yields the
identical ordered expression DAG. This constructive structural
induction proves equality for all 64-bit argument bits over these
pure modular operations, with no commutative rewrite or SMT timeout
claimed as UNSAT. 16 mutated arithmetic words have independently
computed concrete counterexamples and are never executed. No universal
compiler soundness claim.

Actual ARM64 host-planner words are the same source-derived HIA Core;
x64 object e184a55bdd18f1f4771f0b2d9f166b4b951013b84c3ea16aed8350e4a56f3b8c,
A64 object 6f51ebe40d20ba8698e4cfda27e1670fd6dc39e6b953e97adadff2846c8edb64.
Authenticated cross GNU GCC/ld plus real Debian QEMU guest: 45 fresh
bounded planner batches, all 90,434 native A64 host-planner results
exact against x64 host fixture; 12 genuine generated ELF target
modules, 63,498 actual pure ABI arithmetic calls. Whole object text,
all static link CALL26 and full loaded text before/after checked, x0
correct, x18/x19–29/SP/LR verified. Original CPU10/AS256MiB/STACK8MiB/
FSIZE16MiB/NOFILE32/CORE0, exact host+guest readback and guest
dumpability0, 5s bounded readiness / 20s outer wall/guest alarm,
all terminal exit0/stderr0. Independent retained readback recomputes
every native planner fixture result via a separate pure reference,
every target fixture result via original ordered arithmetic,
all complete fixture/output hashes and exact terminal/cap records.
All 18,584 A64 text bytes came from the actual HIA native planner.
Raw private fixture/objects preserved locally; the compact public
records bind their exact identities.

## Reproduction

Use exact #1702 read-only source checkout and the exact prior public
artifact, and a fresh private scratch directory containing these
experiment sources. Copy the exact prior compressed artifact to the
scratch directory then `base64 -w0 ACTUAL.json.gz > source-x64-1715.b64`.
Run `python -B author.py <source-checkout> stream_register_a64.hepta`
(on a fresh output path; compare to checked-in authored bytes), then
`python -B verify.py <source-checkout> <scratch>`,
`python -B observe_a64.py <scratch> <authenticated-cross-tool-root>`,
and `python -B readback.py <scratch>`. The existing checked-in HIA
source can also be copied to a fresh scratch path and verified directly.
Five assertion-dependent CLI programs refuse optimized Python before
options. Ambient native manifest/helper/private producer contexts
refused before hosted assembly. Original gates never relaxed.

Finite emulated Linux ARM64 only; original pure fixtures and
LP64 integers only. No physical Android/Mac, complete native A64
compiler/selfhost, default/installed authority, or production.

The original ABI method is the Arm [AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst)
and [AAELF64](https://github.com/ARM-software/abi-aa/blob/main/aaelf64/aaelf64.rst)
register/ELF framework; actual observation scope is the explicit
finite closed subset above.
