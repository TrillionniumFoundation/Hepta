# Mainline source preimages and retained-reader integration

This source checkpoint extends the native mainline port. It preserves the
original port's first failed observation and its subsequent 32/32 record in
the separate hia-native-main-port-20261210-44de directory.

## Whole inputs

The new `tools/hia_native_mainline_audit_source_history.py` binds three complete
current source files to their exact 6727d9d predecessors, preserving all other
bytes and checking inverse plus forward replay:

| Source | Current bytes | Historical bytes |
| --- | ---: | ---: |
| hepta/hia_program_selfhost.py | 32,286 | 31,634 |
| hepta/hia_optimization.py | 38,884 | 38,560 |
| tools/hia_agent_native_transport.py | 13,345 | 13,116 |

Full SHA256 identities appear in `source-history-observation.json`. Physical
current captures remain current. The named historical data is not written to
the live source checkout and is not used as a current native source contract.
The old public/typed package reader, borrowed-u64 reader, and their fixtures
remain byte-identical.

The two new host-admission methods were moved unchanged into
`tests/test_hia_selfhost_host_admission.py`. The complete original
`tests/test_hia_program_selfhost.py` is restored to 52,005 bytes and SHA256
779b1829875aeba75a24d27e6d17414a56b5b0ecc5bc72f94c70d53a4192ed6c,
preserving its existing caller-history endpoints.

## Actual source checks

The first new selected run passed 38 tests in 2.185 seconds (outer observation
2.711667666 seconds). The final selected run additionally executed all ten
unchanged strict-wire tests and passed **48/48** in 2.237 seconds (outer
observation 2.758823521 seconds). Both retained the 120-second outer budget.
The local interpreter was Python 3.12.16. Full stdout, stderr, command, source
pins, and duration are recorded in the v1/v2 files beside this document.

The six new source controls exercise the actual unchanged public/typed
`roundtrip` reader on the complete selfhost preimage, check the unchanged
borrowed-u64 input identities, compare the independent pagination relation,
verify actual current captures, and bind the whole old reader and fixture
files. They do not claim that the full 544-input `PreparedInputs` constructor
or complete retained/default release suite ran on this source checkpoint.

## Separate ordinary-fixture hunk

`retained-supervisor-integration.patch` is based on public
a8c77836931c0c40820513c074677f539fbeff44, tree
477285195e706f423ab4426151f5cb6e18bd5069. Its original supervisor Git blob is
6df12ab1e815beedba20bb27b6c29ee1fc576550. The independent `git apply --check`
passed on those exact bytes. The hunk is kept separate because the Stage24
owner is extending the same supervisor.

Every existing top-level function, including `historical_buffers` and
`current_historical_buffers`, remains byte-identical. The original 21/22-row
selector and all original assertions/deadlines remain. A new ordinary fixture
entry explicitly adds three disjoint Python-source preimages, producing
24/25 rows before any separately owned Stage24 additions. The only existing
Fixture statement changed selects that new named composition function.

Integration must compose this three-file layer with the independently named
Stage24 additions, preserving both original selector domains and checking
disjoint memberships. This hunk has not been applied to the shared native
port checkout or the Stage24 owner's working source. No central source
inventory, MANIFEST, source map, contract, old product pin, or historical
receipt was regenerated here.

The actual integrated source still needs its original retained controls,
normal source producer, complete default release, wheel, installation, and
Worker gates. All native execution and whole-delivery qualification flags in
this checkpoint remain false.
