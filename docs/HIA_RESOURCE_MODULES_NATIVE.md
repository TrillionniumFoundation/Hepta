# Typed resource modules through the shared HIA kernel

This explicit Linux x86-64 profile connects the original compiler resource
closure rooted at f121 to real module objects and a separate owned-memory
entry. Those ten function bodies already exist in HIA. The increment concerns
module admission, ordered resource signatures, object generation, linking and
the external calling boundary.

The older scalar, borrowed v1, writable v2 and finite CFG v3 profiles retain
their original sources and refusal rules. There is no default compiler,
installed service, MCP route or automatic execution selection in this API.

## Entry points and source ownership

hepta.hia_resource_modules.build_resource_workspace accepts a workspace and
the original source name exported by its entry module. It returns the path to
an unexecuted ELF and retains the workspace, complete verified private Core,
native graph mapping, each module frame and object, the linked payload,
the 256-byte entry descriptor and the build record.

The four explicit, SHA-bound selections are:

| Role | Native owner | Source |
|---|---|---|
| Graph | Existing Core module graph | core_module_graph.hepta |
| Frontend | New resource JSON/assembly packet frontend | resource_module_frontend.hepta |
| Object | New shared resource module kernel | resource_module_object.hepta |
| Linker | New typed resource linker | resource_module_linker.hepta |

All four manifests must identify the same compiler admitted by a matching,
complete-source cold report. The current source authority and each selected
image are checked around native entries and publication. Ambient helper
manifests and native scopes are refused, including present-but-empty selections.

The unchanged graph implementation resolves actual imports and module names.
The complete linked Core is constructed without scalar public exports and
passed to the unchanged Core verifier. Logical module exports remain distinct
from the private Core and from the new external resource ABI. No failing Core
is repaired by deleting fields after rejection.

Python retains JSON/Core admission, graph-result materialization, module
selection and file custody. The new HIA frontend runs the existing JSON decoder
and Core renderer and emits the actual module packet. There is no hosted
assembly or packet fallback. The HIA object owner uses explicitly selected
original general parser, CFG, resource-origin and call-graph routines; it does
not copy a fourth finite CFG implementation. HIA also emits instructions and
performs the link.

Original function-span byte equality refers to the workspace inputs. The native
graph assigns linked function names and relocates call references in the complete
Core and per-module views. Those transformed bytes have their own retained hashes;
they are not described as byte-identical to the original unlinked Core.

## Complete ordered signature

The object profile is hia.resource-module-kernel.v1-linux-x86_64; the build
profile is hia.resource-module-native.v1-linux-x86_64.

Function arguments preserve their complete original order. The allowed type
codes are 01/u64, 06/readbuf and 07/mutbuf; zero through sixteen arguments
are represented. A function may have no resource arguments while retaining
declared read/write/trap effects. In particular, original f96 and f98 keep
mask 14. The result is one full u64.

Block parameters additionally permit usize, u8 and bool. Original graph
reachability, SSA, parallel edge transfer, resource origin and effects checks
remain required. Intraprocedural backedges and nested loops use the shared
kernel machinery. Module dependency cycles and local call cycles are rejected;
a two-second observation is not a proof that arbitrary recursive calls terminate.

The packet begins with HIARSC01, version 1. Import records contain 22
little-endian u64 words: three name lengths, argument count, result type,
sixteen ordered argument types and the effect mask. The JSON envelope schema
is hepta.hia.rsrc-json.v1, whose 22-byte name fits the original packed
24-byte schema capacity.

Internal symbols use .hia_resource_kernel_v1. and retain complete
module/function/type/result/effect information. Public names use:

    .hia_resource_entry_v1.p<argc><ordered-types>r01e<mask>.<logical-name>

argc, each type and mask are two lowercase hexadecimal digits. The public
symbol is at most 128 bytes, including the full signature. It is never located
by assuming that executable code starts a fixed number of bytes after a guard.

The nonzero HRK1 ELF flag is an internal ET_REL profile marker. These objects
do not claim general SysV ELF compatibility. The linker retains the existing
bounded section, symbol, relocation, duplicate-definition, resolution and
range checks. It accepts only the declared internal object profile.

## Separate OS and owned-memory entries

The linked payload begins with the retained ELF image and ends with a
256-byte HIARABI1 descriptor. The link request uses HIARLK01. The ELF's
ordinary process entry executes UD2; it receives no borrowed arguments.

The descriptor binds the actual selected object and public-symbol indices,
the exact 13-byte wrapper, its range and call target, the full ordered
argument/result/effect signature, linked RX bounds and the retained image.
The bridge rechecks those facts against the original object bytes and linked
image; it does not grant a pointer merely because a descriptor asserts one.

The external wrapper uses two C pointers:

- RDI points at caller-owned **16-byte logical slots**. A scalar occupies the
  low u64 with a zero high word. A resource occupies pointer and length.
- RSI points at a separate caller-owned u64 result slot.
- RAX is the zero status result. It is **not** the logical u64 result.

The actual wrapper preserves the inherited stack/frame convention. The target
is reached from the validated wrapper and body range. The OS refusal entry and
this wrapper have independent meanings.

## Owned adapter and valid-memory preconditions

The build API accepts the explicit intent
owned-disjoint-resource-slots.v1; the string and manifests establish no
memory ownership. Only the separate test adapter in
tests/hia_resource_owned_adapter.py constructs the pointers.

The adapter accepts a closed ordered argument list. It accepts no raw address,
fd or preconstructed slot vector. This first external fixture admits at most
one readbuf and one mutbuf, each at most 1 MiB, with at most sixteen total
logical arguments. These are adapter limits, not a claim that every general
resource shape is externally supported.

For each resource the child creates a distinct O_EXCL, mode-0600, single-link
file in its parent's private mode-0700 build directory. Existing names,
unknown authorities, duplicate storage names and read-only authority for a
mutbuf are refused before target entry. The readbuf requires
owned-readonly.v1; the mutbuf requires owned-exclusive-mutbuf.v1.

Both mappings remain live for the call. The readbuf's actual mapping is
changed to PROT_READ, including its canaries, and its bytes must be unchanged
on a successful return. The mutbuf is a separate shared mapping so its exact
written prefix remains observable after a trap. Actual region, slot, result
and image address ranges are checked for disjointness. Storage custody and
source/object/image identities are checked before and after a successful call.

The parent holds no mapping into the executing child. It reads shared storage
and canaries only after the original process owner reports complete cleanup
and ECHILD. The protocol assumes trusted selected images, valid owned regions
and no privileged or hostile same-UID interference. It is not a native sandbox.

Every original byte load/store checks its unsigned index against the descriptor
length before accessing an address. u64 address arithmetic wraps as declared.
The original little-endian low-to-high store order is retained. If a later
store traps, earlier stores remain visible. Partial writes are **not atomic**.
Checked shifts reject a count outside the width; shifted-out result bits wrap.

## Exact compiler target and validation

tools/hia_compiler_resource_workspace.py pins the complete original
selfhost.hepta bytes and ten individual function spans:

f35, f36, f37, f38, f39, f96, f98, f112, f113, f121.

Their closure contains 47 blocks, 360 operations and 32 call sites. Each body
and declared mask 14 are retained, with one real module per function and
actual imports. f112 and f113 preserve readbuf then mutbuf; f121 preserves
its two resource arguments. The original scalar-shaped f96/f98 do not have
their effects erased to fit an older profile.

Source controls compare original Core execution with explicit byte-level
expectations for two fixups, nested searches, predicates, wrapped offsets,
error branches and first faults. Native controls build the four selected
owners, retain real frames/objects and invoke the resulting entry through the
owned adapter. Per-module native counts are evidence of the path used; exact
results, readonly bytes, canaries and mutable prefixes are checked separately.

Malformed packet/signature/descriptor cases and unchanged old-profile
refusals are independent controls. Local and cross-module call cycles are
only built for rejection; cyclic targets are never executed. The original
target owner remains two seconds, and the compiler child remains twenty
seconds. No old Source, cold or Native result qualifies this new profile.

## Official build and generation

The source generators are:

    python -B -m tools.generate_hia_resource_module_object
    python -B -m tools.generate_hia_resource_module_frontend
    python -B -m tools.generate_hia_resource_module_linker

They must run before language-coverage and complete-source support metadata
are regenerated. Generated HIA is an official generator output, not a
hand-edited substitute. Installed discovery and sdist resources include all
three HIA sources and both resource-module guides.

The build CLIs take an exact compiler, matching cold report and fresh output:

    python -I -B tools/build_hia_resource_module_object.py --help
    python -I -B tools/build_hia_resource_module_frontend.py --help
    python -I -B tools/build_hia_resource_module_linker.py --help
    python -I -B tools/compile_hia_resource_modules.py --help

The compile CLI requires all four explicit manifest paths and SHA256 values,
the source entry and memory-authority intent. It produces an unexecuted image;
it does not invoke the owned test adapter.

## Remaining full-compiler work

This increment targets the original f121 closure. It does not close the full
125-function compiler rooted at f0, all Core programs or a universal module ABI.
The full compiler still needs an independently specified multi-mutbuf external
entry, a u32 result, remaining resource operations such as buffer.fill_range,
strict tail-self handling for original f45, and validation near the original
function/block/operation capacities. None of those gates is relaxed here.

The original limits remain 128 function records, 1536 total blocks, 256 blocks
per function, 16 parameters, 2048 SSA values per function, 8192 operations and
12000 relocations. Object input/output/work buffers remain 1 MiB each.
Frontend JSON retains its original 8 MiB, 1048576-node and 128-depth bounds;
link input/output remain 8 MiB with 16 MiB workspace. The trusted image loader
used by these tests retains its separate 1 MiB image bound.

Support metadata declares this scope. Actual generation, Source, cold and
Native receipts determine what was exercised on a particular exact source;
a declaration, a loaded test definition or a published commit is not itself
an execution result.
