# HIA discovery: old failed identity and a new independent observation

The exact default discovery request `{"section":"manifest","max_bytes":8192}` returned its original x230 operation `1a1be0a6eb4-138b0-7f7`. That operation remains **failed / exit 127**, with its original ENOENT launch error and empty stdout/stderr. Its original timestamp is retained. This archive does not turn the old failure into success.

Current read-only inspection found that the configured interpreter and both retained source directories now exist. The current shared controller still selects the old worker/backend/catalog profile. Personal absolute paths and unrelated configuration values are omitted; exact configuration and binary hashes are retained in SUMMARY.json.

An intentionally separate, authorized read-only discovery request used `{"section":"manifest","max_bytes":6144}`. Its initial tool response was **accepted**, with request `hia_1392fe7bfa92111b481dfa1048329fe6f94bded002d56a54ff26efdf178725f4` and new original job `1a26f826a39-10ced-13a8a`. Observing that exact job found **succeeded / exit 0 / output_complete**, 1,525 bytes of original stdout and a **completed** worker report containing the issued manifest. No subsequent HIA call was needed to restart or replay it.

Both requests bind profile `697defc1481eceb601c23d14c7f15013dbb2b94fe1cc1a3de75eb44f572ac28d` and catalog `61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8`. Independent canonicalization reproduces both exact request digests. The only request-argument difference is the bounded discovery page size; no host, executable, authority, selector or permission was changed.

## Why the old operation remains old

The source labelled by the installed controller release, [hia_provider.rs at 09464736](https://github.com/TrillionniumFoundation/hepta-runtime/blob/09464736e815940ee4c5bf91d36f6c84a3faee2c/src/mcp/hia_provider.rs), derives read-only ownership from the complete request digest, including the installed profile. It first observes an existing binding and uses the native no-relaunch path only when no original exists. Mutations retain their separate tool/request-key ownership; changing profile or payload must not grant a second mutation owner.

These rules explain why retrying the same 8192-byte request keeps the old operation. Repairing an interpreter path does not erase that operation's identity. The new request is a distinct observation, not recovery of the historical failed one. The source explanation and matching digest calculation do not constitute a reproducible-build attestation for the deployed binary.

## Scope and disposition

Current limited discovery under the existing profile is observed to work. This does not qualify every manifest argument, every profile, emit/adopt, or the complete MCP surface. The newer 7e/119f capability rollout remains a separate deployment item. No production replacement, configuration edit, cache reset, permission change, worker restart, old identity rebinding or private business replay was performed or is required to preserve this diagnosis.

The evidence includes both original request bytes, the new initial tool response, its exact worker stdout and its authoritative terminal status. The old status is summarized with its personal executable path redacted and a canonical unredacted-status hash retained. Historical failure and current independent success are deliberately kept separate.
