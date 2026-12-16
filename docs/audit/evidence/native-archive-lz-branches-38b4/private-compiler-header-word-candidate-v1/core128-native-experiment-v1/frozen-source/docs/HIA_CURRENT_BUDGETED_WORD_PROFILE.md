# Current compiler word-read object profile

This independent source profile is the next implementation step after the
complete-Core projection. It authors a frontend, an object consumer, and a
linker contract for the actual current `f15 -> f37` read closure. It preserves
the current compiler's internal `RDX` stack/depth convention. Source/data
controls do not qualify any emitted object, linked image, installed entry,
or whole compiler.

## Actual input and admitted scope

The public host interface first consumes the complete, fixed current
`examples/hia_bootstrap/selfhost.hepta` (477114 bytes, SHA-256
`07ee6df7b1ff1ede23ba23434d1324f0de29dec461b6a24ec7bafc530decf37f`).
It regenerates the existing admitted projection with the original parser and
the complete Core/resource checker. A prior dataclass or a reported success
flag is not authority. The selected body set must be exactly the actual
`f15` and `f37`, including the original call target and complete definitions.

`f15` reads a byte from its original borrowed buffer and computes a frame
size using a word read by `f37`. `f37` casts its `u64` offset to `usize` and
uses `buffer.load.u64.le`. Both real signatures have one initial `mutbuf`,
one `u64` result and effects `read, write, trap`; `f37` also has a `u64`
parameter. The native module input is primitive Core v9, one block per
function, with the retained finite single-origin borrowed operation domain
plus little-endian word loading. It is not a general v9 or recursive-module
profile.

The host request records retain ordered parameter names, parameter types,
result order, effects, and any returned-loan metadata. The finite native
import frame cannot represent returned loans; this profile explicitly
rejects them before creating that frame. It does not discard return-origin
information to make an unsupported function appear compatible.

All original object bounds stay in place: 64 modules at linking, 128 local
definitions plus imports, 1536 blocks, 8192 operations, 16 parameters,
262144 Core nodes, 12000 relocations and 8 MiB bounded representations.
The actual current compiler's 127 functions remain the complete admission
input; the two selected functions are only a dependency-closed source slice.

## Two separate calling domains

| Domain | Contract |
| --- | --- |
| Public root | A distinct `.hia_budget_v1_m7_r1_e0e_p...` symbol starts the original fixed budget once. The caller supplies the argument slots and result storage. |
| Internal definition/import | The `.hia_budget_slots_v1.` namespace carries `RDI` argument slots, `RSI` result address, and the already-debited remainder in `RDX`. |
| Retained old profile | Its `HBR1` flag, magic and namespace remain unchanged. It is not accepted as an `HCB1` object. |
| OS entry | Still a trap, not an invocation of the borrowed root ABI. |

One logical argument occupies 16 bytes. The mutbuf slot contains its original
pointer and length; scalar slots retain the original layout. This descriptor
does not establish ownership of pointed-to storage. No raw pointer adapter or
machine-code execution interface is added by the host request tool.

The original depth limit is 256 and the original stack budget is 6 MiB:

```
initial_RDX = (6291456 << 9) | 256
frame_bytes = (local_slots + 2) * 16 + 640
callee_debit = ((frame_bytes + 16) << 9) | 1
```

The object source reuses the exact current `function_start`, `frame`, and
`copy_argument` definitions. The function-entry checks and debit precede
the push, stack probes, argument reads, and user-buffer effects. Each probe
uses at most 4096 bytes. The remaining budget is stored at `RBP-16`, and
the result pointer at `RBP-8`. After staging the complete arguments, an
internal call reloads the caller's saved `RBP-16` immediately before the
call; it never loads the full initial constant.

This budget bounds an active nested call path, not total execution work.
Sibling calls reuse their parent's saved remainder. The exact current
compiler also has a separate self-tail convention, but this finite object
profile keeps the original acyclic call checker and does not claim that
general recursive or self-tail modules are implemented.

The public wrapper grows from 13 to 18 bytes to initialize `EDX` with the
original fixed budget. The linker requires the exact new wrapper prefix,
constant, call and suffix. It retains the complete original ELF, section,
symbol, relocation, range and descriptor checks. A distinct `HIACBA01`
descriptor and `HIACBL01` link frame identify the new contract.

## Word access and original object checks

The new word operation preserves the original current checks: verify
`offset <= length`, then `length - offset >= 8`, before pointer addition or
the eight-byte read. The original descriptor must be the sole borrowed
origin. The original finite operation/type/effect checks, call-argument
staging, imports, duplicate-symbol handling, call graph, relocation and
object-layout checks remain present. Old slot load/store definitions are
retained because this object owner does not use the current monolithic
compiler's constant table, whose address domain overlaps module metadata.

## Data API and normal source authoring

The public Python functions are
`prepare_current_read_object_requests(source_bytes, projection_bytes)` and
`check_current_read_object_requests(source_bytes, projection_bytes, requests_bytes)`.
The latter regenerates the whole source relation; it does not trust edited
request fields or an object-profile label. The separate command is:

```
python -m tools.prepare_hia_current_budgeted_word_requests \
  --source examples/hia_bootstrap/selfhost.hepta \
  --projection current-read-projection.json \
  --output current-budgeted-word-requests.json
```

Only `f15` receives a public budget-initializing wrapper. The `f37` module
exports its typed internal symbol and has no public root. Each request
contains the real module Core, actual import signatures and source indices.
Its status and all native execution/ABI qualification fields remain false.

The ordinary source authors are the three independent modules named
`tools.generate_hia_current_budgeted_word_frontend`,
`tools.generate_hia_current_budgeted_word_object`, and
`tools.generate_hia_current_budgeted_word_linker`. Invoking them normally
writes their three named `.hepta` source files; `--check` compares those
files with normal author output. The authors themselves produce ordinary
v8 HIA through the existing Builder and compactor with the same limits.
Python source authoring is not the execution of the target object consumers.

## Remaining implementation and qualification boundaries

The old profiles, their fixture bytes and their admitted domains remain
unchanged. These new files are separate candidate sources; they do not
modify the current frozen package, source-authority inventory or native
release contract. Package registration and normal native construction must
use a future explicit source generation before this can be delivered.

Actual native frontend framing, actual object output, real link results,
cross-object execution, loaded-byte correspondence and the full compiler's
recursive/returned-loan ABI remain unqualified by this source change.
The root wrapper's distinct constant and the pure-data debit model are not
a machine-level proof. Performance and repeated-checking savings must be
measured on a later authorized normal build; no saving is inferred from
splitting this small closure.
