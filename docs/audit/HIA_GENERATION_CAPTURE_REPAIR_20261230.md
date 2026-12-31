# Generation source capture: same-call snapshot reuse

The generation producer now reuses immutable snapshots returned by the **same
invocation** of the base module's complete capture. It reads genuinely
additional source paths normally and retains the final fresh, complete
byte-and-metadata comparison for every source. This removes one redundant
capture pass without introducing a process, service or cross-request cache.

The patch is integrated against Hepta
`8f765f1076e22db59a133a315436529f590c5f10`. Its production function previously
had the same bytes as `bc2d9beef63b957dff2ad3ebc0f4997cb814fb85`.

## Preserved checks

The base capture still checks the complete source roster, compiler and four
owner source pins, directory traversal, symlink and regular-file policies,
ownership, permissions, link count, size, full contents and physical identity.
Its original two physical read passes remain. Generation retains the sorted
source union, schema, serialization, inclusive size bound, source lengths and
digests. Its final loop still calls the original `_read` for every base and
additional source and compares the complete snapshot.

Retaining the first snapshot makes the capture window stricter: a source
content change, same-byte inode replacement or mode change after base capture
is rejected instead of being captured as a newer local snapshot. These
function-level controls do not demonstrate a bypass of the old installed
selector's separate retained source-map or custody checks.

Only `capture_sources()` changes in the production AST. The source change adds
six lines and removes two; the other code file adds thirteen real-file tests.
No request, context, owner, installation, mapped-byte, terminal or cleanup
limit changes.

## Validation

| Run | Scope | Actual result |
| --- | --- | --- |
| Original function, final new test source | 13 new controls | 5 failures, no errors or skips |
| Isolated candidate | 13 new controls and all 25 existing boundary controls | 38 passed, no skips |
| Integrated production files | Five original generation/Core/JSON test modules | 133 passed, no failures, errors, skips or expected failures |
| Original support-contract generator and checker | Same 2,198 source members | Both exit 0; only the producer and its test digest changed |

The valid RED and isolated GREEN use the identical final test source. Three
RED failures concern the tightened capture window; two concern duplicate
reads. An initial incomplete fixture omitted the four owner sources and
raised `KeyError`; those records remain separately retained and are excluded
from the valid results. The new tests also cover actual additional sources,
late mutations before final verification, all source pins, inventory changes,
file policy, exact size boundary and a fresh independent later invocation.

The integrated suite used Python 3.12.16 and took 18.601035029 seconds. This is
a test duration, not a paired performance measurement. The 38-test and
133-test runs overlap and must not be added as unique coverage. No HIA native
image, new M3 chain or new MCP qualification was executed by these tests.

Reproduce the integrated controls from this checkout:

```sh
python3 -I -B tools/generate_hia_selfhost_contract.py --check
python3 -B -m unittest -v \
  tests.test_hia_module_compiler_v9_generation_installation \
  tests.test_hia_module_compiler_v9_generation_json \
  tests.test_hia_module_compiler_v9_generation_core \
  tests.test_hia_module_compiler_v9_core_producer \
  tests.test_hia_module_compiler_v9_generations
```

## Removed work and its limits

A one-shot comparison against the real 1,198-file inventory used the original
reader and pins. Both complete 192,357-byte source maps were identical, as
were all ordered snapshot byte strings and physical identities.

| Observation | Original | Candidate |
| --- | ---: | ---: |
| Unique files | 1,198 | 1,198 |
| Unique source bytes | 19,444,068 | 19,444,068 |
| Complete `_read` calls | 4,792 | 3,594 |
| Returned bytes across those calls | 77,776,272 | 58,332,204 |

This establishes one removed pass in this function, not a 25% improvement in
complete Worker latency. In the separate original installation-discovery
cProfile, the removed initial generator accounted for 3,594 of 47,570 `_read`
calls and 0.138731395 seconds of instrumented cumulative time. The final
3,594 reads, attributed to the parent function and taking 0.130207959 seconds,
remain. These caller labels correct the reversed labels in the first private
diagnostic summary. The full capture time includes nested base capture and
cannot all be counted as a benefit.

The diagnostic did not run this candidate; its instrumentation and preceding
full source snapshot affect timing. It was installation discovery only, not a
complete `hia_read` request. The exact new source pair must independently pass
the original M3, Worker and MCP gates. The cancelled 60-minute JSON workflow
remains HOLD.

## Evidence

- [Repair, RED/GREEN and integrated records](HIA_GENERATION_CAPTURE_REPAIR_20261230.json)
- [Corrected original installation-discovery profile](HIA_JSON_DISCOVERY_PROFILE_20261230.json)
- [Original MCP journal and RPC cost classification](HIA_RUNTIME_JSON_READ_COST_20261230.json)

The raw logs and original profile remain retained separately. Public records
contain complete hashes and explicit scope without private host paths,
transport credentials or reconstruction of missing terminal records.
