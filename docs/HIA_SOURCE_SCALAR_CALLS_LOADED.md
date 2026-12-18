# HIA-source scalar calls: fresh proof and loaded-byte observation

`hepta.hia_safe_core_loaded.validate_loaded_hia_source_scalar_call_artifact`
connects the explicit source-u8 shared checker to the existing Linux sealed-file,
entry-offset and whole-executable-mapping observer. Its inputs are the original
Core, original object, final shared bytes, caller-owned sealed descriptor and
resolved public entry. The API does not load an image or invoke a function.

The scope is the bounded source-u8 profile in
[HIA_SOURCE_SCALAR_CALLS.md](HIA_SOURCE_SCALAR_CALLS.md): Core v8, two to four
reachable straight-line functions, pure u8 operations, one u8 parameter and
result, and no imports. The full HIA producer generates the object; this shared
layout uses GNU ld. Producer provenance is a separate obligation. Static
HIA-linker ET_EXEC files are never admitted as shared callable images.

## Required sequence

1. Independently validate the exact supplied Core/object/final bytes through
   `validate_safe_core_artifact`, explicit `profile_version=2` and
   `HIA_SOURCE_SCALAR_CALL_LAYOUT`. Require all five original obligations.
2. Seal those exact final bytes in an owned descriptor, then load the descriptor
   through the caller's reviewed loader route.
3. Resolve the exported entry and run the new loaded-validation API before any
   call. It repeats the semantic proof and binds actual Core, function inventory,
   original object/final bytes, current checker and solver to the live image.
4. Apply the qualified ABI, execution budget, authority and lifetime rules.
   Observe the live binding again as required by the surrounding contract.
   Close the library and descriptor in the caller's cleanup path.

The observer duplicates descriptors temporarily and preserves caller ownership.
It checks complete file bytes, exact entry file offset, all executable segment
bytes, contiguous private RX ranges, inode/device identity and repeated mapping
observations. Missing kernel evidence causes refusal. Serialized reports provide
evidence and do not authorize execution.

The u8 proof normalizes arbitrary upper argument-word bits. Qualification uses
uint64 argument and return observations to inspect the whole ABI word; the Core
reference receives its low eight bits. Callers must still obey the selected ABI.

## Compatibility and checks

`validate_loaded_scalar_call_artifact` retains the original direct-backend
layout. The source layout requires explicit selection. Original leaf,
selfhost-leaf and direct-call parsers retain their original domains.

`tests/test_hia_source_scalar_calls_loaded.py` covers both real supplied images,
fresh proofs before and after calls, exact Core/object/final pairing, original
profile refusal, static-image refusal, wrong-entry refusal, sealed-descriptor
ownership and unavailable-memory-evidence refusal. Mismatched entries and
unproved or altered images are never invoked. The original
`tests/test_hia_safe_core_loaded.py` remains a separate regression suite.

This local composition does not itself qualify an installed Worker, ordinary
MCP, slot/lease recovery, another producer checkout, OS/ISA or concurrent host
mutation. The model retains its stated machine, kernel, loader and caller
assumptions. It is not a whole-language or absolute-safety proof.
