# Interrupted sparse call-graph timing campaign — no performance verdict

This note is additive to exact #2036 (head 1d2af140e534079628bfda5a570943f0d8120bed, tree 08262d0f5a4e3e028d16ca72b317e46100b84b52). #2036's completed, independently archived native correctness result remains unchanged. No source, default, runtime authority, or current cold gate is changed.

The frozen preregistration SHA-256 observed before timing was `4073b9fa29ade7590dfdbbc9c1e4edabb0f3935997aad1c1663e9edb234f442a`. Its four separate classic/keyword × primary/held-out campaigns had 40 exact-original inputs each, 8 counterbalanced arms (ABBA+BAAB), original 180+3 owner, original compile/invoke limits, and a predeclared >=1 s wall saving in every pair plus geometric CPU/wall <=.95 in every independent scope. No criteria were changed after starting.

Only tool-observed terminal summaries remain available. These are **not** reconstructed original owner receipts, raw manifests, measured timing reports, or evidence of any speed threshold:

| Scope | Observed tool returncode | Cleanup complete | ECHILD observed | Cleanup started monotonic ns |
| --- | ---: | --- | --- | ---: |
| Full-buffer preflight | 0 | true | true | 23838910721866 |
| Classic primary | 0 | true | true | 23900652710663 |
| Classic held-out | 0 | true | true | 23951261057825 |
| Keyword primary | 0 | true | true | 24011968564757 |
| Keyword held-out | unknown | unknown | unknown | unavailable |

The fourth campaign began but the execution transport disconnected before its terminal receipt was read. Reconnection showed the same Dot's managed environment had been reprovisioned/rolled back: the previous temporary directory and persistent raw archive directory were missing. The exact measured reports, complete raw files, frozen preregistration document, and archive indexes are not recoverable from the tool summaries. We do not infer their contents, recreate missing evidence, claim the fourth process completed, pool incomplete observations, or rerun unchanged timing to replace the interruption.

**Disposition:** no numerical timing verdict, no adoption, original baseline retained. #2036 remains correctness-only. Current matching-source qualification and full keyword acceptance remain unclosed; the absence of timing evidence is not a measured performance failure or success.
