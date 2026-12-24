# Explicit selected Win64 v9 NDU direct COFF and Linux Microsoft ABI diagnostic

Exact original primitive v9 split source from [#1457](https://github.com/TrillionniumFoundation/Hepta/tree/f5a1a01b5960e15b9a50ad797e0135f4d2df1b77),
201 complete functions, 2084 blocks and 11323 operations. The prior independent
Linux AArch64, Android and macOS direct artifacts are separately regenerated
byte-identical. This is a distinct experimental Win64 COFF object owner,
not a conversion of an ELF object, not a default route, and not a Windows
production runtime.

The existing x86-64 primitive instruction vocabulary, source operations,
private array-slot arguments and guards are retained. The public ABI is only
the original two selected borrowed entries: three LP64 pointer/length pairs
and two u64 scalars. RCX/RDX/R8/R9 and the four actual Microsoft x64 stack
argument slots are staged before scratch use. Windows LLP64 *C* long width is
not assumed: the lengths and two budget scalars are explicit 64-bit words,
pointers are 64-bit. No arbitrary C ABI, aggregates, foreign return loan,
variadic, FFI, exceptions/SEH handler or TLS claim.

Every private function retains its private RDI/RSI slot ABI, but every Core
function and public wrapper saves Microsoft nonvolatile RDI,RSI,RBP, keeps RSP
fixed in its body and reserves 32-byte aligned home area. Each required page
and final frame boundary are probed with discarded memory reads before
one fixed stack subtraction. The epilog is an actual add-RSP-constant and
pop RBP/RSI/RDI/RET. The version1 unwind record describes all three actual
push offsets and single actual allocation, no official frame register
(the separately saved RBP value is a private fixed-slot base), and no
handler. For a real Windows guard-page/unwind/CRT environment, OS qualification
is still required. The design follows Microsoft's [x64 calling
convention](https://learn.microsoft.com/cpp/build/x64-calling-convention),
[x64 prolog and epilog](https://learn.microsoft.com/cpp/build/prolog-and-epilog)
and [x64 exception handling](https://learn.microsoft.com/cpp/build/exception-handling-x64).
No page probing or unwinding claim about an actual Windows loader comes from
this static scope.

Direct AMD64 COFF .text/.xdata/.pdata with exact native REL32 calls and
ADDR32NB runtime function table references. For five closed C imports only,
the explicit machine byte sequence maps the private C scratch convention to
RCX/RDX/R8 as appropriate, before actual call-site relocation; no helper
compiler or assembler emits HIA instructions.

Actual COFF object 894606 bytes SHA
`edb4658e9dde3e705694c950de4cbd4939474488774e49cd0fd1d90018e5a262`,
text 848521 bytes SHA
`deb7c737f5a21dcbe50cd044da533be4589ccc45951ab06b28f55dd6c7da9ffb`.
Independent actual parser checks:

- 203 complete .text and version1 unwind ranges, 609 ADDR32NB references,
  1207 exact REL32 call sites, actual frames ≤14016 bytes including home and
  largest prologue45 bytes. Scope does not increase existing 64KiB frame
  and 16MiB text/64MiB object limits.
- GNU objdump independently disassembles 128863 actual instructions.
  5731 in-function branch targets, 784 actual recognized epilog/RETs,
  840 exact original internal call sequence targets and 367 C import calls.
  Complete eight-argument numeric wrapper bytes and failure targets plus
  all 638 actual Core word-memory operand/guard/endian windows.
- One all-u64 exact modeled unsigned guard precedence equivalence UNSAT,
  four SAT partition witnesses, five wrong source/target/manifest selections,
  six actual COFF wrong unwind/relocation/public fifth-stack-argument/word
  condition/libc remap/epilog mutations refused.
- Independent GNU static PE-format relocation-only diagnostic linked the
  exact object with five separate *trap-only* import placeholders, no entry
  point and no CRT imports; actual 609 .pdata RVAs, 203 unwind rows, all 1207
  REL32 and 843693 other HIA bytes checked. **That deliberately nonfunctional
  image is neither a runnable product nor a Windows execution result and
  must never be executed.** No PE executable is supplied as a deliverable.

## Actual Linux Microsoft ABI diagnostic

An independent C/assembly test caller invokes the actual Microsoft x64
argument convention on private Linux x64 RX-mapped COFF text. A separate
small diagnostic near trampoline is used for each original C import;
only the five independently compiled Linux `ms_abi` bridge functions
forward to local Linux libc. All supplied COFF REL32 fields are explicitly
bound, all other actual HIA body bytes retained, all mapped RX bytes checked
before and after each call. This is not the Windows PE linker/loader, Windows
UCRT, OS unwind execution or Windows provider identity.

11 genuine selected original NDU cases were independently reproduced by the
same original source x64 route with the **previous published provider binding
as test input**, and accepted output SHA/semantic digest agrees with the
previous published #1457 actual results. Actual Win64 COFF code returned six
complete accepted responses and five exact refusals with untouched output
tails. The original 1MiB, >1MiB actual ABI refusal, 914063-byte eight×512 typed
request are included. Four additional safe explicit ABI controls use null
input/output and genuine overlapping input/output or binding/output
allocations, no fabricated invalid pointers. All four refuse without runtime
calls or buffer writes.

All 15 actual calls check eight nonvolatile integer registers, full XMM6–15
128-bit state, RSP/alignment, four home words and all four incoming stack
argument slots, MXCSR nonvolatile control, x87 control and clear DF.
Actual guard-backed readonly input/binding, exclusive output, complete
canaries, returned response/refusal and exact mapped RX checks. No claim
that home-space canaries are required preserved by other ABIs; this is
a stronger observed property of these exact callers. Linux libc bridge
allocation attempts/frees/peak are actually observed and zero live for all
cases; typed and full 1MiB peaks match prior original published allocator
observations. No Windows CRT allocator behavior follows.

Actual raw observation SHA
`c55bdf27f439420b70c1c3763dc2ef00f567c219e2a8781407ff253e849eab6d`
(66220 bytes), independent persisted readback of all original case/raw
response rows and actual relocations. Exact source/manifest/published original
report, local observer and historical input assertions refuse different bytes.
No false Windows provider identity is formed. Existing hosted Windows trial
jobs still queued/conclusion null; no Windows worker/physical result.

## Reproduce

Using exact original #1457 source, manifest and prior report:
`qualify.py --source ... --manifest ... --output ...` independently verifies
actual emitted COFF and scope. `audit_object.py <COFF> <source>` decodes the
supplied object. `static_link_diagnostic.py <COFF> <new-output>` produces a
private nonfunctional diagnostic only. `prepare_cases.py` uses exact prior
original binding for finite replay. Independently compile observer/bridge
only with Linux GCC:
```
cc -shared -fPIC -O2 -fno-builtin -Wall -Wextra -Werror bridge.c observer.S -o bridge.so
```
The actual HIA object never passes through GCC. The exact executed bridge
hash is required in the diagnostic script; different builds require a new
explicit qualification rather than inheriting receipt. Run `diagnostic.py`
only on Linux x86-64; `verify_readback.py` independently checks retained
actual files without executing them. The static trap-only PE diagnostic
must never be executed.

This closes one source/ABI/unwind-object and finite Linux cross-ABI backend
boundary. Real Windows linking with genuine CRT, loader/unwind execution,
installed runtime/product, generic Win64 foreign ABI, full native selfhosting
and complete formal ISA safety/performance claims remain unqualified.
DENY_ALL.


## Independent named-object Linux bridge profile

The original diagnostic still defaults to the exact original observer digest
(`57f6c5f4…`); no arbitrary caller-provided binary digest is accepted. GCC's
single-step build can place a random temporary assembler filename in a local
ELF FILE symbol. A separately pinned Dot GCC 14.2.0/binutils 2.44 observer
uses the exact original C and assembly bytes but compiles into stable named
objects before linking:

```sh
cc -c -fPIC -O2 -fno-builtin -Wall -Wextra -Werror bridge.c -o bridge.o
cc -c -fPIC observer.S -o observer.o
cc -shared bridge.o observer.o -o bridge.so
```

Two separate builds matched all three digests (C object
`3fd27067b6a063d5cb02e296dc009ea59d59e481051db6b2bb2604136049f74d`,
observer object `7109f423ea2f1568ea9b2f03c559eb4528a040740381e3c703da7b06bb71dffb`,
shared observer `2b6e59ce89ddbfe110b6411f1a27e354713394b228340b8dfae350f0f46d50f2`).
The explicit diagnostic option `--bridge-profile dot-gcc14-named-objects`
checks that exact binary and both original source hashes; the original
historical profile refuses this different binary. New results are independently
recorded, not inferred from the prior observer or a Windows execution.
