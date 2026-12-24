# Explicit developer Core unknown-opcode reason (v3)

The separate HIA source preserves v1 admission and v2 undefined-value reason. At the terminal branch of the original opcode dispatcher, after all known names fail, record reason 2 and the decoded native opcode string node. Retain status E_HIA_OPCODE, instruction path, function/block/operation indices and original related argument names. Known opcodes with an unsupported version retain reason 0; unresolved arguments retain the earlier reason 1, without opcode dispatch. The host only bounds-checks and decodes these native-owned records, formats the original error message and materializes the ordinary instruction location. It never looks up the opcode or reruns a body verifier.

The v3 image is selected only through a distinct explicit local developer comparison manifest; the original v1/v2 sources, bindings, public default, Agent and Worker paths are untouched. This is a narrow reason/context owner, not a claim of all diagnostic parity or current qualification of the changed source.

## Actual development result on the unchanged #1953 B3

- Parent commit `ab331cc2189cd0e0a201eeab8cc0508f0ffe2586`, tree `bd3651b5ed81e4dbb8675caaa558d065f80ae31a`. Original independently admitted #1953 cold passed 177.231735005 seconds and 5365 source members; cold SHA-256 `2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b`. The original separate keyword gate subsequently failed; it is not repaired or claimed by this work.
- Exact original `admit_cold_build` accepted all 5365 members from unchanged frozen source before experimental compile; B3 SHA-256 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`. `compile_stage` emitted 571230 bytes, ABI status0, unchanged input, fixed original 10 CPU seconds / 256 MiB AS / 8 MiB stack / 1 MiB output and workspace. Source 419090 bytes SHA-256 `19f3420057c6f5e022271959ebb45f1abb3127930bc8f47f5174ced06f341667`, actual generated image SHA-256 `971cd44b40b0ae2e1f64816b29af8acaeec421008394d25626130a0d864116c4`. Generator `--check` independently regenerated the identical bytes.
- Six actual targeted test methods passed: 21 unknown-opcode string/argument combinations match original code, message, ordinary location and related values (including empty, Unicode, and repeated argument names); unresolved argument retains earlier SSA reason1; known v9-only opcode in v8 retains original generic reason0 (the known-version message difference remains); positive and non-opcode controls; six malformed raw trailers rejected with bytes restored; three original native parser + v3 Core direct assembly diagnostic materializations; explicit scope/manifest/change negative controls. No program execution.
- The first harness environment variable ended `_MANIFEST` and was correctly refused as a helper selector; the test-only variable was renamed `_PIN`, without relaxing any production guard. The first manifest initialization failed because staging hash placeholders lacked spaces; the actual emitted bytes were retained and the pin assignment corrected.
- This is an experimental source bundle only, not integrated package data; changed-source generated registry/contract, isolated wheel rebuild and fresh cold admission are pending. No current changed-source acceptance claim. The full original paired wrapper remains unchanged.

## Reproduce

Use the unchanged #1953 source checkout as working directory and this experiment directory as `EXPERIMENT`. The test harness imports its experimental module into the existing package namespace solely for that process. Set `HEPTA_HIA_DEVELOPER_OPCODE_V3_TEST_PIN` to the evidence manifest and `HEPTA_HIA_DEVELOPER_OPCODE_V3_TEST_PARSER` to the separately generated matching-current original parser manifest (`image_sha256=1c7f14326a0bd41e473006ed25d7b102e91e2bafdcb5117082e307291226d61b`). The latter must be the real original parser image; this bundle does not recreate it.

```sh
PYTHONPATH=. python -B "$EXPERIMENT/tools/generate_hia_core_opcode_diagnostic_v3.py" --source-root "$PWD" --output "$EXPERIMENT/hepta/_core_opcode_v3/core-admission-opcode-v3.hepta" --check
PYTHONPATH=. python -B "$EXPERIMENT/run_direct_tests.py"
```

The retained compile receipt is from original `tools.qualify_hia_selfhost.compile_stage`, with unchanged B3 in the admitted source's evidence directory. Raw emitted image is included for independent SHA/readback and explicit developer comparison only.
