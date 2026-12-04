# Original caller terminal measurement

This component measures one original direct caller process. It does not qualify a maintenance study, authorize a model turn, or replace the existing 180-second cell deadline and 3-second cleanup owner.

## What the interval covers

`start_original_caller` captures the original request, selected plan reference, source inventory, executable, implementation, host and boot. Its clock starts before preparation. The original parent observes its direct child with `waitid(WNOWAIT)`, checks the unreaped PID and start ticks, and reaps that same child with `waitpid`. The measured endpoint is that actual observation. The child's final serialization precedes it; the endpoint is not an inferred kernel exit timestamp.

Both original output pipes must reach EOF. Their accumulated bytes and SHA-256, final open-descriptor identity, and complete final file readback must agree. Authored request, launch, and terminal receipts are likewise bound to the exact created bytes, original descriptor, and final path. Captured input and output files retain their complete bytes, mode, and physical identity. Replacing a file, including with identical contents, breaks the original custody. A declared output missing at terminal observation remains missing and cannot be filled by a later replacement.

Only the original live spawn/wait lifecycle creates a `TerminalCallerMeasurement`. JSON documents and booleans cannot restore that capability. Observation or rereading uses the same request and process identity; neither repeats the command nor grants a fresh business budget. A failed caller still retains its measured cost. A pending or incomplete original stream remains unsettled.

## Independent controls

The first review found that a child could replace the same-named raw output file. An actual ordinary Python child reproduced the failing assertion; the pipe-to-file binding fixed it. The independent second review found a separate terminal receipt substitution: before the fix, replacing `TERMINAL.json` between creation and capture still yielded a terminal capability. Original desktop job `1a2401cfd58-e37d-8760` recorded this assertion failure, with complete durable stdout and stderr.

After the receipt fix, original desktop job `1a2401ea6fd-e37d-8777` completed successfully. All 18 neutral lifecycle controls passed in 5.990 seconds; the observed outer test process interval was 6,326,743,646 ns. Both source files were unchanged in bytes and mode before and after execution. Controls cover the real wait endpoint, nonzero exits, same-request pending reads, used namespaces, reference changes, original output replacement, both receipt substitution cases, complete inherited-pipe EOF, missing outputs, stream bounds, and the explicitly unmeasured tail. The adjacent JSON retains complete original requests, terminal status records, and stdout/stderr, including the pre-fix failures.

Final tested sources:

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `tools/hia_maintenance_caller_boundary.py` | 25,597 | `3e697a5978c4039414c99ee2413095f8aa4c4d42bd220c998651c3e993a5e407` |
| `tests/test_hia_maintenance_caller_boundary.py` | 16,799 | `75ebe658966fe898afca7bfdfb7b019953d164eda3bd17c8ae7aae15ccfd4bfb` |

## Remaining cost obligations

The primitive does not authenticate the existing descendant owner's ECHILD chain, join every study operation and deployment cost, or measure its own final serialization and return. Its document keeps these obligations explicit and leaves complete economic wall time unknown. The observed post-caller prefix is recorded separately. It does not recursively launch another wrapper to manufacture a complete-cost claim. A later source-bound study join must establish coverage before any complete economic assessment can use this measurement.

These were ordinary Python control processes. There were no real provider turns, private maintenance tasks, or native candidate executions in this validation. The study protocol remains unfrozen and no study result is claimed.
