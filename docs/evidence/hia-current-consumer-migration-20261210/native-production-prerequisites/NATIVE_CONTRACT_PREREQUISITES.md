# Fresh final-domain native contract: prerequisites

This is a read-only prerequisite review, plus retrieval and byte verification of three missing immutable Git blobs. No native executable was run. No contract or production receipt was generated. The reviewed consumer component is commit `0b5269b83ab7a3fc0839bac6d5c6b32157e54ea1`, tree `41bc86c6e39ac75ada21c24290feba9d2f5d5072`, based on exact `804a7b3e9596085d98e78e2fea4a2865d0267175`. Root is combining this with the independently published source repairs and additional audit-domain reporting; that moving integration is not the native producer source freeze for this review.

## Actual producer route

The existing formal development entry is `tools/derive_hia_native_final_publication.py prepare`. Its immutable selector chain retains four original stages: `source-input`, `preseed`, `preparation`, and `preparation-products`. It requires Linux x86-64, a clean complete checkout at the exact executing HEAD, Python `-I -B` with assertions enabled, and a new output directory disjoint from both source and root transport.

`tools/hia_native_cold_preseed.py` derives `products/hia-source-contract` from `examples/hia_bootstrap/source_contract_generate.hepta` through the original seven native roots, including the assembly, projector, backend and packer. The original observer requires all 16 source inputs and 61 native invocations. It independently rebuilds the current qualification driver and process owner; the two historical root inputs remain separately recorded.

`tools/hia_native_final_native_prepare.py` selects the final 1,878-source authority while retaining the original body in `tools/hia_native_cold_prepare.py`. The body constructs a `HIASPI01` path/hash inventory and a `HIASCG01` packet containing exact metadata and that inventory. It runs the fresh pinned `hia-source-contract` with `PATH` empty. The native process stdout, after exact comparison against the independent observer expectation and strict release-contract validation, is the only body written to `docs/HIA_SELFHOST_CORE_SUPPORT.json`. A Python hash calculation alone is not native production.

## Original bounds

| Boundary | Unchanged requirement |
| --- | --- |
| Individual preseed native invocation | 30 seconds |
| Native contract producer invocation | 30 seconds |
| Preparation module invocation | At most 120 seconds, with a 3-second cleanup budget and process-owner receipt |
| Outer development stage observer | 1,800 seconds, explicitly not a native budget override |
| Later complete cold qualification | 180 seconds work plus 3 seconds cleanup; 2 phase workers, 1 archive worker, at most 2 pending archives and 4 unsealed phases |

The preparation output remains pending source-production evidence. It does not claim whole-cold, whole-native-delivery, or installed-worker qualification. A fresh later derive run must match the exact committed native output pins; cold/install gates retain their separate requirements.

## Original roots: now all locally recoverable

The original carrier is `10d5d035788cf61cad9db5cb83063d4d0e777fa7`, tree `c4f2d17e55d1aba5a76bd28d264382873a704843`. Its parent is original source commit `5622dafbcfa10ad0c6f99214994ee7dcf71523e0`, tree `3987d656b5baf0138abe2ad8500f798a72bd45f5`. Both full commit objects, declared tree bindings, all seven root blobs and the original manifest were verified against the unchanged producer's fixed identities.

The original manifest is `native/bootstrap/linux-x86_64/manifest.json`, 3,577 bytes, SHA-256 `d1c78fa1aa7181b60dfa578ccbf9ec645045b4124ad0893a957fed5a9c648263`. The eight members total 3,681,754 bytes. `native_original_root_objects_verified.json` lists every exact Git blob, byte count and SHA-256.

Five roots were already present with their original bytes. Three historical Git blobs were initially absent from the filtered object cache: manifest `4e585df2ac1b09d07a029dd889c8fb323713153c`, qualification driver `cc578fbf18fc32649b19ac9b2c5d1d6c08fe83ba`, and process owner `b5ee5bc2f9dd4d70ed3ce430d23f5d4511170d4c`. They were fetched from the exact carrier through the GitHub connector, verified by length, SHA-256 and Git blob SHA-1, and written to the immutable Git object cache. The initial missing-object inventory is retained separately from the successful final verification.

The checked-out bootstrap manifest and its driver/owner contain successor bytes. They must not substitute for the original manifest or original root pins. The unchanged `restore_original_roots()` in `tools/derive_hia_background_bridge_publication.py` can now recover the original inputs from the verified carrier, without downloading full repository history or borrowing historical qualification.

## Required fresh evidence and status

| Item | Status |
| --- | --- |
| Original carrier, parent, manifest and seven binaries | Present and byte-verified locally; not executed in this review |
| Final 1,878-source selector and original producer/observer code | Present in the reviewed checkout |
| Combined source including consumer migration, repairs and explicit full audit union | Root integration in progress; no final native build freeze supplied to this child |
| Fresh same-source preseed and `products/hia-source-contract` | Not produced for the combined source |
| Fresh sealed producer packet, owner receipt, stdout and native contract | Not produced for the combined source |
| Before/after source pins, `source-manifest.hiasxm`, preparation-products snapshot, full evidence index and source diff | Not produced for the combined source |
| Final-domain production receipt bound to actual source/output Git identities | Not present; the retained public/typed production reader is bound to historical `cc7edff0f9a79455a87b25fd57d2c0da7e65cc88` |
| Production, cold, delivery or installed authorization | HOLD; none transferred from roots, source relations or historical receipts |

The next ordinary build must name the actual combined-source HEAD and tree before execution. Use a separate disposable checkout because preparation intentionally writes newly produced source products and leaves a reviewed-commit boundary. Keep the predecessor contract, profiles and receipts unchanged in their original commit and full historical relation. A subsequent current-consumer or production successor must describe actual new native output bytes and evidence, rather than silently replacing historical pins or qualifying a source-path migration.

The command shape after an actual combined-source freeze is available is:

```text
python -I -B /absolute/frozen-source/tools/derive_hia_native_final_publication.py prepare \
  --source /absolute/frozen-source \
  --expected-head EXACT_COMBINED_COMMIT \
  --output /absolute/new-disjoint-output \
  --root-git-source /absolute/verified-root-object-transport
```

The pending receipt must bind the executing HEAD/tree, all 1,878 input rows, the old contract Git blob, unchanged authority and metadata, all native preseed calls and roots, fresh producer bytes, sealed stdin, native stdout, process ownership and terminal state, every permitted source change, and the complete output manifest. The committed derive phase must reproduce the exact caller-supplied manifest and contract pins. This review did not execute either phase or bypass a guard.
