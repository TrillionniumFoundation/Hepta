# Position record semantic coverage

The original owner is the exact package hepta/hia_assembly_source_positions.py,
not an assembly grammar validator. This explicit bridge transports original
immutable byte input and sixteen little-endian u64 fields. It does not change
the ordinary package/default path. This is a scalar native staged protocol:
the host performs exact input type checks, byte/word transport, safe array
indexing, fixed stage sequencing, coordinate storage, and final text and
dictionary materialization. There is no hosted semantic prevalidation.
Caller-relayed states and coordinates are not authenticated; this is not an
admission owner or new authority boundary.

| Original decision in sequence | Native operation |
|---|---|
| Raw bytes cap, record multiple of 128, count ≤ raw+1 | record_preflight |
| Decode original complete UTF-8, compute every boundary and EOF | raw_start, raw_step, raw_query, raw_finish |
| Kind/path compatibility, flags, fn/block/op presence, required item | record_head |
| Main span range then boundary | record_span |
| Declared line | record_line |
| Function name required/missing or unexpectedly present | name_mode |
| Function name span and ASCII | record_span, ascii_byte |
| Block name required/missing or unexpectedly present | name_mode |
| Block name span and ASCII | record_span, ascii_byte |
| Absent value exact two missing offsets; ASCII/JSON classification | value_mode |
| ASCII span then bytes | record_span, ascii_byte |
| JSON span then surrounding quote bytes | record_span, quote_pair |
| Complete JSON string contents | json_step, json_finish |
| Expanded origin classification | record_head result bit |

Native path/mask and kind/flag tables are generated from the exact pinned
original package data, and native uses full u64 equality, not narrowing.
Unused item fields are not checked. Native record paths do not imply original
Core inventory membership. Host path/kind strings are generated from the same
pinned data but used only after native acceptance. Duplicate paths remain
ordered; null/absent values do not get a value field. Byte offsets must be
valid boundaries before text scans. Host never sends invalid array indices
to the executable; out-of-range offset transport returns a sentinel, and
the native span stage itself chooses out-of-range before boundary error.

The raw UTF-8 fold is the original previously authored permissive fold. At
each offset it has the count of completed scalars on the current LF-delimited
line and the zero-based line count. Nonzero continuation mode denotes an
interior boundary, returned as zero. At the final offset a nonzero mode
refuses incomplete UTF-8. It restricts first/continuation bytes for
overlong, surrogate and too-high scalar cases, while retaining all valid
Unicode scalars, C0, BOM, bare CR and any non-LF separators. LF alone resets
column; prior strict assembly line limits are not introduced. Source bound
ensures coordinate counters cannot overflow.

For valid raw UTF-8 already established, the JSON content grammar uses a
finite native automaton. State 1 admits non-control/non-quote ordinary bytes
and transitions on reverse solidus to state 2. State 2 accepts exactly the
eight simple escape characters or lowercase u. The four descending hex states
accept exactly ASCII hex and return to state 1 only after four digits.
Every other transition or malformed terminal state refuses; surrounding
quotes are validated separately. This recognizes exactly a single complete
JSON string (surrogate escapes are legal as syntax, including isolated ones),
and no unescaped quote or trailing additional JSON token. Because opening
and closing bytes are exact ASCII quote and full content meets this grammar,
a non-string result after JSON materialization is unreachable on valid
input. Python json.loads is called only after native acceptance to construct
the decoded Python string, preserving its treatment of valid surrogate pairs
and lone escaped surrogates; it is not used to decide acceptance.
Errors preserve public ValueError text and first bad record/index, not the
original implementation's chained exception object/call stack.

The staged scalar profile retains the original 1 MiB raw and raw+1 record
bounds without increasing the native foreign-buffer ceiling. Both the original
and explicit bridge memoize accepted string spans within one immutable raw input
after native validity is established; span and quote checks still occur on
every use. This does not claim equivalent runtime cost. Original full
record expansion is mechanical and no semantic Core verification or default
routing is granted by these results.
