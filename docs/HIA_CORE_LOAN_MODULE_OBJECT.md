# Native HCL1 Core loan module objects

HCL1 is an explicit Linux x86-64 ELF64 object profile. The checked-in HIA
producer parses source and declarations, checks the original native Core call,
CFG, loan and owner rules, then emits actual object bytes and relocations.
Module bodies retain the original compiler kernel. The Python adapter packs
bytes, retains file identities and calls the native entry.

The producer is a separate application, with 120 functions, 1,448 blocks and
7,643 instructions. Its own compilation keeps the original 128-function,
1,536-block, 8,192-instruction, 2,048-SSA-value-per-function, 16-block-parameter
and 1 MiB source/output/workspace capacities. It does not change the original
selfhost compiler or old output profiles. The callable and standalone stdio
link modes are described in [the linker contract](HIA_CORE_LOAN_MODULE_LINKER.md).

The authoring pass shares only complete, alpha-equivalent non-entry return
blocks. It preserves every incoming argument position, operation, effect,
trap and return in execution order. Both original and transformed Core pass
the ordinary verifier. The original safety-kernel function bodies are retained;
this pass does not optimize programs submitted to the native compiler.

The private module metadata occupies bytes [1010448,1017872) in
the explicit HCL1 workspace, below the original literal cache beginning
at 1022128. The old scalar-derived location overlapped literal cache slots
2 and 130 and caused real selected HCL1 object refusals. The relocation
does not change the original literal optimizer, any instruction/resource cap,
or its public frame. Rebuilt images must be admitted under their exact new
source identity; existing old-image receipts must not be reused.

## Function and ownership boundaries

An exported or imported function accepts up to sixteen integer, bool, readbuf
or mutbuf arguments. It returns one scalar or void. The complete declared
argument types, result and effect mask are encoded in its symbol name. Actual
local definitions and imported calls are checked by the native producer; the
native linker compares full names and refuses inconsistent declarations for
the same module/function identity.

Owned buffers remain inside one object. Their allocation, movement, borrowing,
internal call/return, erasure and drop retain the original Core rules and the
existing mmap/munmap lowering. Internal functions may return owned buffers;
this is independent of the boundary restriction. Chains are not supported by
this profile. Exported/imported owner results and returned loans are refused.

Complete Core admission and exact module provenance still precede object
production. A typed ELF marker is not proof that arbitrary machine code obeys
Core ownership. The source build must retain the complete call/resource/stack
analysis, original bodies and exact admitted producer/linker selections.

## Input framing

All numbers are little-endian u64. The 64-byte header has eight words:

| Word | Meaning |
| ---: | --- |
| 0 | Magic bytes HIACOLN1 |
| 1 | Version 1 |
| 2 | Module identifier byte length |
| 3 | Import count |
| 4 | Export count |
| 5 | Canonical source byte length |
| 6, 7 | Zero |

Module identifier bytes follow. Each import has twenty-two words: alias length,
target module length, external function length, argument count, result code,
sixteen argument codes and the exact declared effect mask. Unused argument
slots are zero. Its alias, target module and function bytes follow the record.
Imports are declarations only; they have no stub bodies.

Each export has two lengths followed by the local function name and external
alias. The final bytes are canonical HIA assembly. The source header's module
must exactly match the packet module, and no old exports directive is accepted.
Imported aliases and local functions share one unique namespace. Local source
order otherwise remains unrestricted, including ordinary forward references.

Type codes are u64=1, usize=2, u32=3, u8=4, bool=5, readbuf=6, mutbuf=7, u16=10,
i64=11, isize=12, i32=13, i8=14 and i16=15. A result code of zero means void.
Buffer=8, chain=9 and unit=16 do not cross the boundary. Effects are alloc=1,
read=2, write=4 and trap=8; the exact declaration is a mask from 0 through 15.

Source packet and output capacity are each at most 1 MiB. The workspace must
provide at least 1 MiB; the producer uses its first 1 MiB. Imports plus real
local functions remain within 128 records. There must be 1..128 exports. The
original per-module instruction, block, SSA and relocation bounds are retained.

## Object ABI and output publication

ELF flags contain the little-endian bytes HCL1. Global function symbols use:

    .hia_core_loan_v1.m{module_length:04x}{module}f{function_length:04x}{function}p{argc:02x}{each_type:02x}r{result:02x}e{effects:02x}

The entire ASCII symbol is at most 128 bytes. Definitions point to exact
13-byte internal-ABI wrappers:

    55 48 89 e5 e8 <signed rel32> c9 31 c0 c3

RDI points to sixteen-byte logical argument slots and RSI to the result area.
A scalar occupies the first eight-byte word; a loan occupies pointer and
length words. The wrapper returns zero in RAX. The Core result is in the
result area. External calls use R_X86_64_PLT32, addend -4 and an E8 call opcode
before the relocated imm32. Original native local body/branch fixups are
retained. No host assembler or linker emits these objects.

The producer itself uses the original three-buffer byte ABI: source, output
and workspace. It returns an exact object byte length on success, 0xffffffff
for invalid input or 0xfffffffe for inadequate capacity. Every refusal leaves
the complete output unchanged. Success preserves the output tail. Source
bytes remain unchanged in both cases.

## Full-source cold and post-cold gates

The source contract includes both component generators, HIA programs,
builders, adapters, tests and these documents. The adapters are covered by
the complete hepta Python package inventory. The ordinary builders first
require a completed cold report for the exact current source closure. They
never use an older cold report to qualify new component source.

From a clean feature checkout, generate or check the source contract and run
the original cold entry. Its 180-second qualification and three-second cleanup
budgets and complete original check families remain unchanged:

    python -B -m tools.generate_hia_selfhost_contract --check
    python -B -m tools.replay_hia_selfhost_cold --output /absolute/fresh/cold.json

After that completes, run both normal native suites through the explicit
post-cold entry:

    PYTHONDONTWRITEBYTECODE=1 python -B -m tools.qualify_hia_core_loan_modules \
      --compiler /absolute/fresh/cold.cold/qualification.evidence/B3.image.bin \
      --cold-report /absolute/fresh/cold.json \
      --output /absolute/fresh/post-cold

The post-cold gate checks the exact compiler, outer cold report, hash-bound
nested qualification, complete source map and all original nested checks.
It starts a fresh isolated Python test process without site imports or
bytecode, with fresh fixture directories. Its original process owner enforces
the same 180-second/three-second lifetime. Both native test families must run
completely with no skips. Source, compiler and reports are reread afterwards.
All logs and fixture builds are retained. The gate never starts cold
recursively and refuses prototype environment selectors.

The gate supplies these four explicit test variables; individual suites can
also be invoked using the corresponding pair:

- HEPTA_HIA_CORE_LOAN_OBJECT_COLD_REPORT
- HEPTA_HIA_CORE_LOAN_OBJECT_FIXTURE_EVIDENCE
- HEPTA_HIA_CORE_LOAN_LINKER_COLD_REPORT
- HEPTA_HIA_CORE_LOAN_LINKER_FIXTURE_EVIDENCE

Both fixtures use their normal builders. The linker fixture builds both
components independently from the same completed cold report. The separate
development modes are labelled external application observations and cannot
substitute for this post-cold gate.

## Artifact custody

The ordinary object builder is tools.build_hia_core_loan_module_object.build.
It uses the original admit_cold_build and compile_stage, requires its HIA
source inside that admitted contract, and rereads all inputs plus the complete
source map before publishing the five-field manifest.

ObjectImageSelection(manifest_path, expected_manifest_sha256) checks the exact
manifest, schema, fields, file properties, source hash, image hash and loaded
runtime type. It retains manifest/source/image snapshots and rechecks them
before and after diagnostic() or emit_module(). Warm caches cannot hide file
drift. module_packet and typed_symbol are pure transport helpers. These are
explicit trusted executable selections, not an execution sandbox or a claim
of equivalence for every possible input. No default compiler, Agent or MCP
selection is changed by this profile.
