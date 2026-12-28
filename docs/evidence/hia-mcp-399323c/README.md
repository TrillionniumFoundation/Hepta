# Rust MCP and HIA Worker qualification on 399323c

Nine private OpenSSH profiles passed on one Linux x86-64 development host. The [matrix](matrix.json) pairs Hepta `399323c908b81c55857b08ed94bba332d7121a73` with Runtime `ea03612e3814a02c0121e68dab66cd26e2eca0d1`. The Runtime executable has SHA-256 `93e3a2b93181f7ecfbb97867c9b47abeca1bbce42bd510198e44e829a5a2bd95`. This qualification used an explicit source pair and left the deployed Worker profile unchanged.

## Results

The 14-step local chain passed. All three cold generations agreed in 86.163 seconds against the 180-second gate. The [controls](controls.json) bind the six original M0 sources, four owner images, compiler, linked payload, four object files and unchanged source snapshots. The generation run reconciled 175 native calls for three transitions. Controlled interruption prior to M3, Core and JSON publication left each attempted installation on HOLD without a manifest. Each uninterrupted publication passed separately.

| Profile | Checks | SSH sessions | Module calls | Original jobs | Fresh jobs |
|---|---:|---:|---:|---:|---:|
| Default, keyed discovery and Assembly v2 | 16 | 4 | — | — | — |
| Native slots, scalar execution and leases | 44 | 11 | — | — | — |
| Typed workspace | 18 | 6 | — | — | — |
| Hosted ARM64 objects, proofs and owners | 90 | 20 | — | — | — |
| M0 | 19 | 3 | 106 | 67 | 29 |
| M0 and native Core | 23 | 3 | 109 | 69 | 30 |
| M3 | 21 | 3 | 106 | 67 | 29 |
| M3 and native Core | 26 | 3 | 109 | 69 | 30 |
| M3, native JSON and Core | 30 | 3 | 155 | 90 | 32 |
| **Total** | **287** | **56** | **585** | **362** | **150** |

All 512 module jobs had distinct identities and confirmed terminal publications. Restarts recovered the original owners. The fresh Worker compared the retained receipt and build bytes. Each of the five module profiles reproduced the 7,496-byte word object and the 629,272-byte complete compiler object. These tests never invoked either generated object or any ARM target.

The initial ARM64 proof wheel failed because its isolated Python had no pip. The original HOLD and cleanup digests remain in the controls. Two preparatory Typed suites hit the same packaging dependency. Clean, separate source copies and an existing Python environment with pip, setuptools and wheel passed all three installed tests and all five agent tests. A fresh ARM64 run passed all 90 checks. No authorization rules, timeouts or source pins were relaxed.

The [mutation run](mutations.json) changed seven fields in each of nine private reports, one field per isolated copy. All 63 changes were rejected. All original reports passed again with unchanged hashes. Every accepted profile recorded clean shutdown and private credential removal.

## Scope and remaining two-host requirement

The public [Runtime CI](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52241440749), [hygiene](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52241440804) and [documentary provenance](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52241440819) workflows for this Runtime push all passed. The exact-head CI job passed its release and integration steps.

The same-revision [cross-host preflight integration](../../../tests/hia_cross_host_preflight_integration.py) separately passed all 24 local protocol controls with no skips. The retained report SHA-256 is `f1c5e88902340a45983eb88638b47df537a139fa7a5b7d5c7c356d2767416baf`. Those controls use local subprocesses and committed protocol fixtures.

**Independent controller and Worker machines remain unverified.** The existing-dev SSH fixture checks the same boot, user, interpreter and original inode. The available registered Worker profile selects native helpers without this module installation. A dedicated development controller configuration and reviewed whole-server contract matching the remote producer and Worker namespace were unavailable for the [two-role capture and join](../../HIA_CROSS_HOST_PREFLIGHT.md). That separate preflight alone would still leave the restart and execution qualification to demonstrate on two machines. No installed SSH settings were changed.

## Reproduction

Use the [paired instructions](../hia-mcp-20261228/README.md#reproduction) with the two commits above and fresh private output roots. Use a Python 3.12 environment containing pip, wheel, setuptools, jsonschema and z3-solver for all packaging stages. Bind every module run to the original unchanged chain checkout. The [report reader](../../../tools/summarize_hia_mcp_matrix.py) digest is `5d33ee264b89cdbb1986c69fe70ce6e0b88cb278d3e5d90eb9f519b7e2eccc43`.

Run the published digest and count checks from this directory. The second command additionally checks the original production files in a separate checkout of the measured revision.

```bash
python3 -I -B check.py
python3 -I -B check.py --source "$HEPTA_399323C"
```

The private archive contains 134 files including the original reports, cleanup records, raw call streams, source pins, emitted objects, the interrupted installation receipts and the replay and mutation scripts. Its verified SHA-256 index digest is `9a51a70deedb2c833fe0d2ea2316240d8692563f4ee89aea75cc50874241906d`. Private rows and operation identities stay with the development run. Fresh runs have their own report hashes and operation identifiers.
