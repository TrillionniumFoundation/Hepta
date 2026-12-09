# Background rank: current HIA error ABI and strict binding

## Defect and repair

The background rank release recipe still expected the error renderer's earlier
222,318-byte status source and 5,855-byte status adapter packer. The current
public NDU sources have a borrowed-u64 entry and a 3,421-byte copy packer.
Changing those expected hashes alone would pass the wrong calling convention
to the retained background engine.

The status successor compiles the current public error source in both original
compile passes. Each pass checks the complete 162,312-byte current native image
before selecting its original 161,839-byte status entry. The selection uses
the already reviewed native spans `[0, 62]` and `[535, 161777]`; the complete
result retains the original status image hash. The public source remains
unchanged.

The recipe captures an explicitly named HIA adapter at
`examples/hia_bootstrap/background_rank_error_status_packer.hepta`. Its complete
source is the exact predecessor of the current public packer, reconstructed by
the existing `HIA_NATIVE_BORROWED_U64_NDU_PACKAGE_V1.json` source relation. This
small HIA module preserves the background rank status-to-u64 call boundary.
It does not replace the public packer or duplicate the error renderer.

`HIA_NATIVE_BACKGROUND_RANK_STATUS_V1.json` describes the complete inverse and
forward replay. The graph grows from 936 to 954 nodes and from 592 to 606
handles. Both publication nodes and every original business comparison remain.
The existing background-core graph is unchanged.

## Native status boundary observations

The actual native compiler was built from the four pinned independent native
seeds. Its B1 and B2 were identical, including a B2 construction with nonzero
workspace. Both are 646,696 bytes with SHA-256
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.

The component observer compiled the current error renderer, independently
recovered original error source, explicit status packer and current public
packer twice each. Both constructions agreed for every input. The actual HIA
status packer reconstructed the original background rank r19 image exactly:
161,880 bytes, SHA-256
`0b423516af64a25a3a682f101fba8c92fd0fbd5c724fa3681b5399f69a8d3c2e`.

The native behavioral comparison covered 70 error frames, five output
capacities and three workspace sizes: 1,050 observations and 4,200 actual
native calls. It compared the complete return, output and workspace for both
the background status and public borrowed-u64 ABIs. Success, malformed input,
insufficient output and insufficient workspace cases were included. Guard
bytes and read-only inputs remained unchanged.

The captured observations and exact executed observer are retained in:

- `hia_background_rank_status_evidence/native-probe.json`
- `hia_background_rank_status_evidence/native-seeds.json`
- `hia_background_rank_status_evidence/observer.py.txt`

These records are native component evidence. They do not qualify a complete
cold build, release, installation, wheel, Worker or MCP session.

## Strict r12 binding propagation

The separate strict NDU binder repair changes role r12. Its current ordinary
NDU contract and engine are described by
`HIA_NDU_BINDING_STRICT_SUCCESSOR_V1.json`. Background rank uses its original
tasks/process roles and the status adapter above, so its products must be
constructed independently from the ordinary NDU engine.

The background observer compiled all 35 recipe sources twice and the original
binding twice: 72 actual native compilations. It then executed the original HIA
owner packer, error packer, engine packer and shared linker twice for both the
old and strict binding, using different workspace fills: 16 native pack/link
calls. Before admitting a changed identity it recovered both original complete
background products and their frozen hashes.

| Identity | Previous bytes | Current bytes | Current SHA-256 |
| --- | ---: | ---: | --- |
| Binding HIA source | 192226 | 204677 | `54b61875b8113c99a420c864732bf999a631fd35dba4d8be3d1320b3d54c806f` |
| Binding native image | 269584 | 286660 | `cc8d4798aab9188ed8a1b2046e4d1fe83a71e03d099a3617b44ed20b7eec4f6d` |
| Background engine object | 4543304 | 4560392 | `60843178721bff46c9ecc9fde933ca77c4c35d741f5e7c198fba7733e6db12ce` |
| Background shared component | 4555536 | 4571920 | `fd5832e97334e7a089fecfb5e75ca27e3048ea7609732adf02b6000cfe7dbbc2` |

The exact report and observer are
`hia_background_rank_status_evidence/strict-binding-native-construction.json`
and `hia_background_rank_status_evidence/strict-binding-observer.py.txt`.

`HIA_NDU_BINDING_RELEASE_SUCCESSOR_V1.json` changes eight complete identity
literals in `release_stage_background_rank.hiastd`: source, native image,
engine object and shared component, each with length and hash. It changes two
identity literals in `release_stage_generation_root.hiastd` for admission of
that shared component. All graph instructions, comparisons, publication names,
frame assembly, source captures and limits remain unchanged by this layer.

The generation root consumes the background rank import only through its hash
and length views. It does not embed or execute that import while constructing
its own product. Its final publication and product identity therefore remain
unchanged by the strict r12 successor; the test verifies that dependency fact
directly from the complete graph.

## Preparation and controls

The current preparation author replays the complete original fourteen-stage
compiler/kit/source-builder binding, applies the background ABI selections,
and then applies the strict r12 product identities. Each layer must recover its
complete predecessor before being accepted. The old profiles remain intact.
Preparation selection v4 physically captures all 17 selection sources.

Run the source and graph controls with:

```sh
python -B -m tools.hia_background_error_status
python -B -m unittest -v \
  tests.test_hia_ndu_binding_release_successor \
  tests.test_hia_background_rank_status \
  tests.test_hia_background_error_status \
  tests.test_hia_borrowed_u64_bindings
```

All 45 controls passed for this authored successor. They cover exact graph
inverses, actual construction identities, unchanged business instructions,
both ABI inputs, complete source custody, publication bypass, removed
comparisons, unknown graph endpoints, changed projection bounds and stale
preparation records. Use `--write` on the preparation author to bind an exact
admitted predecessor checkout explicitly; the default invocation is read-only.

The next full-source qualification must generate a new native source contract
that includes the explicit HIA adapter and the exact current recipe hashes.
Historical native observations remain evidence for their captured inputs and
do not substitute for that full current-source gate.
