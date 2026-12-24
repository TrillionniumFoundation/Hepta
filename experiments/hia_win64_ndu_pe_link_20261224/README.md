# Genuine selected Win64 PE/CRT import link, cross-compiled observer only

Separate next evidence on unchanged #1503 Win64 direct object (201 original
v9 functions, 2084 blocks, 11323 ops, actual direct COFF SHA
edb4658e9dde3e705694c950de4cbd4939474488774e49cd0fd1d90018e5a262).
This is the genuine Windows-target PE link using authentic official MinGW
import library, not the preceding deliberately nonfunctional trap-only PE.

Authenticated Debian trixie historical signed archive reverified using existing
trusted Debian keyring (three signing fingerprints, exact Release and index).
Six exact official MinGW packages downloaded and verified by signed index
SHA256/size and extracted only into new workspace paths. No host package
installation or scripts. Actual MinGW GNU ld2.44 linked only the exact COFF,
two-export definition and real official MSVCRT import library (no HIA
machine body through GCC, no trap placeholders). DLL 882638 bytes exact SHA
bd60d5f36792db6be4e05ab50cd6b3585c60d968f00c410996074028f7744f08,
independent full rebuild byte-identical. No initializer or TLS. The PE
imports **msvcrt.dll** by name; actual Windows CRT implementation/resolution
has not executed. It is not a Windows runtime qualification.

Independent binary audit confirms all 203 HIA unwind rows and 609 exact
begin/end/unwind RVAs, exact complete 3236 unwind data bytes, 1207 actual
REL32 instructions (840 internal, 367 five actual named import thunks with
RIP-relative IAT endpoint bound), all 843693 nonrelocation HIA bytes
unchanged, exactly two exported entry RVAs and all section permissions
nonwritable/no RWX. The image has NX/DYNAMIC_BASE/HIGH_ENTROPY_VA flags but
no base relocation directory; no general ASLR/relocation/loader claim.
Eight supplied original actual-image byte mutations (body, unwind RVA,
unwind code, thunk, import name, initial IAT, section RWX, export RVA)
are independently refused. None of the mutated or linked PE files executed.

The independent Win64-target C/assembly observer is actually cross-compiled
by authentic official MinGW GCC14.2 (strict warnings and actual PE imports).
A separate rebuild is byte-identical, exact observer EXE 253873 bytes SHA
ced53244bf76478ddd042a22df572eadcbbad085009c8b51487523529912ab24.
Actual observer's PE unwind record has all 30 codes incl. eight saved
nonvolatile GPRs, full XMM6–15, fixed 280-byte allocation. Actual imports
include the genuine Windows loader, VirtualAlloc/Protect/Query and
RtlLookupFunctionEntry APIs. The observer source intends to verify exact
loaded HIA text, all 203 real lookup entries, five resolved CRT IAT entries,
eight-register/ten-XMM/FP/stack canaries, guarded readonly/exclusive buffers,
all eleven original previous-provider-binding replay rows. These are
**proposed target tests**, not observations; no execution or Windows
provider binding is claimed. Before any future authorized target execution,
externally verify exact DLL, observer and original prior fixture corpus
SHA 663432a08076e445487a2acfc2ed3a4e9d7c0e96b2889a8a9b7c0758b5a18bfe;
a changed build cannot inherit evidence.

Actual Wine isolation preflight failed: bwrap new user+network namespace
returned exit1 (loopback: Failed to create NETLINK_ROUTE socket: Operation
not permitted). No Wine packages/prefix were acquired, no alternative
isolation or restriction bypass attempted, no Windows/Wine process
executed. The real Windows hosted jobs remain unqualified; no rerun.

## Reproduce source/static evidence only

- official_mingw.py uses the same authenticated historical archive as
  the Linux ARM64 QEMU experiment, independently checks all signatures and
  package bytes, refuses changed snapshot or disk limits.
- build.py uses exact #1503 original COFF and the authentic MinGW tool
  root; no external assembler/compiler of HIA source. Independently
  re-verifies actual image and exact expected hash.
- audit_pe.py and negative_pe.py inspect actual supplied file bytes.
- cross_observer.py compiles the independent observer only, verifies exact
  compiler tooling, actual resulting PE identity, import and unwind rows,
  without launching an executable.

This closes one genuine Windows-target PE import/link and finite actual
cross-compile boundary, **not** Windows/Wine runtime execution, OS/CRT
unwind behavior, general foreign ABI, production, native selfhost, absolute
safety or universal performance. DENY_ALL.

Source custody controls: assertion-based acquisition/link/cross-compile refuse
optimized Python before argument processing. The observer C and assembly source
SHA256 values must match the independently recorded inputs before any compiler
process or output directory is created. Link and compiler consume captured
private source/object copies, not unchecked later reads; their bytes are
rechecked afterwards. The mutation driver requires the original pinned COFF
and PE identities before injecting its eight independent structural mutations.
The compiler runs with a closed environment and resolves the pinned official
cc1, assembler, collect2 and linker paths before cross-compilation.
