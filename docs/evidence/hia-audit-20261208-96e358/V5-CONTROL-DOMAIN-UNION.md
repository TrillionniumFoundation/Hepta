# Private v5 test-domain comparison

Read-only analysis of complete existing logs and results; no tests were rerun.

| Domain | Unique method IDs | Scope |
| --- | ---: | --- |
| Original merged-source baseline | 173 | Existing 0afa tree result |
| Current private v5 merged-source | 180 | Complete original 8-block workflow |
| Current private v5 original native source block | 295 | Original 1,098-byte test block |

All 173 baseline IDs are included in the current 180. All seven corresponding original generator/test script hashes remain identical. The current run adds seven IDs. Both current domains ran exact private badafcbf5ded627093270d3db6a674e76df8c973, tree 9066107abda9c24d7692c366d7be6c3a5fbab9c6, with identical complete 9,324-file source manifests.

The two current domains have 18 shared IDs. **475 executions correspond to 457 distinct method IDs.** All actual statuses were OK; no skips or expected/unexpected failures were counted as passes.

V5-CONTROL-DOMAIN-UNION.json records the exact overlap and additions, complete input hashes and original script hashes. Method-ID inclusion is distinct from a claim that every method's full source bytes are unchanged. Later same-tree publication e8be82adc12824b0193fb544a5d74f2df086263f is not substituted for the commit actually executed. Complete native/F2 qualification is outside these results.
