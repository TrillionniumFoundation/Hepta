# Native cold driver syscall frame

This change specializes only the qualification driver's fixed syscall-frame
helper. The existing byte/word `put` helper and the complete original `call`
body remain intact. When the work view has at least 8 bytes and the output
view has at least 64 bytes, nine ordered native word stores replace nine
guarded helper calls. All scalar arguments are captured before either view
is written. Short views execute the original body, including partial writes
before the first trap. The original `word=False` authoring profile is exact.

The independent comparison starts from integration commit
`edaab986511d1d7ee2f3529be041f8f020512532`. Removing the single new guard
must reconstruct the entire original author source, assembly and native
machine image at their pinned SHA-256 values. Only the emitted `call`
function changes; the syscall capsule and driver packer do not change.

## Observed results

Fresh construction used the four pinned native seed roots for 51 native
assembly, projection, compilation and packing invocations. The old policy
reproduced SHA-256
`033cbeae835b5ee70b867cce824106070f26dab1ee2698b3de653e5eb076c4c7`.
The new policy is
`d32d7ec936f7d648e3d69f12289652b62b0a5a3af1e121727b1f3ddbd396e7e4`.
Both complete executables also matched an independent mechanical ELF
packing comparison.

All 2,814 native memory controls passed. They compare every byte of the
shared 512-byte allocation, not just the logical result. The controls cover
143 overlapping-view placements, 70 source/argument aliases, 2,340 short
output/work combinations, 216 short-source reads, and 45 poisoned owner
allocations. Forked children preserve SIGILL and the original partial
writes. An independent ordered-byte oracle identifies the first failing
view and offset and verifies that no following store happened.

Four actual sealed-fd plans, containing 34, 258, 258 and 258 nodes, passed
under both complete native executables. The complete physical journals
and 64-byte receipts agree byte for byte; all eight executions exited zero
with empty stderr. The frame-only CPU benchmark ran six alternating-order
samples of 200,000 calls for each of three alias layouts. The median new/old
CPU ratios were 0.340, 0.297 and 0.344. These are component measurements.
The short complete plans have mixed wall-time results and do not establish
a full-chain speedup.

The current native preseed then passed all 53 invocations. Native source
preparation regenerated both recipes twice with exact equality, retained
all 1,293 source paths and all 60 phases / 479,882 qualification nodes,
and regenerated the release contract through the native contract producer.
Its only additional production source change was the driver's digest in
`docs/HIA_SELFHOST_CORE_SUPPORT.json`. Eight source/guard regression tests
and the exact native release-contract check passed.

## Evidence and scope

`verification.json` contains the complete successful component report,
preseed/preparation identities, test result, failure chronology and archive
manifest. `component-evidence.tar.gz` retains the successful native products,
construction record, all 2,814 case observations, complete plan journals and
receipts, earlier failure records, and current source-preparation evidence.
Archive members are pinned individually and the archive is pinned as a whole.

The first observer attempt was rejected because its generated test module
identifier contained a hyphen. The second passed all native memory controls
but the observer's CPython distribution lacked named `fcntl` constants.
The third used the same Linux sealing ABI values already used by the
existing native-plan verifier and passed the complete gate. Earlier failure
reports and stderr remain in the archive; they are not represented as passes.

Whole cold qualification and whole native delivery remain **false** here.
The original 240-second outer budget, 180-second inner budget, 3-second
cleanup, all 60 phases, lossless journals and mandatory execution trace are
unchanged. The local baseline's ptrace denial is retained separately in the
archive. This component result does not admit an untraced cold execution.

To reproduce the component controls on Linux x86-64:

```sh
python -B -m unittest tests.test_hia_cold_driver_frame tests.test_hia_cold_guarded_write -v
python -B -m tools.qualify_hia_cold_driver_frame \
  --bootstrap native/bootstrap/linux-x86_64/bin \
  --output /tmp/hia-driver-frame-independent
python -B -m tools.generate_hia_selfhost_contract --check
```

The output directory must not already exist. The original traced full-cold
gate must be run independently on the published source before any whole
cold or delivery claim.
