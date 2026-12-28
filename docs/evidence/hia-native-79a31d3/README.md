# Installed M3, native Core and native JSON on 79a31d3

The [source revision](https://github.com/TrillionniumFoundation/Hepta/commit/79a31d33a707f6cdcec0c2e221a7cfc7eee77aea)
completed all [14 local stages](m3.json) on Linux x86-64. Step intervals
totaled 1136.090 seconds. The cold replay passed all 11 checks in
86.980 seconds under the original 180-second limit. The three interruption
tests returned HOLD. Fresh installs, the two control groups and three
Worker trials passed. This successful run used a private disk directory. Earlier
attempts hit a temporary storage limit and two cold deadlines.

[The Agent replay](../../../experiments/hia_m3_agent/79a31d3.json)
rechecked the three Worker bodies, rebuilt three executable successors
and ran four positive and 19 negative private release cases. The 389
launch attempts used the same chain digest. Only the source revision,
chain digest and M3 manifest digest changed against the 38c94fa report.
The three Worker objects were inspected, with execution confined to
separately built images. This local trial did not exercise remote SSH
or modify the active service.

Recheck both public reports with
`python3 -IB experiments/hia_m3_agent/audit.py` from the repository root.
