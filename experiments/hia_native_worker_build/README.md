# Native Worker and Agent image construction

The opt-in path covers the Worker report, JSON wire, execution budget, slot ledger, slot result, retirement state, Agent data JSON, identity, binary64, binary64 formatting and managed lease transition builders. Pass both `--source-builder-manifest` and `--source-builder-manifest-sha256` with the existing matching compiler and cold report. The Worker report includes its own wire companion. The paired selection requires a v3 source builder. Neither development CLI accepts it. Omitting both options preserves the previous route.

The HIA program emits eleven image manifests and the Worker bundle manifest. Each selection compiles that program and all selected inputs through sealed HIA children. The historical command paths retain their validation. Python still admits the exact cold tree, checks the approved products and wire encodings, performs filesystem publication and authors build evidence and operator pins. An installed Worker still needs an independent helper bundle, native request helper, and explicit operator SHA256. No live service is started.

## Reproduction

Run from the repository root on GNU/Linux x86-64, with `experiments/hia_native_filters/audit.py` present. Use an executable temporary filesystem and absolute paths. `SEED` is the reviewed native compiler (the script checks its digest). `CHECK_PYTHON` provides offline Z3, jsonschema, setuptools and wheel. `HEPTA_CLANG` is an installed LLVM 20+ driver accepted by the original multiversion ELF policy. Set `EFFECTS_PYTHON` to a matching Python with Z3 and jsonschema to test the execution and retirement consumers. Otherwise the script creates a private system-site virtual environment and links the installed Z3 package. The ordinary Worker, agent, slot and integration tests run under `CHECK_PYTHON`.

```sh
bash experiments/hia_native_worker_build/run.sh
```

The replay retains the original 180-second cold gate, authorized source selection and every consumer assertion. The Agent fixtures independently run their B1/B2 setup before verifying the original executable identity and loading the newly selected product. The installed-wheel case also runs with a composed 12-selector operator bundle. The operator file contains absolute paths, so its digest is specific to each temporary root.

The transition policy uses tag 0x8c. Its 48,226-byte image and 375-byte
manifest were compared on 9c71ac0 across the ordinary build, the selected
CLI and the selected API. Each route runs the same 21 owner tests with
the reference ledger and with the matching native ledger in separate
interpreters. This exercises a selection change inside the transaction
after the real acquisition inserts its row. Both rows must roll back.

## Historical ten-builder run

The product-only Git index was `6f21467e0d01d10db329e00a95acd2602fa11d73`, based on `6f0b15a51a506fb09f0c54d4fb2a222070c1bb79`. Verify product paths using `sha256sum -c experiments/hia_native_worker_build/products.sha256` at that revision. The original ten product comparisons were captured with matching cold source before this change. All 23 outputs matched across that reference, the historical and selected CLIs, and the instrumented selected API.

The cold gate passed 11/11 in approximately 79 seconds. The audit observed 109 sealed children. It rejected host compiler calls and host rendering of image and bundle manifests. The 411 build refusals include 201 pre-output refusals, every altered child response, stale evidence, timeouts, wrong products and competing publication. The standalone HIA command also passed 175 byte and CLI checks, including 32 distinct changed digest fields rejected by the independent verifier. The operator checks include nine refusals plus installed source drift. `tests.json` binds the reports to 347 distinct original test IDs and 175 repeated native consumer IDs.

## Environment-specific limits

The recorded primary environment used CPython 3.12.16 and SQLite 3.54.1. The execution-budget and retirement groups used CPython 3.14.4 with SQLite 3.46.1 and the system jsonschema package. The accepted independent Clang was Ubuntu 20.1.8. Initial trials are retained separately in `trial_history.json`. The default ROCm toolchain emitted an unapproved `__register_frame_info` import. A first 3.14 environment lacked jsonschema. The original and selected execution-budget routes both reproduced an existing 5-second write-lock timeout with SQLite 3.54.1. That configuration remains unqualified by this patch. The independent runtime correction has separate evidence. No deadline, ABI rule or transaction check was relaxed.

`trial_history.py` is a redaction tool for those retained first-trial logs. It is separate from the repeatable successful run. The source-only program tests, authorized compilation, installed execution and all controls are in `run.sh`. The evidence does not establish full native toolchain delivery.
