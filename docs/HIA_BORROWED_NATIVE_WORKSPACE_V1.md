# Native borrowed workspace compiler

`hia-workspace-borrowed-link ENTRY` reads one complete raw Core workspace from
standard input. Five HIA owners validate its graph and complete internal Core,
project the explicit borrowed module frames, compile ordinary relocatable
objects and link the selected borrowed callable. The final executable uses
Linux x86-64 system calls and contains the actual five compiled HIA owners.
There is no Python, host compiler, assembler or dynamic library in this product.

The construction is declared in
`examples/hia_bootstrap/release_stage_borrowed_workspace.hiastd`. Its native
release DAG captures every source, compiles the owners twice, compares both
complete sets of images, builds through the HIA packer, independently constructs
the complete expected ELF, recaptures sources and publishes the one product.
The shared release catalog and final source authority register this additive
stage separately; this component does not modify either authority itself.

## Supported input and ABI

The finite v8 profile retains one `mutbuf` parameter followed by zero to fifteen
`u64` parameters, exactly one `u64` result, and exactly the declared effects
`read`, `write`, `trap`. Every function has one block. The supported operations
are constants, calls, wrapping addition/subtraction/multiplication, bitwise
and/or/xor, integer casts, byte buffer loads and checked left shifts. Return
loans, resource results, buffer writes and general control flow are outside
this profile and are rejected. Existing compiler capacities remain unchanged.

Each logical argument occupies a complete 16-byte slot. The first slot contains
the owned buffer pointer and length; subsequent slots contain a full-width
unsigned integer and zero padding. Calls preserve both resource words and the
original argument order. The callable receives the slot-array pointer and a
separate eight-byte result pointer. It writes the complete `u64` result and
returns status zero. This is a distinct internal borrowed ABI.

The linked image retains `HBR1` ELF flags and an operating-system entry at byte
232 containing an illegal-instruction trap. A separately resolved 13-byte
callable wrapper is described by the appended, complete 256-byte `HIABABI1`
record. The descriptor lies outside the ELF image. Pointer ownership is supplied
and observed by the caller; a descriptor alone does not establish ownership.

The isolated development observer allocates all pointers itself, preserves the
complete input and logical slots, surrounds the result with canaries and maps
code read/execute before invoking it. It checks full source/artifact identities
before and after the call. It never invokes the operating-system entry as the
borrowed callable.

## Original draft and current implementation

The complete original draft at Git commit
`33bc191ca295e12ed76ba5a9aa47ca5d87f0d752` is retained as explicit data in
`tests/fixtures/hia_borrowed_draft_history_v1.json`. Its 25 complete source files
include the original tests, adapters, authors, documentation and compiler. The
archive contains offline commit/tree/blob proofs and proves that the generated
borrowed frontend/object/linker HIA assets were absent from that original tree.
It conveys no original test pass, native execution or release qualification.

The restored module object authors use the existing acyclic scalar module
support, with the original effect and selection helpers. They preserve the
two-pointer slot ABI. The current general compiler's separate recursive-budget
ABI and its source are unchanged.

The original complete `f15` and `f37` compiler function bodies remain separate
workspace modules in the native cases. Calls between them execute unchanged
bodies and return the full unsigned 64-bit value. The original `f47` closure
contains fourteen functions and fifty-five blocks; the complete closure is a
rejection case for this one-block profile. This gate makes no claim that the
entire compiler is expressible through this finite borrowed entry.

The additional scalar-helper frontend and object owners are retained as actual
HIA sources and are compiled independently twice in the component and release
DAG. They are not separate published command-line products in this stage.
The component's actual callable qualification concerns the borrowed workspace
entry described above.

## Component evidence

The current component gate is `tools/qualify_hia_borrowed_native.py`. Its full
execution performs two independent native constructions, five real workspace
compilations, thirteen isolated callable observations, thirteen whole-input
refusals and a separate actual operating-system-entry trap. Every native process
has a sealed input where applicable, a fixed work budget, a three-second cleanup
budget and a terminal kernel child-reaping observation. Expected native traps
remain failed child executions with completed cleanup, never successful calls.

The recovered component completed 114 actual native invocations. Both builds
produced the same 1,757,723-byte executable with SHA-256
`d2218c0d7f204de5c20f0dc85e624546c55254339b62cddd86601c661f4218ca`.
All callable full buffers/slots/results, expected traps, thirteen refusals and
terminal source captures passed. The source suite passed nine tests, including
complete generated-source equality, unchanged capacities, offline archive
integrity, physical identity changes and release topology. The exact captured
component reports are retained in `HIA_BORROWED_NATIVE_COMPONENT_V1.json`.

These are component results. Whole cold construction, installation and final
native delivery remain separate qualifications over the fully aggregated source.
