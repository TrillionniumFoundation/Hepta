# Offline review of a retained Pair8 Worker handoff

Use an isolated Python 3.11+ environment with Z3 4.15.4. Run against the **original private output directory** of the Runtime Pair8 MCP qualifier. Keep this directory private. It contains process identifiers, machine-specific paths, SSH configuration observations and Worker records.

```sh
python -IB check.py "$OUT" > "$PUBLIC"
python -IB test_check.py --retained "$OUT"
```

Select a new path outside the input directory for `PUBLIC`. Require both commands to succeed before sharing the summary. Without `--retained`, the tests run six local controls and skip the private-data regression. The private test first checks the original, then exercises 29 in-memory changes. No mutation is written to disk.

The default pins select the following observation.

| Input | Digest or commit |
| --- | --- |
| Hepta | `93bea8ccc50e7114404e6299920811e754cd39bd` |
| Runtime | `307a80fbe5daf7090cdd1d656255973f863c90c6` |
| Runtime binary | `d3d4671813eb6bc9da45d1077089f1d80b931b1243984551d36781fc32eab325` |
| Private report | `b687ad73869a5d6787658aa533c76ddaaccfec6e389c7a005574381d9ad688d4` |

A repeat on this source pair can supply externally recorded `--report-sha256` and `--runtime-sha256`. The digests must come from a trusted acquisition record. Computing them solely from whatever is in an untrusted evidence directory cannot establish provenance.

The checker compares both stdio transcripts, every journal event and all fourteen original Worker processes, including stdin, commands, terminal nonces, durable log streams, replayed replies and complete process inventories. It reconstructs the path-bound artifact profile from the retained runtime configuration. It checks the SSH selection and cleanup records and compares the two exact issued Core snapshots and Worker proof against the local CLI inputs. The Worker did not build the ELF. The reader binds the object and final image to the reviewed eight-byte selection, checks both local proof reports and the saved query sidecars, and solves six independently pinned queries. It checks the six recorded mutation refusals without rerunning their original commands.

The public output retains digests, file and observation counts, measured time and bounded claims. Archive it alongside the checker and test file digests. Its inventory digest covers the files read by the checker. Keep the originals for independent audit. A failure exits nonzero with only checker line numbers. The software does not start SSH, execute the image, inspect a live machine, reestablish host identity, issue a deployment authorization or establish general compiler correctness.

## Observed run

All seven tests passed including the original private regression. The
[redacted result](receipt.json) covers 671 verified files, 146 journal
entries and the two sessions. All 14 original responses and terminal
identities matched their restart replays. The end-to-end driver took
50.378 seconds. These are the exact verification sources used.

| File | SHA-256 |
| --- | --- |
| check.py | `97edb16b9cd38c2d436b07a7823e3739afe88cfd4214d795b836a4af13476914` |
| test_check.py | `ca420eb1fe84c54bc02113319b7d44e5889e7e90e6bd352c2f4c0ea6fabbc85e` |
