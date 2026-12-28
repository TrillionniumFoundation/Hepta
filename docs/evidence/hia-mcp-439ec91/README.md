# Rust MCP and HIA Worker qualification on 439ec91

All nine profiles passed through private OpenSSH daemons on one Linux x86-64 development host. The [matrix](matrix.json) binds Hepta `439ec91e217a13deec50d91043088c2dd1ffaeb1` and Rust Runtime `ea03612e3814a02c0121e68dab66cd26e2eca0d1`. The executable SHA-256 is `93e3a2b93181f7ecfbb97867c9b47abeca1bbce42bd510198e44e829a5a2bd95`. Both clean source trees remained unchanged. The private runs left the installed Worker and system SSH settings unchanged.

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

The [controls](controls.json) record a 14-step chain. Three cold generations reached the same fixed point in 129.7605 seconds against a 180-second bound. Checks covered the six production M0 files, owner images, compiler, four module objects, linked payload and unchanged source snapshots. All 175 native calls for the three generation transitions were reconciled. Controlled interruptions before M3, Core and JSON publication each produced a HOLD without a manifest. Separate uninterrupted installations passed.

The same report reader produced byte-identical summaries from the original files and the independently retained copy. The [mutation run](mutations.json) rejected seven changed fields per private report and successfully replayed all nine originals. Cleanup records confirm termination of all nine private daemons and removal of their temporary credentials.

The [journal replay](journal.json) paired 3,257 intents with responses across the nine profiles, including 1,735 tool requests, 71 consumer requests, 1,450 owner checks and one native slot conflict. It reconciled all 585 module calls against the original reports. For the other four profiles the report records the primary calls and the journals also cover follow-up and consumer requests. Five independent in-memory journal mutations per profile were refused, giving 45 journal controls in addition to the 63 report controls.

## Interrupted attempt

The [first run](first.json) reached the same cold fixed point in 75.397 seconds. It exhausted the per-user disk quota with error 122 while persisting the Core and JSON Worker receipts. Both exited with code 120 and the chain and two Worker report files were empty. Four separately completed profiles from this attempt accounted for 168 checks and 41 SSH sessions. All four are excluded above. The complete second run used fresh private directories with the original deadlines and SSH policy.

## Registered service

The [read-only endpoint](registered.json) exposed native helpers and selected the hosted Python compiler with no self-hosted compiler, delivery or execution profile. Six discovery sections and ten initial artifacts accounted for 17 pages and 497,747 bytes. The initial catalog read used eight pages. A [complete inventory](inventory.json) reused the original manifest and read all 32 resources, eight profile artifacts and the v8 opcode catalog using only issued references. The inventory covers 42 artifacts and 1,268,475 bytes across 55 pages, including seven pages for the catalog. These are overlapping reads. Each artifact matched its complete SHA-256.

An isolated service initialized twice from the measured checkout supplied 41 comparable artifacts. The service manifest itself includes issued references and is excluded from this comparison. Exactly 29 entries matched byte for byte. The [inventory](inventory.json) identifies 12 differing entries by field. Differences include compiler and validation implementation, permitted artifact roots and self-hosting source identity. Two entries also varied across new local stores in fields carrying issued references. Both remain counted among the differences.

The [contract check](contracts.json) rebuilt the registered assembly example with the local frontend and verified the canonical Core round trip. An undefined return and two invalid plans were refused. The registered service received no program submission, target execution or installation request. Its deployed revision remains unverified.

The separate [cross-host preflight controls](../../../tests/hia_cross_host_preflight_integration.py) passed all 24 local protocol tests. **A complete module lifecycle on two independent hosts remains unverified.** That qualification still requires the [reviewed controller and producer pair](../../HIA_CROSS_HOST_PREFLIGHT.md), their matching installations and genuine cross-host recovery.

## Replay

For a fresh qualification follow the [paired instructions](../hia-mcp-20261228/README.md#reproduction) at the two commits above. Use private owner-only roots, clean checkouts and Python 3.12 with pip, setuptools, wheel, jsonschema and z3-solver. The original report reader SHA-256 is `5d33ee264b89cdbb1986c69fe70ce6e0b88cb278d3e5d90eb9f519b7e2eccc43`.

From this directory verify the published aggregates and optionally match six M0 files and the Agent store against the checkout.

```bash
python3 -I -S -B check.py
python3 -I -S -B check.py --source "$HEPTA_439EC91"
```

The private archive contains 150 indexed files. Its index SHA-256 is `91b6177ac5d182641677eebef3e4c00fd2cd0d3710584bd57357a4a2558e3172`. Request bodies, issued handles, operation identifiers and local paths remain private. With that archive at `$T`, the original absolute source path at `$HEPTA_439EC91` and the absolute interpreter path at `$PY`, recheck the journals and discovery bytes as follows.

```bash
set -eu
set -o pipefail
( cd "$T" && sha256sum -c INDEX.sha256 )
"$PY" -I -B journal.py "$T/current-ssh" | cmp - journal.json
"$PY" -I -B contracts.py "$HEPTA_439EC91" "$T/registered" | cmp - contracts.json
env -i PATH=/usr/bin:/bin LANG=C.UTF-8 "$PY" -I -B inventory.py \
  "$HEPTA_439EC91" "$T/resources.zlib" | cmp - inventory.json
```
