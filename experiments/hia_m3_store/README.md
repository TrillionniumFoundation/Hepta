# Private M3 to release, journal and managed lease recovery

Starting with the executable compiler rebuilt by the [installed Agent](../hia_m3_agent/README.md), three separate runs rebuilt the service, controller and Store. The first used [67e4f77](../hia_m3_agent/67e4f77.json). The [same input](67e4f77/trace.json) ran again through the complete driver. A [second revision](5765a0b/trace.json) used its own installed compiler and independently qualified cold report.

| Check per run | Observed |
|---|---|
| Cold compiler | Same executable seed before and after reconstruction, same flat image in all three generations |
| Service | 11,803,057 bytes each for flat and executable packages with different SHA-256 values |
| Controller, Store and compatibility packages | 7,040,461, 6,006,711 and 6,206,186 bytes respectively. Each repack matched byte for byte |
| Install, compatibility and codec traces | 1,396 local and 4,290 host exec attempts. No connect or execveat calls were observed in those three builds |
| Agent | Three original tests, 1,924 statement operations and 4,963 sends using the native codec. Eleven additional controls. The codec also refused 98 invalid digest inputs |
| Current v4 selection | 328 runtime files. The request, report, JSON wire and publication products matched. The same selected builder was used for each member within a run |
| Worker | Six SQLite and ten Store processes. Exit 93 after a file effect preceded two UNKNOWN responses and one CONFLICT. Only rejection accounting advanced |
| Managed owner | 15 accepted vectors, 564 refusals and five rollback checks. Three crash windows and three six-process acquisition races. A pending native call stayed fenced. Each race produced one durable acquisition |
| Owner instrumentation | 23 opens, 1,448 statements, 3,143 sends and all nine HIA guard operations |

The constructor substitution, checks and transport still depend on a private Python host. The standalone Agent uses native codec framing. The v4 Worker uses host framing and does not authorize a Store switch. The managed fixture is a separate owner test. Successful execution here does not authorize a production selection, remote invocation or whole-toolchain self-hosting.

## Reproduction and limits

Use GNU/Linux x86-64 with strace and GNU utilities. The replay interpreter was CPython 3.14.4 with SQLite 3.46.1, jsonschema and Z3 4.15.4. An earlier interpreter lacked the required file-seal constant. It was excluded and the affected workloads were repeated. An attempt to substitute the current checkout for the compatibility inputs failed the original source inventory. The pinned legacy checkout supplies its own transport, publisher and other release sources. The native v4 bundle uses the current source tree independently. The runner checks both clean repositories before and after.

Select the full revision from the Agent report. Set CURRENT to that checkout, LEGACY to a clean checkout of `27549d17f7603646caacb91298291e1c3ff8c7e7`, and M3 to its matching private installation root containing chain and rebuilt. The public projections alone cannot recreate private state. OUT must be a fresh path outside both source trees. Run from this evidence directory.

```bash
bash run.sh "$CURRENT" "$LEGACY" "$M3" "$REVISION" "$OUT"
python3 -IB audit.py "$OUT/results" "${REVISION:0:7}"
```

The first record is stored here. The two driver replays retain changed records in the subdirectories named for each revision. Identical projections share files with the first record. The checker verifies their independent trace commitments. Lease IDs are replaced by within-run labels only after verifying equality and uniqueness. Process IDs are omitted. Trace digests and private output paths are specific to each run. Use `python3 -IB audit.py` to recheck all three published records.
