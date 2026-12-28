# Installed M3, native Core and native JSON on 38c94fa

A fresh Linux x86-64 checkout of [38c94fa](https://github.com/TrillionniumFoundation/Hepta/commit/38c94faeeaa293b72e7c5b413e110257bb8f0e66)
completed all [14 local stages](m3.json) in one invocation. Step intervals
totaled 1,354.376 seconds. The cold replay completed 11 checks in 121.557
seconds under the 180-second limit. All three controlled interruptions
returned HOLD without publishing a manifest. All three fresh installations
succeeded. The two control groups and three Worker trials then passed.

The [Agent check](../../../experiments/hia_m3_agent/38c94fa.json) used the
same private chain digest, rechecked the three Worker bodies, produced
three executable successors and exercised the private release in 389
launch attempts. It recorded four positive and 19 negative release cases.
The Worker objects stayed unexecuted. The
[separate continuation trial](../../../experiments/hia_seed_keyword/release/README.md)
used this source revision and the independently recovered CLI.

Run `python3 -IB experiments/hia_m3_agent/audit.py` for the public
cross-run check. All fields in the Agent receipt agreed with b348e7a
except the source revision, chain digest and M3 manifest digest.
The trial left the live service unchanged and exercised no remote SSH path.
