# Exact HIA bootstrap and ARM64 author boundary inventory

Current source is integrated Hepta #1549
50fa70272c8f5528172b644b21d3d5630890e451,
tree 7525e5bbc2edd81efe5c127950244954aa06df04.

Actual source inspection independently regenerates the entire checked
468,872-byte HIA compiler from the existing development author, byte-for-byte.
The canonical HIA source has 126 functions, 1,520 blocks, 8,057 operations,
1,815 direct call sites (630 unique edges), all 126 reachable from compile.
The source call topology has 48 direct callers of named byte-emission sinks
and 60 functions that reach those sinks transitively. These are candidates
requiring dependency review, not a claim all 60 are target-dependent.

The checked HIA source truly implements its admitted scanner, verifier
and original x86 emitter. The Python development author regenerates that
source; it is not the B1/B2/B3 compiler. Original cold qualification's
build_seed explicitly uses Python assembly/verification/direct emission
plus GNU ld for B0, and the subsequent native chain uses prior HIA-generated
images. Independent Python oracles do not produce those successor images.
Exact #1549 physical fresh evidence is #1553/#1555/#1557/#1558;
this source inventory neither inherits nor reruns those observations.

ARM64 boundary: all four existing checked HIA-authored ARM64 helper programs
(encoding, object container, scalar lowering, scalar packet) are actually
admitted by unchanged stock Linux x86-64 and AArch64 direct emitters;
eight ELF objects have exact bytes and digests in the separate inventory.
That is only construction, not execution. Actual whole original compiler
on ARM64 with original x86 successor is independently #1552.
Neither evidence constitutes general ARM64 selfhosting.

Prioritized target work:
1. Preserve exact checked source, explicit B0 trust boundary and native
   generation proof; eliminate hosted author/oracle dependence only with
   independently checked replacement, not by hiding the role.
2. Separate target-independent parse/type/CFG and target-specific machine
   emission and object publication, using the actual call topology as a
   review map. Existing finite A64 authored components are real reusable
   steps, not a replacement for the original general x86 emitter.
3. Broaden target domain via explicit language capabilities, with per-target
   full original and modified fixed-point tests, matching actual output and
   independent execution. Do not treat host architecture as target output.
4. Keep full compiler, portable native machine path, installed Runtime/MCP
   and arbitrary-program formal refinement separate. Finite source/target
   results do not establish absolute safety, deployment or universal speed.

Reproduce both audits from a clean matching #1549 checkout:

    python -B audit_bootstrap_dependencies.py HEPTA NEW_TOPOLOGY_REPORT.json
    python -B audit_arm64_author_inventory.py HEPTA NEW_OBJECT_OUTPUT_DIR

No existing source or default route is changed by this evidence.
