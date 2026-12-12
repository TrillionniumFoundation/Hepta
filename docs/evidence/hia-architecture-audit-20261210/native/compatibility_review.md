# Public Core API compatibility review

Reviewed commit: `7b6a04be83d244dab9987259cc1d0cf942844175`, parent `421c2ca28c664cedc14fe3b840bedaa29f9d47c8`.

## Supported Linux x86-64 behavior

The patch is a small dispatch extension, with no change to the underlying native compiler, target or runtime owners. Default `backend="native"` and `kind="object"` remain. Native linkage still selects `ld` when no linker is supplied. Positional input/output parameters and the keyword-only call shape remain. Exact source and installed-wheel controls exercised object bytes, independent C execution, no fallback, deadlines and publication. No supported-profile regression was observed in the retained 41-test campaign. No additional tests were run for this packaging/review task.

## Intentional API changes

- The visible signature changes the `linker` default from `"ld"` to `None`; the native branch normalizes `None` to `"ld"`. Signature-introspection clients will see this change. Explicit `linker=None` now selects the native default rather than propagating `None` to shared linkage. This is documented normalization, not a supported-path failure observed by these tests.
- `manifest` and `manifest_sha256` become explicit keyword parameters. They are required by selfhost and rejected by native. Invalid-option exception messages/types are not identical to the older forwarding failure.
- Callers switching an existing generic configuration to selfhost must remove any non-null `linker` field. Rejection is intentional because this backend does not accept an external linker.
- Public Core admission supports a broader language than the bounded selfhost compiler. A valid general Core input may be refused by selfhost, including non-tail recursion, nominal input and unsupported target/output choices. No fallback is allowed.

## Concrete remaining portability/diagnostic risk

**Static observation; not a Windows execution result.** The new dispatcher imports `hepta.hia_program_selfhost` at `hepta/hia_core_api.py:26`. That module imports `fcntl` unconditionally at line 12, while the explicit `E_HIA_SELFHOST_TARGET` guard is later in `_Selection` around lines 207–210. On a Python platform without `fcntl`, module import cannot reach that structured target refusal. The existing implementation is explicitly Linux x86-64 only, so this does not falsify its supported-profile claim; it remains a limitation for a future uniform agent-facing cross-platform refusal contract. The underlying module/import pattern predates this API patch. No Windows hardware validation or remedial edit was performed here.

Python documents `fcntl` as Unix-only: https://docs.python.org/3.12/library/fcntl.html (read 2026-12-10 client date).

Source links:

- https://github.com/TrillionniumFoundation/Hepta/blob/7b6a04be83d244dab9987259cc1d0cf942844175/hepta/hia_core_api.py
- https://github.com/TrillionniumFoundation/Hepta/blob/7b6a04be83d244dab9987259cc1d0cf942844175/hepta/hia_program_selfhost.py
- https://github.com/TrillionniumFoundation/Hepta/blob/7b6a04be83d244dab9987259cc1d0cf942844175/docs/HIA_PROGRAM_SELFHOST_BUILD.md

## Admission decision

The retained evidence supports adoption of this exact API extension for the documented Linux x86-64 profile. It does not close general platform support, whole native delivery or deployment. The import/refusal gap should be tracked when introducing portable discovery and uniform agent diagnostics; a stub module or disabled safety guard would not close that work.
