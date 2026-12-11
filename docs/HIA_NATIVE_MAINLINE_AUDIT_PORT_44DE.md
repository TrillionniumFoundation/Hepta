# Mainline audit repairs on the native development line

The native source at `6727d9d655e8465c165568669fd1ea4976cdf773` and the
mainline repair head `fb52a84da2fab2687c1d08077c4a95dc72610e77` share the
earlier ancestor `421c2ca28c664cedc14fe3b840bedaa29f9d47c8`. Mainline PR
#1245 merged as `b9c63fce45f2b85f7770c0c517dc485aee9fbab1` after its 12
check-runs passed. Those results do not automatically qualify the distinct
native development source. This patch ports the four relevant repairs while
retaining the native line's additional behavior.

## Changes

- MCP pagination ends when `nextCursor` is absent. An empty opaque string is
  forwarded; a present null is rejected. Existing page, byte, tool, cycle,
  operation-key and total-deadline controls remain.
- Short exact builtin ASCII string literals use equality for schema const,
  enum and tagged-union discrimination. All other comparisons retain the
  selected wire owner. Actual request, artifact and response encoding is
  unchanged.
- The optimization checker binds the current 40-file shared Core admission
  inventory and its declared helpers, giving 48 distinct source files. The
  native branch's solver-environment, solver-identity and loaded-source
  helpers remain included. Its existing selected scalar-symbolic and CNF
  image bindings remain unchanged. This is source provenance, not a proof
  of complete loaded-code custody or checker correctness.
- The explicit compiler adapter admits Linux x86-64 LP64, little endian,
  memfd and sealing support before input/output/child effects. `fcntl` loads
  after admission. Both existing x86-64 and AArch64 output profiles keep their
  Linux x86-64 compiler host requirement, original budgets and seals.

The newer standalone `hia_core_api.build_core` still accepts only its explicit
direct native backend. It is not given a retired `backend="selfhost"` selector.
The compiler-adapter tests call `build_program_selfhost`, which owns the
behavior being tested.

## Historical source controls

The complete old MCP deadline fixture remains byte-identical. The separately
named `tests/hia_mcp_pagination_source_history.py` binds the whole current
13,345-byte transport to the complete 13,116-byte predecessor by one exact
pagination edit, checks both full SHA256 identities, and checks forward replay.
The original deadline-history test then applies all its original assertions to
that explicitly named predecessor. It retains the same historical fixture,
strict lexical parser checks and original strict-wire test bodies. The live
transport used by ordinary protocol tests is the current source.

## Actual verification

The first local attempt exposed two porting issues: the mainline test used the
retired generic API selector, and the unchanged deadline fixture rejected the
new physical transport. Its partial tool observation is preserved and is not
presented as a complete raw log or a successful run.

After selecting the actual compiler-adapter entrypoint and adding the complete
named pagination source relation, the selected suite passed **32/32** tests:
20 pagination/deadline/source-history, 6 schema-literal, 4 source-inventory and
2 compiler-adapter host-admission tests. The unittest duration was **2.234 s**;
the complete outer observation was **2.634183413 s**, within its 120-second
budget. Original child limits remain. Full stdout/stderr and the execution
record are in `evidence/hia-native-main-port-20261210-44de/`.

The local interpreter was Python 3.12.16. A separate workflow executes the same
selected controls on Python 3.12.14 with a fixed jsonschema dependency; a local
result is not a claim that that hosted run has already succeeded.

## Integration boundary

This is a source-only checkpoint. No old native contract source map, product
pin, cold receipt or release qualification is rewritten. The two new test
modules and the historical-source helper must be registered with the final
development-support inventory during integration. The actual source producer
must regenerate the current native source contract after this patch and the
stage20/24/27 successor repairs have been combined.

The complete current default release, wheel installation and native Worker
lifecycle still require their original gates on that exact integrated source.

## Subsequent complete historical inputs

The new `hia_native_mainline_audit_source_history` layer binds complete
selfhost, optimization and transport preimages without modifying the original
public/typed package reader, borrowed-u64 input reader, or their fixed fixtures.
The two host-admission tests now live in a separate module so the complete
52,005-byte original selfhost test source and its caller-history pins remain
unchanged. The earlier first-failure and 32/32 records above remain intact.

The subsequent source gate passed 48/48 tests, including all ten unchanged
strict-wire methods and six new whole-source continuity controls, under the
same 120-second budget. The full record and a separate ordinary retained
supervisor integration hunk are under
`evidence/hia-native-mainline-history-20261210-44de/`. That hunk preserves the
original 21/22 rows and adds three disjoint inputs at a new named fixture
boundary. It remains separate for integration with the Stage24 owner; this
checkpoint does not claim the complete retained or native release gates.

Final registration must include the new source-history helper, host-admission
test module and source-history test module in addition to the port's earlier
new test/helper files. Central registration and native contract production
remain the responsibility of the final integrated source producer.
