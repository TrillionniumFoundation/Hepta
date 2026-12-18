# Complete word64 consumer to the original classic ABI

This explicit bridge connects a complete current-G3 word64 consumer to the
existing six-argument native adapters. It does not change either compiler
profile. The original current-G3 HIA `slot_bridge.hepta` packer emits the
384-byte entry and copies the entire internal slot ELF. The target is never
loaded or executed by this bridge.

The parent first re-admits all 160 original G0–G3 calls, the actual complete
word64 object origin, every target compiler output and the separately compiled
G3 packer. The child binds the current compiler inventory and all three
independent driver inventories. It retains the original 25 packer cases,
20 wall / 10 CPU / 3 cleanup seconds, 256 MiB address space, 8 MiB stack and
original guarded allocations. No target bytes or entry offset are taken from
an unauthenticated command-line binary. No LLVM or Python emitter produces
the published machine bytes.

The four files in this directory form a separate closed inventory. The
existing four-file current-G3 inventory and sixteen-file word64 inventory stay
unchanged. Keep caches and evidence outside all three directories.

## Source checks

```sh
python3.14 -I -B experiments/hia_word64_slot_bridge/test_word64_slot_bridge_bindings.py \
  --compiler-root /absolute/frozen-compiler
```

These checks reject old-profile requests, missing or changed origin bindings,
changed budgets, shortened controls, and source inventory changes. They also
compare the native case loop and physical output checks with the original
bridge. They do not report a successful HIA compilation or target execution.

## Actual native command

First compile the original complete
`experiments/hia_compiler_owners_modular/slot_bridge.hepta` with
`experiments/hia_current_g3_consumers/run_current_consumer.py`, using the same
frozen compiler, baseline and recursive/bool G3 reports. Independently compile
the complete target with `hia_word64_consumers/run_word64_consumer.py` and
retain its actual report. Then run:

```sh
python3.14 -I -B experiments/hia_word64_slot_bridge/run_word64_source_slot_bridge.py \
  --compiler-root /absolute/frozen-compiler \
  --baseline /absolute/original-baseline \
  --baseline-report-sha256 BASELINE_REPORT_SHA256 \
  --generations /absolute/current-recursive-bool-generations \
  --generations-report-sha256 GENERATIONS_REPORT_SHA256 \
  --consumer /absolute/complete-word64-consumer \
  --consumer-report-sha256 WORD64_CONSUMER_REPORT_SHA256 \
  --packer /absolute/current-G3-complete-slot-packer \
  --packer-report-sha256 PACKER_REPORT_SHA256 \
  --output /absolute/new-word64-classic-bridge
```

The actual `consumer.classic.bin` begins at classic entry zero, with parameters
`pointer, u64, pointer, u64, pointer, u64`. `bridge.json` records the original
target ABI and both complete compilation origins. A consuming harness must
call `word64_slot_bridge_admission.admit_bridge` with the explicit report
digests; reading `bridge.json` or hashing the binary alone is insufficient.
Admission repeats the original physical output reconciliation and preserves
the target's complete word64 object and predecessor lineage.

The measured native outcome remains separate from cold qualification, target
behavior, ordinary/default selection and full MCP service execution. Complete
word-load/store native behavior and service integration are subsequent gates.
