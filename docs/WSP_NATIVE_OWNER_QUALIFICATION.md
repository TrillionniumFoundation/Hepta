# Original request owner: interrupted transaction recovery

The original request owner could mark a rolled-back operation completed after an asynchronous interruption while validating or persisting the response. A failure around COMMIT could also leave a transaction open or obscure the original failure.

The service now records an interrupted request before its finalization path. The existing store transaction owner handles COMMIT inside the protected block and rolls back only if SQLite still reports an open transaction. A lost acknowledgement after a successful COMMIT preserves the database's committed state. Replay observes the original request and does not reissue its business effect.

## Actual regression qualification

The same eight tests were executed on both the unmodified source at commit `0e494f6ef72109fd58cd4db07af5b072f92d1dfe` and the three-file patch, with all 480 required original Python and installation-resource files verified against their exact Git blob identities. The controls use actual SQLite databases and newly opened service instances. The business operation is a SQL probe.

| Source | Tests | Failure points | Skips | Child exit |
| --- | ---: | ---: | ---: | ---: |
| Original | 8 | 11 | 0 | 1 |
| Patched | 8 | 0 | 0 | 0 |

Interpreter: Python 3.12.16; SQLite 3.55.0; Linux x86-64. The original and patched child CPU times were 4.566282 and 5.348548 seconds. Both runs verified complete source identities before and after execution.

```text
python -S -B -m unittest -v tests.test_hia_agent_atomic_request_recovery
```

The controls cover interruption during response validation, after the terminal request UPDATE, before and after COMMIT, while materializing an error, ordinary domain refusal, and same-key success/conflict replay. They distinguish an uncommitted interrupted request from an actually committed request with a lost acknowledgement.

This qualification establishes the original reference request/SQLite recovery behavior. Native journal successor qualification, consumer execution, and full checkpoint transaction integration have separate execution gates. No model edit, Actor call, dynamic-programming solve or live activation was performed by these controls.

## Source identities

- `hepta/hia_agent_service.py`: SHA256 `667d39212038bf568122173c77acacc6e84b01dd4525fe574616f13aea5948cd`.
- `hepta/hia_agent_store.py`: SHA256 `e1094c85dd0cfadb66f4c742977c786df406e303f4853607ca327d0f2a32f51d`.
- `tests/test_hia_agent_atomic_request_recovery.py`: SHA256 `7379ab4d145451a04313764f2a91fe8f01d5a05f8516885f541149c4ba6fc00c`.

The baseline failure log is 13,699 bytes with SHA256 `5126613e482acdb6395557d2736028f839079d2fc6fd0abca901b7e04fb97a4a`; the patched log is 1,828 bytes with SHA256 `c9854324e692a2e6d6bc7b2b23b5d66046114d96fa0fa97835ccb2d872115317`.
