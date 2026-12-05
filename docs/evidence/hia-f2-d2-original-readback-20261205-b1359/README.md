# F2 original derivation readback

This evidence records the original GitHub Actions derivation run 47445846910,
job 145434983611, attempt 1, for source F2
4783b6fae98d414f58b079385c32f7193c5d5c6f and tree
c00bf22540d06794fedf8f81117a9ebb916d761a.

The independent original-artifact reader completed as ROG job
1a24387cfd1-e37d-c421, exit 0, without timeout, with complete durable stdout
543447 bytes and empty stderr. Its recorded read work was 13.296262222 seconds,
peak RSS 102560 KiB, user CPU 0.731698 seconds and system CPU
0.060481999999999994 seconds. These measurements do not include all later
retrieval, publication or caller costs.

## Exact original inputs and 13 deliveries

Artifact 15901310768 is 508635 bytes, SHA256
95a2480e6c6b6b970e3679786569e78e5f26409c23d6d46844c309538f6fd2a7.
All three ZIP members were completely read with CRC and SHA256 checks.
The original delivery.tar is 4771840 bytes, SHA256
b58bfd76bbd1193e0831bbf729739de574d23dab7c8954a17406c110a1fc5762.

Artifact 15900521829 is 61906685 bytes, SHA256
b9192fc12ed42d98b000f6f3aac4b0986a2d59edcd9f49b89cbfc7dfb48f8115.
All 1033 members, 241996034 expanded bytes, were completely read with CRC and
SHA256 checks. Both ZIP buffers were separately hashed again after member reads.

RESULT.json contains every original tar path, complete-byte SHA256 and Git blob
OID, original tar mode, Git mode, and the corresponding exact F2 tree leaf.
The reader independently recomputed eight nonrecursive Git tree OIDs. Eleven
delivery files match the F2 content addresses; this is an OID identity comparison,
not a claim that a second downloaded reference copy was compared byte by byte.

The two actual new manifests are:

* native/bootstrap/linux-x86_64/manifest.json: 5547 bytes,
  SHA256 d9b3009517d04643c8554e957b5b710dad9b4a9ed1316336ec31dfdad2e441fb,
  Git 1d844df1331982b54461ae3bf8e6e022ebe9411f.
* native/frontend/linux-x86_64/manifest.json: 7090 bytes,
  SHA256 2f60c0735e681e4c27690ad9afa2372c0d68927e21fbe8cd0d2ccc53412cd8ea,
  Git ae5d74ae139541cd80e28db9f49345834865068d.

Their complete original strings are embedded losslessly in RESULT.json and the
compressed original reports. The delivery manifest was also compared byte for
byte between the two original artifacts and structurally to its original job
log line. All six producer reports match that manifest's original size/SHA pins.

## Retained bytes

ORIGINAL-STDOUT.txt is the complete 543447-byte stdout, SHA256
ece95646b9b1a60d7d59be5aa687f4fc3a2695c587902872ded6be290d48f783.
It was read through 34 contiguous original-job byte cursors to EOF. An
intermediate read response began with non-JSON error text; the exact failed
response was not retained. The same job and unchanged cursor were then read
successfully. The native or artifact-reading process was never restarted by
that retrieval recovery.

ORIGINAL-REPORTS.json.gz.base64 is a lossless text encoding of a 375625-byte gzip,
SHA256 7d090167f2fe784ccd72619345df841201ce890e4208aaeb56d485f9f7f75791.
The uncompressed JSON is 1975862 bytes, SHA256
7e34dcfd75583a90037952910ea68ae489b4fc32ac2bf1d3d4714053eb41485c.
It preserves the complete six producer JSON reports, original manifest/outcomes
text, the two new manifests and the complete original artifact member inventory.
The original ZIP artifacts remain identified separately by their Actions IDs;
their entire binary contents are not duplicated in this text evidence bundle.

All original u64/nanosecond data remains in original text. Public metadata
projections do not rewrite those originals. Temporary signed download URLs are
excluded from this public bundle.

## Earlier actual failures and the storage repair

The first readback job 1a2437d0c42-e37d-c2fc failed with OSError before a confirmed
artifact download. The subsequent small create-only write diagnostic
1a2437f54a2-e37d-c333 returned errno 122, Disk quota exceeded, even though statvfs
reported free space. No user quota was increased and no other files were deleted.

The revised reader uses one in-memory ZIP buffer at a time, streams member
verification in at most 1 MiB blocks, retains only the fixed sub-5-MiB delivery
tar and required report originals, then writes compressed evidence to durable
stdout. The original 256 MiB address-space bound, 60 CPU-second bound,
180-second read-only work limit and 183-second supervisor bound remained fixed.

Its first launch, job 1a24383c31d-e37d-c3ab, failed with HTTPError before any ZIP
bytes. The exact HTTP status was not recorded. The two original handoffs expired
at 00:01:22/24Z; the launch occurred at 00:03:58.365Z. Intent v3 preserved that
failure and used fresh temporary handoffs for the same immutable artifact IDs
immediately before launch. The source reader was unchanged.

## Scope

D2 was frozen separately as sole child of F2:
5c3497f569949bc6ff2043a3bb0f25a5b00f226e, tree
ff24da70108ed576e68c68a1d766f3e72bdb4839.
This evidence-only child does not modify that product ref or any native source.

The original derivation is source derivation only. Its manifests explicitly
retain whole_cold_qualified=false and whole_native_delivery_qualified=false.
The original F2 formal/kernel/Core native failures are preserved. The observed
Core transport success on another host does not replace those failures.
Product cold work remains 180+3 seconds, two phase workers, one archive worker,
60 phases and 479882 nodes. No captured HIA/native member, provider turn or
private maintenance task was executed by these readback procedures.
