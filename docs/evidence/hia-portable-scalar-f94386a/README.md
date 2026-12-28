# Native portable scalar observations for f94386a

All three original qualifiers ran from commit
`f94386a753e5812a18f73afab68d749010ac271d`. Each host prepared its own
22 canonical fixture files and checked each file against the same generator.
The sorted SHA-256 maps of all source files and all fixtures matched across
hosts. The qualifiers reported stable source snapshots and matching expected
results. Counts refer to logical function calls inside the observer.

| Actual target | Programs | Calls | Extra observations |
| --- | ---: | ---: | --- |
| Linux x86-64 | 11 | 868 | Functional reference |
| macOS arm64 | 11 | 868 | Integer ABI, loaded text and mapping permissions |
| Physical Android arm64, API 36 | 11 | 868 | Integer ABI, loaded text, private RX mappings, device cleanup |

The Linux and Mac runs used `tools/hia_platform_evidence.py`.
The Android run used `tools/qualify_hia_android_arm64_scalar.py` with a
complete Git tree, individually pinned host tools and a pre-observed device
binding. One freestanding observer executed over USB. Its exit status was
observed, its device-side SHA-256 remained stable and its temporary file
and directory were removed. All three native case streams had identical
case indices and return values. The two ARM observers additionally emitted
22 text and 22 mapping records each.

The first Mac observer exceeded the original 20-second command budget
without producing any case output. A fresh run used the same checkout,
fixtures, observer binary hash and timeout. It passed. The summary retains
the failure and counts only the three successful observations.

`fixtures.json` is the sorted file-to-SHA-256 map checked on all three targets.
`summary.json` contains a public projection of the observations.
Private paths, device identity material and process addresses are omitted.
`cases.stdout` is the complete Linux observer output. Its digest also matches
the projected case lines of each ARM observer. Run `python3 -IB check.py`
here to recompute the 868 common answers and check summary consistency.
The local raw captures are required for full independent ABI and mapping
review. These observations exclude JNI and app lifecycle, floating-point
and vector registers, full ABI proofs and full toolchain self-hosting.
Any later source commit needs its own execution receipts.
