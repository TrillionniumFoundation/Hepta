# Native scalar leaf producer builds

The two original scalar leaf builders now accept the paired `--source-builder-manifest` and `--source-builder-manifest-sha256` options. The selected path uses v3 HIA source envelopes and compiler commands. A HIA command converts the exact v1 or v2 source header for delivery, then emits the nested operator manifest from HIA-computed digests. The old build path, selector, compiler limits, independent final-byte proofs and Worker authority are unchanged.

| Producer | Source files | HIA digests | Sealed commands | Executable bytes |
| --- | ---: | ---: | ---: | ---: |
| v1 register | 11 | 15 | 26 | 79384 |
| v2 immediate | 13 | 17 | 28 | 90216 |

The host verifies source identities, the exact command outputs, manifest fields and serialization, supervises processes and publishes the files. The executable retains mode 0500. Publication validates the original single-link selector before linking and again after removing the private staging links. It retains open file descriptors to identify its own files on rollback. A competing replacement must survive. No MCP role, default emitter, production activation or proof authority was added.

## Reproduce

Run `bash experiments/hia_native_leaf_build/run.sh` at the root of a clean Linux x86-64 checkout. Set `SEED` to the reviewed native compiler, `CHECK_PYTHON` to the absolute offline Python with pinned Z3 and packaging dependencies, and `TMPDIR` to a private executable filesystem with enough free quota. This uses GNU ld, git, taskset and the original source, Agent and packaging requirements. The trial used Python 3.14 for the build tools and 3.12 for consumer tests. The audit reuses the observer from `experiments/hia_native_filters`. Machine-specific paths and timestamps can change raw evidence hashes.

The product file set in `products.sha256` was tested as tree `6f0b15a51a506fb09f0c54d4fb2a222070c1bb79` over `e6723d7c82ede4a9ac72b86bb00eb2c668d772a9`. The old builds supplied `original.json`. The audit verifies all four original machine-code products, and permits the fresh cold report and source support document to change in historical manifest comparisons. For the same cold receipt, selected CLI, selected API and default manifests must be identical byte for byte.

## Result

- All eleven cold checks passed in 80.87 seconds with the original 180-second limit. The 97 regression tests and 39 consumer tests passed. The same 39 methods ran again with the native selector, including the original Agent execution, budget, ledger, journal, lifetime and negative proof cases.
- All 51 object files and 51 linked images compared equal across the two producer paths. The v2 suite checked 51 independent final-byte validation reports. Both builds produced the same wheel. Each isolated installation performed 1024 actual calls while checking loaded bytes and object identity.
- The 146 rejection cases cover 62 pre-admission refusals with no output or child starts, changes at all 54 observed child outputs, cross-version manifests, alternate serialization, stale evidence, wrong mode, extra links and post-publication failures. They recorded 1567 starts. Another 179 direct command cases exercised source headers, all manifest digest positions and the 1 MiB command bound.
