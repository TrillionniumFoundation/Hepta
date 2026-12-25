# Deterministic complete source export of the new composed Wave29 candidate

The exact separately published source-only commit `6e3ca697063cba3a9638cd64d5aefc2a85200a1f`, tree `534745ef99d07bcdd06734fc7d2edb51c8d02126`, was used to construct a new source-support archive without executing any source code. Original 5,522 source pins plus exact support JSON independently read and verified. Three compressed outputs were byte-identical, including a final build using the atomic temporary output directory. All 5,523 archive members and Git executable modes match the exact source tree (107,641,044 bytes); the separate offline readback passes. Archive 24,382,675 bytes; SHA-256 `d474f1956b5a2365d837bde097c21aa9419462a0a197ff0877e372bd89c642f5`. 17 total checker + builder fixture tests passed. The 31 generated binary parts are intentionally not duplicated into this branch: the source is pinned and the artifact is reproducible, so archival storage is not inflated.

## Reproduce using the exact source checkout

```sh
python -B -m unittest -v test_audit_full_support_archive test_build_full_support_archive
python -B build_full_support_archive.py /path/to/exact-source-checkout /tmp/new-complete-support-export bd29caf22c600dfebc11a839731bd51e1390e064d20cc31baa07ec47da651b97
python -B audit_full_support_archive.py /tmp/new-complete-support-export/FULL-SOURCE-SUPPORT.tar.gz.parts.json d474f1956b5a2365d837bde097c21aa9419462a0a197ff0877e372bd89c642f5 bd29caf22c600dfebc11a839731bd51e1390e064d20cc31baa07ec47da651b97
```

The builder only copies existing source-file bytes whose SHA-256 is declared, preserving regular executable modes; no installed package, source validator, native execution, formal proof, admission or production/release qualification is claimed. The original #2214 archive and validator are untouched.
