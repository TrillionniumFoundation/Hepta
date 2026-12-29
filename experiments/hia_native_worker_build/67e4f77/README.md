# Eleven native Worker builders

The clean input was Hepta `67e4f7714b5761a7d63ad91ecd181858b5827835`. Run the parent [procedure](../README.md) with CPython 3.12.14, SQLite 3.53.1, Z3 4.15.4 and Clang 21 on x86-64 Linux. Both interpreter settings used the same environment. The eleven cold checks finished in 127.656 seconds under the original 180-second limit.

| Observation | Result |
|---|---|
| Selected construction | 119 sealed commands, 25 matching products in eleven profiles |
| Invalid builds | 451 refused including 221 before any child started. 1,949 total starts across controls |
| Command boundaries | 191 cases across twelve roles. Exit codes 0, 2, 3 and 64 occurred 47, 120, 12 and 12 times |
| Installed consumer | Twelve selections, nine refusals and a separate refusal on source drift |
| Test identity | 372 distinct original tests, 199 selected replays, 42 additional runs with the matching ledger and lease transition |

Run `python3 -IB experiments/hia_native_worker_build/verify_runs.py` from a checkout containing this record. It verifies the archived report digests, checks the expected products against the parent inventory and reconciles the individual consumer groups. Raw test logs and machine-specific operator files stay private. Recomputing the test ID digests requires a fresh run. Authorization and publication still use the host. This run did not activate a production Worker.
