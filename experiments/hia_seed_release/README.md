# One native seed to a private eight-member release

Two Linux x86-64 machines ran [cold.sh](cold.sh) in separate empty
directories. The [first](first.log) and [second](second.log) outputs
match after removing timestamps. Both hosts rebuilt all eight members.
The initial inputs were one previously verified compiler executable and
the source files. Neither host consumed an earlier Agent, installer, MCP
service, package or controller at build time. The script uses shell and
file utilities for scheduling, transport, independent comparisons and
time limits. HIA commands produce all program images and package bytes.

1. [Rebuild the compiler and Agent](../hia_m3_agent/README.md) three
   times. Use the Agent to rebuild the release installer and selector.
2. Bootstrap the [direct compiler](../hia_wide_direct/README.md) from
   the new G3 compiler. Produce all 62 flat images and 62 ELF objects.
3. Build the [bridge, request audit and service](../hia_direct_bundle/README.md).
   Execute the 35 original packing cases with HIA standalone commands.
4. Compile the planner, writer and package command with both the new
   compiler and the new Agent. Require byte equality.
5. Package the compiler, service, Agent, packer, planner, installer,
   selector and writer. Install and select the flat Agent. Use the
   installed tools to install and select the executable Agent and
   then roll back. Check the selected files, modes and contents, rebuild
   each package with its installed writer and recheck the selection.

The two 11,803,057-byte packages differ in the Agent only. Independent
reference construction used the original release oracle with each
[modular installation](../hia_mcp_release/report.json) and the verified
direct service substituted in the service slot. It produced the following
SHA-256 values before the cold trials.

| Agent | Expected package |
| --- | --- |
| Flat | `3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d` |
| Executable | `5f41d2547479bed205590d1447eae0e10ac19796eea8b3f094e59d08a6f1a538` |

The first integration attempt stopped because it asked the flat Agent to
emit an executable. That Agent correctly refused the request. Both final
runs require status 2 and empty stdout for this request. The flat Agent
then rebuilds the original compiler body. The executable Agent rebuilds
the package writer. The installed compiler reproduces the workspace writer
under both profiles. The installed selector rejects the stale update and
the rollback with the wrong package. A wrong package also fails before the
first installation.

The first host used a staging directory containing the eab6106 examples
and original tools plus the two new source packages. The second used an
archive of tree `fac61c86c6dc4731c0230aad1b1f2b9a2db5b7ea`
from [846f109](https://github.com/TrillionniumFoundation/Hepta/commit/846f109c96667ba9c934749b6366ffe4f88e41ed).
The [dependency list](dependencies.sha256) records shared inputs.
The host still controls source admission and the initial compiler remains
a trust input. This script does not start the service. The separately
[observed service replay](../hia_direct_bundle/second.log) uses the
same service image. Installed Worker dispatch, the independent production
publisher and other targets require their own tests.

## Reproduction

Use an absolute seed path. The script creates a new directory outside
the checkout and checks the seed before executing it. The audit verifies
both retained logs, the selection receipts and the measured dependencies.

~~~sh
set -eu
D=experiments/hia_seed_release
sha256sum -c "$D/dependencies.sha256"
base=$(mktemp -d)
bash "$D/cold.sh" "$PWD" "$SEED" "$base/rebuilt"
python3 -IB "$D/audit.py"
~~~
