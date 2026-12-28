# Native Core patch, patch-result and workspace builds

Three existing builders accept paired `--source-builder-manifest` and `--source-builder-manifest-sha256` options. The existing routes remain available. The selected route admits the original cold compiler and a v3 builder from the same sources. It delegates source wrapping, compilation, digesting, runtime manifest rendering, two-image framing and final executable packing to HIA. Python retains source and command verification, independent product inspection, process supervision, build receipts, file ownership and publication.

| Builder | Product | Bytes | Observed commands |
| --- | --- | ---: | ---: |
| `build_hia_core_patch_cli.py` | `hia-patch-core` | 845857 | 37 |
| `build_hia_core_patch_result_cli.py` | `hia-patch-result` | 845922 | 37 |
| `build_hia_core_workspace_cli.py` | `hia-workspace-elf` | 1094678 | 33 |

The compiler image limit remains 1 MiB. The two patch applications retain their 2 MiB plus 4096 byte build limit and the workspace application retains its 2 MiB build limit. The seal, deadline and admission checks remain in force. The original workspace pipeline and the new two-image builders share the existing transport logic, each with its own command identities and bounds. The checks grant no durable patch publication, activation or whole-toolchain qualification.

## Reproduction

Run `bash experiments/hia_native_core_pair_build/run.sh` at the repository root on Linux x86-64 with the original cold, strace and wheel test prerequisites. Set `SEED` to the reviewed CLI compiler, `CHECK_PYTHON` to the absolute offline packaging and solver interpreter, and `TMPDIR` to a private executable filesystem with enough free quota. The trial used Python 3.14 for the build tools and 3.12 for wheel and consumer tests. The script uses the existing audit modules in `experiments/hia_native_filters` and `experiments/hia_native_workspace_build`. It prints the private evidence directory. Raw digests depend on paths and timing.

The product files in `products.sha256` were measured before adding this experiment. The original three builders on tree `e25273ac88e38f80abc6726bcd337ccd67c2eaa7` produced the inventory in `original.json`. The staged product tree was `e6723d7c82ede4a9ac72b86bb00eb2c668d772a9`. The first cold attempt exhausted filesystem quota during the final report write. The attempt was archived and counted as a failed run. After recovery the same source tree passed 11 checks under the original 180-second limit in 81.54 seconds. During experiment setup the predecessor observer had to be copied into the products-only checkout and one test adapter was corrected to reuse the initialized admission class. The recorded runs include complete replays after those corrections.

## Independent checks

- All 16 pre-change image, executable and runtime manifest files matched byte for byte across the default builder, selected CLI and selected API. The API observer prevented hosted compilation, packing and runtime manifest rendering, then verified 107 sealed command identities, limits and exact stream digests. The separate four-stage workspace control verified another 53 sealed commands and its original executable digest.
- The original regression and consumer gates passed 94 and 54 distinct methods. The selected replays ran 52 native consumer cases separately. They include both patch and patch-result kernel sets, installed wheel acceptance and refusal, semantic rejection, workspace compilation, interruptions and real partial descriptor writes. The two independently built wheels matched.
- Every one of the 107 selected child output positions was changed individually. The 214 refusal cases also include 71 zero-start checks, wrong command roles, timeout and stderr retention, late source or evidence drift, link withdrawal and preservation of a competing writer. The negative trials observed 3248 child starts.
- Another 103 direct ABI cases covered framing, swapped or malformed inputs, all four patch runtime manifests and exact maximum output sizes. The tests compare native bytes with independent packer references. Synthetic boundary output is inspected only and never executed or published.
