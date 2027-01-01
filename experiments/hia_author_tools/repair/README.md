# Held-out HIA source repair trials

Ten fresh Codex agent sessions attempted 28 synthetic HIA programs in paired arms. Each participant saw a given program once. The control received the original v1 checker diagnostic. The treatment also received the optional source projection. Both arms used the same inherited agent model and reasoning settings, without an override. The collaboration service did not expose a model build ID, billed tokens or inference cost.

| Frozen cohort | Cases per arm | First edits correct, control / treatment | Source queries, control / treatment | Median diagnostic plus source bytes, control / treatment | Median paired byte savings in each four-case half |
|---|---:|---:|---:|---:|---:|
| Full source in the prompt, structured projection | 12 | 12 / 12 | 0 / 0 | 1,572 / 2,042 | — |
| Source available on demand, structured projection | 8 | 8 / 8 | 15 / 8 | 847 / 926 | −116, −248.5 |
| New on-demand sources, compact projection | 8 | 8 / 8 | 15 / 8 | 816.5 / 591.5 | +229, +42 |

Each cohort used new modules and fresh participants. The first cohort supplied complete line-numbered sources and allowed one edit per program. It measured identical first-edit results, with more input bytes for the projection. The second cohort exposed a full-source read, arbitrary line ranges and literal search at an equal eight-query budget per program. The full JSON projection repeated the diagnostic the participant had already received. It reduced source queries, but missed the prespecified median-byte criterion in both independent halves.

The final cohort was frozen after the first two results and before producing its compact-format packets. It tested the additive compact display on eight new 177–185-line, 22-function modules in four fresh sessions, with unchanged access and budgets. Control and treatment charged 5,880 and 4,925 visible bytes in total. Both halves had positive median paired byte savings and full first-edit correctness. Three of the eight individual tasks consumed more bytes with compact hints. These measurements concern source retrieval for this exercise. All tasks had single-line faults, a participant completed four or twelve tasks, and no production distribution or billing model was sampled.

All 56 returned edits recovered the exact intended canonical Core. Reference execution also checked 4,120 export/input observations across the paired edits. The fixed one-attempt design measured no retry cycles because every edit succeeded.

## Replay

The separate [visible token counts](visible_tokens.json) use the published `o200k_base` encoding on each diagnostic and source-read response. Median counts per task for control and treatment were 525.5 / 699.5 with full source, 269 / 322.5 with the full JSON and on-demand reads, and 269.5 / 214.5 in the compact confirmation. These are descriptive counts of visible text. The preregistered decision used bytes, and provider-side usage was unavailable. To reproduce the counts with the optional `tiktoken` package:

```sh
python experiments/hia_author_tools/repair/replay.py --export-visible /tmp/hia-visible
python experiments/hia_author_tools/repair/count_visible_tokens.py /tmp/hia-visible/segments.jsonl
```

Run from the repository root with its normal Python environment.

```sh
python -B experiments/hia_author_tools/repair/replay.py --export-visible /tmp/hia-repair-visible
```

The three compressed protocol files contain the original frozen assignments, instructions, source modules and independent VM targets. The replay binds their decompressed SHA-256 identities. The observations contain the literal returned edits, initial packet identities, original projections and each source request with its output length and SHA-256. The script reconstructs the exact recorded task packets and source reads. The current checker must still reject each original input with the recorded code, message and phase, and bind that refusal to the same source bytes. Any recorded non-null line remains exact. Current diagnostics additionally carry source spans; those new fields do not replace the four-field v1 diagnostic that the historical participant actually received. The current advisory location ranges and source identity must still equal the recorded projection. Each recorded edit is then reapplied with the current checker and reference VM, and the original packet and accounting hashes are checked. The protocols, observations and measurements remain unchanged. It does not contact a provider or rerun a learner.

The optional export writes a UTF-8 JSONL file named `segments.jsonl`. Each record identifies the cohort, subject portfolio, task and arm. The preregistered byte cost is the UTF-8 length of `diagnostic` plus all `source_outputs`; the shared user contract, tool instructions, protocol framing, repeated context and hidden reasoning fall outside that count. In the full-source cohort the supplied listing is recorded as one output segment with zero source queries. In the on-demand cohorts each source result corresponds to one logged query, even when a subject requested several independent queries in one orchestration call. These are domain-source queries rather than model round trips. Time stamps, packet hashes and optional public-text tokenization permit further auditing without inferring provider usage.
