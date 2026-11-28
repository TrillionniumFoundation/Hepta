# Native NDU wheel members

The ordinary `tools.hia_wheel_backend.build_wheel` path delegates to
`build_hia_default_release.build`. Its strict branch constructs the NDU leaf and
rank resources with the same admitted source kit, compiler and newly built
`hia-nominal-constructor`. The eight resources enter the wheel before RECORD
is generated. No post-install file overlay is used on this path.

## Closed native mapping

`ndu_package_members.hepta` admits the complete products, the two unchanged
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
the rank contract remains
`d0a4b5d83dd0f6802728adf19cd4b2e2349af72416c894420e612cb1fdd232fd`.
Both complete JSON inputs, including their source inventories and resource
names, are verified without changes.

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
