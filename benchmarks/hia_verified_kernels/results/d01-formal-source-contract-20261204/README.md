# Original d01 formal failure

The original formal run [47239617017](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47239617017/job/144727529278) failed before whole cold qualification. Its native owner returned 74 after 143,162,495,228 ns. This was not the separate 180-second cold qualification timeout.

The complete Actions artifact is ID 15791440609, 25,006,467 bytes, SHA-256 `218f452f871482c23c3126f122d1712e3efd3cf7c50a9d324406f7bfe0022945`. The readback checked every byte and CRC of its 108 members, totaling 68,198,267 uncompressed bytes. Original stages s0 through s5 have complete success receipts matching their complete journal digests. The retained s6 journal contains 249 physical chunks, including 65 AZ03 references, reconstructing 2,603,358 logical bytes and 36 complete records. It has no trusted success receipt.

The last records retain both complete contract documents. Each has 371,573 bytes and 1,897 source-map entries. All non-map metadata and all but one map value are identical. The newly captured `worker_evaluate_full_capsule.hepta` has SHA-256 `1a0a35e0875c55a489de5a75a16cffd8f74c4407430c4d7b24a22528db2c90d1`, independently matching that full file in the published d01 commit. The retained contract still declares `5f5abb810941f941e69ec09a6cdec22626f8e05212384d2b963ba8889401f24f` for it. The published `stage_binding` next compares the native-produced contract with the frozen contract. This identifies the contract mismatch that must be repaired; an absent failed-node record does not turn the partial stage into a success.

Use the existing native preseed and source preparation producers to regenerate the contract and associated files, review all changed outputs, freeze a new source candidate, and run fresh qualification with the original budgets. This evidence does not authorize hand-editing the retained digest or replacing the native producer with a hosted serializer.

The adjacent inspector is a read-only forensic tool. It binds the exact original artifact and five source files, uses only the source-bound pure decoder and logical journal reader, and never imports or executes the native image qualification class. It reconstructs backward reference bytes and checks physical boundaries, sizes and complete records. It does not reproduce native archive admission or grant build/release qualification.

Run from a checkout of the published d01 source, with the original artifact downloaded separately:

```sh
python3 inspect_d01_formal_contract.py --artifact /absolute/path/original-artifact.zip --source /absolute/path/d01-source --output /absolute/path/new-observation.json
```

The output is create-only. `formal-first-cause.json` contains the original build observer, full member inventory, source pins, stage receipt checks, journal reconstruction sizes, and the exact differing source pin.
