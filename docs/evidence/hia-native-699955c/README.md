# M3 installation and native composition on 699955c

The [static range checker revision](https://github.com/TrillionniumFoundation/Hepta/commit/699955c2a13b02a10aa0e8e15a3593f5abede054)
passed all 14 steps of the [local chain](m3.json). The cold replay
completed 11 checks in 71.413 seconds under the 180-second limit.
Step durations summed to 1157.485 seconds. M0 and all three generations,
M3 installation, native Core and JSON composition, the original controls
and the three installed Worker routes passed. The three deliberate
interruptions held before publication.

The separate [Agent reconstruction](../../../experiments/hia_m3_agent/699955c.json)
recorded 389 launches, three executable generations and 23 release
controls. Four positive cases passed and 19 inputs were rejected.
The Worker objects supplied bytes for comparison. Their scalar wrappers
were never invoked. Executable successors used the separate compiler.
This local trial kept the running service unchanged.

Recheck with `python3 -IB experiments/hia_m3_agent/audit.py`.
