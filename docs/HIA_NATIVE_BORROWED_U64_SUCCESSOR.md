# Native borrowed-u64 compiler and error-route successor

This change adds the explicit `selfhost_flat_u64` module profile to the x86-64
HIA compiler and replaces the active assembly prefix of the NDU rank error
route with ordinary HIA control flow. The complete original renderer remains
inside the HIA module. The packer copies the complete compiler output and no
longer prepends assembly or patches a call into that prefix.

This is a qualified native component and a prepared source successor. It is
not a successful whole cold replay, ordinary release, installed source rebuild
or installed Worker qualification. The support declaration keeps those
claims separate.

## Language and ABI boundary

The new profile requires the first public function to have exactly
`(readbuf, mutbuf, mutbuf) -> u64`. The existing six System V AMD64 pointer and
length arguments remain unchanged; the result uses all 64 bits of RAX.
Ordinary flat modules, `selfhost_elf` and `selfhost_exec` keep their exact u32
entry requirement. Combining the new module profile with exports is refused.

The compiler introduces no syscall, raw pointer, indirect call, atomic or new
effect operation. Its existing scalar, version, effect and loan checks still
apply. The x86-64 emitter already moves the complete result slot into RAX, so
this successor changes source parsing and entry verification without adding
machine instruction templates. The AArch64 author explicitly selects the
retained `borrowed-u32-v95` source profile; its three existing generated HIA
sources remain byte identical. AArch64 execution of the new profile is not
claimed.

The compiler has 127 functions, 1516 blocks and 8169 operations. The original
limits of 128 functions, 1536 blocks and 8192 operations remain unchanged.

## Recorded native construction

`HIA_NATIVE_BORROWED_U64_CONSTRUCTION_V1.json` records the actual independent
seed and native compiler calls, error observations, native source-builder
construction, small and wide kit construction, and exact NDU graph inverse.
It is evidence of those bounded observations, not a replacement for a fresh
execution receipt.

| Product | Bytes | SHA-256 |
| --- | ---: | --- |
| Current selfhost source | 475486 | `d128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b` |
| Native B1 = B2 fixed point | 646696 | `cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03` |
| HIA error route | 162312 | `7d92a6211f032850c84a102bf01ca8627916b1dffd3c7c0f687abc5824be41b2` |
| Rank engine | 4568567 | `3540dd2b221be36619bf742c194b752fc438bf463e94a5d41cedaabac41984fb` |
| Source builder | 819827 | `a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb` |
| Small kit body | 703965 | `c45139191c460d7da37288bc9b0b405886aa441240a7b47dbe927fd12cc1135b` |
| Wide kit body | 702223 | `6d898ad7ebba955a004608748279871770cf7ce225924dbbf7db85323029daa5` |

The component campaign makes 67 native compile calls and checks 1050 complete
old/new error observations. Each observation compares the return value, whole
output and whole workspace, including guards and immutable input. It also
checks full-width integer boundaries and runtime-dependent arithmetic, the
old u32 and executable profiles, forbidden entry shapes, scalar/effect/version
and loan refusals, malformed packer frames, and actual executable stdout. The
new compiler recompiles the original selfhost source to its exact retained
original compiler image. Two independent rank and kit constructions reproduce
the same complete products.

Run the public component gate from the integrated repository:

```sh
python -I -B tools/qualify_hia_borrowed_u64.py \
  --source-root "$HIA_SOURCE" --output "$HIA_U64_OUTPUT/component"

python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_borrowed_u64_profile tests.test_hia_borrowed_u64_bindings \
  tests.test_hia_borrowed_u64_export tests.test_hia_borrowed_u64_descriptor
```

`HIA_SOURCE` must be an absolute actual checkout, and the output must be new.
The original source objects must be present locally at
`e9cf979a62b01537c05c9a96ff3880b5e181153e`. The gate reads three exact original
blobs with object replacement and lazy fetch disabled, and checks their complete
pins. `--reference-root` can select another local repository retaining those
same objects. It cannot select different reference content.

## Exact source and recipe lineage

`tools/hia_borrowed_u64_release_binding.py` binds all fourteen current release
graphs to the actually constructed compiler and kits. Twelve also bind the
actual new source builder. Its 138 compiler/kit edits and 24 builder literal
edits change only typed identity assertions and kit object boundaries. Complete
inverse reconstruction recovers each retained current graph. Node counts,
publication counts, operation order, business assertions and budgets remain
unchanged. `HIA_NATIVE_BORROWED_U64_RELEASE_BINDING_V1.json` pins the complete
before/after graphs, edits, construction record and retained lineage records.
The eight-node NDU evaluator identity successor is recorded separately in the
construction record and produced by the existing NDU recipe author.

The original C2 service construction has seven pre-cold stages. Its exact
source construction must be retained: calling the generic earlier cold author
would restore an obsolete complete-VM stage. The explicit successor is
`tools/hia_borrowed_u64_cold_profile.py`, with profile
`inline-read-guarded-word-c2-service-borrowed-u64-v1`. It proves complete inverse
metadata and phase-catalog identities, checks the actual current compiler and
all sixty physical plans, and retains the existing seven construction plans
and recipe byte for byte.

Only the reference-core compiler block-count assertion changes, from the
actual previous count 1514 to the actual current count 1516. Its plan retains
504 nodes; the other 59 qualification plans are unchanged. The whole cold
budget remains 180 seconds with 3 seconds for cleanup. No phase, business
assertion, resource limit or historical fixture is removed.

The native cold CLI takes its report profile from the bound descriptor. The
selected 59-root bundle recipe therefore carries the same
`selfhost-core-linux-x86_64-v96-borrowed-u64-flat` profile as the source
contract and native report admitter. This is a typed data-field successor:
only 16 bytes inside the existing 48-byte ASCII profile change. The complete
307168-byte recipe retains its 59 roots, 60 phases and 907 bindings. Its inverse
recovers every byte of the retained 59-root recipe before the existing 57-root
and earlier inverses run. All seven construction graphs remain byte identical.
Neither the Python chain observer nor the native report admitter accepts the
old profile for the new contract.

The physical recipe can be reproduced by ordinary HIA compiled through the
fixed original computational seed roots. The HIA producer checks the entire
256-byte input header, copies the whole recipe and writes only the declared
profile data. Its five actual native calls perform assembly, projection,
machine emission, filter packing and execution. The canonical typed data
composition independently checks the complete result and inverse; it does not
stand in for that native execution. Use the directory containing the original
seven-root receipt and images as `HIA_ORIGINAL_ROOTS`:

```sh
python -I -B tools/hia_borrowed_u64_cold_profile.py \
  --source "$HIA_SOURCE" --bootstrap "$HIA_ORIGINAL_ROOTS" \
  --author-bundle-recipe "$HIA_U64_OUTPUT/bundle-authoring"
```

Run this source-authoring step before freezing and capturing the committed
inputs. It accepts only the exact retained or current recipe and records all
native inputs and outputs in a new evidence directory. It uses no target or
successor compiler and grants no cold or delivery qualification. The source
contract must then be produced by the independent native contract producer;
the fresh seven-stage construction derives the actual descriptor and bound
entry from these source bytes.

The native authority keeps exactly 1911 paths and the source contract keeps
1910 non-self identities. The final proposed contract is produced by the
independently seeded native HIA contract producer. A final merged source-map
calculation is preparation evidence; the integrated checkout must still be
recaptured physically by the public preparer below.

## Physical preparation and native delivery

Use a committed integration checkout and fresh absolute output paths. Set
`HIA_SOURCE` to that checkout, `HIA_HEAD` to its full commit ID,
`HIA_ROOT_RECEIPT` to the existing original seven-root receipt, and
`HIA_U64_OUTPUT` to a new parent for the run. Execute these commands from
`HIA_SOURCE`:

```sh
python -I -B tools/hia_native_cold_preseed.py \
  --source "$HIA_SOURCE" --output "$HIA_U64_OUTPUT/preseed" \
  --root-receipt "$HIA_ROOT_RECEIPT"

python -I -B tools/hia_borrowed_u64_prepare.py \
  --frontend-vm-profile inline-read-guarded-word-c2-service-borrowed-u64-v1 \
  --source "$HIA_SOURCE" --base "$HIA_HEAD" \
  --preseed "$HIA_U64_OUTPUT/preseed" --output "$HIA_U64_OUTPUT/preparation"

python -I -B tools/hia_native_cold_construct.py \
  --source "$HIA_SOURCE" --head "$HIA_HEAD" \
  --preparation "$HIA_U64_OUTPUT/preparation" \
  --preseed "$HIA_U64_OUTPUT/preseed" --output "$HIA_U64_OUTPUT/build"
```

The explicit preparer retains the complete original preparation main body and
requires an exact inverse of the selected AST. It adds only this profile's
construction author, release identity binding and data-only controls. The
native contract producer, process ownership, source recapture, original
physical checks, sixty phases and original deadlines remain in place. It does
not invoke the candidate compiler to produce the source contract.

After the seven-stage native construction has succeeded, run the ordinary
public commands on that same frozen source and its actual outputs:

```sh
"$HIA_U64_OUTPUT/build/toolchain/hia-cold" \
  --source "$HIA_SOURCE" --output "$HIA_U64_OUTPUT/cold" \
  --toolchain "$HIA_U64_OUTPUT/build/toolchain" \
  --bundle "$HIA_U64_OUTPUT/build/toolchain/cold-bundle.hiadat"

"$HIA_U64_OUTPUT/build/toolchain/hia-source-bootstrap" \
  --source "$HIA_SOURCE" --cold "$HIA_U64_OUTPUT/cold" \
  --bootstrap "$HIA_U64_OUTPUT/build/bootstrap" \
  --output "$HIA_U64_OUTPUT/source-bootstrap"

"$HIA_U64_OUTPUT/source-bootstrap/hia-release-build" \
  --output "$HIA_U64_OUTPUT/release" \
  --compiler "$HIA_U64_OUTPUT/cold/qualification/base/B3.flat" \
  --cold-report "$HIA_U64_OUTPUT/cold/final-cold.json" --source "$HIA_SOURCE"
```

The component fixed point is not an admitted B3 receipt. After the complete
cold run, rerun the component gate with
`--compiler-flat "$HIA_U64_OUTPUT/cold/qualification/base/B3.flat"` and a new
output. That option checks and exercises the exact actual supplied image; the
separate whole cold report supplies its provenance. Ordinary release
installation, installed whole-source rebuild and installed Worker acceptance
remain required. Existing source/gate workflows are retained; this explicit
new profile does not silently replace their historical acceptance source.

For the installed native Worker, the existing public eleven-tool campaign
accepts the actual installed runtime's reviewed MCP argv:

```sh
python -B tools/hia_agent_native_qualification.py \
  --campaign-id "$HIA_U64_CAMPAIGN_ID" \
  --mcp-command-json "$HIA_REVIEWED_MCP_COMMAND_JSON" \
  --cwd "$HIA_INSTALLED_WORKING_DIRECTORY" \
  --output "$HIA_U64_OUTPUT/installed-worker.json"
```

Select that argv from the actual installed manifest. A hosted in-process
service run is a different mode. The scripted loop requires complete scalar-u8
equivalence proofs, complete planned workload, actual artifact reduction,
adoption, stale adoption refusal and rollback. It retains each request intent
and result. A new campaign uses a new identity; uncertain original requests
are recovered under their original identity and store. This command is an
available public acceptance entry, not a claim that the historical missing
39-call campaign has been recovered.

## Assembly removal boundary

`tools/hia_ndu_rank_native_owner_error.S` is no longer consumed by the new
error packer's machine construction. It remains an exact retained reference
in the 89-source NDU contract and the 1911-path native authority. This change
does not delete it or conceal it as a HIA machine-byte constant. Removing that
reference is a separate reviewed authority and package membership successor,
after the complete new delivery chain has succeeded. The repository's other
assembly adapters remain outside this component's claim.

## Exact host dependencies and original limits

Development preparation uses Linux x86-64, Python with assertions enabled,
Git, GNU `as` and `objcopy`, and `strace`. The original source-derivation
workflow selects Python 3.12.14 and `jsonschema==4.26.0`; the existing native
default installation workflow additionally selects `setuptools==78.1.1` and
`wheel==0.46.3`. The native processes need their existing `memfd`, sealing,
`execveat(AT_EMPTY_PATH)`, executable mappings and process-ownership operations.
The actual tracing preflight must pass. Outputs need sufficient physical space
for complete source copies and retained native journals; these commands do
not discard failed evidence or enlarge a deadline when a host is too slow.

| Entry or stage | Original work limit | Existing observer/cleanup boundary |
| --- | ---: | --- |
| Native preseed and frontend construction calls | 30 s per actual call | Existing constructor unchanged |
| Preparation module calls | 120 s per call | Original process ownership and cleanup |
| Preparation native contract producer | 30 s | Original process ownership and cleanup |
| Seven-stage construction | 180 s | 360 s observer; 3 s native cleanup |
| Native source export | 60 s for each of modes 0 and 1 | Exact 128-byte export receipts |
| Full cold replay | 180 s | 360 s observer; 3 s native cleanup |
| Post-cold bootstrap | 180 s | 360 s observer; 3 s native cleanup |
| Ordinary release | 1800 s | 1830 s observer; 3 s cleanup |
| Install and verify | Existing operation contract | 360 s per stage; 3 s cleanup |
| Installed whole-source rebuild | 1800 s | 1830 s observer; 3 s cleanup |
| Native wheel | 3600 s | 3600 s stage boundary; 3 s cleanup |
| Original 47-selector historical gate | 900 s | Original 393 methods retained |

The default distribution bridge retains eight native stage limits. Its outer
observer allowance is 9114 seconds for the whole fresh eight-stage request,
8751 seconds when that request reuses an admitted cold directory, and 756
seconds for cold-only construction. These are the existing sums plus transport
and cleanup allowances; they do not replace an inner native deadline.

## Original seven-root receipt

The authoritative acquisition procedure is the step "Bind the clean exact
source and original construction roots" in
`.github/workflows/hia-native-source-derivation.yml`. It obtains carrier commit
`10d5d035788cf61cad9db5cb83063d4d0e777fa7`, requires its sole parent
`5622dafbcfa10ad0c6f99214994ee7dcf71523e0`, and checks that parent's tree
`3987d656b5baf0138abe2ad8500f798a72bd45f5`. It checks each complete commit/blob
object and all seven fixed executable sizes and SHA-256 values before writing
new protected files and `original-roots.json`.

If those objects are not local, the workflow's exact acquisition command is:

```sh
git fetch --no-tags --depth=2 origin 10d5d035788cf61cad9db5cb83063d4d0e777fa7
```

Run that existing workflow extraction block against the selected clean source,
with `GITHUB_WORKSPACE`, `HIA_EXPECTED_HEAD` and `HIA_DERIVATION` bound to the
actual checkout, commit and a new output directory. Its resulting receipt is
`$HIA_DERIVATION/original-roots/original-roots.json`; retain `custody.json` and
the original seven images with it. A receipt transported to another machine
must name the exact copied and reread local files. An older successful cold
report is not an original-root receipt. The current runtime bootstrap contains
derived driver/owner images and is also not interchangeable with these seven
original construction roots.

## Physical native-only chain and distribution publication

The public native commands above can be observed as a complete source-export,
cold, ordinary release, installation and installed rebuild chain using the
existing observers. This route physically exports exactly the 1911 captured
authority files before those product calls:

```sh
python -I -B tools/hia_native_cold_export.py \
  --source "$HIA_SOURCE" --build "$HIA_U64_OUTPUT/build" \
  --preparation "$HIA_U64_OUTPUT/preparation" \
  --output "$HIA_U64_OUTPUT/native-source"

python -I -B tools/hia_native_cold_chain.py \
  --source "$HIA_SOURCE" --head "$HIA_HEAD" \
  --preparation "$HIA_U64_OUTPUT/preparation" \
  --build "$HIA_U64_OUTPUT/build" --export "$HIA_U64_OUTPUT/native-source" \
  --output "$HIA_U64_OUTPUT/production" --release-format auto
```

Select this observed chain or the individual product commands as appropriate
for the actual run; successful prior stages must retain their original
identities. `--stop-after-cold` has its explicitly limited scope. The full
observer checks the installed package bytes, all installed members and the
complete installed rebuild, and leaves whole Worker acceptance separate.

Default PEP/native distribution additionally needs fresh committed bootstrap
and frontend publications. The old frontend `sources.hiasxm` binds the old
selfhost source, so it cannot be reused for this successor. First export the
actual seven-stage construction through the new explicit reader. Set the
three report hash variables below to the SHA-256 of the actual corresponding
preseed, preparation and build JSON bytes; set `HIA_TREE` to the exact commit's
tree. All inputs remain at their original physical locations.

```sh
python -I -B tools/export_hia_borrowed_u64_bootstrap.py \
  --source-profile inline-read-guarded-word-c2-service-borrowed-u64-v1 \
  --source "$HIA_SOURCE" --expected-head "$HIA_HEAD" --expected-tree "$HIA_TREE" \
  --preseed "$HIA_U64_OUTPUT/preseed" --preseed-sha256 "$HIA_PRESEED_SHA" \
  --preparation "$HIA_U64_OUTPUT/preparation" --preparation-sha256 "$HIA_PREPARATION_SHA" \
  --build "$HIA_U64_OUTPUT/build" --build-sha256 "$HIA_BUILD_SHA" \
  --output "$HIA_U64_OUTPUT/bootstrap-publication"

python -I -B tools/author_hia_native_distribution_frontend.py \
  --source "$HIA_SOURCE" --expected-head "$HIA_HEAD" --expected-tree "$HIA_TREE" \
  --output "$HIA_U64_OUTPUT/frontend-authoring"

python -I -B tools/construct_hia_native_distribution_frontend.py \
  --source "$HIA_SOURCE" --expected-head "$HIA_HEAD" --expected-tree "$HIA_TREE" \
  --bootstrap "$HIA_U64_OUTPUT/bootstrap-publication/bin" \
  --bootstrap-manifest "$HIA_U64_OUTPUT/bootstrap-publication/manifest.json" \
  --bootstrap-manifest-sha256 "$HIA_BOOTSTRAP_MANIFEST_SHA" \
  --initial-root-receipt "$HIA_ROOT_RECEIPT" --initial-root-receipt-sha256 "$HIA_ROOT_RECEIPT_SHA" \
  --authoring-report "$HIA_U64_OUTPUT/frontend-authoring/report.json" \
  --authoring-report-sha256 "$HIA_FRONTEND_AUTHORING_SHA" \
  --output "$HIA_U64_OUTPUT/frontend-construction"
```

The new export reader requires the actual new preparation selection receipt.
Preparation captures all eight declared selector, profile, test and evidence
inputs and checks their bytes and physical identities again before success.
Export checks those inputs against both the actual preparation commit and the
selected current commit. Its exact metadata inverse then invokes the complete
unchanged original export metadata/catalog assertion. It retains every other
original root, native producer, source, stage, process and publication check.

Publish the exact `bootstrap-publication` and
`frontend-construction/frontend` products into the repository's existing
`native/bootstrap/linux-x86_64` and `native/frontend/linux-x86_64` locations,
preserving their complete inventories and protected executable modes. This is
a separate artifact publication commit after construction, not a change to
the 1911-path authority. The adapter requires those manifest bytes to be
committed and the checkout clean; editing a manifest pin without constructing
its claimed products does not satisfy this sequence.

From that committed publication checkout, the existing full default gate is:

```sh
python -B tools/qualify_hia_native_default_distribution.py \
  --source "$HIA_SOURCE" --output "$HIA_U64_OUTPUT/default-installation" \
  --build-default
```

It executes the omitted and explicit-false default PEP paths, two actual native
builds, complete wheel installation/readback and the original seven CLI cases.
The actual installed Worker/MCP campaign remains the separate public entry
documented above. None of the newly added source-selection controls declares
these production stages successful before they run.
