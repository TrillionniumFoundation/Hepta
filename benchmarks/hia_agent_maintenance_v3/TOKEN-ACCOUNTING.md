# Original Codex usage and the unchanged task allowance

The draft study counts `input_tokens + output_tokens` against the original
32,768-token allowance. It retains all five counters from the original complete
Codex 0.159.2 JSONL usage event. Cached input, cache writes and reasoning output
are detail counters already included in their input or output totals. They are
not additional tokens, and cache hits are not deducted from the task allowance.
This total is not a price or CPU-cost estimate.

The source-bound pure helper `model_usage_tokens` in
`tools/hia_maintenance_judge.py` supplies the same calculation to the maintenance
provider parser, live phase ledger, independent judge and cost aggregation.
It requires the exact five original nonnegative integer counters. Each input
detail must fit within input and reasoning must fit within output; the helper
does not assume that input detail categories are mutually exclusive. Missing,
malformed or still unsettled provider usage does not become a zero-cost turn.
An unsettled provider process prevents another turn even if an original usage
prefix has already been observed.

An attempted turn with all five counters equal to zero also remains unknown.
In this exact Codex version the Responses usage field is optional, and the
JSONL event processor emits `Usage::default()` when it has no original usage
update. Those five zero counters cannot distinguish missing upstream usage
from a real zero count. The maintenance parser retains the counters and raw
stream, records no known token charge, and prevents another proposal. This
does not alter the pure arithmetic helper's zero result or the known zero
model cost of an inventory with no attempted provider turns.

## Exact upstream source

All references are to the public `openai/codex` `rust-v0.159.2` source. The
complete retrieved UTF-8 contents were hashed; these are source observations,
not a claim that a native CLI binary was rebuilt from those files.

| File | Git blob | SHA-256 |
| --- | --- | --- |
| [exec_events.rs](https://github.com/openai/codex/blob/rust-v0.159.2/codex-rs/exec/src/exec_events.rs) | `06565c097b28d3bf2ad592943cc30c776b45e236` | `dafa872d7e86a099e56e28a329dcb9c03db90ed768c3b88cca8c91d46dc1d0e5` |
| [event_processor_with_jsonl_output.rs](https://github.com/openai/codex/blob/rust-v0.159.2/codex-rs/exec/src/event_processor_with_jsonl_output.rs) | `73e0c9d911c82aae67c44e6b1a4ce54c7092b6be` | `bc296541b385f9b4ca2c28cc638e25a8d6b1332b2cd67f5a03eaa97a3d612b19` |
| [responses.rs](https://github.com/openai/codex/blob/rust-v0.159.2/codex-rs/codex-api/src/sse/responses.rs) | `c01b13f1fe63d5065babac0d96cf1d74e4a4dbb4` | `6c7b6e9d121c03658954b759d5febf71667f673a9647bcd41f674fa7ecd63f65` |

`ResponseCompletedUsage` maps the total input and output fields directly and
separately copies their detail fields. `usage_from_last_total` then copies all
five fields directly into the JSONL `Usage` object. The upstream Responses
control has input 100, cached input 40, cache writes 60, output 10 and reasoning
5, with a total of 110. The previous draft formula incorrectly counted 175.

## Correction before study freeze

The original four focused accounting controls failed on the previous draft,
including the 175-versus-110 discrepancy and an inflated total at the exact
32,768 boundary. Those failing source and output records are retained. The
corrected provider and judge satisfy the same controls. The phase ledger also
rejects a reported charge that disagrees with the complete original counters.

The work limit remains 180 seconds, the token limit remains 32,768, and the
three-turn, three-candidate and native allowances are unchanged. No private
maintenance tasks or real model turns had been run under the draft. Historical
protocols, original receipts and prior failures are preserved. This accounting
correction establishes neither provider availability nor a completed study.
