# Native NDU wheel members

The ordinary `tools.hia_wheel_backend.build_wheel` path delegates to
`build_hia_default_release.build`. Its strict branch constructs the NDU leaf and
rank resources with the same admitted source kit, compiler and newly built
`hia-nominal-constructor`. The eight resources enter the wheel before RECORD
is generated. No post-install file overlay is used on this path.

## Closed native mapping

`ndu_package_members.hepta` admits the complete products, both exact
whole contracts and all 89 source files named by those contracts. The native
policy determines the eight destination names and ZIP file modes.

| Public construction member | Wheel member | ZIP mode |
| --- | --- | --- |
| hia-ndu-evaluator.elf | hepta/_hia_ndu_evaluator.elf | 0500 |
| hia-ndu-evaluator-native-build.json | hepta/_hia_ndu_evaluator_build.json | 0400 |
| hia-ndu-rank-engine.bin | hepta/_hia_ndu_rank_engine.bin | 0400 |
| hia-ndu-rank-context.bin | hepta/_hia_ndu_rank_context.bin | 0400 |
| hia-ndu-normalizer.elf | hepta/_hia_ndu_normalizer.elf | 0500 |
| hia-ndu-public-proof.elf | hepta/_hia_ndu_public_proof.elf | 0500 |
| hia-ndu-threshold.hiadat | hepta/_hia_ndu_threshold.hiadat | 0400 |
| hia-ndu-rank-build.json | hepta/_hia_ndu_rank_build.json | 0400 |

The original evaluator contract SHA256 remains
`9d04ec9fab8a0f0ce2d467a951793fc92a890baae8cae985ab9cbfe7476b89a2`;
the current rank contract is
`d8197dbc670c6d316e49025070d0584aab5895c8d063e7467253476d1228ee76`.
Its complete predecessor is
`d0a4b5d83dd0f6802728adf19cd4b2e2349af72416c894420e612cb1fdd232fd`.
The compiler successor changes only the selfhost entry in the 89-source map.
All five complete rank products, 21 role identities, eleven threshold chunks,
native protocols and source-kit limits retain their predecessor values.

`tools.build_hia_ndu_compiler_successor` freezes the new identity contract
before two independent native constructions. Each construction builds a fresh
normalizer and all evaluator/rank members through the ordinary source kits.
It requires every complete product and role to match the retained identities.
The constructor captures the actual compiler, native calls and every consumed
source; the final readback must match those captured inputs. The frozen complete
predecessor is available from `ndu_rank_predecessor_bytes()` in
`tests.hia_installed_resource_history`, so a clean checkout can repeat the
construction without a historical build directory.

The new contract records the actual compiler identity and declares required
constructions. It carries no inherited execution PASS. Current construction
receipts remain separate from historical persistent-campaign qualifications,
matching cold, full release and installed rebuild.

## ABI

All words are unsigned 64-bit little-endian values. The existing six-argument
flat image ABI supplies separate input, output and workspace buffers.

`HIANDUI1` starts with a 32-byte header containing magic, version 1, count 99
and the exact full input extent. Each ordered record contains ordinal,
UTF-8 name length and data length, followed by the exact name and complete
data bytes. The records contain the eight products, both packaged contracts,
then the 89 source members in their fixed order. Input must be smaller than
64 MiB. The workspace must provide at least 16,384 bytes.

The policy checks every name, ordinal, size and whole SHA256 before writing
the output member stream. A malformed frame returns 16; a changed complete
payload returns 17. Refusal leaves the output buffer unchanged.

`HIANDUP1` has a 24-byte header containing magic, count 8 and full output
extent. Each record contains destination-name length, mode, data length, the
32-byte SHA256, destination name and complete data. The wrapper checks every
returned byte against the already captured construction. Its fixed output
domain is at most 32 MiB.

`HIANDUZ1` is a separate, closed operation. A 32-byte header contains magic,
member index, central-record extent and zero. It accepts one original central
directory record for that indexed NDU member, with no extra field, comment or
other disk and the original regular-file mode 0644. It changes only the four
external-attribute bytes to the fixed mode above. The existing HIA ZIP owners
continue to generate the remaining directory fields, local records, CRCs and
archive boundaries.

The generated policy remains within the original compiler limits: 19
functions, 380 blocks and 6,050 operations. The original streaming SHA
function bodies are retained; only its unused standalone entry is omitted
from the embedded policy.

## Captured bytes and final publication

`tools.hia_ndu_package.CapturedInputs` distinguishes source admission from
physical captures. It checks the executing wrapper against its selected
physical root, records regular-file identities and whole bytes, and reads
them again at the end. Strict construction also captures the real cold
report. The public constructors use the captured same-build source seed,
compiler and normalizer.

The writer captures the complete final wheel before opening it for
verification. The ZIP reader receives those immutable bytes. The existing
HIA ZIP/inflate path reads every member, checks the exact inventory and
verifies the eight modes. The build report hashes that same captured wheel,
and the final return rereads the physical wheel and all construction inputs.
A replacement after ZIP verification is a refusal, including a replacement
that happens before the report is written.

## Installation modes

ZIP modes and installed modes are separate facts. A real pip installation
with umask 022 may produce regular data files at 0644 and executable files at
0755; it does not preserve exact read-only ZIP modes. The qualification records
the actual pip version, its input-wheel hash, every installed member, every
RECORD row and the installed modes. It does not chmod installed resources to
manufacture a mode result. The NDU consumers bind complete regular-file
contents and their physical identities; their existing resource admission
does not require an exact 0400 or 0500 path mode.

## Qualification boundaries

`tests/test_hia_ndu_package_members.py` checks exact author output, compiler
limits, unchanged SHA bodies, whole-contract refusal, executing-root admission
and late physical changes.

`tools/qualify_hia_ndu_native_package.py` independently recompiles the policy,
compares its complete image with the actual construction, and runs 173 native
controls. These include all 99 payloads individually changed, frame/extent
refusals, every fixed ZIP mode, wrong member fields and capacity canaries.

`tools/qualify_hia_ndu_native_wheel.py` uses the production constructors and
the actual HIA wheel writer, then invokes pip with an explicit installer
interpreter. Its retained gate still uses the separately specified original
QA interpreter. It verifies the complete installed RECORD before executing
the unchanged RUNNER from `qualify_hia_ndu_rank_installed.py`: 16 retained
original methods, one explicit native-hello successor, three default entry
checks and the existing 97 mutation controls. The original Rust-only hello
method stays unchanged in its original source. Original per-call and 180-second
outer limits are preserved.

These component commands use explicitly recorded development compiler inputs.
They do not claim matching-current-cold qualification, a complete distribution
installation, the editable backend, or successful installed rebuild. Those
results require the final combined source and its ordinary full chain.

## Complete host package custody in a native cold build

The strict wheel builder keeps the original native cold source map unchanged.
A native cold report qualifies its HIA sources and compiler generations. It
does not qualify the Python import library, Python authoring modules, or the
mechanical C source files shipped in a wheel.

The module tools/hia_native_package_custody.py captures the explicit MANIFEST
inventory and every tracked Python file in hepta/ and tools/ before construction.
Every captured input must be a regular file whose bytes and executable mode
match its verified Git commit, directory objects and blob. The complete
worktree must have no tracked changes. All captured native implementation
sources must also match the independently admitted native cold map; the two
fixed carrier C include files are classified as host transport sources.
Loaded tools and hepta modules and namespaces must belong to that same
physical source root. The complete inventory, source bytes, Git identity and
actual B1/B2/B3 inputs are checked again at publication.

A formally prepared native source snapshot may be committed in an ordinary
successor together with host packaging changes. The report records the
original cold_source_head and the exact host_source_head separately.
All native source hashes must remain those of the original admitted report.
This does not give the new host implementation cold qualification and does
not by itself establish complete delivery qualification.

The original hosted-source _inputs gate remains unchanged. Only the explicit
native-cold path uses the separate package source manifest for verifying base
wheel resources. Native component compilation continues to receive the
original native map. The NDU constructor receives the exact typed package
custody object to admit its Python orchestration file; its HIA source and all
99 native package records retain their original admission.

The wheel provenance and build report include both domains and set
host_package_is_native_qualified and whole_native_delivery_qualified to
false. Real wheel construction, complete RECORD verification, actual pip
installation and the retained installed behavior gates remain separate
execution requirements. Source custody controls alone do not satisfy them.

The ordinary PEP 517 backend selects the original hosted cold entry or the
current native cold replay from the validated source-contract domain. The
native route obtains the compiler through the physical generation reader;
it does not use the hosted image filename as a substitute for native B3.


## Actual execution of captured package sources

The native branch of the ordinary build API enters a fresh Python process
through hia_native_package_entry.py. Before importing tools or hepta,
the entry captures every tracked Python source in those two namespaces from
the clean, verified Git tree. Its private loader compiles and executes those
immutable bytes directly. A changed or preloaded module cannot be admitted
merely because its __file__ points at a currently valid file.

This fixes a reproduced boundary error: a long-lived process could retain a
function from an older commit while the same path and Git tree had moved to
a newer version. The original physical-file guard accepted that combination.
The new public API delegates to the fresh entry; its result identifies the
newly captured and actually executed commit independently of the caller.

The source controls exercise that real two-commit case, temporary replacement
of a file after capture, changes to loaded and unloaded files, module and
loader replacement, foreign aliases, package search paths, an untracked
module, and a changed Git head. These are source-execution controls with
explicit synthetic outputs; they provide no native or wheel qualification.

The source-execution receipt is part of the existing typed package custody.
Every captured file, complete Git identity, active module and loader,
namespace search path, entry, final wheel and final build report are checked
again before the ordinary build returns. The original native cold admission,
physical three-generation reader and compiler limits remain unchanged.
