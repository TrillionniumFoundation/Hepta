# HIA static ELF linker (explicit Linux x86-64 profile)

The checked-in `elf_static_linker.hepta` performs object parsing, exact-name
strong/common/weak symbol resolution, section layout, relocation validation/application
and ET_EXEC emission. `native_filter_packer.hepta` emits its standalone syscall
CLI. Runtime requires neither Python, ld, libc nor a dynamic interpreter. The
host build driver still owns files, completed-cold-compiler admission and receipts.
This is not a default production linker switch or whole-toolchain retirement.

## Wire and application limits

Input is little-endian `HIALNK01`, u64 object count, u64 entry-name length, u64
reserved zero, exact entry bytes, then one u64 byte length plus ET_REL bytes for
each object. There are no implicit trailing bytes. Entry is an explicitly chosen
zero-argument scalar C-ABI function; ELF symbol tables do not encode a checked
high-level function signature. The caller must supply that ABI. The low byte of
its scalar return is the process exit status.

Separate application profile: input/output8MiB, private workspace16MiB,
64objects/4096sections/32768symbols/8192globaldefinitions/32768relocations,
4096byte symbol names and at most4096byte power-of-two section alignment. These
are not raised compiler ceilings; the native compiler retains its original1MiB
source/output/workspace and all existing function/SSA/block/node limits.
No native application output is written until all admission/resolution/relocation
checks succeed. Bad input, unsupported features, unresolved referenced strong
symbols, duplicate strong definitions and overlapping/overflowed fixups return
INVALID; insufficient caller output/workspace returns NO_SPACE. CLI invalid/
space/I/O/usage statuses are2/3/4/64. Partial external writes are not transactional
publication; EINTR is retried and a later I/O failure preserves the actual prefix.

## Native scope

- ELF64 little-endian x86-64 ET_REL, one ordinary SYMTAB per object.
- Allocated PROGBITS/NOBITS with read/execute or read/write layout, never W+X;
  zero initialization of BSS; independent private symbols across objects.
- Exact byte names, local/global/weak binding, absolute symbols, defined-strong
  over weak, deterministic first weak definition and unresolved weak address0.
- Global `SHN_COMMON` data with `STT_NOTYPE`, `STT_OBJECT` or `STT_COMMON`,
  power-of-two alignment from 1 through 4096 bytes, and an unsigned size.
  Multiple commons merge by maximum size and maximum alignment. Defined strong
  symbols take precedence over commons; commons take precedence over weak
  definitions. Only the selected commons allocate space, after every definition
  has been considered. Their RW storage is zero-filled and never executable.
- RELA NONE/64/PC32/PLT32/32/32S, actual target extent, symbol, overlap and
  signed/unsigned narrowing checks. Static PC/PLT references resolve directly.
- GNU `FEATURE_1_AND` CET bits IBT/SHSTK are understood: the emitted startup has
  neither feature, so the intersection is zero, as with ld and that startup.
  Other allocated notes/needed or unknown properties are refused, not dropped.
- RX and RW load segments, nonexecuting RW stack, no interpreter/dynamic loader.

TLS, COMDAT, merging/string-section semantics, other relocation
types/targets, static libc allocation and the full module/
package/build graph are still open. Unsupported objects are not relabeled valid.
The linker preserves admitted machine code; it is not a machine-code verifier.

## Bounded COMMON data extension

The support author declares the application profile
`hepta.hia.elf-static-linker.v2-common-data`. Admitting it into a native release
requires the normal source inventory, contract and product reconstruction;
component execution alone does not qualify the current release contract. It
retains `HIALNK01` framing and every existing compiler, application, symbol,
relocation and workspace limit. It does not make the general object linker or
whole HIA language complete.

The ELF ABI uses `st_value` as a common symbol's alignment and `st_size` as its
storage size. The implementation checks alignment before doing arithmetic,
retains pending size/alignment in its existing bounded symbol records, and checks
the remaining output capacity before adding size to the final address. A
zero-sized common is permitted. An overridden common does not allocate storage;
its metadata still has to satisfy the supported profile. Common allocations
share the existing zero-filled RW segment and output byte budget with data/BSS.
This output has no symbol table or dynamic symbol lookup.

Local or weak `SHN_COMMON`, function/section/file/TLS or target-specific common
types, zero alignment, non-power-of-two alignment and alignment above 4096 are
outside this profile and return INVALID. `STT_COMMON` on another section index
is also rejected, as required for an ET_REL input. Common allocation or output
capacity exhaustion returns NO_SPACE. All of these refusals leave output
unchanged. Common addresses pass through the original relocation extent,
overlap, signed and unsigned narrowing checks; an entry must still be a defined
executable function.

These rules follow the [System V ELF ABI 4.2 symbol table](https://gabi.xinuos.com/v42/elf/05-symtab.html),
the GNU assembler's [`.comm` directive](https://sourceware.org/binutils/docs/as/Comm.html),
and GNU ld's [`--warn-common` resolution rules](https://sourceware.org/binutils/docs/ld/Options.html#index-_002d_002dwarn_002dcommon).
The size and alignment maxima are independent: the larger common need not have
the stricter alignment. Choosing both maxima satisfies all admitted declarations.

The earlier source at `19e567da27485aa88c737ed472aed76a34abd0d3` and the independently
advanced native candidate `620d2eb097ac9fcdccb8c0251258d3b5c8cc6eb9` share generator
blob `d25407efea6d90c781a4873f13d89a410b8e2892`, which refuses `SHN_COMMON`.
Their historical qualification does not qualify this extension. The latter
candidate's v96 Core/module/composite work is separate from this linker change;
its support must be assessed from that candidate's contract rather than an older
v95 inventory. No historical evidence is rewritten by this extension.

## Shared linkage for direct HIA objects

`elf_shared_linker.hepta` is a separate, pinned linker for the single ET_REL
object produced by the direct emitter. It resolves internal PLT32 calls,
constructs import stubs and eager GOT relocations for the seven supported libc
functions, and writes ET_DYN with separate R/RX/RW segments, GNU_RELRO, a
non-executable stack, and both loader hash tables. It does not execute a
system linker. The system dynamic loader and libc still execute the emitted
shared library. This is not a general-purpose multi-object shared linker.

To build the source-bound helper, use `tools.build_hia_json_preflight` with
`--candidate elf-shared-linker` and a completed matching cold compiler.
Select its manifest with `HEPTA_HIA_ELF_SHARED_LINKER_MANIFEST` for direct
builds, or include it in the worker's pinned native-helper bundle. The build
still checks the final shared ABI independently before publication. Without a
selection, the existing external-linker route remains unchanged.

The same direct linker also has a standalone Linux x86-64 form. Build it with
`python -B -m tools.build_hia_elf_linker --kind direct-shared` and the same
`--compiler`, `--cold-report`, and `--output` options as the static linker.
`hia-elf-link-direct-shared` reads one direct HIA ET_REL object on stdin and
writes ET_DYN on stdout. Input and output are each bounded to 64 MiB. A malformed
or unsupported object produces no output, and no external linker or Python
runtime is called. This form emits bytes, not a verified-kernel receipt; it is
not a replacement for the independently checked `hia build --kind shared`
publication route.

## Verification boundary

Independent Core execution and a real foreign ld control precede native B0.
Fresh B1/B2 compile the linker and packer. Complete output is compared with Core;
real kernel execution covers data/BSS, nonzero addends, absolute relocations,
weak resolution, two independently HIA-emitted objects, private-name collisions,
typed C callers and pure HIA entry selection. Negative input controls require
unchanged output. The standalone CLI is also observed through real syscall traces
and injected first read/write EINTR, not host payload parsing or mock linking.
COMMON controls additionally compare GNU ld behavior and full Core/native output,
execute the resulting ELF, check merged extent/alignment and initially zero
storage, cover each strong/common/weak ordering, and exercise type, relocation
and capacity refusals through the existing linker test gate.
Clean-source/cold/full/remote/platform gates remain separate until recorded.
