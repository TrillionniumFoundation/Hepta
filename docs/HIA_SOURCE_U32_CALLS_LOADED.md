# HIA-source u32 calls: fresh model proof and live executable bytes

The existing supplied-artifact validator already admits an explicit HIA-source
u32 call profile. The loaded-image interface now has a matching entry point:

```python
from hepta.hia_safe_core_loaded import validate_loaded_hia_source_u32_scalar_call_artifact

report = validate_loaded_hia_source_u32_scalar_call_artifact(
    original_core, original_object_bytes, original_final_image_bytes,
    caller_owned_sealed_fd, caller_owned_entry,
)
```

The caller first validates the supplied object and final ELF before loading,
retains its `dlopen` reference and sealed descriptor, then uses this entry to
revalidate the original Core and observe the actual executable mapping. This
entry does not compile, load, invoke or adopt code and accepts no previous
proof receipt as authority.

## Explicit profile

The source and instruction admissions remain those of
`hia.safe-core.pure-u32-hia-source-calls.supplied-shared-elf.x86_64.v1`:
primitive Core v8; two to four nonrecursive, straight-line functions; one u32
argument and return per function; constants, wrapping addition/subtraction and
the admitted calls. The independent decoder selects the existing u32
normalization and narrow ADD/SUB rules. This change adds no instruction or
source operation.

The original direct and HIA-source u8 entry points retain their own layouts.
Selecting u32 is explicit; the u32 entry rejects a u8 source, and the u8 entry
rejects a u32 source. Static ET_EXEC files are not accepted as callable shared
images.

## Proof and loading boundary

The combined interface reruns all five original obligations: a nonvacuous
caller contract, machine memory bounds, SysV stack/register preservation,
terminal coverage, and source-to-final-image return/abort/memory agreement.
Only complete results with the expected SAT/UNSAT outcomes, exact profile,
source inventory and Core/object/final-image identities continue to the live
observer. UNKNOWN, a refuted source, or an incomplete result stops first.

The observer binds the complete sealed file to the checked image, its actual
export address to the checked ELF offset, and the complete executable segment
to continuous private RX mappings of the expected device, inode and file
positions. It compares actual process memory with final-image bytes and
rechecks mapping identity and permissions. A wrong entry, another sealed
inode, an unsealed file or unavailable process-memory evidence is a refusal.
The common observer also detects private copy-on-write changes that leave the
sealed file unchanged.

## Regression checks

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_source_u32_calls_loaded \
  tests.test_hia_source_u32_calls \
  tests.test_hia_source_scalar_calls_loaded \
  tests.test_hia_scalar_calls_loaded \
  tests.test_hia_safe_core_loaded
```

The new suite uses the original source-produced `repeated` and `depth4`
artifacts in `tests/fixtures/hia_source_u32_call_artifacts.json`, and verifies
them before loading. Each has fresh model and live-byte checks before and
after actual calls. The 80 calls combine ten low-word values, including
wrapping boundaries, with four upper-word patterns. Full 64-bit RAX is checked
against the independent wrapping arithmetic formula and the Core interpreter.
Negative controls cover mismatched object/final files, altered valid Core,
UNKNOWN solver answers, old/new profile separation, wrong entries, wrong or
unsealed descriptors, static files and unavailable process-memory evidence.
The common loaded-observer suite retains its actual private COW control.

The fixtures retain their original producer provenance. Rechecking them does
not qualify a newly built complete producer or a Runtime/MCP installation.
This interface is Linux x86-64 only. The independent Python models, Z3,
conforming sequential caller/loader, live stack and OS/hardware remain within
the stated trust boundary. Neither whole-language soundness nor protection
against a hostile host changing memory between observations is established.
