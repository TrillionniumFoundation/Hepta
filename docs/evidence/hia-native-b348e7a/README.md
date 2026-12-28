# From installed M3 to a backend rebuilt after rollback

A single [b348e7a](https://github.com/TrillionniumFoundation/Hepta/commit/b348e7aa6a652750f05fb24b79fc38dbfb1e8586)
checkout on Linux x86-64 completed the [14 stages](m3.json). The original
cold owner passed eleven checks in 103.552 seconds within its 180-second
limit. The recorded step intervals total 1,204.520 seconds. An earlier
memory-filesystem attempt exhausted the user's quota at the Worker stage
and produced no complete chain receipt. This run started again from cold
in a new directory on disk.

M0 accounted for 38 calls and the three transitions for 175. Each staged
interruption left the requested HOLD with no published installation.
Fresh M3, Core and JSON installation attempts then published their private
manifests. Both control suites and all three Worker qualifications passed.

| Installation | Worker processes | Calls | Checks |
| --- | ---: | ---: | ---: |
| M3 | 49 | 47 | 16 |
| M3 and Core | 51 | 49 | 18 |
| M3, Core and JSON | 73 | 71 | 19 |

## Connection to the backend replay

The [private Agent receipt](../../../experiments/hia_m3_agent/b348e7a.json)
binds the installed M3 manifest to this chain. Its 389 launch attempts
covered three successor generations, four positive release cases and
19 refusals. All three Worker objects retained the eight scalar exports.
The separate private f0 profile reproduced the compiler body with its own
78-byte wrapper. The Agent rebuilt the executables through selfhost_exec.
No Worker object ran.

After checking every file in the Agent receipt, the third executable
compiler was passed directly as the seed to the [rollback driver](../../../experiments/hia_seed_backend/run.sh).
That driver came from [9cb7ad4](https://github.com/TrillionniumFoundation/Hepta/commit/9cb7ad4e13ea8da04addf48ba1f8351a7da18894).
Its 2,139-file support contract and release dependency list matched
b348e7a byte for byte. The selected package rebuilt the inventory after
the third private selection. The pre-release and post-rollback sets
matched across 128 images and 133 manifests. Both logs had SHA-256
`0c0c3e546f8267f8da3e4462c5789821d8c169b4dd7efa920d6f838044db8709`.
The release log had SHA-256
`0e0bb05953d2058873c7f88ba57895125d7871feb2c6df41b187ce877891dc62`.
All three digests agreed with the [prior replay](../../../experiments/hia_seed_backend/result.json).

A separate Linux host checked out the identical b348e7a commit and tree,
replayed the private release and used its compiler for all 54 candidate roles.
All 54 images and 54 manifests matched the independently built selected
profile, including the dedicated encoder. This separate trial used the
previously reviewed seed. There was no transport or active service change.

Run `python3 -IB experiments/hia_m3_agent/audit.py` to check the public
projections. To repeat the connection, follow the Agent qualification and
use its `native/compiler-3` as SEED in the [backend replay instructions](../../../experiments/hia_seed_backend/README.md).
The [explicit f0 lifecycle](../../../experiments/hia_seed_backend/buffers/README.md)
exercises separate fresh builds through the borrowed-buffer interface.
