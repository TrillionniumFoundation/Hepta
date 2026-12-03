# Native collection command wheel

This explicit profile converts a complete HIASET01 release to a native command
wheel. Every original member is retained. Only the hia command dispatcher is
replaced, after the original ordinary dispatcher has been reproduced exactly
and the existing HIA wheel layout owner has transformed its checked sources.

The default development entry is
tools.build_hia_native_command_wheel.build(source, package, package_sha,
compiler, compiler_sha, cold, cold_sha, output). The compiler argument is the
exact B3.flat admitted by the matching native cold report. The entry returns
the final wheel path and writes output/build.json. It rejects incomplete
source identity, stale source contracts, non-collection input and incomplete
dispatcher proof.

## Native ownership

The original native cold admission, wrong-compiler and wrong-source rejection
controls, source-seed reproduction of B3 and ordinary dispatcher reproduction
remain mandatory. The collection branch of
tools/qualify_native_wheel_dispatch.py uses the complete current authority;
its historical package branch and the entire original native gate/transform
body are unchanged.

The checked native_wheel_collection.hepta is compiled by the supplied B3.
The checked native_wheel_collection_packer.hepta is also compiled by that
B3 and emits the executable. Each compile receipt binds the frozen compiler,
source and actual produced flat bytes. The actual cold report selects the
existing native compiler observer. No host linker is used by the production
builder.

The native collection owner generates every ZIP header, CRC, metadata byte,
RECORD row and member offset. The mechanical syscall carrier writes only
admitted spans. Python authors and independent observers are development
tools; they do not construct the ZIP or occur among wheel members.

## Explicit input and output profiles

HIAWSC01 has a 128-byte header followed by the entire collection and the
qualified replacement dispatcher.

| Offset | Field |
| --- | --- |
| 0 | HIAWSC01 |
| 8 | Version 1, u64 |
| 16 | Collection extent, u64 |
| 24 | Replacement extent, u64 |
| 32 | Complete collection SHA256, raw 32 bytes |
| 64 | Original hia SHA256, raw 32 bytes |
| 96 | Qualified replacement SHA256, raw 32 bytes |

The collection retains the original limits: at most 4 volumes, 384 total
members, and 268,435,456 bytes per HIAREL volume. Each volume retains its
canonical HIAREL01/02 condition. The set limit is 1,073,872,896 bytes; the
replacement dispatcher is 176 through 4,194,304 bytes. Legacy owners,
transports and limits are unchanged.

The carrier captures one request, makes its pages read-only, and keeps its
262,144-byte work state private. HIA returns HIAWSO01 span descriptors:

| Offset | Field |
| --- | --- |
| 0 | HIAWSO01 |
| 8 | Kind: 0 done, 1 inline, 2 immutable input, 3 private work |
| 16 | Offset in the selected view |
| 24 | Span length |
| 32 | Complete ZIP length |
| 40 | ZIP member count |
| 48, 56 | Zero reserved fields |

An inline response contains 64 plus span-length bytes, with offset 64.
Other responses contain exactly 64 bytes. Every span is bounded by its view.
The carrier limits writes to 65,536 bytes, rejects inconsistent totals, and
requires the terminal sum to equal the declared ZIP length. There are at most
1,166 calls for 388 ZIP members.

The carrier's single data mapping is 1,078,341,632 bytes. It does not hold a
second full ZIP buffer. The original 2 GiB address-space limit is retained.
Input admission finishes before any ZIP output is published. The raw ABI
requires immutable captured input and private zero-initialized work; those
conditions are enforced by the product carrier.

## Metadata and complete readback

expected_wheel_metadata(source) returns (METADATA_bytes, WHEEL_bytes) only
after checking the current release contract, source pins and selected
collection catalog publications. It does not consume an untracked build plan
or a user-controlled format flag.

METADATA is unchanged. WHEEL uses
Generator: hepta.hia.native-wheel-set.v1. The package metadata schema is
hepta.hia.native-wheel-set-package.v1 and binds collection SHA/extent,
member count, volume count, and both dispatcher identities.

The complete release appears under hia_core-0.3.0.data/scripts/; four
dist-info members contain METADATA, WHEEL, native-package.json and RECORD.
The independent observer verifies every name, mode, extent, SHA, ZIP CRC and
RECORD entry. build.json includes original package/compiler/cold pins,
the full dispatcher qualification report, two native compilation receipts,
native execution receipt, qualified dispatcher pin and all ZIP member pins.

This interface does not claim to replace the separate Python import/object
API. Successful component controls do not substitute for matching-source
cold, full release, installation, Worker and public behavior qualification.

## Reproduction

Generate or check the two source artifacts:

    python3 -B -m tools.generate_hia_native_wheel_collection --check
    python3 -B -m tools.generate_hia_native_wheel_collection_packer --check

Run the native component/interface gate using an explicitly pinned B3.flat:

    python3 -B -m tools.qualify_hia_native_wheel_collection \
      --source /absolute/source \
      --compiler /absolute/B3.flat \
      --compiler-sha ACTUAL_SHA256 \
      --output /absolute/new-component-output

The gate rechecks author/source identity, compiles both owners with the native
observer, compares the HIA-produced ELF with an independent mechanical oracle,
and runs all controls without skips.

The initial actual capacity gates used the same 211,005-byte executable,
SHA256 0b338720ac556a49fffc85d4d0e0507dfc5cb19bbab47b50c1e3fc1008aa6a37:

| Fixture | Input set | Native ZIP | Elapsed | Peak RSS |
| --- | ---: | ---: | ---: | ---: |
| Two volumes | 268,436,221 B | 268,437,869 B | 20.250 s | 261,632 KiB |
| Four exact 256 MiB volumes | 1,073,742,531 B | 1,073,744,268 B | 77.198 s | 1,047,552 KiB |

Both ran under the unchanged 2 GiB address-space limit. Their complete
member/CRC/RECORD checks and input-unchanged observations passed. These are
explicit capacity fixtures, not final-source release qualifications.
