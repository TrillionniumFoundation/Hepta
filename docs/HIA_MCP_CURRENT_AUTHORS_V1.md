# Current Core MCP author closure

The explicit `hepta.hia.mcp-current-author-sources.v1` contract binds 220 Hepta
source members. Its canonical role map contains all 64 service, bridge and audit
roles and their 62 complete HIA sources. The full HTTP session is one additional
source, outside those canonical counts. The public catalog retains all 12 tools
and both existing independent scalar validation method declarations.

`tools/hia_mcp_author_closure.py` records the complete member and role domains.
`tools/qualify_hia_mcp_author_closure.py` generates the contract and reproduces
the authors through captured Python source and a private source materialization.
All project imports and project data opens in that materialization must be
admitted. Complete output bytes are compared to the contract, verified as Core,
round-tripped, and saved. Source and template-tool identities are rechecked.

## Explicit compatibility changes

The three MCP-specific builders emit the existing v9 word64 load operation.
The Core builder and ordinary JSON decoder retain their current source. A
separate MCP JSON author applies the reviewed 72-byte arena/raw-number profile
to the current complete Core decoder and preflight, with exact edit anchors.
The ordinary 56-byte decoder has a complete inverse from that profile.

The public catalog order is separate from the retained private ordinal prefix.
The new slot tool is public schema 12, SDK 15, service 16 and bridge 13. Resource
service ordinal 12 and metadata service ordinals 13–15 remain fixed. Full input
and output schemas are retained, including null constants and unsigned 64-bit
output checks. No functions are removed to fit a compiler budget.

The checked-in output of each author can exceed a single native module's
bounds. Counts below use the complete assembly before any further word64
lowering. Each row counts functions, blocks and operations, excluding block
terminators.

| Source | Current Hepta | Frozen Hepta copy in Runtime |
| --- | ---: | ---: |
| `agent_response_schema.hepta` | 186 / 2,404 / 9,457 | 176 / 2,253 / 8,945 |
| `mcp_input_diagnostic.hepta` | 71 / 962 / 8,347 | 71 / 962 / 8,299 |

Both current sources exceed the 8,192-operation single-module bound. The
response schema also exceeds the 128-function and 1,536-block bounds. A
complete module workspace and its own native qualification are required
for these consumers. Source replay supplies no native acceptance.

The Runtime column uses `hepta-runtime` commit
`48532f57f92e9ea1b30174df2f2efdd168a1ee92`. Its
`hia/native/public_hia_service_current_sources.json` retains Hepta
`03b2e88c5c4b512d72331cc9870909ef59ea5556` under
`hia/authoring/public_hia_service_current`. Both contracts map the same
64 roles to 62 source paths. Of the 217 retained Hepta members, 199 match
current Hepta byte-for-byte and 18 differ. Current Hepta adds three members.
The changed HIA sources are the two above and `mcp_service_bootstrap.hepta`.
The Runtime binding separately includes its retained author contract and
three sealed adapters, bringing its total to 221 files.

## Reproduction

Run from a checkout containing GNU `as`, `nm`, `objcopy` and `objdump`:

```sh
python -B tools/qualify_hia_mcp_author_closure.py --check-contract
python -B tools/run_hia_unittest_gate.py tests.test_hia_mcp_author_closure
python -B tools/qualify_hia_mcp_author_closure.py --output /absolute/new/evidence-directory
```

The full replay uses a fresh interpreter, rejects ambient native selections,
requires the installed full-cost pin to be absent, and writes evidence outside
the checkout. The output directory must be new. No generated HIA target runs.
After an intentional source change, `--update-contract` regenerates only the
input contract; the complete replay must still pass against checked-in outputs.

## Runtime boundary

The Runtime-owned sealed configuration contract, sealed bootstrap source and
sealed bootstrap author remain explicit external adapter requirements. Their
three relative paths are not members of the Hepta author domain. A Runtime
current-source profile must bind those adapters and the same Hepta contract,
retain its inherited-state and audit source relations, and independently pass
the current compiler, composition and public behavior gates.

The historical Runtime v1 215-member package is preserved separately. This new
contract contains neither itself nor `HIA_SELFHOST_CORE_SUPPORT.json`, avoiding
a hash cycle. The outer selfhost source identity includes this contract and all
its Hepta members. No historical cold or native receipts transfer to this set.
