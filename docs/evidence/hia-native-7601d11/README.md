# M3, Core and JSON on 7601d11

A clean [direct-reader checkout](https://github.com/TrillionniumFoundation/Hepta/commit/7601d11643de67fd4d0e01256395313f22030718)
passed the [14-step local chain](m3.json). All 11 cold checks passed in
107.467 seconds under the 180-second limit. The step times totaled
1246.848 seconds. Three interrupted installations held as required.
The fresh M3, Core and JSON installations, original controls and all
three installed Worker trials passed.

The [Agent receipt](../../../experiments/hia_m3_agent/7601d11.json)
records 389 launches including three executable successor generations,
four positive and 19 negative release controls. Only the revision, chain
digest and M3 manifest digest changed from 9f8f164. The three Worker
objects stayed unexecuted. This local run used the separate compiler
executable and did not exercise Runtime MCP.

Recheck with `python3 -IB experiments/hia_m3_agent/audit.py`.
