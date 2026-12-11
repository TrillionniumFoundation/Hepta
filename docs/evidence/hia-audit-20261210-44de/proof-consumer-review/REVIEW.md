# Independent static review of live proof consumers

Source: `6727d9d655e8465c165568669fd1ea4976cdf773`.
This review reads exact public Git objects and source files. It does not execute
native images, reproduce a failure, alter tracked repository files, or qualify
a release. The root agent's previously reported complete native attempt remains
failed at this review boundary; a local author/control pass cannot replace it.

## Result

There are three relevant migration groups, with two distinct embedded catalog
records in the generation-root group:

1. `background_rank` imports `hia-rank-public-proof.bin` at node 937 and still
   checks the old length and digest at nodes 940 and 943. The actual new proof
   identity is 16,474,620 bytes /
   `988d59aa320d08a0fa6c45cb7dcaacad0fcef2d9c17938889420b719dd1f8c40`.
   The old identity is 16,146,940 bytes /
   `558c78e5578bc3b1be00a3591dc6b3f5988338e679d0593a496af9ce73a1f6b0`.
   Core owns this narrow two-literal successor. This review has not yet reviewed
   its final committed patch.
2. `generation_root` compiles two catalogs that retain old runtime identities:
   `background_rank_proof_depot_catalog.hepta` names that same old proof; record
   1 of `native_runtime_depot_resource_catalog.hepta` names the old
   `hia-nominal-constructor`. The latter record was independently decoded from
   the HIA source's constant/add/write operations without running HIA code.
   These are runtime resource admission identities embedded in generated native
   components. They do not, by themselves, imply that construction of the
   unchanged old catalog will fail; they bind the resulting loader to the old
   products. Core owns both catalog/root migrations.
3. `ndu_evaluator` imports the constructor at node 524, handle 401. Node 689 is
   an opcode-9 inline SHA assertion, not an opcode-8 equality. Node 1203 also
   contains its old SHA as the publication literal; node 1204 publishes handle
   401 as `hia-ndu-normalizer.elf`. An audit restricted to equality-node
   consumers misses this live edge. Runtime owns this NDU construction and
   installed-consumer migration.

The old constructor is 5,980,873 bytes /
`84619bd15d8408f52c04519af11664cc4fa52cac352e7ad6680b6d50429123c6`.
The current proof-constructor successor identifies 6,308,553 bytes /
`6d9d48b0e72edd87829c490a852abd8702a551d3c69dd5d78ce67e533dcc0f6b`.

## Independent coverage and limits

`review_live_proof_consumers.py` reads all 30 registered release DAGs, using only
Python standard-library parsing and `git show`. It checks graph extents,
publication counts, direct import identity views, inline SHA assertions and
direct publication literals. The exact raw sources and their hashes are
recorded in `live-proof-consumers.json`.

The constructor is also imported by `core`, `typed_coordinator_v6` and
`public_selfhost`, but these direct imports have no fixed old identity equality,
inline SHA assertion, or direct fixed publication pin under this reader's
declared scope. This is not a proof of absence of every possible indirect
consumer. The proof DAG already has current constructor length/SHA checks.

The current NDU rank contract has 89 bound source files. Their complete public
Git bytes total 22,413,942 bytes; all 89 hashes match. This distinguishes an
external constructor-product identity migration from drift in that declared
source domain. It does not qualify a current native NDU build.

## Generation-root migration closure

The current root graph is 107,716 bytes /
`372ea4e16d9465f70e1251503eb6c95d595263d5076b1418168f55435c20d208`:
1,867 nodes, 578 opcode-8 comparisons and one publication. Node 1851 is the
current final product SHA literal
`82ff41bcc2a0a7719fb90dcaa7cb5182f27cc58871b406d955b969c78bdef00c`.
It comes through `HIA_BACKGROUND_BRIDGE_SUCCESSOR_V1.json`. Older root-build or
borrowed-composite receipts describe earlier product identities; they must not
be presented as this graph's current final pin.

The proof-depot source is 6,707 bytes /
`3451c3f2b2c1f25a8cfc92127a20307dea7cdd7a2d0c2ddd12d288b97bf04319`.
Its source handles are 5 and 149; flat handles are 17 and 161. Its native
construction dependency chain is:

`catalog source -> flat -> background_bind_capsule_object (node 1657 / handle
1134) -> background_bind_capsule (node 1671 / handle 1144) -> root_object (node
1830 / handle 1260) -> root_image (node 1849 / handle 1272)`.

The constructor-depot source is 16,321 bytes /
`932283356a43d0d9334c6d4bc238821fb28e8b9c6f6bdbe140c100e8291272dc`.
Its source handles are 115 and 259; flat handles are 127 and 271. Its chain is:

`catalog source -> flat -> global_capsule_object (node 1541 / handle 1050) ->
global_capsule (node 1566 / handle 1068) -> root_object -> root_image`.

`root-catalog-dataflow.json` records the complete identity-comparison and native
call closure found by following the typed graph operands. Packet extents and
hashes, object/capsule identities, repeated comparisons and final publication
must all be preserved and rebound only to actual newly constructed bytes.
Changing only the last root-image digest is incomplete.

There is an explicit current proof-catalog author at
`tools/generate_hia_background_rank_proof_depot_catalog.py`. It can supply the
template for a separately named exact successor: retain its complete old
endpoint and the basename, Q2 protocol and fixed one-record domain; change only
the one record's length and four digest words. No corresponding explicitly
named Q2 constructor-depot author was found in the searched `tools/` and
`hepta/` Python authoring sources. The older
`generate_hia_native_runtime_resource_catalog.py` is the separate Q1 installation
path profile and is not evidence that it authored the current Q2 depot source.
A new pure source relation should bind both whole current source endpoints and
restrict the change to record 1, retaining the other three complete records.

The published `docs/hia_generation_borrowed_composite_evidence/observer.py.txt`
contains a real native component construction pattern: actual source builder,
kit composer, packers and linker; restricted proposal discovery; then complete
strict replay. That observer is pinned to a different source and graph. It is a
template for a new separately named current observer, not a reusable successful
receipt or an unmodified current CLI. Its original 120-second per-call and
1,830-second overall bounds must not be relaxed. The final integrated source
still requires the ordinary complete native release and installation gates.

## NDU migration closure

The rank contract is 18,186 bytes /
`d0fd5efae2bc3f7b8ea621984d445fd1da34c71b3c9b0b0a431ebe60205f43b1`.
The ordinary producer is
`tools.hia_ndu_rank_release.stage_ndu_rank(work, seed, builds, call, compiler,
normalizer, publish)`; `append_rank_recipe` emits the corresponding native DAG.

The actual framing is `HIANRM01` / `<8sQQ32sQ>`: constructor length, mode
`0o500`, SHA and a zero reserved word. The record is embedded in the proof.
Then `HIANKI01` records for constructor, proof and threshold are embedded in the
context. Consequently constructor, proof, context and the complete contract
must move together. Engine, threshold and all 21 rank roles must be independently
verified unchanged by actual construction; their preservation is not inferred.

The existing `build_hia_ndu_compiler_successor.py` is explicitly compiler-only
and retains all old product identities, including the constructor. It cannot
be relabeled as the new constructor successor. Its two independent complete
native constructions, source custody and final readback provide a useful
pattern for a separately named source-bound producer.

The installed-consumer closure includes at least:

- `release_stage_ndu_evaluator.hiastd`: inline product SHA assertions and
  publication digest literals, including the complete contract publication.
- `hepta/hia_ndu_rank_native.py`: complete contract pin and runtime product
  admission.
- `tools/hia_ndu_release_members.py` and `tools/hia_ndu_package.py`: complete
  contract pin, product installation and package custody.
- `tools/generate_hia_ndu_package_members.py`: a separately named new profile,
  then the complete generated `ndu_package_members.hepta` 99-row inventory.
- Existing borrowed-u64/strict successor relations: preserve their complete
  preimages and add the new relation above them; do not rewrite old evidence.

Once the new contract, source and all consumers agree, the existing ordinary
positive component gate is:

```sh
python3 -I -B /absolute/source/tools/qualify_hia_architecture_components.py \
  --source /absolute/source --head COMMIT --tree TREE \
  --output /new/unique/output --source-builder /actual/hia-source-build \
  --normalizer /actual/hia-nominal-constructor
```

It requires committed source and actual pinned prerequisites. Its original
180-second construction, 120-second per-call and 360-second architecture-control
bounds remain, as do the complete 72 original controls. Component success does
not qualify the whole release owner, cold build, wheel or installed lifecycle.

## Handoff

Core and Runtime received the disjoint implementation scopes and all important
pins directly. No shared contract/registry edits were performed in this review.
Stable final implementation patches have not yet been independently reviewed
by this agent at the time this note was written.
