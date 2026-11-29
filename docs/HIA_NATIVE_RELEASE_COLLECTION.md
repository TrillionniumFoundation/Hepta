# Native HIA release collections

The current release owner selects the **collection** construction family and
publishes an **HIASET01** collection. This format carries the complete installed
product inventory across one to four bounded volumes. Every nested volume
uses the existing HIAREL01 or HIAREL02 grammar and its original limits.
The legacy readers, installers, finalizer and HIASUB01 runner remain
independent compatibility implementations.

## Wire and publication contracts

The collection admits at most 384 members in aggregate and four volumes.
Each volume remains limited to 268435456 bytes and 384 members. The
collection manifest is bounded by 131072 bytes; the complete collection
limit is 1073872896 bytes. Its 64-byte header is followed by 64-byte volume
descriptors, variable member records and exactly covered volume payloads.
It binds each complete volume and every member with SHA-256 and records
canonical names, modes, sizes and offsets. Global names are strictly
ordered and unique. Missing, repeated, reordered, mutated and extra bytes
fail admission.

**hia-directory-release-set** plans the complete inventory before publishing
output. It captures each regular file, checks metadata and bytes again,
rechecks the directory inventory, and emits one collection from a single
bounded mapping. It never keeps a second complete collection buffer.

**hia-release-set** admits the whole collection before making its one private
pending directory. It verifies the retained descriptor identities, every
member and all volume bytes, then performs one atomic no-replace
publication. The verify and attest commands preserve the original
descriptor custody rules. They require the complete collection.

**hia-release-set-finalize** uses the original sealed HIAFIN01 inventory/FD
frame with collection-specific executable names and receipt schemas.
It requires install and source-attestation receipts to agree on the
aggregate file count, complete collection bytes, outer digest and volume
count. Duplicate, unknown and missing receipt fields are refused.

The native release owner obtains **hia-subprocess-set** from the actual DAG
publication table. It retains that row's FD and extent, hashes that same
FD, and writes the resulting digest into the finalizer frame. It checks
that the retained FD and extent still identify the selected row before
creating the frame. The old bootstrap runner pin does not supply this
new finalizer identity.

## Distinct subprocess profile

**hia-subprocess-set** implements HIASUB02 requests and HIASBR02 receipts.
Its stdout bound is the complete collection limit. Its stdin bound adds
65552 bytes for the retained source-attestation tail. It requires exactly
2147483648 bytes of address space. The existing cleanup, executable-size,
stderr, descriptor, seal and process-ownership contracts remain in force.

The runner streams through bounded I/O buffers and sealed descriptors.
It does not map the entire stdin and stdout simultaneously. The old
HIASUB01 profile still rejects I/O limits above 536870912 bytes and rejects
the new request magic.

## Source construction and default selection

**release_stage_collection.hiastd** is logical stage 33. It publishes:

- hia-release-set
- hia-directory-release-set
- hia-release-set-finalize
- hia-subprocess-set

The recipe captures all HIA and mechanical adapter inputs, compiles its
HIA inputs twice, invokes native HIA packers, compares complete expected
ELF bytes, recaptures its inputs and publishes the four verified products.
It retains the original DAG node, handle and byte limits.

The native post-cold author selects the collection profile when the actual
release owner registers this family. The collection post plan adds
hia-release-set as the ninth publication and declares the top-level
release_format field with value "collection". Explicit legacy construction
retains the eight-tool domain and the old absence of that field. The plan
is included in preparation's after-source-pins.json; it is intentionally
a development-plan extra outside the native source-manifest domain.

The cold-chain observer must check that plan's complete preparation pin
before choosing its format. Native post receipts, stage receipts,
publication bytes and manifests still undergo their complete existing
binding checks. A format declaration does not replace cold admission.

## Regeneration

Run these authors from an integrated source tree, before the final
preparation/freeze cycle:

    python -B -m tools.generate_hia_release_collection
    python -B -m tools.generate_hia_release_collection_transport
    python -B -m tools.generate_hia_release_collection_directory
    python -B -m tools.generate_hia_release_collection_finalize
    python -B -m tools.generate_hia_release_collection_subprocess
    python -B -m tools.generate_hia_release_collection_release
    python -B -m tools.generate_hia_release_extension_catalog
    python -B -m tools.generate_hia_release_owner

The integrated native source authority and hosted source custody lists
must include the new actual inputs. Then run the normal native preparation
to regenerate Worker, contract and cold/post construction plans. Commit
those deterministic inputs before starting a fresh matching-source
qualification. The cold budget remains 180 seconds plus its original
3-second cleanup allowance; the ordinary/install/rebuild budget remains
1800 seconds.

## Reproducible component gates

An explicitly supplied native B3 compiler builds every image used by:

    python -B -m tools.qualify_hia_release_collection \
      --compiler /absolute/path/to/hia-source-build \
      --output /absolute/path/to/new-component-results

This executes all 17 native core and kernel tests with zero skips and
compares every constructed ELF with its captured adapter and compiled
HIA images. The two unittest modules require the explicit
HIA_COLLECTION_CORE_ARTIFACTS and HIA_COLLECTION_ARTIFACTS directories;
the qualification command supplies fresh ones automatically.

The additional executable qualification tools are:

- tools.qualify_hia_release_collection_owner: 14 owner FD/SHA controls
  and 32 strict install/source-attestation receipt controls.
- tools.qualify_hia_release_collection_profiles: old/new protocol
  boundaries and maximum-domain native streaming I/O under the retained
  2 GiB address-space bound.
- tools.qualify_hia_release_collection_finalize: real descriptor,
  publication, failure and receipt-loss finalization cases.

The implementation campaign also exercised native pack, install, verify
and byte-exact repack of a 268435920-byte, two-volume collection under a
kernel 2 GiB address-space limit. The maximum-I/O probe supplied a sealed
1073938448-byte stdin, captured 1073872896 bytes of stdout, and compared
every output byte with the input prefix. The native probe checked the
actual soft and hard address-space limits.

These are component and capacity results. They do not certify a new
whole-source release, a matching-source cold chain, an installed Worker
or a final wheel. Those results belong only to the final integrated commit
and its fresh complete qualification.
