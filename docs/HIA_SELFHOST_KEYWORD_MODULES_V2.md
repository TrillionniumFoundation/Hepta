# Current 106-token HIA keyword compiler

The current compiler has three HIA implementation owners: the complete keyword
table initializer, the semantic compiler, and the bundle packer. They live in
`examples/hia_bootstrap/selfhost_keyword_{table,core,bundle_packer}.hepta`.

The current dictionary contains 106 entries with token IDs 300 through 405.
The `HIAKWT02` version-2 table occupies 5,680 bytes at offsets 1,035,032 through
1,040,712, after current schema and scalar-constant storage. Required workspace
remains 1,048,576 bytes. The original function, block, instruction and SSA limits
remain unchanged. The delivery frame is still `HIAKWB01` version 1; table and
delivery versions describe different interfaces.

The original 395-byte adapter remains available to historical 98-token controls.
The current adapter changes its one initializer-length comparison from 5,296 to
5,680 while retaining the two fixed native call holes. Initializer and semantic
compiler share one private workspace, with no clearing or outside writes between
them. The bare semantic component is not an initialized standalone compiler.

## Native release stage

`release_stage_keyword.hiastd` publishes `hia-keyword-compile` in the native
release DAG. Its six captured HIA inputs are compiled twice. The HIA packer
emits the executable; independent native DAG operations compare every byte with
the actual component images and a prefix independently interpreted from the HIA
writer. The DAG recaptures all source inputs before publication.

```sh
python -B -m tools.generate_hia_keyword_release --check
```

The stage is registered by the aggregate release owner. This component does not
change shared stage catalogs, native source authority, or the final contract.

## Build from a matching native cold run

After aggregate registration and native cold qualification of the three owners:

```sh
python -B -m tools.build_hia_keyword_current \
  --compiler /absolute/current-cold/compiler.flat \
  --cold-report /absolute/current-cold/report.json \
  --output /absolute/new-keyword-build
```

This entry requires native-v2 cold evidence. It checks all three HIA inputs
against that cold source map and binds host orchestration to clean Git blobs
through the existing component-custody reader. HIA emits the components, flat
bundle and `hia-keyword-compile.elf`; the executable uses direct Linux x86-64
syscalls and the original one-MiB source/output/workspace ABI. The result makes
no whole-release or successor-qualification claim.

The restored historical builder and full qualification interface retain their
strict original matching-source admission. They do not convert hosted cold
evidence into native-v2 authority. The current entry above handles the native
source domain explicitly.

## Independent current component replay

```sh
python -B -m tools.qualify_hia_keyword_current_components \
  --output /absolute/new-keyword-component-evidence
```

This finite replay starts from seven committed native roots and performs:

- Two independent builds of all three owners and their complete packed bundle.
- 5,369 actual native observations: 1,312 full keyword subjects at both offsets,
  table/packed lookup comparisons, 45 compiler-program pairs, initialization
  checks and seven ABI length combinations.
- Three actual component and bundle successor generations through the HIA
  syscall executable, comparing complete B1/B2/B3 bytes.
- Actual v9 execution of all four little/big-endian load/store combinations and
  the u64 return entry, with machine bytes compared to the current monolithic
  baseline built from the native roots.
- All 17 original keyword source and delivery tests in a separate physical
  historical source tree.

Each native invocation retains sealed input, raw output and a process-owner
receipt. Observation batches keep the existing 20-second work bound, 10-second
CPU limit and three-second cleanup bound. The generic seed filter has a different
capacity profile; successor keyword calls use the HIA keyword packer's own
executable delivery so their one-MiB public ABI stays intact.

`hia_selfhost_keyword_child_v2.py` accepts only its v2 request and reads exactly
the current table span. The original child remains unchanged for the old span.
Component observations do not grant current cold or whole-release qualification.

## Complete original 98-token/v8 domain

`hia_keyword_source_history_v1.json` holds 66 complete inputs and seven complete
Git directory objects proving their membership in actual main commit
`f501602a677fc4fc85ea8344299f1e94c1e555c4`. Both original test files remain identical
in the current checkout. The old compiler, contract, authoring files, HIA modules
and subprocess children are materialized together. Test bodies are not rewritten.

The prior `HIAKWT01` table has 98 entries and 5,296 bytes at offsets 1,016,592
through 1,021,888. Its full bytes and all token IDs map to the current dictionary
through eight explicit additions. Current scalar-constant storage occupies the
old region, so the old layout cannot qualify the current compiler.

```sh
python -B -m tools.hia_keyword_source_history \
  --compiler /absolute/observed-native-baseline.flat \
  --output /absolute/new-original-keyword-evidence
```

Supplying a native baseline runs all 17 original tests. Omitting it explicitly
runs 13 source-only tests and records that native delivery tests were not run.
Loaded, started and stopped IDs must match the complete selected plan; errors,
failures, skips and missing tests fail the gate. Parent and child both compare
complete retained membership, directory identities, nine-field leaf identities
and full bytes before and after execution. Descriptor traversal never follows
symlinks. Historical qualification never transfers to current native claims.

## Source controls

```sh
python -B -m tools.generate_hia_selfhost_keyword_modules --check
python -B -m tools.generate_hia_keyword_source_history --check
python -B -m tools.hia_merged_keyword_controls --report /absolute/current-keyword-source.json
python -B -m unittest tests.test_hia_keyword_current tests.test_hia_keyword_source_history
```

The v3 source fixture binds the current observer and native builder; the prior
v2 draft fixture is unchanged. Ten original tests run on current code, two fixed
table tests run on explicit prior data, and ten additional controls check the
complete 106-token layout. The separate 17-test historical replay proves the
whole original input domain independently of those two prior-data comparisons.
