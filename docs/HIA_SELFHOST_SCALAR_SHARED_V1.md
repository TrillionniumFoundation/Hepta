# Finite selfhost scalar shared output, version 1

This explicit standalone API compiles primitive HIA Core through an
operator-pinned native HIA compiler, links its actual object bytes, independently
validates the final image, and only then publishes a new shared file. It closes
a finite object-to-checked-shared boundary. It does not enable a new MCP
producer, evaluate/adopt route, production installation, or whole native worker.

## Declared source and machine scope

The admitted Core has exactly one function, one block, one unsigned u8 argument
and one u8 result, no effects, and at most 64 operations. Supported operations
are const, wrapping add/sub/mul, bit.and/or/xor/not. Input must explicitly use
primitive Core v8. There are no borrowed ranges, resources, general calls,
loops, foreign exports, agent machine plans or implicit optimization.

The actual selfhost object has an internal body prefix and one public wrapper
symbol covering the suffix. The wrapper makes exactly one direct call to the
body at text offset zero. Both regions end in RET. The independent binding
rejects other branches/exits, imports, relocations, additional loader symbols,
startup hooks, text changes and unreviewed load authorities. The whole text,
including the body without its own symbol, is bound to one executable mapping.

The original canonical two-function/abort layout and the existing pure leaf
layout remain separate. Their default decoder does not admit the new exact
selfhost spellings. This profile adds only MOV RAX,[RSP] for the compiler's stack
probe and the REX.W accumulator AND RAX,sign-extended imm32 spelling. Both use
the already modeled load/ALU semantics; no general SIB or narrow arithmetic
decoder is introduced.

## Public API

    from hashlib import sha256
    from pathlib import Path
    from hepta.hia_selfhost_scalar_shared import build_verified_selfhost_scalar_shared

    manifest = Path("/absolute/fresh-compiler/compiler-manifest.json")
    result = build_verified_selfhost_scalar_shared(
        program_core,
        "/absolute/existing-directory/subject.so",
        manifest=manifest,
        manifest_sha256=sha256(manifest.read_bytes()).hexdigest(),
        query_directory="/absolute/new-query-directory",
    )
    object_bytes = bytes.fromhex(result["object_bytes_hex"])

The manifest and executable must match the current source contract. An old
qualified compiler's manifest must not be rewritten to pretend it belongs to
the new source. Build the current compiler through the existing matching-source
cold workflow. The native compiler still owns source parsing, admission and
object encoding. The Python adapter owns public admission, process/path custody,
linking, proof orchestration and publication.

The object receipt is checked against the actual compiler stdout object. It is
never checked against, or relabeled as, the linked shared image. The result
retains object bytes separately from the final image hash, compiler identity,
linker identity and independent proof. The bounded hex field exists so a
standalone caller can retain the exact object for a later loaded-image binding.

The output must be a new path under an existing nonsymlink directory. One
original total deadline, at most 60 seconds, covers admission, selection,
compiler execution, linking, proof and publication. The native compiler
retains its at-most-30-second per-operation cap. Existing command cleanup is
reserved inside the total budget. A failed/unknown/refuted or late proof cannot
publish the shared image.

GNU ld links only the actual supplied object, without libc or CRT inputs.
Source, compiler selection, object bytes, final bytes, linker identity,
directory custody and publication are checked again before completion.

## Independent verification and actual use

The supplied-artifact layout is:

    hia.safe-core.pure-u8-selfhost-scalar.elf.x86_64.v1

The corresponding proof profile is:

    hia.safe-core.pure-u8-selfhost-scalar.supplied-elf.x86_64.v1

All five original obligations remain mandatory: nonvacuous caller assumptions,
memory bounds, SysV stack/register preservation, model termination, and exact
Core-to-final-image results and caller memory. The proof models arbitrary high
argument bits and requires a normalized complete RAX result. A C u8 call that
observes only AL is weaker evidence and cannot replace this requirement.

A build result does not authorize execution. A caller must first obtain the
fresh independent result, keep the actual object/final bytes, load an owned
sealed image, and call bind_loaded_safe_core_artifact with the explicit layout
before invoking the entry. That observer checks the exact wrapper offset,
sealed file, inode/file offset, whole executable bytes and mapping identity.
Keep the descriptor and loaded library alive through the calls. Recheck the
live binding afterwards when qualifying a finite campaign.

The Python Core/ISA/ELF models, Z3, CPython and its loaded-code correspondence,
linker/loader, OS and hardware remain assumptions. This is not a Lean proof of
the decoder or compiler, a whole-language soundness proof, an absolute safety
claim, or a guarantee for concurrency, signals, side channels or arbitrary
native callers.

## Qualification

The strict source/proof module is tests.test_hia_selfhost_scalar_shared. It
includes the retained real d03 identity object, unchanged old-profile refusal,
explicit instruction admission, independent proof without producer reemission,
a refuted different Core, and 1,024 complete-RAX calls after fresh proof and
whole-text loaded binding. The ordinary leaf tests remain in the same formal
gate, so the shared loader refactor is checked against that original behavior.

The actual compiler campaign is tools/qualify_hia_selfhost_scalar_shared.py.
It requires a clean frozen complete Git tree, its own matching cold report/B3
and a manifest built from that B3. It declares nine programs, 2,304 independent
Core/reference cases, 45 original SMT queries and 9,216 full-RAX native
observations across four input-high-bit patterns, all inside one 180-second
campaign. Each object is freshly emitted through the actual public API.
Complete source, original inputs, loaded bytes and descriptor cleanup are
checked before reporting PASS. The caller must supervise this original process
with a bounded process owner and retain any failed original attempt.

No result is claimed by this document before the exact-source campaign
completes. A successful standalone finite campaign does not qualify an Agent
or Runtime integration. The default object-only worker selection remains
unchanged. The separate opt-in profile is described in
[HIA_AGENT_SELFHOST_SHARED_V1.md](HIA_AGENT_SELFHOST_SHARED_V1.md); it requires
its own discovery, receipt, proof, replay and Runtime qualification and
explicitly does not enable shared evaluation or adoption.
