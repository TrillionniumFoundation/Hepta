# Exact 91 source: native release, installation and installed rebuild

This evidence records an actual successful run of the repository's original complete production-chain recipe at source commit `91bb753d88420e29250000c80e75b2e45da6d7c4`, tree `8dd1c362f5441905fa19e5b5034ee332c2a982fa`. It is an evidence-only child; it is not a new product candidate.

## Observed result

The original 60-phase cold qualification passed in **97.554341772 seconds** under its unchanged **180-second work / 3-second cleanup** limits. Both B1 and B2 equal B3, whose complete bytes are `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.

The normal native release build passed in **919.056770401 seconds** under its original 1,800-second budget. The actual collection contains **369 members in two volumes**, totals **314,606,643 bytes**, and has SHA-256 `99afdbd3c6a7eeda1ab9c9bc9ae91a14588fb49c28fecc2f1a4b6165d7c1f06f`.

The ordinary installer completed in 46.946967146 seconds and the installed verifier completed in 23.955162601 seconds. The original recipe read every installed member and compared its complete bytes, physical mode and relevant identity with that collection.

The **installed** `hia-release-build` then rebuilt the entire release in **889.178407234 seconds** under the unchanged 1,800-second budget. Its complete 314,606,643-byte output and original receipt equal the first release byte for byte. All six original stages returned zero with empty stderr; their traces contained only the expected native descendants. The durable outer job completed successfully with complete, durable output.

A separate read-only terminal observer subsequently checked all **8,639 tracked Git blobs / 563,704,901 bytes and physical modes** against the same exact tree, read both whole packages and compared every byte again. It passed in 4.805698041804135 seconds. Its complete 790-byte result is reproduced unchanged in `READBACK.json`; its source is `readback.py`.

The full original chain report is 61,260 bytes / SHA-256 `babda46995e556a5f428cdf883fd76ba0f4a5e60d164dd2f6ed5a06bffe1dd1d`. It contains execution-host paths and is retained on that host; `RESULT.json` is an explicit public projection rather than a substitute for those original bytes.

## Original recipe

Use a fresh isolated checkout of the exact source above and the original qualified root receipt. Set `HEPTA`, `TASK` and `ROOT_RECEIPT` to absolute paths for that checkout, an empty task directory and that original receipt. Use the repository's existing Python environment for source authoring and observers. These are the actual repository entry points and argument shapes used; no installed binary is manually replaced.

```sh
cd "$HEPTA"
python -I -B tools/hia_native_cold_preseed.py --source "$HEPTA" --output "$TASK/preseed-v1" --root-receipt "$ROOT_RECEIPT"
python -I -B tools/hia_native_cold_prepare.py --source "$HEPTA" --base 91bb753d88420e29250000c80e75b2e45da6d7c4 --preseed "$TASK/preseed-v1" --output "$TASK/preparation-v1"
python -I -B tools/hia_native_cold_prepare.py --source "$HEPTA" --base 91bb753d88420e29250000c80e75b2e45da6d7c4 --preseed "$TASK/preseed-v1" --output "$TASK/preparation-v2"
python -I -B tools/hia_native_cold_construct.py --source "$HEPTA" --head 91bb753d88420e29250000c80e75b2e45da6d7c4 --preparation "$TASK/preparation-v2" --preseed "$TASK/preseed-v1" --output "$TASK/build-v1"
python -I -B tools/hia_native_cold_export.py --source "$HEPTA" --build "$TASK/build-v1" --preparation "$TASK/preparation-v2" --output "$TASK/export-v1"
python -I -B tools/hia_native_cold_chain.py --source "$HEPTA" --head 91bb753d88420e29250000c80e75b2e45da6d7c4 --preparation "$TASK/preparation-v2" --build "$TASK/build-v1" --export "$TASK/export-v1" --output "$TASK/chain-v1"
```

The second prepare must report no changed source or development artifact. Retain the two normal untracked development-plan outputs; they are produced by the official author chain. Keep the source-bound driver and original work, cleanup, per-stage and resource bounds unchanged. The full-chain command deliberately has no `--stop-after-cold`.

For the exact saved attempt, feed `readback.py` a JSON object on standard input containing `task`, `head`, `tree`, `source_files`, `source_bytes`, `report` and `package`; the expected values are all in `RESULT.json` except your private absolute task directory. It creates only `chain-readback-v1/RESULT.json`. The published script is the exact observer executed, not a native launch or installation transport. A fresh rerun's timings and path-bearing full-report digest will differ and must be recorded as new evidence.

## Boundaries and retained failures

This closes this exact candidate's official cold, ordinary release, depot installation, installation verification and installed whole-source rebuild. It does **not** qualify a physically clean machine, whole Worker, installed fifteen-case Page gate, eleven business MCP calls, Rust routing, adoption/rollback/restart, a fresh real Agent, or that Agent's installed final loaded bytes. In particular, this is not the Runtime acceptance reader's two public-default cases.

The separate d9 release failure, 8e formal cold timeout, same-91 verified-kernels native-owner failure, original reader failures, sealed-stdin observer refusal and UNKNOWN launch identities remain retained. No old failure was overwritten, no unknown request was assigned a new key, and no original admission or resource limit was loosened. The official Worker install was still running when this evidence was frozen and receives no PASS claim here.

Related independent evidence from the same 91 source:
- [Original eighteen Safe sources compiled with the unchanged B3 and bounds](https://github.com/TrillionniumFoundation/Hepta/commit/17bf5c988b598a7568751ed7639b82c256e83445).
- [Same-source formal cold archives and source-demo loaded-byte readback](https://github.com/TrillionniumFoundation/Hepta/commit/053f0ac4f1b9b6801212da2f1e87b4104480821c). That source-demo scope is distinct from installed Worker artifacts.
