# Trace a backward data slice to the selected return slot

An HIA program can now answer a structural dependency query from its
assembly bytes. The native slicer takes a function and a value name. It
resolves names, follows ordinary operands, follows CFG arguments by slot
and propagates demands through calls. A separate hosted checker rebuilds
the answers from admitted Core. The result is for inspection and planning.
The report never authorizes deleting or moving an instruction.

## Example

Use the Linux x86-64 environment and `IDX` directory from
[VALUE_INDEX.md](VALUE_INDEX.md). `F` is the trusted FRAMES compiler.
Choose a fresh private `SLICE` directory. `ROOT` contains the pinned
`hepta/` package. Start here.

```bash
set -euo pipefail
bash slice.sh "$F" "$IDX" "$SLICE"
python3 -IB slice_report.py "$ROOT" "$SLICE/slice" run result \
    <slice-example.hia.inc | cmp - slice-example.json
```

The [input](slice-example.hia.inc) calls the same two-result function
twice. `pair(left,right)` returns `left,right` unchanged.

```text
first:u8,skipLeft:u8 = call pair(a,b)
skipRight:u8,last:u8 = call pair(c,d)
result:u8 = int.add.wrap(first,last)
```

The [checked report](slice-example.json) finds `a` and `d` as the
structural input values. `first` needs the first returned slot of its
call. `last` needs the second slot of a different call. The corresponding
unused call operands and sibling results remain listed under `operations`.
Both calls remain in the review list. Seven distinct definitions and
six dependency edges occur in this slice.

## Meaning of a minimal shape

The root context ends at the selected function's formals. Start from the
selected definition and repeatedly apply the following rules until no new
facts are added.

1. A demanded result of an ordinary instruction needs every argument of
   that instruction. Repeated argument positions are distinct witnesses.
2. A demanded non-entry block parameter needs the matching argument on
   every incoming edge. A branch with the same target twice contributes
   two edges. The entry parameter and the signature share one definition.
3. A demanded call result in slot `j` activates a summary for its callee
   and slot `j`. Every normal return contributes the operand in that slot.
4. For each demanded formal in such a summary, request the actual argument
   in the corresponding slot at every call subscribed to precisely that
   summary. Propagate that request in the caller's own context.

The [native HIA implementation](slice.hia.inc) makes reverse sweeps over
compact source records. Demand bits only accumulate. The independent
[Core implementation](value_slice.py) uses a queue of newly reached
definitions, per-result summaries and caller subscriptions. Both must
agree on every position, declaration link and mask, including all zeroes.
The worklist generates the least set closed under these rules. It also
records the concrete operand paths that derive each edge. Cyclic CFGs and
recursive calls use the same finite summaries.

This is structural minimality. It does not prove a minimal executable
program or even a complete semantic dependence graph. All incoming edges
are possible. Predicates, execution counts, aliasing, memory contents,
accounting for resources, exceptional termination and call signatures
can impose additional dependencies. For example a loop bound can change
the result through its iteration count while appearing only in the
control review. A code change needs a separate semantic decision.

## Inspect a report

The [report generator](slice_report.py) admits the original source,
compares the native answer, and emits these separate views.

| Field | Interpretation |
| --- | --- |
| `definitions` and `root_inputs` | Typed demanded values and the input boundary of the selected function |
| `operations` | Instructions supplying demanded results, including unselected sibling results and argument positions |
| `other_observations` | Other uses of live bindings in each context, including returned-loan contracts |
| `branch_conditions` | Conditions and both targets across the static call closure of the root function |
| `effect_or_resource_barriers` | Potential reads, writes, allocations, traps, ownership and loan operations, and all calls across that same static scope |
| `shape` | Core digest, root path, all nonzero masks and exact structural derivations |
| `shape_sha256` | Digest of the canonical shape, stable across equivalent v1/v2 syntax |

Both control and effect annotations deliberately include off-path sites.
A barrier's `on_data_path` field says whether it supplies a selected result.
Branch predicates are tracked separately from data-only arguments. Memory
dependence analysis is absent. No choice of arithmetic mode or ownership
action is inferred.

A shape edge contains the consumer definition path, consumer context,
operand path, source definition path, source context, reason and optional
callee formal path. Context `-1` denotes the root, and other integers
denote zero-based return slots. `check_shape` reconstructs this exact
shape from admitted Core. Both a missing dependency and a strict superset
fail replay. The certificate is executable evidence for this definition
of slicing. It does not constitute a machine-checked compiler proof.

## Native wire format

For the raw command put `slice FUNCTION VALUE` and LF directly before a
single admitted assembly module. The indexed input is ordinary HIA text,
with no graph or positions supplied by the host.

```bash
{ printf 'slice run result\n'; cat slice-example.hia.inc; } |
    "$SLICE/slice" | sha256sum
```

The result starts with `HIASLC1` and LF, followed by two equal-length
arrays of little-endian 64-bit words. The number of records is the total
byte length minus eight divided by sixteen. Each mask in the first array
corresponds to one descriptor in the second. Bit zero means a root
demand. Bit `j+1` means demand under return slot `j` of the containing
function. A function marker collects its activated summary slots.
Argument and returned-value masks mark the individual witnesses.

Descriptor bits 0–19 hold the original token start, 20–29 its byte length,
30–34 the role, 35–42 its item slot and 43–63 the one-based primary
record number. Roles extend the [value index](VALUE_INDEX.md) with
function and block names (`3` and `4`), the callee (`20`) and jump, then
and else targets (`21` through `23`). Rows follow structural parser order.
A short call can report arguments before the callee even though its
callee appears earlier on the line. Character positions stay attached
to their own physical spellings.

Use the native command on admitted input. The syntax pass itself does
not grant Core admission. The packet must fit 1 MiB and 16,384 lines.
The tool accepts up to 61,438 retained records, 63 return slots and
65,536 sweeps. A valid 64-output function lies outside this profile.
A missing value or budget refusal returns status 2 without a partial
certificate.

## Replay and coverage

`SOURCE_586` is the exact input tree at revision
`586d7e1678220e7e73c0de4fb0be21a01cb29757`. Reference matrices default
to `../hia_agent_audit`. Override the path with `--references DIRECTORY`.

```bash
python3 -IB qualify_slice.py "$ROOT" "$SLICE/slice" | cmp - slice-controls.json
python3 -IB slice_corpus.py "$ROOT" "$SLICE/slice" \
    --inputs "$SOURCE_586" --jobs 3 | cmp - slice-586d7e1.json
```

The [controls](slice-controls.json) cover 13 pairs of equivalent v1 and
v2 programs. They include nested and repeated calls, escaped names,
loops, recursion, two branches into the same block, returned loans,
off-path writes and checked arithmetic, borrowing and the slot boundary.
All 26 shapes were replayed. The checker rejected 52 variants with a
missing or extra demand. Four native refusals and a self-query of the
generated source were also checked.

The [corpus run](slice-586d7e1.json) on two Linux x86-64 hosts produced
byte-identical receipts. Across 555 assembly texts the driver selected
555 returned values, 531 incoming parameters, 489 call results and 554
ordinary instruction results for 2,129 queries. It compares the entire
position table on every call. The figure of 5,528,566 positions counts
each document once. It covers value and label positions. The selected
queries are a sample of possible roots.

The 2,129 queries involved 89,423 demanded definitions counted per query.
The largest slice reached 1,064 definitions. The witnesses include
47,348 ordinary operands, 53,277 incoming edges, 8,498 returned values
and 5,349 actual-to-formal transfers. The checks never run submitted
programs or apply a rewrite.
