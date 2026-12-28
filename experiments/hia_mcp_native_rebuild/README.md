# Rebuild the complete MCP role inventory

The driver reads all 64 roles and 62 unique paths from the frozen author
contract. Each source is compiled in four modules by the word64 owner, then
wrapped with the current G3 HIA slot packer. Each invocation uses a fresh
interpreter and retains the original child limits. Independent sources can
run concurrently. Input size determines dispatch order.

For an actual build use an unchanged, clean compiler checkout. Retain the
original evidence folders from the [modular chain](../hia_compiler_owners_modular/README.md)
and [word64 object build](../hia_word64_consumers/README.md). The baseline
and recursive/bool report names are both `chain.json`. The object and
slot-packer report names are both `report.json`. The slot packer is the
complete `hia_compiler_owners_modular/slot_bridge.hepta` compiled with
`hia_current_g3_consumers/run_current_consumer.py` and four parts. Supply
the original report hashes from each build, with absolute paths. For
example, use these shell variables with a fresh external destination.

```sh
python3 -I -B experiments/hia_mcp_native_rebuild/build.py \
  --root "$COMPILER" --expected-head "$HEAD_SHA" \
  --baseline "$BASE" --baseline-report-sha256 "$BASE_SHA" \
  --generations "$G3" --generations-report-sha256 "$G3_SHA" \
  --object "$OBJECT" --object-report-sha256 "$OBJECT_SHA" \
  --slot-packer "$SLOT" --slot-packer-report-sha256 "$SLOT_SHA" \
  --jobs 3 --output "$DEST"
```

The program writes logs and original evidence next to each per-source
receipt. A failed source remains visible, other sources continue, and
incomplete input never advances to packaging. The final
[package driver](../hia_current_mcp_package/README.md) independently
re-admits every original product, then checks 35 native packer cases.
The final files remain private assembly artifacts. No service is executed,
installed or activated. This experiment retains Python orchestration,
the existing Worker and controller, and original absolute-path custody.

## Scope of the earlier role comparison

The supplementary [role observation](../../docs/evidence/hia-native-f94386a/README.md)
records a different two-entry comparison. Run it from a clean checkout
using the third generation of the [Agent replay](../hia_agent_rebuild/README.md).

```sh
python3 -I -B experiments/hia_agent_rebuild/compare_mcp_roles.py \
  --root "$COMPILER" --expected-head "$HEAD_SHA" \
  --generation "$AGENT_G3" --output "$FRESH_DIRECTORY"
```

For f94386a this exits 1 with status PARTIAL. The four original refusals
are compared with modular builds of the same sources. A receipt from this
comparison cannot substitute for a complete build, wrap or package receipt.

## Re-admission and optional local service replay

Run the new drivers outside the clean f94386a checkout. Retain the
original build directory and compiler inputs. The second driver checks
the observed admission digest and the exact private controller. This
fixture uses those original identities throughout. It copies the service
into an unused private output directory. It exercises only stdio discovery
and the three local read-only methods, without a Worker. Linux x86-64
with strace is required. The archive excludes configuration, trace files,
executable bytes and private storage paths.

```sh
python3 -IB experiments/hia_mcp_native_rebuild/readmit.py \
  --root "$COMPILER" --build "$DEST" --output "$READMISSION" \
  --build-sha256 246eae2aa72243324dbae7c055f5c849edfea37f9cc876230484dc7362f002ae
python3 -IB experiments/hia_mcp_native_rebuild/discovery.py \
  --root "$COMPILER" --build "$DEST" --admission "$READMISSION/reconciled.json" \
  --admission-sha256 bc4ce2574a3ffd38cf70c7e7082f54b9a0e10ee50cd68443c7e3ebf2546f2d45 \
  --controller "$CONTROLLER" --output "$FRESH"
```
