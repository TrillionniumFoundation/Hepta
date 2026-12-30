# Send the assembly spelling shared by the Agent and the Worker

[prepare.py](prepare.py) is an offline client helper. Obtain a manifest
through `hia_describe` and read its exact bytes with `hia_read`. Check the
manifest hash issued in that response. Supply the import formats exposed
by the calling client. The helper intersects those declarations with
the issued frontend and the matching repository tool catalog. A client
may expose fewer formats than the live service.

Use the selected format explicitly. A v2 program can be sent as canonical
v1 when the client supports only v1 assembly. The original and canonical
sources must pass admission and produce identical canonical Core bytes.
The helper retains the source map and normalization provenance. It does
not upgrade the Core schema, change ownership, choose a target, or
automatically dispatch an operation. Use trusted, current discovery inputs.
A digest establishes identity, not authorization.

~~~sh
D=experiments/hia_mcp_authoring
python3 -IB "$D/test_prepare.py" -v
python3 -IB "$D/prepare.py" experiments/hia_native_rewrite_proof/after.hepta \
  --manifest "$MANIFEST" --manifest-sha256 "$MANIFEST_SHA256" \
  --client-format hia-asm.v1 --client-format core-json --wire hia-asm.v1
~~~

Use the returned wire_source bytes as the UTF-8 artifact, then the
wire_format as the import format. Check the resulting artifact and
candidate against wire_sha256 and core_sha256, respectively. Stop on a
mismatch. The helper assumes this repository's hosted assembly semantics.
A source-equivalence receipt and machine verification remain separate.

## Connected observation

The [summary](connected.json) comes from a connected service with an
installation distinct from the [isolated Runtime experiment](https://github.com/TrillionniumFoundation/hepta-runtime/tree/20ba4d6f8186c8cacd7adbaa6193b1a479d730ec/experiments/hia_pair_observation).
The full catalog was 451,950 bytes, read in seven pages and compared
byte for byte with the repository's 12 definitions. Discovery advertised
v2 while the calling surface's assembly import admitted v1. The tool
was developed after that run. Replaying it on the issued manifest and
the v2 input of [the local comparison](../hia_agent_plan_comparison/README.md)
reproduced the exact v1 artifact and admitted Core digests.

With that Core and the same explicit v5 plan, the service emitted both
shared images and proved the requested encoding and independent final
byte claims. The returned images had the same digests as the local
comparison. Each matched all 256 possible byte inputs. The planned
text section used 170 bytes versus 197. Both complete files used 13,720
bytes, so the frozen file-size outcome was unchanged. The external cost
ledger was incomplete. No adoption or rollback was attempted on this
service. The summary omits service identifiers and private state. It
cannot authorize installation or substitute for the original receipts.
