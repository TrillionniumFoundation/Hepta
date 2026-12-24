# Explicit HCL2 matching-source cold experiment

The HCL2 producer and typed linker have separately demonstrated a finite
native machine-code fixed point from selected hosted Direct prototype seeds.
The experimental source paths were outside the prior complete cold source
inventory. That was a real admission gap: a successful cold report from a
source tree that omitted these exact HCL2 files could not authorize them.

This candidate explicitly includes the final HCL2 producer, linker, linker
derivation, finite replay helper, qualification code and refusal tests in
the ordinary complete source manifest. The original cold profile and all
existing HCL1, default Worker and MCP profiles are unchanged.

Run a fresh ordinary cold replay on the exact resulting source tree.
Do not reuse an earlier, sanitized or partial replay receipt.

```sh
python -B tools/replay_hia_selfhost_cold.py --output NEW_COLD.json
python -B tools/qualify_hia_hcl2_experimental.py \
  --compiler EXACT_NESTED_B3.image.bin --cold-report NEW_COLD.json \
  --output NEW_HCL2_QUALIFICATION_DIRECTORY
```

The second command explicitly requires the original complete successful
cold source manifest and three identical native generation identities, the
complete nested report and checks, exact nested compiler bytes, immutable
selected HCL2 source/packet identities and a separately isolated 180-second
process owner with 3-second cleanup budget. Both predecessor images are
built only by the selected B3 native compiler using the existing original
compile stage. Only then are those actual new images mapped RX and called
with their original byte ABI. Both native successors must match the
previously independently measured exact object and payload identities;
P1/L1 and P2/L2 must execute the native generation/relink, with exact
output, scratch, refusal and guard checks. The proof scope is two closed
self-source packets, 24 actual invocations including 14 refusal controls.
Source-only checks and a child receipt do not qualify the outer owner.

The loader uses Linux x86-64 LP64. Linker transport retains the existing
explicit 8 MiB input, 8 MiB output and 16 MiB workspace, distinct from the
original compiler's fixed 1 MiB source/output/workspace. This does not
increase the original compiler or general foreign-loan limits.

This profile is research-only, DENY_ALL. A matching source cold replay and
successful experimental post-cold qualification are still required; the
source contract itself is not execution evidence. No complete native
response owner, installable compiler, default dispatcher, MCP route,
production adoption, all-input refinement or security sandbox is claimed.

A distinct historical-byte compatibility diagnostic, not admitted by this
gate, is in `experiments/hia_hcl2_historical_b3_20261224/`. Its actual
24-call finite result confirms the original compiler/byte ABI path can
produce the selected HCL2 sources, including the explicit linker workspace.
The exact later source inventory still requires a fresh cold replay.
