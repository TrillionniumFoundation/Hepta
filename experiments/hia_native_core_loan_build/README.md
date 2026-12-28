# Observed HCL1 object and linker construction

The product-only base tree is `b82b33a5e00d24bab551ff0264b85941ee7a8749`. The 12-file change produced `3163da66c83c58472cbe059803ddff9ec26769df`. The separate experiment captures the previous object, linker and manifests plus the twelve Controller outputs used to detect regressions in the shared observation path.

## Use

For either `tools/build_hia_core_loan_module_object.py`, `tools/build_hia_core_loan_module_linker.py` or `tools/qualify_hia_core_loan_modules.py`, add the pair `--source-builder-manifest` and `--source-builder-manifest-sha256` to the ordinary cold compiler, cold report and output arguments. Both omitted retains existing behavior. The pinned mode requires a matching v3 producer. A fresh HIA observer performs the actual flat compiler call under the original ABI and the original 1 MiB bounds. HIA computes the three digests and renders the exact existing 377-byte manifest. A host independently validates it before publication.

The original isolated post-cold test process receives the explicit pair only when selected. Both suites still build fresh matching-cold fixtures. The parent checks the actual manifest and compilation receipt in the object fixture and in both linker fixtures before granting the additional check. All nine original checks remain required. This route grants no production switch or all-input equivalence claim.

## Results and reproduction

The first cold on the ordinary filesystem exhausted the unchanged 180-second budget. The owner recorded complete cleanup. The retry used a new temporary filesystem and eight lightly loaded core groups. The source inventory, 180-second deadline and 3-second cleanup budget stayed identical. Both outcomes appear in `trials.json`. The successful cold took 82.652 seconds with 11 outer checks and 5,157 nested checks.

The two original qualification summaries were byte-identical under ordinary and selected execution. They covered 31 tests, 77 object and 209 linker observations and 27 execution records. The ordinary gate passed nine checks and the selected gate passed ten. A separate observer recorded 17 sealed processes for each builder and blocked Python compilation and ABI child fallback. The two images and two runtime manifests matched the historical and current ordinary files. The runs covered 151 distinct tests, 31 selected replays, 125 refusal cases and 289 standalone boundaries. All twelve existing Controller files were also rebuilt and matched their earlier hashes.

For a fresh run on Linux x86-64 set `TMPDIR` to a private executable directory, `CHECK_PYTHON` to the offline test interpreter, and `SEED` to the reviewed x86-64 compiler with digest `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`. Run `bash experiments/hia_native_core_loan_build/run.sh` from the checkout. The script performs one fresh cold and stops on failure. It keeps raw diagnostic artifacts under the reported work directory. Cold replay, supervision, release checks, test orchestration and evidence publication still depend on the host.
