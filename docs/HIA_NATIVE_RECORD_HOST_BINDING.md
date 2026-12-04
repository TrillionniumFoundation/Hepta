# Explicit native record host-binding wheel

`hia.host-binding=true` selects a formal `hia-core` wheel profile whose ordinary
`from hepta.hia_program import VerifiedProgram` import binds the compiled HIA
record owner. The wheel contains the retained Python verifier, decoder and
runtime providers. Only the qualified `VerifiedProgram` class definition is
replaced in the installed module. The repository reference source remains
unchanged.

This profile has its own actual wheel construction, complete archive and
installation `RECORD` validation, real pip installation, public import and
record qualification. It is a component delivery profile. It does not claim
that its retained providers, the whole SDK, the default command distribution,
or the separate final native cold generation have been rewritten or qualified.

## Selection and existing profiles

The PEP 517 backend accepts the exact string `hia.host-binding=true`, including
a one-element configuration list. An absent setting or `false` preserves the
existing default builder. Selecting both this profile and
`hia.reference-wheel=true` is rejected. An editable host-binding installation is
rejected because its source and extension inventory is immutable.

The distribution name and version remain `hia-core` / `0.3.0`. The declared
`Requires-Python: >=3.11`, `verification` extra and `optimization` extra are
retained, including their pinned `z3-solver==4.15.4.0` requirement. The explicit
profile uses a full CPython ABI/platform tag and `Root-Is-Purelib: false`.
It supports GIL-enabled CPython 3.11 through 3.14 on Linux x86-64. A wheel is
bound to its observed host runtime, including the exact Python executable,
shared library, dataclass source and compiled primitive profile; building on
another host requires that host's own qualification.

The final native delivery branch has a newer default command backend than the
record component branch. Integration must retain that backend's native-only
default and reference-profile behavior, adding only the explicit host-binding
dispatch. Replacing the final backend with the older component backend would
violate the existing delivery contract.

## Strict construction and development qualification

The production PEP 517 hook always invokes strict construction. It obtains its
compiler and report from the existing cold selector; on the final delivery
branch this is `_select_cold_inputs`. The standalone strict constructor can
also consume explicitly supplied cold inputs:

```sh
python -B -m tools.build_hia_native_host_binding \
  --compiler /absolute/path/to/qualified-compiler.bin \
  --cold-report /absolute/path/to/matching-cold-report.json \
  --output /absolute/outside-source/new-host-binding-output --cc cc
```

Before creating output, strict construction calls the existing
`admit_cold_build` authority, requires the exact record HIA source in its
admitted source map, and checks every captured provider/build input against
one committed Git generation. The complete cold report, admitted source map,
compiler identity and source generation are retained in the wheel profile.
The cold admission and committed inputs are checked again before publication.
No success receipt, source authority entry or cold gate is synthesized here.

The current component CI explicitly uses development construction:

```sh
python -B -m tools.qualify_hia_native_host_binding \
  --compiler /absolute/path/to/B3.flat \
  --output /absolute/outside-source/new-host-binding-qualification \
  --development --cc cc
```

That constructor is useful before the final generation contains these new
sources. It performs the same native build, wheel, pip installation and record
gates, but labels the wheel with build tag `1hiahostbindingdev` and sets
`development_candidate=true`. Its report keeps
`strict_matching_cold_construction_qualified=false`,
`default_command_distribution_qualified=false` and
`whole_native_delivery_qualified=false`. The strict build tag is
`1hiahostbinding`; the PEP 517 hook has no development fallback.

The component bootstrap still uses the separately documented existing B0
Python assembler/verifier/backend trust boundary. B1, B2 and B3 execute their
preceding native generations and are checked against the existing byte pins.
This bootstrap is not the final native cold domain. A successful development
wheel run cannot authorize removal of that reference boundary.

## Exact installed transformation and runtime binding

The builder captures every retained Python provider plus the record HIA,
authoring sources, C carrier, builder, compiler driver and project metadata.
It finds the single top-level `VerifiedProgram` class and includes its decorator
in the transformation boundary. The exact original 4,322-byte class must have
SHA256 `f856aa2f9509c1cc8f2e8286d79c00a98a7625af578b6d316714148dc156efef`.
Only that span becomes the mechanical binding:

```python
from .hia_record_host_binding import bind_record as _bind_record_host
_record_native = _bind_record_host(globals(), _decode.__builtins__)
VerifiedProgram = _record_native.VerifiedProgram
```

All other module bytes and retained Python provider bytes are copied exactly.
The profile retains the original and installed whole-module hashes, exact
class hash and original line interval. This also permits the final delivery
module's separately changed providers when its record class is still exact;
it does not transfer qualification of the rest of that module.

The installed loader checks the actual runtime, all retained providers, the
physical extension, HIA source and HIA image before loading the native owner.
It then compares the compiled host profile and embedded image with the build
receipt and binds the real module globals and captured function builtins.
A fresh PEP 489 module state on each module execution preserves the previously
qualified class-identity and reload behavior. Missing or changed native bytes,
changed providers and mismatched runtime pins cause ordinary import to fail.
There is no old-record fallback or environment activation switch.

The profile is custody metadata inside a trusted wheel. Its hashes do not
constitute a signature or grant authority to a wheel from an untrusted source.
The independent qualification supplies the expected profile and original
captured source bytes when verifying the archive.

## Archive, installation and semantic qualification

Archive verification checks the exact inventory, member types and modes,
ABI-tagged name, metadata, transformed source, artifact pins, duplicate or
escaping names, and the complete `RECORD` bytes. Construction is create-only.
Both archive and installed-profile admission reject duplicate JSON keys. A
negative archive control includes a duplicated, same-valued profile key with
a correctly rebuilt complete `RECORD`, so ordinary JSON decoding would still
equal the expected profile while both admission paths must reject the ambiguity.
The builder records and rechecks the actual compiler, complete Python header
inventory, Python binary/shared library, dataclass source, HIA compile receipt,
and every source input before reporting success.

Qualification installs the resulting wheel with an actual isolated pip child,
using `--no-deps --no-index --no-compile --target`. It verifies every installed
`RECORD` hash and size, every physical member, all original wheel payload modes
and bytes, and the three expected pip provenance additions. All subsequent
record gates load the extension and HIA image from that installation.

The unchanged original component gates cover record objects and ABI, private
state, state/pickle objects and ABI, report objects and ABI, generator policy,
replacement objects and ABI, and payload/hash behavior with an actual HIA SHA
image. Two isolated public-import lanes run the existing 21 API tests and
observe construction through `verify_program`, properties, reports, pickle,
copying, subclass behavior, replacement, builtins capture, exceptions and
reload semantics. The installed native lane executes zero old record bodies.

The independent record oracle remains the unchanged source with SHA256
`9ecd0fbdec86f5245d0dd7afeee94bfc1e7c55c2596f3bb7bea1077a2f5ba82d`.
When integrating a final provider module with a different whole-module hash,
the qualifier requires this preserved source through `--reference-source`.
The public reference lane retains the selected generation's untransformed
providers, so provider changes must pass its actual public API comparisons.

Refusal controls cover missing or unmatched cold inputs before output,
unqualified class changes, malformed/conflicting selection, modified or
extra prepared metadata, editable selection, damaged archive provider/owner/
RECORD, and normal import with missing or changed installed native bytes,
changed providers or mismatched runtime pins. Installed files are restored
exactly after each mutation and the full installation is checked again.

## Evidence and remaining delivery gate

The final local source completed the actual installed-wheel chain on all four
supported runtime versions:

| Actual runtime | Installed public observation pairs | Original API tests in each lane |
|---|---:|---:|
| CPython 3.11.18 | 15 | 21 |
| CPython 3.12.14 | 15 | 21 |
| CPython 3.13.18 | 17 | 21 |
| CPython 3.14.10 | 17 | 21 |

Each run completed 20 subprocess commands, all 11 original record gate reports
and 19 refusal controls. The wheel had 304 complete `RECORD` rows; pip's
installation had 307, including exactly its three provenance additions. Every
run retained 297 Python providers, executed zero old record bodies in the
native lane, and rechecked the same 329 source inputs. The installed owner image
was the unchanged 350,331-byte HIA image with SHA256
`a515d58cd53ce956837b9706160d3c4b8951746dcef16290ad758731a1b54c02`.
These development builds record the base Git commit and the exact modified
source inputs; the later exact-source CI must bind the implementation commit.

Two earlier 3.13/3.14 runs reached all record and public gates but failed the
metadata control because those minimal host installations lacked setuptools.
They remain preserved as failures. The final complete runs used separate
virtual environments with setuptools 78.1.1 and wheel 0.46.3, matching the
existing CI dependency pins. The system-managed runtimes were not modified.

The four local development qualifications and retained development failures
are recorded in [docs/evidence/native_record/host-binding-local-results.json](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/host-binding-local-results.json)
and its referenced complete gzip archives. The four jobs of
`.github/workflows/hia-native-record.yml` run this actual wheel qualification
after the existing component gates without changing their assertions or
budgets. The new `HIA_RECORD_HOST_BINDING_V1` log stream publishes the exact
complete gzip bytes with numbered base64 chunks, byte count, SHA256 and Git
blob identity. The artifact preserves all wheel, installation and build bytes.

### Exact-source CI

[PR run 46638568473](https://github.com/TrillionniumFoundation/Hepta/actions/runs/46638568473)
checked out implementation commit `35df1fd5c98537a8d37f4a236a0a6101d75ea865`,
tree `550ae76ac05a75f4118a35e2a403bb4337ed6a8e`. All four jobs completed all
17 steps successfully, including the new actual wheel and pip installation
qualification:

| Actual CI runtime | Job | Complete installed-wheel evidence SHA256 |
|---|---:|---|
| CPython 3.11.18 | 142611439950 | `62da41e0fdd93349e699afd693c7fa79d8d2651e8571414a6d28adaa1cd2641e` |
| CPython 3.12.16 | 142611439295 | `2a8040a8da044876325926566b312571cb310fb4b40eeb6851922985b19f304b` |
| CPython 3.13.18 | 142611439888 | `2ce021f01af64daf39a63126eb09434b69ac02956cec9684e6a4eccaf830b272` |
| CPython 3.14.10 | 142611439818 | `eea9bebd0f40937eb261da1a9be1a9c104115f400d0f61a7d897dee895156edf` |

All 12 complete bootstrap, component and installed-wheel archives were
recovered from the numbered raw-byte log streams. Each was independently
checked for byte count, SHA256 and Git blob identity. They are retained as
[docs/evidence/native_record/host-binding-35df1fd-cpython{311,312,313,314}-{bootstrap,components,installed}.json.gz](https://github.com/TrillionniumFoundation/Hepta/tree/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record).
The full job steps, archive identities, observed runtimes and gate metrics are
in [host-binding-35df1fd-ci-results.json](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/host-binding-35df1fd-ci-results.json).

Each CI job retained all 14 component commands / 12 component gate reports,
then completed 20 installed-wheel commands / 11 record reports and all
19 refusal controls. The component and installed-wheel builds produced exactly
the same extension bytes within each runtime and the same HIA image across
all four runtimes. The 329 installed qualification inputs, 311 construction
inputs, 29 component inputs, 297 retained public providers and 3,043 existing
B0 bootstrap inputs were checked against Git objects at the exact implementation
commit: 3,068 distinct source files in total. The B0 inventory is the existing
component compiler boundary, not the final native cold domain.

This CI qualifies the new builder, loader, metadata and installation path at
that exact source. It does not grant qualification to later implementation
changes. Final integration must add the new source to the proper final source
authority, run that generation's actual matching cold process, and exercise
the strict constructor and installed qualification. Until then, strict cold
construction and final whole delivery remain unqualified. The existing command
wheel, unchanged reference and active final source tree are not removed by this
component change.
