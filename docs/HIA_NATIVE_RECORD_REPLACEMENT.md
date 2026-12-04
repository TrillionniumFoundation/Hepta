# Native record replacement and staged public integration

## Qualified scope

This continuation adds HIA-owned dataclass replacement and exercises the complete
record component through an ordinary `hepta.hia_program` import in isolated staged
installation directories. It is based on
`0ad6d02b37615f4b1f49d8fa13cdd091c0a6fdf0`.

The checked-in original `hepta/hia_program.py` remains byte-identical: 46,928 bytes,
SHA256 `9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d`.
The B0 reference boundary, original object/ABI/private gates and their budgets,
native command wheel, native-owned selfhost support contract, and default installed
distribution are unchanged. Staged integration does not authorize retirement of
the retained verifier, decoder, runtime, or other providers.

## Replacement control

`tools/hia_verified_record_replace_source.py` authors the independent `HIAVXQ01`
protocol, integrated into the same compiled record image. Its workspace, effect,
and literal headers are `HIAVXW01`, `HIAVXE01`, and `HIAVXL01`. Mode 0 performs
replacement; mode 1 queries the 21 literals. Internal carrier mode 16 exposes the
protocol. Effects 160–165 provide mechanical dynamic dictionary insertion,
keyword invocation, formatting, repr, string concatenation, and raising.

HIA selects the traversal of actual dataclass metadata, ClassVar exclusions,
`init=False` restrictions, required InitVars, field reads, and final
`self.__class__(**changes)` invocation. It preserves the order of repeated field
names, dynamic global lookup, right-hand-side evaluation before dictionary-key
evaluation, and exception construction. Caller keyword dictionaries are copied
by the call binder. The constructor remains a data constructor, not verification
authority.

CPython 3.14 exposes `VerifiedProgram.__replace__` and therefore `copy.replace`.
CPython 3.12 has no public replacement protocol, so the carrier preserves that
absence; its private replacement entry is compared with the actual 3.12
`dataclasses.replace` on dataclass instances. The 3.12 metadata restrictions raise
the actual `ValueError` global, while the 3.14 protocol uses the actual `TypeError`
global. HIA selects that profile. Neither path executes the original replacement,
field helper, state helper, or record method bodies.

The independent replacement gate covers arbitrary field values, aliases, unknown
keywords, actual metadata iterators, ClassVars, InitVars, custom truth tests,
dynamic names, custom formatting/repr, constructor replacement, actual global
rebinding, marker exceptions, StopIteration, and 4,096 metadata entries. The ABI
gate separately explores both supported profiles and injects faults at every
reached policy position, with source/output/workspace canaries and cross-wire
refusals.

## Nested builtins capture correction

The staged public gate exposed a real difference in the earlier report carrier.
Replacing the module's `__builtins__` leaves an existing Python function's captured
builtins unchanged, but a nested generator function captures the module's current
builtins when `MAKE_FUNCTION` runs. In the retained failure, the reference raises
`NameError` for `all` and the earlier native path incorrectly succeeds.

HIA now places the existing generator-function effect before the outer iterable's
item access and iteration. That effect creates a mechanical C closure with the
actual globals and builtins capture. A subsequent HIA-selected ordinary call
supplies the iterator and produces the lazy native generator. No Python function
body is created or executed. Capturing before item access also preserves changes
made by mappings or `__iter__`; nested parameter and return generators each get
their own capture at the corresponding point. Dictionary, module, missing, and
invalid builtins bindings are observed in the differential controls.

This retains the original report ABI gate assertions. Added dynamic-object cases
increase the report differential coverage from 294 to 312 pairs. The new HIA
effect sequences extend the existing ABI exploration to 9,059 calls and 838
fault-position controls; its 132 ordinary paths, 8 throw paths, 51 refusal
controls, and 80 literals remain covered.

## Public installation integration

`tools/qualify_hia_verified_record_public.py` creates two independent package
directories from all 296 retained Python provider files. The reference directory
is unchanged. In the native directory, AST boundaries identify and replace only
the `VerifiedProgram` definition with the existing extension-loading mechanism,
the compiled class binding, and actual module-global/builtins binding. The compiled
extension is copied into that same `hepta` package. There is no additional
distribution name or change to the native command wheel.

Fresh `python -I -B` processes perform ordinary imports from each directory.
Every imported `hepta` module must originate in its own staged package, and all
package bytes are checked before and after execution. The native lane checks the
embedded image identity, rejects Python record-method implementations, and
profiles actual calls. The original lane supplies a positive control for the
body-call detector: the final local run observes 509 original method calls there
and zero in the native lane.

The gate runs all 21 unchanged tests from `tests/test_hia_program.py` in each lane,
with no skips. Fifteen additional public observation groups cover the imported
class and metadata, real primitive and composite verification returns, reporting,
normalization, runtime consumption, forged records, structured/core mismatches,
all pickle protocols, copy/deepcopy aliases, subclass identity, decoder rebinding,
captured builtins, and reload behavior. CPython 3.14 additionally exercises public
`copy.replace` and its unknown-keyword refusal. A separate missing-extension
control requires ordinary import to fail without an old-class fallback.

The retained source loader deliberately refuses module reload. The staged
integration preserves both the newly created class identity before that refusal
and the old object's subsequent pickle rejection. It does not weaken the loaded
source contract to make reload succeed.

## Actual qualification of this source

The unified driver completed 13 commands and 11 gate reports on CPython 3.12.14,
all using one native image. All 27 selected component inputs, the complete staged
provider package, and the pinned compiler remained unchanged.

| Gate | Actual local result |
| --- | --- |
| Original object semantics | 1,268 pairs; zero original body calls |
| Original record ABI | 512 calls; 28 paths; 39 refusals; 14 literals |
| Original private construction | 10 isolated processes, all reaped |
| Payload properties | 86 pairs; 204 ABI calls; 14 inputs using actual HIA SHA |
| State/copy/pickle | 199 pairs; 1,763 ABI calls; 436 fault controls |
| Reports | 312 pairs plus 24 coupled pairs; 9,059 ABI calls; 838 fault controls |
| Replacement | 182 pairs; 2,583 ABI calls; 54 paths; 184 fault controls; 53 refusals; 21 literals |
| Staged public import | 21 unchanged original tests per lane; 15 observation pairs; missing-owner import refusal |
| Interrupt controls | Four CPU-bounded original/native subprocesses, unchanged |

Exact current artifacts:

- Compiler: 641,344 bytes; SHA256 `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
- Generated HIA source: 330,313 bytes; SHA256 `feaf2aaedbd34ff0aefa629806a187e40209b086faf2e39c6bc877d1fe001238`; Git blob `37d0f98bba43feab00ac1f08509468f1bc9a87eb`.
- Native HIA image: 316,072 bytes; SHA256 `a6a1654cdb6d2a3a5f5ce10d8e0de884c9575312e7a0a9c81b6a6dd6a1bc1d09`.
- Mechanical carrier source: 57,100 bytes; SHA256 `03070ea9c271c3c1a8b695f17afbfe26b7300dd830a6c38067f9c1e0e9d588c8`.
- Local compiled extension: 384,104 bytes; SHA256 `0efefc951aae9d63df0027fa93a636f4ef34b2c39a621f87a49f4b91a932e242`.
- [Complete current component evidence](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/replace-public-components-cpython312-20261201.json.gz): 147,870 bytes; SHA256 `c2e4b210356d9c085570857071f2a63ee9a1272a6537247f79407b9ea8b437c8`.
- [Retained earlier failing observations](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/replace-public-before-fix-controls.json.gz): 82,323 bytes; SHA256 `b36dc63fd828e7ea746be9a1335ee6688c6a227f048a821248803c39249e9cd6`. These retain the 3.12 exception-type mismatch and nested-builtins mismatch with their build/source identities; they do not qualify the successor source.

The exact implementation commit
`e611aaaf83a065bc7d79c1bdb084b3f122984b88`, tree
`36d2102a726943dd45bae82de5bceee306b6b2d4`, subsequently passed both jobs in
[PR run 46627016135](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46627016135).
Every step succeeded, including generation of the checked-in HIA, actual B1/B2/B3
reconstruction through the retained B0 boundary, all 13 commands and 11 reports,
independent image comparison, and artifact retention. Both CI jobs produced the
same 316,072-byte HIA image listed above.

| Exact-source CI result | CPython 3.12.16 | CPython 3.14.10 |
| --- | --- | --- |
| Job | 142571312452 | 142571312029 |
| Replacement object pairs | 182, no public `__replace__` | 198, actual `__replace__` and `copy.replace` |
| Staged public observation pairs | 15 | 17 |
| Unchanged public tests | 21 per lane, no skips | 21 per lane, no skips |
| Native old-record body calls | 0 | 0 |
| Actual frozen-setter owner profile | pre-slots `cls` | final `__class__` |
| All other component gates | PASS | PASS |

The [complete CI binding record](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/replace-public-e611aaa-ci.json)
retains the actual job steps, commands, complete source-input pins, generated
source identity, all gate metrics, and the four full archive identities:

| CI artifact | Bytes | SHA256 |
| --- | ---: | --- |
| [3.12 complete components](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/replace-public-e611aaa-cpython312-components.json.gz) | 147,808 | `15aca68f4a6f0016a2230c7e24f1ed71582e86bc2ded9a97dad9357e80cebb28` |
| [3.12 complete bootstrap](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/replace-public-e611aaa-cpython312-bootstrap.json.gz) | 305,637 | `7546739b5069261e7288c41a8e26a4728d6fa1a6b74b082e91b4b22cbd077e15` |
| [3.14 complete components](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/replace-public-e611aaa-cpython314-components.json.gz) | 151,206 | `38ba660af3c94b9a2de2924416dbac1a08f06329ef0bab80bcfca19441c726ce` |
| [3.14 complete bootstrap](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/replace-public-e611aaa-cpython314-bootstrap.json.gz) | 305,636 | `ad0e3170eef68b9de719d92020bd4b2b1effebe6682fecc87af324e7b5f08030` |

Each numbered CI base64 stream was recovered completely and checked by byte
count, SHA256, and Git blob identity. The decoded component archives match all
27 component source pins and all 296 retained provider files in the qualified
implementation tree. Each decoded bootstrap archive records three actual native
successors matching the fixed compiler and unchanged captured inputs. These are
component bootstrap results; their full-cold claim remains false. This evidence
update changes documentation and retained observations only.

## Retained owner-profile CI history

The preceding exact commit `0ad6d02b37615f4b1f49d8fa13cdd091c0a6fdf0` passed both
jobs in [PR run 46620445179](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46620445179).
That source observes the actual dataclasses frozen-setter closure metadata during
the carrier build, rather than hardcoding a Python micro-version. Its 3.12.16
profile captures the pre-slots class through `cls`; its 3.14.10 profile captures
the final class through `__class__`. No generated setter method body is executed
to obtain that profile.

| Actual earlier CI | Complete components | Complete bootstrap |
| --- | --- | --- |
| CPython 3.12.16, job 142548486580 | [59,483-byte evidence](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/owner-profile-0ad6d02-cpython312-components.json.gz), SHA256 `f4ee654ad630b505448bbf293f9c9a1a9f23dd990b7fb2cec5d21d6ba1695f8a` | [305,636-byte evidence](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/owner-profile-0ad6d02-cpython312-bootstrap.json.gz), SHA256 `8903f3bb6ac08a9abe23c95a8229d5554f2dd5a1e5cf27b44faf5522ff25e9c7` |
| CPython 3.14.10, job 142548487105 | [63,887-byte evidence](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/owner-profile-0ad6d02-cpython314-components.json.gz), SHA256 `7ac3c318bb8b712c638a9b2961d2b88b3e9f9d919afdcfd11e5fe5532a303486` | [305,632-byte evidence](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/owner-profile-0ad6d02-cpython314-bootstrap.json.gz), SHA256 `6a75b2b8bcef5ede0c2d1da6a848e63353e88794af73e2e025b5d3249b905fd3` |

Both earlier jobs executed all ten commands and eight reports for the earlier
261,039-byte image. These complete gzip archives were recovered from the published
numbered base64 streams and verified by byte count, SHA256, and Git blob identity.
They remain explicitly historical evidence for their pinned source.

## Remaining boundaries

This commit does not activate the staged binding in the default distribution,
retire the Python B0 reference, qualify every retained dependency provider as
native, or claim whole-program/full-cold/whole-repository completion. Integration
with the final native delivery generation requires its own current-source gates.
Complete Python function/generator reflection, exact traceback objects, all
allocation failures, and complete cyclic-GC schedules remain outside these
component observations.
