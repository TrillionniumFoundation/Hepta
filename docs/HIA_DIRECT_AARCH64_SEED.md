# Direct AArch64 seed backend

`seed_aarch64_backend.hepta` is an HIA program that emits little-endian AArch64
machine code directly from the existing checked `HIAERW02` reference wire. Four
fixed independent x86-64 HIA seed roots build the cross-backend. That native
cross-backend emits the AArch64 implementation of the same compiler source.
Neither compiler nor its generated products invokes LLVM, Clang, an assembler,
a linker, a source interpreter or a host code generator.

## Supported domain and unchanged limits

The original finite seed domain supports unsigned wrapping add/subtract/multiply,
bit operations, unsigned comparisons, checked shift counts, constants, selection,
functions, parallel block arguments, branches, loops, borrowed-buffer length,
byte loads/stores, little-endian word loads and range fill. Signed scalar type
tags, division/remainder, checked arithmetic, owning allocations, nominal types
and general Core remain unsupported. Unsupported operation/type tags are refused.

The entire inherited wire admission and logical lowering remain unchanged at
the author AST level. Only the numeric encoder, branch recording, branch
resolution and prologue change. The new author adds AArch64 register roles,
immediate encoding and bounded address construction.

Input, exact output and minimum workspace retain their original 1 MiB bounds.
Limits remain 2,048 virtual registers, 64 staged arguments, 128 functions,
16,384 wire instructions and 32,768 relocations. A complete measurement pass
refuses oversized results before any output byte is written. The emission pass
then resolves every branch. Conditional displacements have checked signed
19-bit word ranges; B/BL have checked signed 26-bit word ranges. No branch is
silently truncated or replaced by a host call.

Statuses remain 0xfffffffd for buffer ABI refusal, 0xffffffff for wire refusal,
and 0xfffffffe for output capacity. Success is the exact positive byte length.
Target traps use an undefined A64 instruction, observed as SIGILL on Linux/QEMU.

## ABI

The public six-word ABI is (source, source_n, output, output_n, workspace,
workspace_n), returning u32. Arguments occupy x0 through x5. The code preserves
x19 through x29, restores SP, keeps SP aligned to 16 bytes, saves the frame/link
pair, leaves x18 untouched, and probes each allocated 4 KiB stack step.
x16 is reserved for address construction. Internal calls retain the original
argument/result arrays and staged parallel assignments.

Reference: [AAPCS64](https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst)
and [Arm A64 base instructions](https://support.arm.com/documentation/ddi0602/2026-03/Base-Instructions).

## Actual evidence

Base commit: ce9b4f6ce75949e4d9c7b3a9ca02e76ecdd4dc70. Only separately added
component, observer, test, documentation and evidence files are changed.

| Product | Bytes | SHA-256 |
| --- | ---: | --- |
| HIA source | 125,063 | 67b3086da787f328497e3e30b1a7bdba7fe6c27b27e54da42c37753c674f8609 |
| x86-64 cross-backend | 154,038 | 56362dcf7e98c90ec27ab3702b175cd52583804394b219529334151c8ccaa9fc |
| AArch64 B1, B2 and B3, each | 177,736 | 5c657f652ecad06d7d35e6252937899af94066efaa4a6e24cb6a5f9bd7dce7c9 |

The source has 44 functions, 520 blocks and 2,071 operations. B1 is emitted by
the native cross-backend. B2 is emitted by actually running B1 under QEMU against
the same projected HIA compiler source. B3 is emitted by running B2. All complete
machine-code byte strings match.

ROG QEMU 10.2.1 passed 526 actual execution controls in 9.481945549 seconds:

- 400 scalar cases across 1-, 8-, 16-, 32- and 64-bit widths;
- 72 parallel argument, branch and nested-call controls;
- six loop/backedge controls with the maximum 2,048-register frame;
- ten successful borrowed-buffer controls and 19 actual bounds/shift traps;
- 17 malformed/unsupported-wire refusals, including signed i64/i32 tags;
- two complete native self-compilations producing B2 and B3.

Every successful execution checks all source/output/workspace bytes, guards,
return value, x19 through x29, and stack restoration/alignment. Independent
Python arithmetic/parallel-assignment expectations and the original x86-64 native
seed execute the same valid wire. Refusal controls compare complete compiler
observations and check that output remains untouched.

A separate native HIA encoder observer emitted 71 vectors comprising 134 A64
instruction words. Every byte matched Clang 21.1.8's independent A64 assembler.
Clang is exclusively a development oracle; it produces no compiler or tested
target product.

Four native repository tests pass: exact source regeneration and unchanged
admission, malformed/signed refusal, original buffer budgets, and an admitted
8,500-operation program that exceeds target output capacity and is refused before
any output publication.

The complete original ELF envelopes, raw stdout/stderr, compiled generations,
native construction receipts, encoder oracle source/object and all control
records are retained in `docs/evidence/direct_aarch64_seed/20ed0eea1ba2.tar.gz`.
The adjacent JSON retains authoritative original process identities and logs.

## Reproduce

```sh
python3 -B -m tools.generate_hia_seed_aarch64_backend
python3 -B -m unittest -v tests.test_hia_seed_aarch64_backend
python3 -B -m tools.qualify_hia_seed_aarch64_encoding \
  --bootstrap native/bootstrap/linux-x86_64/bin \
  --clang /usr/bin/clang --output NEW_ENCODING_DIRECTORY
python3 -B -m tools.qualify_hia_seed_aarch64_backend \
  --bootstrap native/bootstrap/linux-x86_64/bin \
  --qemu /usr/bin/qemu-aarch64 --output NEW_EXECUTION_DIRECTORY
```

QEMU children retain a 10-second CPU cap, 20-second wall cap and 8 MiB stack cap,
preserving stricter inherited limits. QEMU host address space is not claimed as
a native target's 256 MiB envelope. The compiler's 1 MiB input/output/workspace
bounds are actually enforced and tested.

## Remaining delivery gates

This is actual direct finite AArch64 emission and QEMU execution. Physical Linux
AArch64 hardware, Android, iOS, installed releases, MCP adoption/rollback, LAN
reconnect and complete source-derived cold release remain unqualified. The Linux
ELF envelope is a development observer, not a production linker or install image.
General Core, modules/libraries/runtime integration and native delivery/source
support catalogs require separate integration. Existing source contracts, release
profiles and deadlines are unchanged.

The unit test and this document were reconstructed from the completed local
work after its execution environment became unavailable, the original four-test local native success remains recorded in the adjacent
receipt index. The attempted subsequent ROG handoff has no confirmed terminal
receipt, so no remote unit rerun is claimed. The five implementation/qualification
files and their original results were already durable there before the outage.
