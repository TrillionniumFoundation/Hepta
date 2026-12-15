# Fixed-main compatibility of the selected formal profile

This is a source-data comparison, not a mathematical or product run. It compares all 45 runtime-source paths of source commit `73a75f2963c65dac83cdf7bc231ea1b9ac4641e6` with fixed main `9821f0f6e07612eab26e564580aa465ecda02eb0`. Full bytes were read for every existing blob and checked against its size and Git identity; the accompanying matrix records independent SHA-256 digests.

## Findings

The 45 paths comprise 8 identical files, 19 changed files and 18 absent files. Nine absent paths are the not-yet-ported formal feature; nine are runtime modules that are no longer present in this fixed main. The actual selected exporter, the actual u32 sample, the two existing Lean models and the pinned Lean dependency declarations are byte-identical. The current raw-source and export format can therefore be reused as an interface, while the checker and source-loading observations require a distinct main profile.

The historical qualifier cannot run unmodified: it imports three absent runtime modules for default-native selection and loaded-code attestation. These modules will not be copied into main as compatibility stubs. The current main uses its own explicit helper selection. Its source-identity utility verifies source bytes and Git/file modes; it does not provide the historical recorder's independent comparison of executed module code with source compilation. Any main-specific observation must state that difference explicitly.

The generic 89-theorem Lean bridge already has its own retained kernel evidence. It is unchanged by this comparison. The new 73a75 per-input bridge profile has not been executed, and this report does not turn its source review into a main qualification. Neither this report nor the generic bridge establishes general Python/JSON, ISA, ABI or loaded-machine-image refinement.

## Next source change

Prepare a separate main-specific selected translation and model-bridge profile using the current actual exporter/checker and the exact proved mathematical models. Preserve the existing top-level seven-model/114-theorem inventory and fixed x+y specification gate. Keep the historical profile available for its own native-branch source. No execution route, native fixture or product workflow is introduced by this comparison.
