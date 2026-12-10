# Current native MCP pending-state correction

The native status mapper must distinguish a verified live task from an
observation that cannot identify its original owner. The retained mapper could
report `accepted` after a missing-owner observation, a malformed response, or a
failed later transport read. The corrected mapper reports `unknown` with
`retry_action: observe_original` until a matching live owner or the existing
complete terminal proof resolves the operation.

The HIA change retains the original job, host and request identity. It never
resubmits the task. A later valid running observation may resolve an earlier
uncertain observation. The terminal path still requires its complete receipt,
page bytes, final observation, Worker report and response-schema admission.

The status author and source come from the reviewed correction in commit
`eb8c0bf3faafbe3f795f2c357563552377eddbfe`. The process change ports only the one
missing uncertainty flag into the current source, preserving its later
environment-profile binding. The current sealed runner implementation remains
unchanged. Older native products and their qualification flags are not imported.

## Actual component execution

`tools.qualify_hia_mcp_job_bridge_current` builds a fresh hosted B0 and executes
native B1, B2 and B3 from the current complete compiler source. Each native
generation is 646,696 bytes with SHA-256
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.
It then builds ten current native roles, two byte-pinned historical comparison
roles, and the native Worker prepare filter. The historical status assertion
must reproduce `accepted` and fail before the corrected controls are admitted.

The final observed run passed all 41 original status and Worker prepare tests,
with zero skips, in 7.925 seconds. The complete observer took 20.289 seconds and
checked 4,699 actual source inputs before and after execution, including the
new observer, test and fixed 685-byte missing-owner fixture.

| Current product | Bytes | SHA-256 |
| --- | ---: | --- |
| Status mapper | 197,126 | `5a9bf52e73171290ad61289d055899702f882ff401a6d7713d05b11d380223a6` |
| Process mapper | 144,130 | `e4013ee6daa04e6d1ef972b292b6d110fb94e9a8c0fc150922c14ee457f5ae87` |
| Worker prepare executable | 396,305 | `f06e77cc0afb83436a019bcc45254f35e860e5bd1f327f3494ad8435722aa475` |

The retained controls cover all thirteen lifecycle classifications, matching
and mismatched live owners, running and activating tasks, unknown launches,
malformed observations, stale acceptance after transport failure, complete
terminal resolution, and incomplete or changing terminal evidence. Their
external-operation acknowledgements are private fixture inputs; they do not
prove remote service durability.

```sh
python -B -m tools.qualify_hia_mcp_job_bridge_current --output /absolute/new/evidence
```

This is a current-source native component result. The complete native source
contract, cold release, installation and service activation must be rebuilt
and qualified after integrating these two changed HIA sources. Whole cold,
whole service and whole native delivery qualification remain false.
