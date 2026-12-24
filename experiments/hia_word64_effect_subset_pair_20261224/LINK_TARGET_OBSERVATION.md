# Independent actual fixed HIA linker and private slot target follow-up

This separate development experiment stacks on the exact #1460 producer pair and does not alter it. It is not matching source G3 selection or an ordinary compiler release.

## Actual original native HIA linker

A historical explicitly development-only B2 image SHA `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96` rebuilt the original unchanged fixed linker source SHA `60f35b56c240f73c99957ad7bfad8b10b067b0c7cf0e34ce646f5332f67b7d16` using the actual original native compiler child. Result 150,697 bytes exactly matches the original fixed owner SHA `e2cddff198a4bbf3ef294e168a6c7e0fb3bb17991a78f54fadd41d02acb5582f`. No old cold receipt is admitted; the seed is development only. Actual linker source build receipt SHA e59909b9… and actual two-call owned process receipt SHA 4f6e93e3… are retained privately.

The original fixed `OwnedFlatCompiler` linker used its original 8 MiB output and 16 MiB work area, 20 wall / 10 CPU / 3 cleanup, 256 MiB AS and 8 MiB stack. Correct full effect-typed e0a import/definition produced original admitted 4,352-byte complete payload (SHA 344aa515…) and actual ELF SHA f14e92d8…. Forged e0e import of the exact e0a definition returned INVALID 4294967295 with the whole output untouched. Actual source/RX/guards are checked for both; the valid descriptor is independently decoded by the original strict transport. The receipt `link-observation.json` SHA c62e06980bc9c790f40f4d677fe9f33ac8f0f8163f0c9dbc4234012f28e1e28d records all bound objects and call evidence pins.

## Actual private fixed slot target execution

The exact admitted privately produced ELF `f14e92d8c6c7e1e68c24bdd1cf67e9e64120e146c3df8f6e63b2c7f676f59e3f` at descriptor-bound callable offset 1,889 was mapped RX once per owned child. The original two-pointer internal slot ABI had exactly three disjoint guarded logical 16-byte loan descriptors and separate result slot. No externally supplied executable or pointer was accepted. The user-facing classic bridge was not built or selected.

* 4,100 finite real normal target entries: independent low-32 little-endian value from the first four original input bytes; full RAX zero, canonical u32 result; original source, output, work, slots, result guards, RX code unchanged. Transcript SHA a70eb83e7e4e17fa53ff3ac00c892ad9d3d1c3f3685b620f9e216902ce75cfaf. Actual original owner receipt SHA aa3aa72ed251cd8104cfcdc880f682b7d8d750b24d2acc45f596a9221f02fa74.
* Eight separate short-buffer inputs (lengths 0 through 7), each actual SIGILL under original owner, pre-entry custody and completed cleanup; no false post-return/free/rollback observation.

The exact target report `target-observation.json` SHA `656755423fd761225bd7cedf2d45009901865689d9666e6770be8934fe50bb16` covers 4,108 native target entries. It is only a fixed finite cross-module read/trap helper and full-effect public slot witness, not complete original Word64 behavior, all-input proof, actual matching G3 source pair, classic bridge or ordinary/default selection. The previous original #1399 stock target failure remains a failure.

To reproduce, use the exact clean original #1420 source root and actual #1460 Direct output in separate private paths. The development seed is the explicitly pinned historical bytes and grants no cold authority; no fallback accepted.
```sh
python -I -B link-observation.py --compiler-root /frozen/Hepta-1420 \
  --seed /exact/development/B2.image.bin --previous /actual/direct-output \
  --output /new/link-observation
python -I -B target-observation.py --compiler-root /frozen/Hepta-1420 \
  --link /new/link-observation --output /new/target-observation
```
