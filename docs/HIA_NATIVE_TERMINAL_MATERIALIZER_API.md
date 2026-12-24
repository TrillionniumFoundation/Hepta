# Explicit finite native terminal materializer (Core v9)

This pass is not an ordinary optimizer/default, installer, new backend or agent tool. It is an explicit compiler API:

```python
from hepta.hia_core_api import materialize_core_terminals, build_core
optimized, receipt = materialize_core_terminals(
    verified_core, functions=("f112", "f113"),
    manifest=manifest_path, manifest_sha256=exact_manifest_sha256)
# Optional ordinary caller-selected compiler, not selected by the pass:
# build_core(optimized, output, backend="selfhost", manifest=compiler_manifest,
#            manifest_sha256=compiler_manifest_sha256)
```

Primitive typed Core v9 only. Explicit numeric functions, 64 selected blocks,
128 edges, 16 argument slots, 1 MiB frame/image cap and original 512-byte
workspace. Full Core verification before and after, including caller-constructed
VerifiedProgram. Native discovers safe equivalent terminal records and materializes
dense graph records/edges/raw body bytes. Independent host reference verifies
native output; the host only serializes the actual native output. Opaque body
SHA/Core correspondence, JSON framing, general SSA and serialization remain
host-owned. Native image is fixed trusted code, not a sandbox for arbitrary
executables. No runtime or installed/default authority is conveyed.

Explicit local manifest file (the caller must independently compute/pin its raw
SHA256), with the original exact image as sibling file:

```json
{"schema":"hepta.hia.core-terminal-materializer-native.v1","source_sha256":"c469cbb95a8d929ae50663a119ad30f2ba8b95904681a5293349c1bf664b16fc","image_path":"native-terminal-merge-materializer.image.bin","image_sha256":"853e019c3df31bd093e504e326f48d879daa58899cf6b93e6ed676b7c0354b83","compiler_sha256":"b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"}
```

Image bytes originate in verified scoped draft #1867, not bundled executable
activation. Every API call reads the manifest, package source and image freshly
and checks exact admission both before and after successful native output.
Mutation, missing pin, unmatched known tuple, refused native entry or readback
mismatch is an exception, never a fallback. Explicit package-data contains only
the identical HIA source file, not an executable or Agent resource/discovery role.

Source author reproducibility: `python tools/generate_hia_terminal_materializer.py
--root <exact source checkout> --output <new dir>` reproduces the packaged
`hepta/hia_terminal_merge_materializer.hepta` bytes; compiler generator unchanged.
For actual package API replay, run `tools/qualify_hia_terminal_materializer_api.py`
with `--package-root` (exact source or installed wheel extraction),
`--prior` #1867 experiment directory, `--overcap` #1802 combined source,
`--compact` #1814 compact source and `--output` new report path.
