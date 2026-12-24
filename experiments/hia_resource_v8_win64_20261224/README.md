# Exact original v8 scalar resource: selected Win64 COFF and actual Linux Microsoft ABI

Same immutable #1510 source and descriptor as #1525 Linux ARM64 guest and
#1534 physical Mac/Android qualification:
a16ecafb4025e565d4a2876aa7f4099faab98339.
Original source SHA c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143,
descriptor 8559 bytes SHA
985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8,
primitive v8 Core SHA 18171a88b3f6bcb8c2855d76a17335f1e94bfdd5d83f842deb26dc3789ec9e02,
12 functions/30 blocks/4319 operations, empty effects. New separate explicit
exact-source profile, no source rewrite, ELF conversion, generic capability
or widening prior caps. Prior Win64 scalar-leaf API genuinely refuses both
original assembly bytes and canonical Core under its unchanged source cap;
prior selected eight-word NDU v9 owner also genuinely refuses. Three further
wrong source/descriptor/target selections independently refuse.

Actual direct AMD64 COFF SHA
ae353d11fb2cf9e35bbc7b9f1166361f073366331ccc9481b8d405d014a029b7
(135689 bytes), .text 132842 bytes SHA
a6990775e74143d26ac226ae8d9bac3c7a3b164ee846d2203c0e9641039863b9,
15 complete function spans, 15 version1 unwind rows, 45 ADDR32NB references.
Reuses reviewed primitive machine lowering and fixed-frame Windows target
frame/COFF writer, three public 0/0/1-word wrappers, full-width RCX argument
only for word lookup, full RAX u64 result, private RDI/RSI slot convention
and saved RDI/RSI/RBP throughout. Fixed source max frame4208 including
32-byte home, page probes before a single subtraction; original frame/text
caps retained. No stack arguments, foreign pointer input or generic ABI.

Independent actual supplied-object decoder and objdump cover complete
19895 instructions, 2179 in-function branch targets, 24 recognized actual
epilogue returns, 24 REL32 call sites (12 internal exact original source
callee sequence, 12 closed abort calls), all 15 actual unwind records and
the complete three public 0/1-word machine wrapper byte sequences. Six
actual COFF mutants refused (unwind, ADDR32NB, public input, probe,
call placeholder, source internal target). No mutant executed. This is
not general ISA refinement or all-input machine proof.

## Genuine Windows-target PE link, static only

Exact official authenticated historical MinGW binutils2.44/MSVCRT import
library from #1522 reused without installation. Actual original COFF linked
as 140619-byte PE32+ DLL SHA
7727224b17021ef5dd9b46b9f8e57f3dbf7eb04faaa948ceeb3c2f5632e40ca1.
No artificial trap placeholders; real named sole abort import into
msvcrt.dll through actual RIP/IAT thunk. Independently all 24 REL32 and
132746 nonrelocation HIA bytes, 15 unwind rows/45 RVAs/220 exact unwind
bytes, three export RVAs and actual PE section permissions checked.
No initializer/TLS, no RWX. NX/DYNAMIC_BASE/HIGH_ENTROPY_VA flags present
but no base relocation directory: no general loader/ASLR behavior claim.
Eight actual linked PE mutants independently refused and not executed.
Final-source exact COFF and actual CRT-linked PE independently reproduced
byte-identical. Windows/Wine execution remains absent.

## Actual Linux Microsoft calling convention diagnostic

The independently compiled earlier Linux x64 Microsoft ABI observer
(which is not a Windows CRT/loader) maps exact original COFF text in private
RX memory and resolves all 24 REL32 to exact internal entries or one near
abort trampoline to independently compiled Linux ms_abi adapter. None
of the original valid/invalid scalar calls invoked any runtime allocation/
copy hook, and no abort occurred. HIA body never compiled by GCC.
Two actual runs, each all **1077 original calls** (2 metadata, full 1070
words and 5 invalid high-u64 indices), exact 34480-byte raw SHA
c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21,
byte-identical to actual prior Linux ARM64, Mac and Android raw. Actual
observations each complete eight nonvolatile GPRs, XMM6–15 full128,
SP/home/unused stack word canaries, DF/MXCSR controls/x87; complete exact
RX mapping before/after every call. Each selected word returns full u64,
unused argument registers/words carry independent sentinels. Actual own
RX mapping released.

Actual retained bridge SHA 57f6c5f46fabde1b7b46f17b432d0ea3a803c2731aa3f8e0380615042fd96b83,
independent fresh rebuild SHA bf92f782328e27841c75632ba982d0efa00d5fab9c6835f125f3fbec5152c463
differs in six nonloaded .strtab bytes, all PT_LOAD bytes identical.
Each exact bridge identity actually separately executed all calls, not
inheriting full-file receipt. Independent retained parser restores all
24 actual REL32 and matches full original nonrelocation text for both runs;
all 1077 raw rows per run individually compared and full 8559 original
descriptor bytes reconstructed with exact final zero padding. Public raw
content is already the exact #1525 Git blob
737596b6932ae1f62ff3036f93d474f87d641dcf; no duplicate raw or binaries added.

## Reproduce bounded source/diagnostic

emit.py exact original source/descriptor only. audit_object.py and
negative_object.py independently inspect supplied COFF and original source.
link.py exact official isolated tool-root from #1522, audit_pe.py and
negative_pe.py static supplied-image validation. No PE launch.
Independent existing observer sources
experiments/hia_win64_ndu_word_object_20261224/bridge.c and observer.S
can be compiled on Linux using cc -shared -fPIC -O2 -fno-builtin -Wall
-Wextra -Werror. diagnostic.py binds the explicit retained or rebuilt
observer full-file hash, runs only Linux x64 and the exact original
descriptor/COFF; verify_readback.py checks retained raw and resolved
bytes without re-execution. No Windows/Wine runtime, actual Windows CRT
allocation/unwind, general platform ABI, production, installed MCP or
native selfhosting claims. DENY_ALL.
