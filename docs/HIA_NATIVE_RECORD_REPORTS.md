# Native HIA VerifiedProgram reports and component qualification

The execution results and exact artifacts below describe the original report
component generation. The [replacement and staged public integration continuation](HIA_NATIVE_RECORD_REPLACEMENT.md)
records the later owner-profile CI, nested-builtins correction, current source
identities, and their separate qualification. Earlier evidence is not transferred
to that successor source.

## Scope

This change adds compiled HIA control for `VerifiedProgram.as_dict`, `scalar_entrypoints`, `normalization_report`, and `report` to the record component on commit `1362c49315e136537e8153f181b473964f95d6bd`. It includes the generated HIA source, the mechanical CPython carrier, independent object and ABI qualification, and reproducible component CI.

The default public import has not been replaced by this component change. The supplied verifier, decoder, profile, and feature providers keep their own implementation and qualification responsibilities. This evidence does not establish complete program verification, full cold qualification, or retirement of every original public implementation.

## HIA ownership

`tools/hia_verified_record_report_source.py` authors the control tables. `tools/generate_hia_verified_record.py` integrates them into `examples/hia_bootstrap/verified_record.hepta`, which the pinned B3 compiler turns into native machine code.

HIA selects each global lookup, attribute access, item access, call, iterator step, branch, yield, dictionary field, and exception continuation. Arbitrary Python objects stay as CPython references in the carrier. The report methods do not call their original Python bodies or original nested generator-expression bodies.

| Public operation | HIA-controlled behavior |
| --- | --- |
| `as_dict` | Load the actual decoder before observing its argument; pass the actual current node/depth globals as ordered keyword arguments. |
| `scalar_entrypoints` | Observe export membership and item access; otherwise filter public function signatures using lazy, nested generator continuations. |
| `normalization_report` | Reverify through the supplied provider, preserve repeated structured-byte/schema accesses, and evaluate every output value in the original order. |
| `report` | Preserve revalidation, nested normalization, function/block counting, repeated feature/schema/structured-byte observations, and claim construction order. |

The carrier binds the actual globals dictionary and captured builtins dictionary through the existing `bind_payload_globals` interface. Each invocation retains those dictionaries, while modifications to their contents remain observable. A callable loaded before an argument remains the callable used for that call even if argument evaluation rebinds its global.

The `all`, `frozenset`, and `sum` dependencies receive lazy native iterators. The carrier does not precompute their iterables. This preserves partial consumption, ignored generators, late consumption, user exceptions, and mutations performed by replacement callables.

## Wire and lifecycle behavior

The separate `HIAVRQ01` request wire uses these modes:

| Mode | Meaning |
| --- | --- |
| 0–3 | The four public report operations, in the order listed above |
| 4 | Lazy scalar-entrypoint generator |
| 5–6 | Parameter and return-type predicate generators |
| 7 | Lazy block-count generator |
| 8 | HIA literal queries |
| 9 | Thrown-exception continuation for a generator |

Its workspace, effect, and literal headers are `HIAVRW01`, `HIAVRE01`, and `HIAVRL01`. Report effects occupy opcodes 128–155; the four methods use internal carrier modes 12–15. The existing record, payload-property, and state wires remain distinct, including the original record wire's refusal of mode 8.

The native generator carrier supports iteration, `send`, `close`, and `throw`. HIA distinguishes a never-started thrown StopIteration from a thrown StopIteration after execution began, preserving the latter's RuntimeError cause and context. Tests cover the deprecated multi-argument throw form, malformed arguments, reentry, and partial consumption.

A frame is marked closed before its references are retired, so a destructor cannot resume a partially cleared frame. Slot pointers are cleared before decref. Closed generators reject resumption with the same StopIteration behavior as the reference. CPython 3.12 retains a never-started closed generator's iterator until the generator itself is released; the carrier preserves that profile-specific lifetime. CPython 3.14 clears that frame immediately, matching its [`gen_close` implementation](https://github.com/python/cpython/blob/v3.14.4/Objects/genobject.c).

Both report and state iterator loops poll CPython's pending signal handler at a mechanical effect boundary. A raised exception becomes feedback to the selected HIA continuation. This keeps pure C loops interruptible without moving their semantic branches out of HIA.

The HIA table encoding groups byte columns into bounded scalar constants, and literal dispatch uses bounded batches. These changes fit the existing B3 source limits without increasing the compiler's workspace, output, or assertion budgets.

## Executed qualification

The final local qualification ran all ten commands and eight gates against one compiled image on CPython 3.12.14. All 22 pinned component inputs and the compiler remained unchanged during the run.

| Gate | Final actual result |
| --- | --- |
| Original object gate | 1,268 original/native pairs; zero original body calls |
| Original record ABI | 512 calls, 28 paths, 39 refusals, 14 literals |
| Original private construction | 10 isolated processes, all reaped |
| Payload properties | 86 pairs, 204 ABI calls, and 14 inputs using the actual native HIA SHA image |
| State/copy/pickle | 199 pairs; zero original body calls |
| State ABI | 1,763 calls, 24 paths, 436 fault controls, 43 refusals, 10 literals |
| Report object controls | 294 dynamic-object pairs plus 24 coupled JSON/SHA method pairs; zero original body calls |
| Report ABI | 8,815 calls, 132 ordinary paths, 8 throw paths, 814 fault controls, 51 refusals, 80 literals |
| Interrupt controls | Four CPU-bounded subprocesses: original/native scalar filtering and original/native state iteration |

Report comparisons observe dynamic mappings, repeated field reads, actual callable and builtins fallback, global rebinding, arbitrary property/provider results, malformed inputs, error order, marker identity, BaseException, StopIteration conversion, partial/late consumption, close/send/throw behavior, and destructor reentry. Native profiling rejects calls into all original record methods and their nested code.

The new close-created regression first failed against the earlier carrier: it released the iterator too early on CPython 3.12. The complete failed run and its source/image identities are retained, and the final run passes the same control after the lifetime fix. Observations are frozen at the call boundary; unrelated later cyclic-GC scheduling is not treated as a synchronous close event.

The unchanged original qualification scripts and budgets were not edited.

### Exact artifacts

- Compiler: 641,344 bytes; SHA256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
- Generated HIA source: 276,939 bytes; SHA256 `9c2cb15bb1cb201b4fd06e644b39b9981c7e1f63d50a6401c6e183f0bca72b64`; Git blob `f3d58427eeae7e015e5b9f00b7601ccaa3ad5e9f`.
- Native HIA image: 261,039 bytes; SHA256 `821467ae91e2eee8f5155bb606fa494da71c81db851340e0a6e612177730f4d1`. This is byte-identical to the independently compiled ROG CPython 3.14.4 image for these HIA tables.
- Final local carrier: 322,096 bytes; SHA256 `f2dc46067644eecd3e0434c5a43f3e459ea1f6037f8cff17023ce85cf35caa3f`.
- [Complete final component evidence](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/reports-components-cpython312-20261201.json.gz): 59,331 bytes; SHA256 `e7f4ed7f016e9c854b94e19f74f27f3a4c0471a35f6bb6b0f414a56b9ec4750d`.
- [Retained close-created failure](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/reports-close-created-before-fix.json.gz) includes the failed report, build, source pins, preceding gates, and logs.
- [Component bootstrap evidence](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/reports-bootstrap-cpython312-20261201.json.gz) includes the source manifest, original B0 receipt, and all three native generation receipts.

The final carrier's new lifetime and interrupt changes have completed the local 3.12 gate. The committed CI matrix independently repeats the complete gate on 3.12 and 3.14; a workflow definition alone is not evidence that either CI job has passed.

## Reproducible component CI

`.github/workflows/hia-native-record.yml` checks out the exact source commit and runs a CPython 3.12/3.14 matrix. It uses the existing frozen dependencies and GNU tools. The helper rebuilds B0 through the repository's existing `build_seed` boundary, then executes B1, B2, and B3 through `compile_stage`. Each of the three successors must independently match the fixed compiler size and SHA above. This exact helper was executed locally: all three generations matched, and its captured source manifest remained unchanged.

This component bootstrap records the existing Python B0 source closure. It neither regenerates nor overwrites `docs/HIA_SELFHOST_CORE_SUPPORT.json`, and it does not turn that native-owned support contract or the separate Core/full-cold workflow into a passing claim.

The workflow regenerates the actual record HIA, runs the unified component driver, verifies the independently observed native-image identity, and requires the generated source to match the checked-in source. Complete bootstrap and component artifacts are retained for seven days, including on failure.

Three log protocols provide recoverable bytes without requiring artifact ZIP extraction:

- `HIA_RECORD_SOURCE_V1`: generated HIA source.
- `HIA_RECORD_EVIDENCE_V1`: complete component evidence archive.
- `HIA_RECORD_BOOTSTRAP_V1`: complete bootstrap report/receipt archive.

Each stream has a JSON `META` line with byte count, SHA256, Git blob SHA1, and chunk count; numbered `CHUNK` lines contain at most 16,384 base64 characters; an `END` line repeats the SHA256. Archive bytes are published as raw base64 without recompressing an existing driver archive. The full source stream was independently decoded and compared byte-for-byte, including its Git blob identity.

## Remaining boundaries

The complete Python function/generator reflection surface, exact traceback objects, all allocation-failure schedules, and the interpreter's complete GC scheduling remain outside this component gate. Dependency-provider implementation retirement, default-import activation, the native-owned full cold contract, and whole-repository retirement remain separate work. The record component is not an authority that permits skipping a consumer's verification.
