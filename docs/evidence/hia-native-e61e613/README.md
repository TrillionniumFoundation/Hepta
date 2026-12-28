# M3 installation and native composition on e61e613

The [checked buffer release revision](https://github.com/TrillionniumFoundation/Hepta/commit/e61e6136b1751c7b596dfb9021fe8b3c0c75f43e)
passed all 14 steps of the [local chain](m3.json). The cold replay
completed 11 checks in 94.875 seconds under the 180-second limit.
Step durations summed to 1144.605 seconds. M0 and all three generations,
M3 installation, native Core and JSON composition, the original controls
and the three installed Worker routes passed. The three deliberate
interruptions held before publication.

The separate [Agent reconstruction](../../../experiments/hia_m3_agent/e61e613.json)
recorded 389 launches, three executable generations and 23 release
controls. Four positive cases passed and 19 inputs were rejected.
The Worker objects supplied bytes for comparison. Their scalar wrappers
were never invoked. Executable successors used the separate compiler.
This local trial kept the running service unchanged.

See the [independent compiler lifecycle](../hia-mcp-e61e613/compiler/README.md)
for the separate Rust MCP and OpenSSH trials on this revision.

Recheck with `python3 -IB experiments/hia_m3_agent/audit.py`.
