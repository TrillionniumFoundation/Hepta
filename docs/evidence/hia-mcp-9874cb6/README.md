# Rust MCP and HIA Worker qualification on 9874cb6

All nine profiles passed through a private OpenSSH daemon on one Linux x86-64 development host. The [matrix](matrix.json) binds Hepta `9874cb6a039f133e9d097cf693174d933ec14c7b` and Rust Runtime `ea03612e3814a02c0121e68dab66cd26e2eca0d1`. The executable SHA-256 is `93e3a2b93181f7ecfbb97867c9b47abeca1bbce42bd510198e44e829a5a2bd95`. Both clean source trees remained unchanged. The private runs left the installed Worker and system SSH settings unchanged.

## Acceptance results

| Profile | Checks | SSH sessions | Module calls | Original jobs | Fresh jobs |
|---|---:|---:|---:|---:|---:|
| Default with keyed discovery and Assembly v2 | 16 | 4 | — | — | — |
| Native slots, scalar execution and leases | 44 | 11 | — | — | — |
| Typed workspace | 18 | 6 | — | — | — |
| ARM64 objects, proofs and owners | 90 | 20 | — | — | — |
| M0 | 19 | 3 | 106 | 67 | 29 |
| M0 with native Core | 23 | 3 | 109 | 69 | 30 |
| M3 | 21 | 3 | 106 | 67 | 29 |
| M3 with native Core | 26 | 3 | 109 | 69 | 30 |
| M3 with native JSON and Core | 30 | 3 | 155 | 90 | 32 |
| **Total** | **287** | **56** | **585** | **362** | **150** |

All 512 module jobs had distinct identifiers and published successful terminal results. After controller restart the original owner, Worker receipt and response matched. A fresh Worker also reproduced the retained build bytes. The five module profiles emitted identical word and complete compiler objects of 7,496 and 629,272 bytes. The tests left those objects unexecuted. Separate scalar execution tests covered all 256 input bytes, slot adoption, leases, rollback and replay. ARM64 scenarios checked object production on the host without running a target device.

The [controls](controls.json) record a 14-step chain. Three cold generations reached the same fixed point in 71.442 seconds against a 180-second bound. Checks covered the six production M0 files, owner images, compiler, four module objects, linked payload and unchanged source snapshots. All 175 native calls for the three generation transitions were reconciled. Controlled interruptions before M3, Core and JSON publication each produced a HOLD without a manifest. Separate uninterrupted installations passed.

The same report reader produced byte-identical summaries from the original files and the independently retained copy. The [mutation run](mutations.json) rejected seven changed fields per private report and successfully replayed all nine originals. Cleanup records confirm termination of all nine private daemons and removal of their temporary credentials.

## Earlier attempts

These attempts are excluded from the acceptance totals. Each subsequent attempt used a fresh output directory and preserved the original deadlines and SSH checks.

* The [shared parent attempts](holds.json) stopped at authentication before opening a session. The new private root was under the owner's runtime directory.
* The [policy checks](probe-holds.json) stopped three attempts on empty effective-policy output despite exit zero. The preceding 261 execution, 209 Typed and 421 ARM64 rechecks were identical to their respective baselines. The cause of the empty responses remains unconfirmed. Each HOLD retained its separate report and cleanup digest.
* In the [local M0 attempt](native-timeout.json) one native process exceeded its deadline and the observer confirmed cleanup. A fresh M0 and M0 Core preparation in the private runtime directory passed with the same source, manifest selection rules and deadlines.

## Scope and replay

The 24 local [cross-host preflight controls](../../../tests/hia_cross_host_preflight_integration.py) passed separately. The retained report SHA-256 is `777807c4df4a39281fe7cc0ea1fb80409f5ff4dcc6881d122e728cfb21a9dfc5`. These exercise local subprocesses and protocol fixtures. **Controller and Worker on independent machines remain unverified.** The registered development endpoint enables native helpers without the required self-hosted module installation. A separate reviewed controller and producer pair is still needed for [two-role capture and join](../../HIA_CROSS_HOST_PREFLIGHT.md), followed by actual restart and execution on both machines.

For a fresh qualification follow the [paired instructions](../hia-mcp-20261228/README.md#reproduction) using the two commits above. Use private owner-only roots, a clean source checkout and Python 3.12 with pip, setuptools, wheel, jsonschema and z3-solver for the packaging tests. The original report reader has SHA-256 `5d33ee264b89cdbb1986c69fe70ce6e0b88cb278d3e5d90eb9f519b7e2eccc43`.

From this directory verify the aggregate receipts and optionally check the six M0 sources and Agent store against the measured revision.

```bash
python3 -I -S -B check.py
python3 -I -S -B check.py --source "$HEPTA_9874CB6"
```

The private archive indexes 138 retained files, including the call streams, cleanup records, source files, emitted objects, installation reports and replay scripts. Its verified index digest is `791c084b55a1200998c34a6f931f36b32d496295082cb89db861f494320ffb5b`. Operation identifiers remain in the private records.
