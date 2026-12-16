# Owned inputs after the ordinary native chain

The ordinary cold-chain observer now prepares a complete owned input tree after
its existing cold, post-bootstrap, release, installation, verification and
installed source rebuild have all succeeded. The native source exporter copies
and verifies the source tree. The ordinary native release installer installs
the unchanged package. The transport retains the actual B3 compiler, cold
report, source map, exporter and producer receipts alongside that installation.

This change fixes a delivery connection: the previous ordinary rebuild received
its compiler, cold report and source from the original work directory. Preparing
the owned tree makes those inputs available together under one installation
root. An actual isolated rebuild using that tree remains a separate product
qualification. No installation or native execution is claimed by source tests.

## Production connection and immutable receipts

`tools/hia_native_cold_chain.py` keeps its original stage commands and limits.
After their complete success it freezes `ordinary-chain.receipt.json` as an
exclusive, read-only file. That file contains the ordinary result before any
owned-input fields are added. Its SHA-256 and the construction receipt captured
before the chain runs are passed to `tools/hia_native_owned_inputs.py` together
with the independently selected source commit.

The owned manifest names the frozen ordinary receipt and the construction
receipt. The final chain report names the owned manifest. There is no cycle
through the mutable final report. The final report retains
`ordinary_chain_passed`, `ordinary_chain_receipt`, `owned_inputs_prepared` and
`owned_rebuild_qualified` separately. If owned preparation fails, the original
ordinary success remains available in its immutable receipt and the extended
chain report remains failed. The owned rebuild field stays false.
The mutable final report stays `passed=false` until owned preparation and its
complete verification succeed. The ordinary success is published only in its
frozen receipt and the explicitly named `CURRENT_NATIVE_ORDINARY_CHAIN_PASS`
stage log, so an observer cannot mistake it for an early extended-chain success.

`--stop-after-cold` keeps its existing cold-only scope. Full ordinary chains
perform owned preparation automatically after the original rebuild succeeds;
there is no new opt-in flag that silently skips it. The default native wheel
frontend and protocol-03 Worker installer have their own generation/admission
paths. This source change does not claim to have regenerated or qualified them.

## Required producer data

Preparation requires both externally supplied producer SHA-256 commitments and
an explicit expected source commit. Agreement between two untrusted source-head
fields cannot substitute for that external selection. Admission requires:

- A complete ordinary-chain result for that commit, with every original stage
  terminal under its existing deadline, no error stream and the original
  source-preservation and native-descendant checks.
- A complete seven-stage construction for the same commit, its actual exporter
  pin, all stage receipts, the retained-node total and the original 180-second
  qualification and 3-second cleanup limits.
- The full HIASXM01 map, exact authority inventory and the contract's complete
  nonself source map. Every owned source file is read and checked.
- A successful same-source cold report with all 14 checks, all 19 families and
  all 60 source-bound phases, the original scheduler limits and the original
  180/3-second bounds.
- The actual B3 bytes, B1/B2/B3 fixed point, distinct modified fixed point, cold
  report pin and actual post-bootstrap HIASBOK1 receipt.
- The complete ordinary package and every member. HIASET01 collections retain
  their volume digests, canonical inner packages and full manifest/payload
  coverage. Existing HIAREL01/HIAREL02 package callers keep their original format.

These checks establish consistency of captured data under the externally
retained producer commitments. They do not turn assertions in an arbitrary
untrusted receipt into a proof that a native execution occurred. Producer
qualification still belongs to the actual original runs and their evidence.

## Owned layout

| Path | Role |
| --- | --- |
| `installation.json` | Independently pinned complete installation manifest |
| `depot/<package-sha256>/` | Complete native package installed by the native installer |
| `project/source/` | Full source tree copied and verified by the native exporter |
| `inputs/B3.flat` | Actual same-source compiler |
| `inputs/final-cold.json` | Original successful cold report |
| `inputs/source.manifest.hiasxm` | Complete source-map bytes |
| `inputs/ordinary-chain.receipt.json` | Frozen successful ordinary chain |
| `inputs/construction-receipt.json` | Independently pinned successful construction |
| `bin/hia-cold-source-export` | Actual construction-owned native exporter |

Files have their original protected modes: data is `0400`, native entries are
`0500`. Verification rejects symlinks, shared file inodes, changed ownership,
changed modes, missing or extra files/directories, and content or physical
identity changes observed across the full readback. It requires an independent
manifest digest and the expected source commit. It launches no program.

The package retains its 384-member domain and 512 MiB transport ceiling. Native
package members retain the original 256 MiB read bound; source members retain
the 64 MiB limit and the complete map retains its 4096-entry bound.
The source-export calls retain 60 seconds each and the package install retains
360 seconds. Their process groups use the existing distribution observer's
bounded cleanup. Process-group termination is recorded as such; it does not
claim a complete historical descendant inventory.

## API

```python
prepared = prepare(
    ordinary_chain_path, ordinary_chain_sha256,
    construction_path, construction_sha256,
    expected_head=selected_source_commit,
    output=new_owned_root,
    evidence=new_evidence_directory,
)

checked = verify(
    new_owned_root,
    externally_retained_manifest_sha256,
    expected_head=selected_source_commit,
)

argv = rebuild_arguments(
    new_owned_root,
    externally_retained_manifest_sha256,
    expected_head=selected_source_commit,
    output=new_rebuild_output,
)
```

`rebuild_arguments` only produces a verified argument list. Its entry, source,
compiler and cold report all refer to the owned installation. It keeps the
original 1800-second entry argument and performs no execution, namespace setup,
diagnostic or workflow dispatch. Neither `prepare` nor `verify` sets
`owned_rebuild_qualified` or `whole_native_delivery_qualified` to true.

The command-line interface exposes `prepare`, `verify` and `arguments` with
explicit receipt pins and `--expected-head`. It has no rebuild execution action.

## Source provenance and controls

The complete source-map, filesystem-capture and collection readers are extracted
from the already reviewed `installed-native-inputs-v1` development implementation
with Git blob `c789ab3204db189006390d156ed1cf2afeb5077c`. Seventeen helper function
bodies are retained exactly. The shared file checker adds an explicit bounded
maximum so native package members keep their original 256 MiB domain while
source files keep their 64 MiB bound. The new connection adds external expected-head
binding, complete producer admission, immutable ordinary-receipt separation,
the normal-chain hook and packaging registration. It does not copy the old
isolated rebuild driver or create an entry-diagnostic fixture.

`tests/test_hia_native_owned_inputs.py` uses explicitly synthetic, non-ELF control
bytes. Native export, native launch and process creation are forbidden throughout
the test suite. Positive cases test data consistency and owned-path construction;
negative cases exercise producer identity, stale pins, partial phases, changed
bounds, incomplete cleanup, manifest tampering, path redirection and extra files.
These controls cannot qualify a product, an installed rebuild, or a new source
domain. Actual same-source native qualification and later distribution/Worker
integration remain open until their original requirements are met.
