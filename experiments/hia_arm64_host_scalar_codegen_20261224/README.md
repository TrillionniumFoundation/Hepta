# Actual ARM64-hosted authored finite scalar packet → A64 code → object

Exact #1549 source checkout 50fa70272c8f5528172b644b21d3d5630890e451
tree7525e5bbc2edd81efe5c127950244954aa06df04; all 2313 original source
contract members independently checked, no source or capability changes.
Three existing authored HIA primitives freshly emitted with unchanged
stock direct Linux AArch64 backend and original f0 1MiB foreign manifest.
Exact original source files independently pinned:
arm64_scalar_packet.hepta (37 functions,2512 ops);
arm64_scalar_lowering.hepta (16 functions,736 ops);
arm64_object_container.hepta (12 functions,484 ops).
The existing installed owner/manifest remains linux-x86_64 restricted;
this is a separate explicit finite ARM64-host guest experiment, not an
owner/loader/install/authority change or native whole backend.

Actual independent object and Linux ARM64 glibc links:
- packet direct object5f8ed628… (292304B), DSO1ceb46f5…,
  39 original spans/279916 text, 381 private/wrapper and 37 abort calls;
- lowering objectfb6df6ff… (49184B), DSO14c59ec5…,
  18 spans/44896 text, 103 private/wrapper and 16 abort calls;
- container object13845026… (41832B), DSO7ce773fb…,
  15 spans/37792 text, 103 private/wrapper and 12 abort calls.
All actual HIA function bytes/call relocation relations independently
verified; only f0 dynamic export, sole named GLIBC_2.17 abort import,
RELRO/NOW/nonexec stack/no RWX. No generated output code passed through
Clang/GCC; only independent C/assembly test caller built by authenticated
cross GCC, same real glibc/QEMU from #1552.

Actual 11 **original frozen scalar workload fixtures**, independent retained
hosted reference identities derived from the existing source/fixture and
existing tests. All original JSON and HIALOW01 packet scratch/record bounds
unchanged (max packet workspace45302 on these cases). Every fresh guest f0
call independently gates same original host and guest exact six numeric
limits from #1552 (CPU10,AS256MiB,STACK8MiB,FSIZE16MiB,NOFILE32,CORE0 with
guest dumpability0). Parent only sends one-byte readiness after actual
host cap readback and guest exact readiness, no fallback. Source readonly,
separate exclusive guard-backed outputs/workspace; actual complete
AAPCS64 GPR,D,SP/LR/x18 and actual RX mapped full HIA/glibc text+inode
before/after each call. All actual terminal exit0/stderr0.

Each actual guest packet output (original canonical Core input) is exactly
the independent original HIALOW01 reference and is fed **unchanged as the
actual next lowerer input**, not the reference packet. Actual lowerer returns
exact complete original finite A64 machine instruction bytes and frame;
actual text is packed into original container wire (typed command/symbol
and raw actual text). Both actual native HIA container calls return
byte-identical original independent Android ELF and Mach-O native object
bytes. 44 actual fresh main helper calls (11 packet+11 lowerer+22 container),
11 ELF and 11 Mach-O actual generated objects; exact bytes retained in
evidence/actual-generated with identities. No output code execution in this
scope, no physical ARM64 device claim. First original fixture independently
repeated another four actual calls with exact object output.

Three additional genuine original malformed input controls under same exact
resource gate: duplicate JSON actual 0xfffffffc (original parser scratch
contract does not require unchanged output/workspace; observed changed
scratch explicitly retained), lowering and object-container wrong magic both
actual 0xfffffffd and output/workspace fully unchanged. No mutated machine
code executed. Independent retained readback verifies every actual 44
main calls, original input/packet/text/container actual chain joins,
all output/header/cursor/tail contracts, every actual generated object
against original independent references and exact defined symbol/no
undefined imports, 3 refusal rows and first-repeat object equality.

Finite A64-hosted A64 **code generation** is evidenced, not whole
ARM64 native backend/compiler selfhosting or all-language/global
optimization, absolute safety, installed MCP, production, or physical
Android/macOS execution. Output target filenames denote original native
object containers, not a physical target loader test. DENY_ALL.
