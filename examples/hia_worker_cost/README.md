# Local M3 Worker source-check costs

These probes measure two Python API operations on an admitted Linux x86-64
development installation. They never start a Worker journal or publish an
artifact. A fresh end-to-end run with the existing 45-second deadline is still
required to qualify the Worker.

## Observations

The Worker, service, generation producers and snapshot reader named in
`evidence.json` have identical source hashes on 11ce24d, d458514 and
1d4bfca. The local supervisor recorded a timeout for JSON Worker 037 on the
first two revisions and Core Worker 035 on the third. The owner event spans
measure the interval from `qualification_started` to the last
`owned_child_reaped`. They include reaping and do not measure CPU time or
the exact point of delay. The JSON 037 outcome on 1d4bfca was outside this
sample. The source operations below are measurable contributors. These data
alone cannot attribute a timeout to a specific call.

The microbenchmarks used a single admitted 1d4bfca installation, CPython
3.12.16, ordinary filesystem caching, and alternating pair order. Other work
was running on this host. Each table entry is the median elapsed time in
milliseconds, followed by process CPU time in parentheses.

| Operation | Original | Comparison | Pairs |
| --- | ---: | ---: | ---: |
| One selected JSON producer description | 1341.523 (1236.710) | 506.155 (459.977) | 4 |
| One sweep over 1,194 source files | 80.241 (77.371) | 46.841 (44.237) | 6 |

The first row uses the original public `description()` and a paired-check
model on that exact installed producer. The original method constructs its
Core description between two full selection checks and then asks for a
separately checked JSON identity. That identity recursively rechecks Core
and M3. The paired model assembles the nested fields before the final full
check. It keeps both source, artifact and mapped-owner checks. Every timed
and profiled call returned identical canonical bytes. An extra untimed pair
counted returns from `_read` for paths in the Worker source roster using
`sys.setprofile`. The counts fell from 16,760 snapshots (283,003,326 bytes)
to 7,184 (121,581,562 bytes). These are returned bytes including repeats,
independent of any filesystem cache or physical disk transfers.

The second row compares the actual two reader implementations on the same
1,194 paths containing 19,404,862 bytes. Each returned path, byte string and
eight-field identity was checked against the same reference outside the
timed interval. The candidate reads the admitted file size plus one instead
of requesting the full 4 MiB cap plus one. It preserves the file size cap,
growth probe, ownership, descriptor and final pathname checks. The separate
experiments overlap in work. Their speedups cannot be multiplied to predict
a Worker run.

## Reproduce

Use trusted local checkouts and a completed native cold report with its
original nested report and B3 still available. For the description probe,
keep the matching private JSON installation and all its parent installations
at their original paths. The normal selector loads private native owners.
The snapshot probe imports the candidate Python file into a separate module
in this process. Supply a trusted source file without a bytecode cache and
its independently reviewed digest.

Set `PROBES` to the absolute directory containing these scripts. Set
`COLD`, `JSON_MANIFEST`, `READER` to the operator-selected report,
JSON installation manifest and candidate `hia_program_selfhost.py`.
Use the corresponding SHA-256 values as the three pins. Run from the
unchanged checkout used for the cold report and redirect output outside it.

```sh
nice -n 19 python -I -B "$PROBES/read_snapshots.py" \
  --cold "$COLD" --cold-pin "$COLD_PIN" \
  --candidate "$READER" --candidate-pin "$READER_PIN"
nice -n 19 python -I -B "$PROBES/description.py" \
  --cold "$COLD" --cold-pin "$COLD_PIN" \
  --manifest "$JSON_MANIFEST" --manifest-pin "$JSON_PIN"
```

Both scripts verify the cold and nested report digests, B3, the full current
source contract through `admit_cold_build`, and the Worker source roster.
The description probe also matches the retained M0 cold report and compiler
against those inputs. On a paired implementation it measures that public
method and uses the older nested construction as the model. The
`actual_public_method` field identifies the measured implementation.
`wall_process_ns` contains raw elapsed and process CPU nanoseconds per call.

The records under `measurements` are the two script outputs.
`matched_source_sha256` and `local_owners` summarize the separate source
and supervisor comparison. Only digests, public code names, counts, statuses
and durations are retained. Rebuilding locally changes report and manifest
pins, path-dependent description digests, and timing samples.
