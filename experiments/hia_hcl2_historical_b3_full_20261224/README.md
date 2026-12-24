# Historical B3 complete HCL2 response successor (development only)

Exact parent #1466 (commit 3de72ad96831ef71ab3f39d0a4c91776efab8772,
tree 05919520ca4cebf2abbf61c3fd4bf156b085a4d4). This evidence-only
experiment leaves its authoritative 2205-member cold source contract
unchanged. A fresh matching cold replay of that exact source is still
required. No installation, authority/adoption, current cold pass,
production or full formal correctness is claimed.

The predecessor images were actually emitted by the historical physical
B3 compiler SHA b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96.
The original local cold qualification was FAIL (-9); the same binary
identity independently appears in completed historical ROG source
804e19ddb20f96d9b4bcc5eac35ea0e561ba8701. This is distinct from the
selected Direct-built predecessor experiment and is never admitted as
the current matching source cold chain. The portable predecessor
compatibility diagnostic and its exact report are in the parent.

```sh
PYTHONPATH=. python -B experiments/hia_hcl2_historical_b3_full_20261224/qualify_historical_full.py \
 --output ACTUAL_FULL --source-dir experiments/hia_hcl2_explicit_v9_20261224 \
 --response-packets EXACT_RESPONSE_PACKETS --prepared EXACT_PREPARED \
 --producer HISTORICAL_B3_P0_IMAGE --linker HISTORICAL_B3_L0_IMAGE \
 --historical-compatibility-report experiments/hia_hcl2_historical_b3_20261224/actual-historical-24.json \
 --old-link-magic-control
PYTHONPATH=. python -B experiments/hia_hcl2_finite_self_emission_20261224/qualify_successor_response.py \
 --actual ACTUAL_FULL --source-dir experiments/hia_hcl2_explicit_v9_20261224 \
 --cases EXACT_ORIGINAL_RAW_CASES --original EXACT_ORIGINAL_RESPONSES --output ACTUAL_RESPONSE
```

Exact current response packet manifest SHA
8ac78a3868bce0f9bbaeb1a736a239c4c129bfbf9642f4cf4ead616c130d1a78
is the published #1457 tested split fixture; exact prepared manifest
09d937a5d5bb6fd185867dd45ddd18e125a88476b18cfaa775f4790d3c6f217f.
The actual selected historical compatibility report SHA
21fb43ef5044d486ce28e56ad51910f9b8c0f2dc63fe77be92dc5778c3eb6f70.
The genuine corrected original case and response file SHA-256 respectively
236476254b0113e6450669e87dc4a34503485db471429cd8d5783b9eeecc3050 and
e5b3e1f877d6481f9f20358cf20a1f9875eec2c203fe38d28ea71e7a85e0f513;
corrected original Rust binary SHA c497498d2e3743d0074a5cf0b3c31fe9b4e2823d87e88bbdf6c5061827925cf6.

The actual historical B3-produced P0 emits all six complete exact native
packets including four full response modules. L0 actually links both
complete typed response entries (737280-byte image plus 256-byte
descriptor); selected P1 and L1 are actual native successors. Six P1
objects and four L1 payloads plus full scratch match their actual
predecessors byte-for-byte. P2/L2 are independently reloaded. 38 actual
calls, including 16 paired refusal calls with exact no-write controls.

The actual full successor response target replay performs 102 native calls,
45 semantic JSON responses exactly match genuine corrected original
responses under the separate HIA provider identity, 52 original refusals,
one bounded-only response and four no-write controls. One input beyond
1 MiB was refused by the private host cap only, not a native call.
Six measured modeled-utility output examples are retained, purely
advisory, DENY_ALL, no activation or empirical risk claim.

This is an actual historical-byte compatibility route, not a matching
source cold qualification. The source manifest of #1466 is deliberately
not regenerated or broadened for this independent evidence-only experiment.
