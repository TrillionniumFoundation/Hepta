# Exact D4 cold-failure diagnostics

This evidence-only branch preserves read-only analysis of four original failed GitHub cold campaigns at source `93f1ad5bf6562147d1731af0567cad47cd9a2484` / tree `44300190045d3ba35f7864e825951018c00e063e`. It changes no producer, deadline, source manifest, phase plan, native root, or acceptance condition.

## Retained failure

All four original coordinator calls ended with exit 74 after their inner owned cold process reached the unchanged 180-second deadline. The inner work times were 180.003512425, 180.001909961, 180.000847033, and 180.009804331 seconds. Cleanup completed within the unchanged 3-second deadline, with no remaining children. The first three campaigns retained 31 complete nonempty phase archives (342879 nodes); the fourth retained 29 (297518 nodes). A complete archive's bytes and members were independently checked against the original phase files; that structural observation does not substitute for a producer's successful sealing receipt.

The original plan remains 60 phases and 479882 nodes. No partial phase, successful earlier source generation, older ce9 qualification, or diagnostic parser output is claimed as a current full-cold qualification.

## Contents

- `D4-cold-readonly-diagnostics-v4.zip`: 523979 bytes, SHA-256 `c1bff871b198e3d35ff9e4fe364a73c211f7831c676ddfb486c3d178b817d3fe`. Includes per-phase diagnostic reports, top timing summaries, corrected parser, original archive crosschecks, phase matrix, and actual image-to-role hashes.
- `index.json`: exact four original ZIP hashes, report hashes, counts, timing scope, and supporting readback hashes.
- `journal_diagnostic.py`: bounded, read-only AZ01/AZ02/AZ03 and logical-record diagnostic parser. Its 7 positive and 9 negative synthetic controls passed on the actual Mac Python runtime; these are parser controls, not cold qualification.

The full original ZIPs and per-run decoded records remain at the physical paths recorded in the index and bundle. They were not copied again into this branch.

## Interpretation and field correction

Owned-process elapsed observations include process management and may overlap across parallel workers. Their sum is neither campaign wall time nor CPU time; subtracting it from 180 seconds would be invalid.

For mode-0 HIASBR01, the actual wire fields are signed exit code (word 1), stop reason (word 2), raw wait status (word 3), output complete (word 12), output durable (word 13), elapsed nanoseconds (word 14), and child reaped (word 15). Earlier diagnostic versions mislabeled words 1–3. Version 4 corrects their names, adds nonzero-exit and signal controls, and preserves every raw receipt hash and every elapsed value. Old reports remain retained; the bundle contains corrected reports.

A complete logical prefix is not a complete phase. In final1's partially retained original-cli run, the full embedded receipt proves that the target exited successfully in 589860626 ns, while its output record was only partly journaled when the owner deadline ended. That is one concrete tail observation, not proof that journaling explains the entire campaign runtime.

Other machines and later campaign results must be recorded independently with their exact source, toolchain, reports, and budgets. This branch deliberately provides no successful current cold receipt and is not a release artifact.
