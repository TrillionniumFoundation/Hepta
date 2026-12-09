# F7 background status ABI and package source history

The completed background status ABI repair is the graph from
`384fb9a7ea57d65ab674fe8b54bb771dfa6efe9e`, integrated on public source head
`183e4a014b453c92f6f9769527005381dd1b327b`. It checks the full current borrowed-u64
error image and constructs the exact retained status ABI image from two verified
extents. It leaves all original business and publication assertions intact.
The F9 SafeCore draft is not part of this successor.

The original December 9 package v1 helper and JSON profile remain byte-for-byte
unchanged. The new F7 package reader records complete inverse and forward source
relations to their `9380a296548a6f85f16686d3ad4d984e116dbeae` endpoints. It preserves
all original v1 and borrowed-u64 test assertions. Named historical data views
contain the original manifest, native contract and test source; current physical
capture dictionaries continue to hold actual current bytes, modes and inodes.

The package declares the F7 helper, source profile, controls, instructions and
native-production record, plus the two process ownership test files from the
integration parent. Existing unrelated integration changes remain current. This
relation does not claim that every development file in the repository is still
at the historical package endpoint.

## Pending source relation and actual native binding

`pending_native_contract` is a truthful preparation state. In that state the new
reader permits inspection of complete source predecessors, but refuses current
package inventory and caller qualification. It does not invent a new native
contract, accept the old contract for the changed graph, or claim a passed
native release. Source-only checks can pass while native qualification is pending.

The contract successor must keep all 1,910 original source identities, changing
only `examples/hia_bootstrap/release_stage_background_core.hiastd`, from SHA-256
`6d57143d20f7a48c174baf614d7e87467f93f0853fdc3131d339099f217a02aa` to
`5089b857e6c834df418bf0ab36849075724c46829e9d7ee377fb8692c975419f`. All other native
contract fields must equal the original. A separate native change requires its
own reviewed successor; it cannot be hidden in this F7 seal.

## Commands

Run from the selected, committed source checkout. Use new output directories.
`PRESEED` is the original preseed directory containing its complete `report.json`
and actual native `hia-source-contract` product.

```sh
SOURCE=$(pwd -P)
BASE=$(git rev-parse HEAD)
python -B -m tools.hia_background_error_status
python -B -m unittest -v tests.test_hia_background_error_status tests.test_hia_borrowed_u64_bindings tests.test_hia_borrowed_u64_export tests.test_hia_f7_package_successor
python -B tools/hia_borrowed_u64_prepare.py --source "$SOURCE" --base "$BASE" --preseed "$PRESEED" --output "$PREPARATION" --frontend-vm-profile inline-read-guarded-word-c2-service-borrowed-u64-v1
python -B tools/generate_hia_f7_package_successor.py --source "$SOURCE" --preparation "$PREPARATION" --preseed "$PRESEED"
python -B -m unittest -v tests.test_hia_f7_package_successor tests.test_hia_audit_package_successor tests.test_hia_borrowed_u64_ndu tests.test_hia_current_caller_input_profile tests.test_hia_current_caller_physical_inventory
```

The original native preparer generates the contract by running the actual HIA
producer under its original 30 second work bound. Its successful receipt must
retain seven initial construction stages, sixty qualification phases and all
original source recapture checks. The package author only reads that contract.
It checks the actual native stdout, native executable, original preseed,
complete producer input, original deadline and completed process ownership;
then it binds those complete records into the package source relation. It writes
only the successor profile, production record and the reader's exact profile pin.

The source-history author uses the fixed original Git object by default. A
`--previous-root` directory can supply the same explicitly pinned old files when
the original Git object is unavailable. It is not a selectable predecessor.
To refresh a pending relation before native preparation, run the author without
`--preparation` and `--preseed`; this is refused if the native contract has already
changed. The command never writes `docs/HIA_SELFHOST_CORE_SUPPORT.json`.

After native binding, commit the actual contract and the three updated package
relation files together, then run the unchanged full native default distribution
gate on that exact source. A successful package relation is not cold, release,
installed-rebuild or retirement qualification. The earlier 31 component controls
and the original release exit 65 observation are evidence of their stated scopes;
the fresh full release result remains decisive.
