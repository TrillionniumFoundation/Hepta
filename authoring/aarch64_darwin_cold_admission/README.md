# HIA admission of Darwin construction receipts

This component adds a HIA consumer for the success receipt produced by the
qualified six-stage Darwin construction owner. The consumer itself is HIA,
compiled to AArch64 by the retained native Darwin C2 compiler and wrapped by
the native HIA executable packer. Python files in this directory are
development serialization and independent qualification orchestration.

## Exact interface and trust boundary

The borrowed-buffer entry is (readbuf, mutbuf, mutbuf) -> u32. Its input is
exactly 4,224 bytes:

| Bytes | Meaning |
| --- | --- |
| 0..31 | A caller-supplied, previously trusted SHA-256 of the complete trace |
| 32..255 | The original 224-byte HIDCBU01 construction request |
| 256..4223 | The original 3,968-byte trace: six 64-byte birth records, six 512-byte terminal records, then one 512-byte construction summary |

The prior digest must come from the caller's retained execution evidence or
another independently authenticated source. A party allowed to choose both a
receipt and its expected digest can describe a consistent execution that did
not happen. Admission of these bytes does not prove operating-system
execution, authenticate a producer, or rerun construction.

The entry recomputes both SHA-256 values in HIA. It compares the request hash
with the summary and the complete trace hash with the caller's prior digest.
Every input byte is consequently bound. The fixed source, compiler, packer,
flat-code and wire digests bind this exact retained construction profile.

Success writes exactly 128 bytes and returns 128. The result contains
HIDCAD01, version 1, owner PID, parent PID, six stages, four complete-byte
comparisons, construction start and summary creation ticks, request SHA-256,
and complete trace SHA-256. The output tail is unchanged.

Refusal returns 4294967295 for invalid input, 4294967294 for output capacity
below 128, or 4294967293 for workspace below 8,192. Every refusal leaves the
entire output unchanged. Input extent and capacity refusals leave workspace
unchanged; other refused requests may use workspace while hashing.

The SHA helper retains every round, schedule and padding operation from the
qualified leaf owner. Its only change is a complete, reversible relocation
of scratch from offset 3,145,728 to offset 0. Scratch occupies bytes 0..1087,
the two digests 1088..1151, and the copied input begins at 2048. All regions are
disjoint, and the original 1 MiB compiler source/image/workspace limits remain
unchanged.

## Complete field rules

All offsets in this table are relative to the named record.

| Record | Fields | Rule |
| --- | --- | --- |
| Request | 0, 8, 16 | Exact magic, bounded parent PID, original 180-second construction limit |
| Request | 24..79 | Seven distinct descriptors in 3..31 |
| Request | 80..127 | Exact compiler/source/packer sizes, file limit, reserved zero and version |
| Request | 128..223 | Exact retained compiler/source/packer SHA-256 values |
| Birth | 0..63 | Exact magic/version/reserved zero; bounded, distinct child PID; nonzero start seconds and microseconds below one million; owner and child/start identity equal to terminal; fork tick inside the stage work window |
| Terminal | 0..87 | Exact magic/version/success and owner/parent/child/start linkage; zero wait status; reaped and ECHILD flags equal one |
| Terminal | 88..151 | Common bounded timebase; original alternating 20/15-second budgets; checked ceiling duration arithmetic; work deadline capped by the construction deadline; ordered stage/fork/cleanup/end times; exact three-second cleanup duration |
| Terminal | 152..191 | All timeout, signal, parent-loss, error-phase and reserved bytes zero |
| Terminal | 192..351 | Exact stage-specific target/input/output lengths, scope/resources, and all three SHA-256 values; output hash equals its summary slot |
| Terminal | 352..423 | Birth flag, reserved zero, 192-byte internal leaf request, private-input unlink, writable-target close, closure flag, original 4 MiB owner state, 1 MiB I/O bound, and raw-entry profile 4 |
| Terminal | 424..471 | Zero-extended device values and nonzero inodes; required equality for repeated source/packer and prior generated executable; pairwise non-aliasing between every different file role |
| Terminal | 472..511 | All reserved bytes zero |
| Summary | 0..127 | Exact magic/version/success; owner/parent linkage; six stages/four comparisons/three generations; original limits; bounded common timebase and checked full construction deadline |
| Summary | 128..415 | Source/seed/packer hashes equal the original request; six output hashes equal their corresponding stage terminal |
| Summary | 416..447 | HIA-computed SHA-256 of all original request bytes |
| Summary | 448..511 | Exact retained input/final sizes and all reserved bytes zero |

The success subset uses six distinct child PIDs, as the retained qualification
does. Child start identities are checked as complete PID/seconds/microseconds
triples. The file graph includes the seed, source, packer, six outputs and three
wire inputs; shared content alone cannot replace the required file identities.

The original owner can observe a completed child immediately before a work
deadline and finish receipt publication during cleanup. This consumer checks
the original status and cleanup contract, and does not invent a stronger
claim that every terminal tick precedes its work deadline. It also cannot
recover the owner's additional clock check after the summary fsync from the
summary bytes themselves.

## Preserved producer and evidence

The producer source is Hepta commit
9095ba6b65ac784d676672b893ffa9ff1533d978; its retained evidence successor is
32f8febf4011c81800552f0da5f33866e066294d. The positive.request and positive.trace
fixtures are exact reads of the original Mac
cold-construction-native-v3/construction-cases/full-three-generations
files. The positive trace is not reserialized.

PROVENANCE.json records the source, observation and fixture identities.
The actual Mac qualification re-reads these original files and independently
reconstructs the packer wire from the actual retained flat image before
executing the new consumer.

The cases module includes both immutable-prior-digest byte mutations and
independent semantic negatives that recompute the prior digest. Request
negatives also recompute the request digest, so simple digest mismatch cannot
conceal a missing field check. Accepted synthetic data controls change
timebase, timestamps, PIDs, descriptor numbers and file identities; their
admission demonstrates profile validation and makes no execution claim.

The native qualifier retains complete output and workspace bytes for each
case, input/canary checks, bounded process receipts and the exact linked HIA
image. The C observer has no HIA parser or receipt semantics.

## Development template names and retained evidence

The admission, construction and leaf-owner authoring templates use the names
`admission.py.txt`, `construction.py.txt` and `policy.py.txt`. They contain
Python AST input to development serializers; they are not HIA programs. The
actual generated HIA remains in the existing `.hepta` files under
`examples/hia_bootstrap`.

The naming migration from commit
`7dffa867f8fa6cea68ecc1eafb373196850c0468` preserves every template byte and all
four generated HIA source files. The whole-tree Core-only check continues to
reject both legacy HIA suffixes and non-HIA content under `.hepta`, including
inside `authoring`.

The original definition, provenance, execution receipts and archived hardware
inputs retain their original names and hashes. Current package and evidence
readers first capture the physical current inputs, then check an exact,
reversible relation to the original complete comparison bytes. This source
migration does not claim a new Darwin hardware run or extend native
qualification. The dedicated regression suite checks both the current naming
and unchanged historical comparison data:

    python -B -m unittest -v tests.test_hia_darwin_authoring_templates

## Reproduction and scope

Development source reproduction and author tests:

    python -B -m authoring.aarch64_darwin_cold_admission.generate --check
    python -B -m unittest -v tests.test_hia_darwin_cold_admission

The actual Darwin qualification takes a frozen input manifest and the retained
Mac construction directory, then invokes native C2, native P2 and the HIA
consumer. Its qualifier takes --base and --output arguments; the output
directory must not already exist. All process work and cleanup limits remain
explicit; there are no automatic retries. The generated definition never
claims native qualification; that claim belongs only to a successful,
separately retained native observation.

This component qualifies construction-receipt admission only. The current
Darwin compiler remains an explicit seed. Target-independent preseed, the full
60-phase Darwin cold contract, installation, general descendant adoption and
whole native product delivery remain separate, unqualified gates.
