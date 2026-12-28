# Offline review of Pair8 operator packages

Use the original private output directories from the Runtime Pair8 qualifier with `--operator-package` selected. The checker reads the files in place and never opens an SSH connection. Use Python 3.11 or later with Z3 4.15.4. Keep both directories and all raw process records private.

| Selected input | Commit or SHA-256 |
| --- | --- |
| Hepta | `221e5f3717945c52a911c1997aaa79b3f1468fb1` |
| Runtime | `130cd818f28e2740d9ac8933b4b07e1f5f096b88` |
| Runtime binary | `d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325` |
| First private report | `9cb0b911e9d781c24cee08b7b564ac8e0aeac24e6a05b6d9458ea5ae29611e8e` |
| Second private report | `4f2cdf26c41752f260b67f67ea8a7ee3cdc563afa332ef1d8ecd31ee4ed62554` |
| Canonical package | `093d1c62da1dff5ded234006a5934164b2b759966bfd6177e6cf62c936a85e02` |
| Changed proof with a valid new digest | `b3653002b831715611d6e3dacd87f8dabf8e5e673119b126ba4bef3233ceabaa` |

Run from this directory. Supply new output paths outside both evidence directories. Use the report digests from a trusted acquisition record. A digest calculated solely from untrusted evidence cannot establish provenance.

```sh
set -e
SECOND_SHA=4f2cdf26c41752f260b67f67ea8a7ee3cdc563afa332ef1d8ecd31ee4ed62554
python -IB check_operator.py "$OUT1" > "$PUBLIC1"
python -IB test_check_operator.py --retained "$OUT1"
python -IB check_operator.py "$OUT2" --report-sha256 "$SECOND_SHA" > "$PUBLIC2"
python -IB test_check_operator.py --retained "$OUT2" --report-sha256 "$SECOND_SHA"
```

Both runs must pass independently. The first stage binds fourteen original Worker operations, their replayed responses and exact Core snapshots to a local ELF build, a supplied-byte review and six saved solver queries. The checker re-solves the six pinned queries and binds them to the 37,555-byte package, its four embedded subjects and the issued local operator receipt.

A second private loopback uses the ordinary Worker to store and read the package as opaque bytes. Four Worker owners cover discovery, the manifest read, upload and readback. Two distinct operator processes run the supplied-package verifier on the exact readback and on a package whose final solver result was changed to `sat`. The changed package uses its own correct outer digest. The expected outcomes are a verified exit 0 and a specific fresh-proof refusal with exit 2. The checker reconciles both process requests, owners, streams, terminal records and replay identities. It also checks both fixtures' policy captures and cleanup records.

The retained test overlays 28 changes in memory per run, including eleven reports with recomputed input digests. Without `--retained`, it runs three inert controls. The historical handoff remains available through [check.py](check.py) with its original defaults.

The summary authenticates consistency with selected originals. It grants no image execution, deployment or release authority. The Worker makes no package verification claim. The checker does not inspect current host state, run an image or generalize the observations beyond this pair, target and profile.

## Recorded comparison

| Private evidence | First directory | Second directory |
| --- | ---: | ---: |
| [Receipt 1](ssh-operator-1.json) and [receipt 2](ssh-operator-2.json), elapsed seconds | 83.691 | 74.960 |
| Files checked | 1,078 | 1,084 |
| Worker responses matched after restart | 18 | 18 |
| Distinct terminal records matched, including two explicit verification processes | 20 | 20 |
| In-memory changes rejected | 28 | 28 |

The first review stopped when the checker tried to pair six process records with four Worker terminals in phase two. The checker now matches the four Worker terminals to the four corresponding requests. It checks the other two process records independently against the verification requests and terminal data. Both original directories passed without a new acquisition. The earlier private run of the original profile also passed all seven compatibility tests including its retained controls.
