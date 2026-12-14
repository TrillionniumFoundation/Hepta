# Four bounded reads in the private value-name interner

Status: normal source generation and 58 source/Core VM controls passed. No native compiler qualification or
speed measurement has been performed. The original PR1306 native gate remains a
failure at the original 180-second qualification limit, with three seconds for
cleanup. These four reads are a structural performance hypothesis, not an
established explanation of that timeout.

## Exact predecessor and change

The predecessor is Hepta `208aaa493ddcb8f29aa8d2e64afe989eec9fd631`, tree
`15b647f548d944d1bbad03a3a0cfd61b76ffec28`.
`tools/hia_selfhost_names.py` is the actual author of the HIA function. Its
complete original UTF-8 file has 45,895 bytes and SHA-256
`72d2a3aa4231304939be67de24762427c9d51d275e58d33f5f8c1b78717878aa`.
The corrected author has 45,927 bytes and SHA-256
`35ebd3f1d3ea54315f236b6870e1e496b734b8d01d53f42c8aed97694207079f`.
All four changes are inside `read_value_name`; no other author bytes change.
The first draft accidentally named a nonexistent `state_get` helper. Its normal
generation failed with `KeyError: 'state_get'` before producing a new compiler;
that draft and original failure remain preserved. The corrected four calls
explicitly name the existing `state_get32`, adding 32 bytes in total.

| Actual read | New read | Stored-value bound | Dominating write |
| --- | --- | --- | --- |
| `get(w, 472)` for the hash slot | `state_get32(w, 472)` | `0..2**32-1` | Successful `identifier` masks every hash update and then uses full `put(w, 472, h)` |
| `get(w, 480)` for the next value index | `state_get32(w, 480)` | `0..2048` | `parse_function` performs full `put(w, 480, 0)`; the only later writer is full `put(w, 480, index + 1)` after `index < 2048` |
| `get(w, 456)` for the source position written to a new record | `state_get32(w, 456)` | At most the unchanged 1 MiB source limit | Successful `identifier` writes the actual scanner position with full `put(w, 456, begin)` |
| `get(w, base + 16)` for an already interned index | `state_get32(w, base + 16)` | `0..2047` | The vacant-record branch writes full `put(w, base + 16, index)` only after `index < 2048` |

`read_value_name` has 952 original bytes including the leading newline and the
two final newlines. Its SHA-256 is
`26f483a939a7b54697c123d98df9733656cc5e8efa85e413ce62ed99982c7ed9`.
The four inverse substitutions reconstruct the complete original function and
the complete original author file byte for byte. `DRAFT.json` and `SOURCE.diff`
bind this independently checked inverse; the static preparation does not run a
compiler or execute a program.

## Initialization and bounds

The actual `compile` entry in `tools/generate_hia_selfhost.py` rejects workspace
smaller than 1,048,576 bytes, source larger than 1,048,576 bytes, and output larger
than 1,048,576 bytes before parsing. This change does not alter those conditions,
the original buffer ownership/aliasing contract, or the observed disjoint
source/output/workspace contract used by the native qualifier. It does not
authorize calls to the internal interner on arbitrary externally modified
workspace bytes.

At the beginning of every admitted function, `parse_function` resets the full
word at 480 and zeroes all 49,152 bytes of the 2,048-entry table. This occurs
before `parse_params` or any body-value parsing. The table occupies
`[955152,1004304)`, with 24 bytes per record. Its last complete record ends at
1,004,304, below the unchanged workspace minimum. The existing subsequent block
name table begins at 1,004,304. The candidate does not move either table or any
other workspace region.

The hash is masked before the slot is derived. Multiplication and masking are
unchanged; the final shift gives a slot in `0..2047`. Each probe increments and
masks the slot with 2047, and the loop still rejects after at most 2048 probes.
The four-byte read of `base + 16` therefore remains inside the same complete
eight-byte record field that the original code read.

A record's size is zero only when vacant. On insertion, `identifier` has already
accepted a size in `1..128`, checked every identifier byte, and performed the
complete full-word writes of its source position, size, and masked hash. An
identifier failure returns before any proposed read. The insertion branch
checks the next index against 2048 before writing the record. Existing records
are consumed only after the zero-size branch has been bypassed and
`same_identifier` has compared the exact size and every source byte. The hash
still serves only to select a probe position, not as name equality.

The proposed source control also follows actual call edges and the unchanged
literal-token dispatch of `expect`: removing
`parse_function` from the graph makes `read_value_name` unreachable from
`compile`, and the calls before the complete table clear cannot reach it. This
does not mistake an ordinary header-token `expect` for its distinct value-name
branches at kinds 256/260. A direct kind-256 call is a positive control for the
analysis. This checks the initialization boundary against the composed source;
it is not a substitute for the original native malformed-input and workspace
observation controls.

## Dynamic writes and limits of the static reasoning

The constant-address inventory alone is not exhaustive and is not a formal
non-aliasing proof. The normal generator's actual composed source has also been
projected to all direct `put`, `state_put32`, `store` and bulk workspace calls.
The full projection, with the complete bodies containing dynamic addresses, is
`WRITE_INVENTORY.json`, 68,607 bytes, SHA-256
`56d0808b12a6d8b792f690f7e389f1ac432b1be421c4d725ecde8deaf8d1e992`.

There are two other actual constant writers: `validate_exports` copies the
retained source position into 456 and the retained hash into 472 using full
`put`. The source control includes both rather than claiming `identifier` is
their only writer. Each new read of either field in `read_value_name` is still
dominated by that invocation's successful `identifier`, with no intervening
call before the hash read or the vacant-record position read. The table probe
only performs `same_identifier` reads before the latter branch. Counter 480
instead persists across calls within one function, so its full reset, bounded
increment and separation from other writes are essential.

The only dynamic non-helper workspace writes in the low header are the two
output-list writes and the return-list write:

| Writer | Existing bound before the write | Complete byte extent |
| --- | --- | --- |
| `owned_read_outputs`: `296 + count*16`, `304 + count*16` | `count < 3` before either full word write | Union within `[296,344)` |
| `return_results`: `400 + count*8` | `count < function.result_count`; `read_result_types` admits at most 3 | `[400,424)` |

The full words at 440 and 448 end at 448 and 456 respectively. The next full
word after the interner counter begins at 488. Neither overlaps the protected
intervals `[456,464)`, `[472,480)`, `[480,488)`. The only low-address bulk clear
is `[0,256)`. The other bulk clears are the existing graph/loan areas, the SSA
area, and the complete value-name table.

The remaining dynamic writes use the unchanged higher workspace regions:
function records `[4096,45056)` (128 functions), block records
`[45056,536576)` (1536 blocks; 16 parameters within a record), SSA records
`[536576,569344)` (2048 values), the argument area starting at 569344 (16
actual arguments), relocations `[570368,858368)` (12000 entries), call graph
and marks `[858368,875776)`, capabilities `[875776,924928)`, loan work areas
`[924928,928528)` (including the 256-entry queue), formal/block origins
`[928528,955152)`, the value-name and block-name tables, and exports
`[1010448,1016592)` (128 entries). Their index admission and full-write code are
unchanged. In particular the private value-name record index and probe slot
remain bounded as described above; multiplication cannot wrap those addresses
back into the low header. This is a source-level audit of the existing closed
compiler path and its established limits, not a new universal memory theorem.

The generic word helpers intentionally accept an address parameter, so their
dynamic `at + i` stores are traced through these actual call sites rather than
misclassified as an additional arbitrary low-header writer. The separate
workspace-forwarding projection records whether the actual source passes `w`
to a differently named writable formal or creates a workspace alias. Source
observations, complete native workspace observations and the unchanged
malformed-input controls remain separate evidence; no such check is replaced
by this inventory.

The actual forwarding projection is 346 bytes, SHA-256
`243ba2f1308ef05b18e6b247749c9a968b675e5f55f0e7861a5ccc0ced25f5c5`.
It records no workspace alias assignments and no forwarding to a different
formal; the only direct workspace intrinsics are `byte`, `length`, `store`, and
`fill_range`. Both projections bind the complete composed author SHA-256
`293bc028cf6b726e53edf10652d86563e3a1a46f76f9da62ff3101d5a7f1b9d2`.

## Why the read widths agree in this domain

The original `get` reads eight little-endian bytes and returns a `u64`. The
existing `state_get32` reads the first four bytes with the same little-endian
composition and also returns a `u64`. The original `put` writes all eight bytes;
it is unchanged. For each listed bound, that full write sets bytes four through
seven to zero. Therefore, at these four initialized read sites, both readers
produce the same `u64`. The source text removes four byte loads and their
shift/or contributions inside each invoked helper; it does not establish an
observed end-to-end timing gain.

No generic `get`/`put`, numeric token at offset 16, public value width, full hash
write, full index write, error code, probe limit, capacity, identifier comparison,
or qualifier budget changes. The prior four narrowed reads in
`same_identifier`/`lookup_identifier` remain unchanged. The existing scanner
error read at offset 40 was already narrowed by the normal generator; the new
closed source inventory records it explicitly when inspecting this function.

## Source controls and normal generation

The existing source inventory and all its negative cases remain. The candidate
adds wrong-field, wrong-buffer, wrong-record-offset and write substitutions to
that closed inventory. An exact inverse/function hash and the actual full-word
writer inventory check the relation to the predecessor. Core VM boundary cases
start the workspace with nonzero bytes, use the actual unchanged full `put`, and
compare both readers plus the high four bytes. The counter maximum, both end
records, the source boundary, and the maximum 32-bit hash are included. A
separate full-width value at offset 16 demonstrates that the two readers are
not globally interchangeable. These are finite controls, not a proof of all
programs.

The unchanged normal generators have produced both checked-in HIA programs,
followed by the normal source contract generator. Each generated HIA file has
exactly four call targets changed from `f37` (`get`) to `f39` (`state_get32`);
their byte lengths remain 466,227 and 451,531. The contract changes only the
four affected source hashes. All 58 declared source/Core VM controls passed
with zero skips in 13.594 seconds, using the original strict unittest runner;
the complete 3,342-file source map is identical before and after that gate,
SHA-256 `42f84d666c0b71e4d1076976e9429035fe66bf59b24c751780e5ff3967595f8e`.
The original source-control job is `1a273a84f3d-10ced-1773e`, with authoritative
success/exit 0 and complete durable output. The first failed author-generation
job `1a2739efb58-10ced-17663` and its complete stderr are retained separately.

The five resulting changed paths must be frozen as a new source before the new
classic cold and full keyword qualification. The original 180+3 owner, 19 families/38 phases,
case sets, all reference processes, two native workers, bounded archive path,
and original false qualification fields remain in force. The previous 208
timeout and the separate B07 55-case result keep their original identities.
