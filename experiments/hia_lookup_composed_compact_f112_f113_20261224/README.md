# Exact pure-terminal compaction closes composed source cap refusal

Optional source-level HIA experiment starts from exact #1702
`5eeb378bf008d70921eef9cae3702146a9a755a6` and original actual
#1720 cold-admitted B3 `b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
The individually proved f112 (#1769) and f113 (#1794) combined
source in #1802 required 1,547 blocks and actually refused original
edge target cap INVALID18. Original bounds are 1,536 blocks and
8,192 instructions. The original compiler source/author/default
remain untouched.

Exact pure-terminal compaction removes 12 duplicate return
blocks in those two functions only. The f112 blocks have either
the same pure const0 or const1 return with identical ordered
readbuf/mutbuf params (6 zero-return and 5 one-return blocks,
deduplicate 9); f113 has four identical returns of ordered scalar
param2 with the same readbuf/mutbuf/u64 params (deduplicate 3).
No memory read, guard, hash test, exact identifier comparison,
fallback, branch condition, argument vector or effectful operation
moves or disappears. Redirect only predecessor target labels to the
retained alpha-equivalent terminal. Each redirected terminal's
ordered parameter bindings and return/trap/no-write behavior are
identical. The whole independently verified Core dictionary
comparison proves that the only differences from #1802 combined
source are those terminal removals and edge target redirects.

The actual compact source SHA256 47051c9e… has 126 functions,
**1,535 blocks and 8,146 operations** (was 1,547/8,155).
Original default author re-renders original source exactly before
and after. No cap widening, no new helper state or authority.
Source proof, alpha-normalized return keys, complete edge map,
prior proof/source/author/correctness hashes and fixture hashes
are in generation.json.

## Actual correctness and native self-source recurrence

* 607 f112 +413 f113 helper fixture rows: 4,080 actual old/compact
  VM/native calls, 188 real bounds/SIGILL trap rows. The exact
  prior fixture populations include malformed source offsets,
  collisions/earliest match, short/zero workspaces, u64 wrap,
  partial hash bounds/first trap; complete output/workspace/status
  agree byte-for-byte against independent reference.
* Original admitted B3 actually emitted C1 from compact candidate
  source. Fresh actual C1 and C2 each compiled the same source to
  C2 and C3. All three 636,868-byte native images are identical
  SHA256 01cb3f908d121ae68768be048d03b2d4c95aa8296d18e713fc65af38edd00915;
  complete raw output, full 1 MiB workspace and status identical.
  Both independently recurrent f112-only and f113-only actual
  images from #1802 also compile the compact source to that same
  raw output/workspace/status.
* Twelve full input cases, original B3, both individual actual
  compiler images and compact C1 all byte/status/workspace exact:
  original selfhost, compact self-source, both individual
  self-sources, exact resource, ordinary and long-name bytesum,
  short resource, malformed, leading-zero, overflow, and original
  noncompacted over-cap #1802 source. The latter remains actually
  INVALID18/phase0/1,535 admitted/no output on all four compilers.
  No source limit was relaxed to admit the compact candidate.
* Actual unchanged correctness owner 180+3 PASS/ECHILD. Complete
  report 0001b54a…. actual_compact_image.zip preserves only one
  unique actual image, independently reopened losslessly; the
  three actual generations agree exactly.

## Actual quality-matched paired entry timing

80 balanced AB/BA actual native entry pairs against original B3,
fresh independent buffers, held exact RX maps, every complete
output/workspace/status equal and tied to preceding correctness.
Original timing owner 180+3 PASS/ECHILD.

| Same input | CPU original, s | CPU compact, s | Ratio | Faster pairs |
|--|--:|--:|--:|--:|
| Original selfhost | 9.249843 | 8.745331 | .945457 | 12/16 |
| Compact self-source | 9.092910 | 9.031961 | .993297 | 12/16 |
| Exact resource | 1.845144 | 1.851524 | 1.003458 | 5/12 |
| Resource short | .919828 | .919792 | .999960 | 5/8 |
| Long-name bytesum | .021075 | .020170 | .957080 | 4/8 |
| Bytesum | .010185 | .010731 | 1.053648 | 3/8 |

Selfhost-original median paired CPU ratio .967771; own compact
self-source median .992023. The original-selfhost total is a
favorable scoped point estimate, but own-source gain is small,
resource essentially neutral and tiny plain bytesum adverse.
Refusal timing totals are particularly sensitive to microsecond
variation; all raw observations retained. These actual combined
measurements are not the sum of individual gains, not broad speedup
or stable cold evidence, and not matching full candidate acceptance.
Retain original default until exact candidate source/cold and
matching post-gates qualify independently. No owner, installed
route, production authority or default changed. `DENY_ALL` unchanged.

## Reproduce

Use exact #1702 source and #1720 actual original cold report/B3,
exact #1769/#1794 prior experiment directories, and exact #1802
composition evidence directory. Run `compact_candidate.py
--root <#1702> --unroll <#1769> --prefilter <#1794> --prior <#1802>
--output <fresh dir> --explicit-compact`. Run
`qualify_compact.py` with the same root/unroll/prefilter/prior,
`--compiler <B3.image.bin> --cold <original cold.json>
--generated <generated dir> --output <fresh dir>`.
Finally run `benchmark_compact.py` with same root/compiler/cold,
`--candidate <actual C1.image.bin> --candidate-source <exact compact .hepta>
--correctness <verified correctness.json> --qualification <owner qualification>
--output <fresh dir>`. Coordinate isolated CPU. Timing pins this
actual candidate and correctness identity; if a reproduction differs,
stop and review rather than silently substitute proof.
