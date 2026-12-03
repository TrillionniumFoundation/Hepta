# Native retained metadata identity and private query batches

The retained metadata owner uses the `HIARAU05` composition with 21 native
roles. The additional batch, index and page-tree roles are compiled HIA
programs. The syscall capsule executes their bounded operations; it does not
decide record identity, query results, page ordering or transaction publication.

## Observable contract

Every successful metadata query reads all retained original records in its
admitted namespace before publishing a result. A previously observed request keeps its request ID, owner, tool and
accepted time. A terminal record keeps its terminal state and elapsed value.
An Unknown record can complete. A changed terminal record is refused; restoring
the original record permits a later fresh query. New, deleted and recreated
records are reconciled through the current namespace observation.

The index is disposable, held by an unnamed private inode, and owned by the
live audit process. A query compares fresh original content against the prior
committed identity snapshot. Changed membership builds a separate copy-on-write
tree. Original-byte and namespace fences complete before the new snapshot and
private responses are published. This path does not claim persistent cache
reuse across process restarts or an asynchronous pending-index worker.

Private metadata requests use `SCM_RIGHTS` reply capabilities and versioned
request/reply frames. The owner groups at most eight queries, preserves their
original deadlines and releases each owned descriptor exactly once. The
collection window remains 1 ms for usage and 2 ms for archive paging. The
query deadline remains three seconds, including original reads, validation and
the final fences. Cancellation, malformed ancillary data and expired requests
do not authorize reuse of another caller's response channel.

## Queued requests and HTTP metadata frames

A fresh group can encounter requests that were already queued while an earlier
group performed its original-record scan. If its original collection cutoff
has already passed, the owner drains only immediately available requests of the
same kind whose recorded entry times lie within that first member's original
window. It checks each original absolute deadline and retains the eight-member
limit. An empty nonblocking receive freezes the group immediately. This path
never waits for another arrival, changes an entry time, joins an already frozen
group or extends the one- or two-millisecond cutoff.

The HTTP producer uses the metadata frame's existing zero-length opaque catalog
field. The unchanged reader still accepts and validates its original complete
format, including nonzero catalog lengths. The producer retains all headers,
body bytes and SDK descriptors that the metadata decision reads. Complete
native before/after response differentials cover both modes and original input
boundaries. This avoids copying an unused catalog for every request; it does
not cache a query result or skip retained-original reads or final fences.

## Incremental snapshots and refused operations

Incremental construction still reads and validates every retained original.
A complete drain of the held namespace watch selects either a copy-on-write
update of the previous private tree or a full new tree. Actual retained
deletions, namespace loss and unknown events require the full path. Recognized
temporary publication names do not imply that a retained record disappeared.
An unchanged record is skipped only when both its complete value and its
stable file identity match. Final tree membership must equal the complete
observation count before publication.

A duplicated descriptor owns the new transaction's handle to the existing
private inode. It does not replace the old committed identity context until
the normal commit and final namespace fences succeed. A failed shared-header
write is not described as rolled back; the next attempt must rebuild. The old
reachable pages and committed identity context remain authoritative.

Descriptor ownership is recorded immediately after a successful kernel
allocation returns, before another clock check can refuse the request.
Rejection closes each new owned descriptor once; it does not close a borrowed
old descriptor or retry a close after an interrupted return. A refused
read-only tree continuation is reset without replacing its committed root,
page extent, row count or generation. A new query must perform actual page
reads and validation again. These transitions neither extend the three-second
deadline nor reuse the rejected request's result.

## Bounded observations

Page validation checks the same complete header, records, separators and unused
bytes as the scalar implementation. The bounded word routines only change how
those bytes are read:

- Zero spans use eight-byte equality followed by an exact remaining-byte tail.
- Hexadecimal validation computes independent byte-lane predicates, with no
  cross-byte carries, then checks any remaining bytes individually.
- Key comparison skips equal eight-byte words. It compares the first differing
  word by its bytes in original lexical order; it never compares little-endian
  word values as lexical keys.
- Binary-search midpoints use the equivalent unsigned right shift by one.

No page format, capacity, I/O continuation, copy-on-write allocation rule,
commit boundary or query deadline changes. The actual old and new native page
programs produced identical complete input/output traces and final page bytes
under the original 16,385-record controls.

## Construction and independent controls

The metadata integration preserves the existing controller publications. Stage
11 retains its six products and includes the three new audit source inputs. The public
HTTP component builder uses the current `HIAMHP02` composition and a 48-byte
`HIAMBR01` bridge reference. The reference binds the complete bridge executable's
size and SHA-256; it does not embed the entire bridge in that slot. The
component constructor places the already-qualified native bridge in the parent
of the controller directory, matching the production bootstrap's held-directory
capture and SHA-256 verification.

The following commands consume selected actual native compiler products or the
four pinned native seed roots. Use fresh output directories. They are component
qualifications and do not replace matching-source cold admission, release
construction, installation or installed Worker validation.

```sh
python3 -B -m tools.qualify_hia_mcp_request_audit_sources \
  --source "$SOURCE_ROOT" --bootstrap "$NATIVE_COMPILER" \
  --cold-receipt "$COLD_RECEIPT" --output "$AUDIT_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_index_tree_words \
  --compiler "$NATIVE_COMPILER" \
  --original-index-author tests/fixtures/hia_index_word_original/index_state_author_v1.py \
  --output "$WORD_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_index_tree \
  --image "$AUDIT_OUTPUT/index_tree.flat" --construction "$TREE_CONSTRUCTION" \
  --rows 16385 --output "$TREE_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_index_tree_faults \
  --image "$AUDIT_OUTPUT/index_tree.flat" --output "$FAULT_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_metadata_late_fd \
  --build "$AUDIT_OUTPUT" --output "$FD_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_index_cow_continuations \
  --build "$AUDIT_OUTPUT" --output "$CONTINUATION_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_metadata_queue \
  --build "$AUDIT_OUTPUT" --output "$QUEUE_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_http_catalog_frame \
  --source "$SOURCE_ROOT" --bootstrap "$NATIVE_SEED_ROOTS" \
  --existing "$HTTP_COMPONENT_OUTPUT" \
  --before-source tests/fixtures/hia_http_catalog_original/post_v1.hepta.txt \
  --output "$HTTP_FRAME_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_metadata_batch \
  --audit "$AUDIT_OUTPUT/hia-mcp-request-audit" --output "$BATCH_OUTPUT"

python3 -B -m tools.qualify_hia_mcp_metadata_batch_public \
  --bundle "$STDIO_CONTROLLER" --http-bundle "$HTTP_CONTROLLER" \
  --output "$PUBLIC_OUTPUT"
```

The original scalar author fixture is pinned by the native differential
qualifier. It is an independent test input, not a selected production author.
The HTTP producer fixture likewise preserves the exact original HIA source as
test data; it is not a second production implementation. Its qualifier accepts
an existing component build only when its recorded producer source and actual
image match one of the two exactly selected, freshly compiled producers. The
metadata reader and SDK source/image bindings must remain identical.

The scalar/word gate covers every byte value at every key position, zero-tail
bits throughout a page, word boundaries, remaining-byte tails, mixed words and
first-difference lexical order.

The retained original Rust source fixture and its original run receipt remain
reference inputs. The legacy usage-policy qualifier's two original observation
pins remain unchanged. Fresh independently collected Rust observations are
versioned separately; they must not be reported as recovery of missing legacy
files. Previous native checkpoints, partial stdout/stderr and source-stage
snapshots are not selected production or test inputs.
