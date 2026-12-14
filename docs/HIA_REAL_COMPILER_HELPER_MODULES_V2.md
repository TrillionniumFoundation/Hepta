# Finite real compiler helper modules v2

The original compiler witnesses in this guide bind commit
`33bc191ca295e12ed76ba5a9aa47ca5d87f0d752`. Their complete original source is
retained in `tests/fixtures/hia_borrowed_draft_history_v1.json`, including offline
Git commit, tree and blob proofs. Current fixture construction reads those
exact bytes and keeps every original body/span hash and refusal control.
The current v9 compiler is a separate subject; these historical witnesses do
not qualify the current native compiler or whole product.

This explicit Linux x86-64 source-tree profile adds the pure scalar predicates
needed by two actual compiler helpers. It is independent of the effect-zero
typed module v1 profile and does not activate an ordinary compiler, CLI backend
or MCP selection. Its API only produces objects and a linked executable.

## The actual compiler slice

The retained original `examples/hia_bootstrap/selfhost.hepta` is 466,227 bytes with
SHA256 `afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76`.
Its real `f98` (`scalar_type`) calls real `f96` (`integer_type`). Both are
single-block u64-to-u64 functions with original `read,write,trap` declarations.
Their bodies use scalar constants, comparisons, boolean operations, select
and the real call. These particular bodies do not perform memory operations;
their conservative declarations are nevertheless preserved.

`tools.hia_compiler_scalar_helper_workspace` verifies the complete original
Core, checks both raw function spans, and copies both function dictionaries
without changing their bodies or declarations. It places caller and callee
in different modules. Only the zero-argument observation entry is new.
The native module graph may mechanically rename admitted functions; its
original mapping remains in the receipt. There is no fabricated import body
and no host function substitutes for the compiler helper.

## Versioned selection and supported semantics

The profile is `hia.scalar-helper-slots.v2-linux-x86_64`; its object manifest
schema is `hepta.hia.scalar-helper-module-object-native.v2`, with fixed source
`examples/hia_bootstrap/scalar_helper_module_object.hepta`. The other roles
are the existing native graph and ELF linker. All three full manifest/source/
image identities are checked, and their compiler SHA256 values must match
before any graph, object or linker entry. Ambient manifest keys are refused
even when their value is empty. There is no fallback to v1.

Each function still has at most 16 parameters, one scalar result, one block
and a return terminator. Types remain u64, usize, u32, u16, u8 and bool.
Alongside v1's finite constants, wrapping arithmetic, bitwise operations and
calls, v2 adds only compare.eq, compare.le, compare.ge, bool.and, bool.or and
select. Ordered comparisons require unsigned integer operands; equality also
accepts bool. Select requires a bool condition and exactly matching scalar
alternatives and result. General CFG, loops, recursive calls, signed/resource
values, loans, capabilities, allocation and memory operations remain refused.

HIA parses each actual effect declaration. Only unique read=2, write=4 and
trap=8 declarations, or the empty set, are admitted. Unknown/alloc bits and
malformed declarations are rejected. Each caller declaration must cover its
callee's complete declaration. The implementation does not erase effects or
claim support for general effectful bodies.

## Packet and native interface

The entry requires valid disjoint input, output and workspace buffers, with
stable input during the call. The explicit Python bridge allocates fresh
buffers and maps selected trusted images; it is not a raw-pointer sandbox.
Input/output/workspace retain 1 MiB limits. The existing linker retains
64 objects, 8 MiB input/output and 16 MiB workspace. Compiler function, block,
SSA, instruction, relocation and parameter capacities are unchanged.

The eight little-endian u64 header words are:

| Word | Value |
| --- | --- |
| 0 | ASCII `HIAMODC2` interpreted little-endian |
| 1 | Version 2 |
| 2 | Module-name byte length |
| 3 | Import count, at most 127 |
| 4 | Export count, at most 128 |
| 5 | Nonzero assembly byte length |
| 6–7 | Zero |

The module name follows. Each import has exactly 22 u64 words: three name
lengths, arity, result type, sixteen parameter type slots, and the full-u64
declared-effect mask. Unused slots are zero. Alias/module/symbol names follow
the complete 176-byte record. Exports retain two lengths and their local/public
names. Assembly must consume the remaining input exactly. Names retain the
original ASCII identifier grammar and 128-byte bound.

The original `HIAMODC1`/version1/168-byte import record is not accepted here;
v1 likewise refuses the v2 header. All full-width fields and body checks finish
in the retained admission passes before the output-writing pass.

The internal argument slots remain 16 bytes, with the original result area.
Public SysV wrappers are separate from internal symbols. HIA constructs:

```
.hia_slots_v2_declared.mLLLL<module>fLLLL<symbol>pNN<TT...>rTTeHH
```

LLLL is four lowercase hex digits giving the following byte length, NN is
two-digit arity, each TT is a two-digit scalar type code, and HH is the
two-digit declared-effect mask. The terminating NUL is outside symbol length.
Fixed widths and length-delimited names remove delimiter ambiguity. This
prefix is disjoint from v1 and public wrapper names.

HIA emits defined/undefined symbols and actual PLT32 relocations. The retained
HIA linker matches the complete bytes, so a different parameter/result/effect
signature or version cannot satisfy an import. This does not establish the
body of an arbitrary externally supplied ELF: the supported composition only
links freshly emitted objects from all admitted bodies and the pinned image.

## Source ownership, receipts and qualification

HIA owns graph resolution, body checks, declaration coverage, instruction
bytes, signature-coded names, relocatable objects and linking. Python retains
JSON/Core admission, mechanical framing, selected-file custody and publication.
The v2 API reuses these mechanical v1 stages through a closed profile branch.

The record schema is `hepta.hia.typed-scalar-helper-module-build.v2`. It keeps
the original graph receipt, three full image identities and compiler identity,
actual module source/packet/object hashes and final executable hash. It records
declaration binding while target execution, general module ABI, general
selfhost closure, default activation and all-input refinement remain false.

Fresh official generation, a new source snapshot and matching-source cold
compiler are required before this slice can receive native qualification.
The real compiler witness must use the existing bounded full-u64 observer;
the low eight process exit bits do not establish a full result. Source review,
mapping an image or producing an executable is not execution. Previous typed
or keyword qualifications stay attached to their own exact sources.
