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

The complete source can exceed a single native module's bounds. In the current
author set, the output schema has 176 functions, 2,253 blocks and 8,945 operations;
the input schema has 71 functions, 962 blocks and 8,299 operations before explicit
word64 lowering. A complete module workspace and its own native qualification
are required for such consumers. Source replay supplies no native acceptance.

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

Regenerate the dependent contracts in this order when an admitted member changes,
including `hepta/hia_agent_contract.py` after adding an installed HIA resource:

```sh
python -B tools/qualify_hia_mcp_author_closure.py --update-contract
python -B tests/test_hia_selfhost_language_coverage.py --generate-inventory
python -B tools/generate_hia_selfhost_contract.py
python -B tools/qualify_hia_mcp_author_closure.py --check-contract
python -B tools/generate_hia_selfhost_contract.py --check
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_language_coverage.SelfhostLanguageSourceTests tests.test_hia_selfhost_contract.SelfhostContractTests tests.test_hia_mcp_author_closure
```

The selfhost contract includes the complete author manifest. Updating only that
outer contract preserves a stale inner source pin and the current-author gate
correctly rejects it. The language inventory also records the semantic support
projection, which excludes `source_identity`. Generate it before the outer
source identity so both its semantic digest and its recorded file digest agree.
This projection excludes the source identity to avoid a hash cycle. Regeneration
updates recorded bytes and hashes; it does not relax source custody, change the
member domain, or qualify native code. If any generator changes source bytes,
regenerate the dependent contracts before running their original checks.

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
