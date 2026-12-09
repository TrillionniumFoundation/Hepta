# Background path error status ABI successor

This change repairs the background release recipe's use of the error renderer
after the borrowed-u64 NDU entry was introduced. It has component execution
evidence and complete recipe/source inverse relations. A fresh complete native
preparation, cold qualification, release, installation and installed rebuild
remain required for the resulting source contract.

## Observed failure

The fixed source commit `7dffa867f8fa6cea68ecc1eafb373196850c0468` completed a
fresh seven-stage native construction, all 60 cold phases and the post-cold
source bootstrap. Its ordinary release then returned 65 before publishing a
release. It did so within its original 1800-second limit. The retained proof
group had completed; the next group was `release_stage_background_core.hiastd`.

The background graph still checked a 222318-byte error source with SHA-256
`04a4f0acc7cdb370ff3586cf92074c346eacc0793e85da6d3e476896d6d91486`.
The actual current source is 222909 bytes with SHA-256
`1fff2f746a4c91a82ace7cc57a1d0ef12f000af81a51009676e58bbcaea91d55`.
The independent source-literal observer found four failing comparisons in the
original graph, at one-based nodes 1899, 1902, 2183 and 2184. All other 432 source
comparisons matched. Two literals feed these four comparisons.

Refreshing those source literals alone would leave an ABI error. The original
background bridge requires a zero return status, then reads the rendered size
from workspace word zero. The current public NDU error entry returns that size
directly as a u64; it maps the two original error statuses to u64 sentinels.
The generic callback adapter's u32 truncation does not turn a successful
positive JSON size into zero.

## Complete native image relation

The completed cold compiler image was 646696 bytes, SHA-256
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.
The existing `HIA_NATIVE_BORROWED_U64_NDU_PACKAGE_V1.json` relation recovered
the complete preceding error source. Two actual native compiler calls compiled
that source and the current source independently:

| Image | Bytes | SHA-256 |
| --- | ---: | --- |
| Original zero-success status entry | 161839 | `1f531adac19950868dfde8df17f8b68668d87a0a79121c44d338221644898d2b` |
| Current public borrowed-u64 entry | 162312 | `7d92a6211f032850c84a102bf01ca8627916b1dffd3c7c0f687abc5824be41b2` |

Taking the last 161839 bytes of the current image was tested and rejected: its
hash is `bedd46be7ca0986dfb12807675286acbef31984dc1d6404e3ed555ed60d15ecb`.
The original 62-byte SysV entry wrapper is still at the front of the current
image. The complete original function body begins at offset 535. These two
complete comparisons passed:

```python
current[:62] == original[:62]
current[535:] == original[62:]
```

Consequently `current[:62] + current[535:]` is byte-for-byte identical to the
entire independently compiled original status image. This relation adds no
machine-instruction literals and guesses no relocation. Both complete image
identities and the exact two extents are fixed in the new profile.

The complete retained error corpus was also executed: 70 input frames, five
output capacities and three workspace sizes produced 1050 observations. Each
observation called the original image, the explicit status projection and the
unchanged public u64 image, for 3150 actual native calls. The status entry and
projection returned identical statuses and wrote identical complete outputs
and workspaces. The u64 entry returned the defined size/sentinel mapping with
the same bytes. Guard regions and read-only inputs remained unchanged. There
were 103 successful positive-length u64 returns, 172 insufficient-capacity
status returns and 775 other refusals. The corpus includes path escaping,
invalid path bytes, empty paths, long paths and malformed frames.

These observations qualify this bounded ABI compatibility relation. They do
not constitute a fresh release run or a proof of the whole language.

## Native recipe change

`tools.hia_background_error_status` authors one explicit complete graph
successor. Each of the two independently compiled error images is checked at
its full current size and SHA-256 before the graph selects two bounded op-15
views and concatenates them with the existing op-16 operation. The original
status-image checks, duplicate-compilation comparison and every background
business/publication assertion remain in place.

| Property | Retained graph | Successor graph |
| --- | ---: | ---: |
| Complete bytes | 176889 | 177769 |
| Nodes | 3135 | 3153 |
| Greatest handle | 2016 | 2030 |
| Publications | 2 | 2 |
| Native node limit | 8192 | 8192 |
| Native handle limit | 2048 | 2048 |

The retained graph SHA-256 is
`6d57143d20f7a48c174baf614d7e87467f93f0853fdc3131d339099f217a02aa`.
The successor graph SHA-256 is
`5089b857e6c834df418bf0ab36849075724c46829e9d7ee377fb8692c975419f`.
The inverse removes only the two declared projection sequences and restores
the two original source literals. It must recover every byte of the complete
retained graph. The original borrowed-u64 binding reader then verifies its
existing predecessor relation without changes to the historical profile.

The public NDU source, NDU packer, generic callback adapters and background
bridge source are unchanged. All background `path_error` consumers receive
the original complete status image through their existing bundle entry.

## Preparation and retained checks

The current preparation entry still uses the complete original native
preparer, its AST inverse, native contract producer, physical source custody,
subprocess ownership, phase catalog and deadlines. Its two release-binding
calls select the new author. That author first verifies the original complete
bindings for all 14 stages, using the explicit background predecessor where
needed, then applies the new background relation.

The development selection receipt advances explicitly from v1 to v2 and
captures all eight original sources plus the new author, profile and tests.
A v1 receipt cannot qualify the new selection. The complete original source
bytes of the preparation selector, selection reader and retained binding
tests are recoverable through the profile's fixed full-file splice relations.
All original assertion ASTs are unchanged. The retained binding tests select
the explicit complete predecessor data; current-graph controls are separate.

```sh
python -B -m tools.hia_background_error_status --write
python -B -m tools.hia_background_error_status
python -B -m unittest -v \
  tests.test_hia_background_error_status \
  tests.test_hia_borrowed_u64_bindings \
  tests.test_hia_borrowed_u64_export
```

The 31 current and retained tests passed. The independent source-literal
observer checked all 436 comparisons against the successor with zero
mismatches and retained all eight negative controls. The native source
dependency checker retained its 1911-path authority and 1910 cold source paths.
No source-authority membership or native execution budget was expanded.

The checked-in native contract is intentionally not relabelled as a successful
new contract by this component patch. The reviewed combined source candidate
must run the original native preparation producer and all subsequent required
gates. The previous fixed-commit cold success and failed ordinary release remain
separate historical executions.
