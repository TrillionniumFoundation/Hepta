# One complete M3 installation and private Agent rebuild

The [14-step projection](m3.json) and the [Agent receipt](../../../experiments/hia_m3_agent/4a93725.json)
refer to the same [source commit](https://github.com/TrillionniumFoundation/Hepta/commit/4a937257d1763cead7844c905743bd5203fd2ba9)
and the same private chain digest. The original Linux x86-64 driver
completed in one invocation. The step intervals total 1,959.212 seconds.
The cold replay passed eleven checks in 140.432 seconds. A separate disk
trial of this commit stopped at the cold deadline. The successful run
used a fresh executable memory filesystem and the same 180-second limit.

M0 reconciled 38 calls. Three generation transitions reconciled 175.
The M3, Core and JSON interruption trials returned the expected HOLD
without a published manifest. Fresh attempts published all three
private installations. The Core and JSON controls covered eight native
cases, four accepted packages and 24 refused packages.

| Installation | Worker processes | Tool calls | Checks |
| --- | ---: | ---: | ---: |
| M3 | 49 | 47 | 16 |
| M3 with native Core | 51 | 49 | 18 |
| M3 with native Core and JSON | 73 | 71 | 19 |

All three Workers emitted identical 629,272-byte objects and replayed
the original requests. The Worker objects retained 126 functions and
did not expose the private compiler entry. No Worker object executed.
The private rebuild separately readmitted the M3 image, matched the
function bodies, rebuilt three executable successors and ran four
positive and 19 negative release cases. Its trace recorded 389 launches.
No active service changed. Local observations exclude Rust MCP and SSH.

Run `python3 -IB experiments/hia_m3_agent/audit.py` for offline checks.
To reproduce the [projection](../../../experiments/hia_m3_agent/project.py)
from the private records supply `--root`, `--chain`, `--head` and the
independently retained `--digest` of the original chain file. The
projector checks the receipt hashes, manifest files and full step order
before publishing a fixed set of fields without deployment paths.
