# Native local Service slot leases

The native local Service entry provides the four non-RPC slot operations:
`inspect_slot`, `acquire_slot`, `invoke_lease`, and `release_slot`.
The caller selects an already installed Service and an authorized local state
root. A request supplies a slot or a previously issued lease; it supplies no
executable path, Store SQL, installation identity, or adoption authority.

Construction, component behaviour, complete Service behaviour, installed
behaviour, and whole release qualification are recorded separately. The
qualification records identify the exact source and product hashes and the
scope of each completed check.

## Installed entry

The dedicated installed command is:

```sh
/path/to/installed/hia-service-slot-lease \
  --state-root /absolute/authorized/state \
  --request-stdin < request.json > response.json
```

The entry captures the request once, verifies its installed native profile, and
passes the captured request and the fixed native component set to the local
Service process. It accepts one request and returns one response. The command is
separate from the eleven public MCP tools.

For ordinary text slot names, the UTF-8 JSON form is convenient:

```json
{"operation":"inspect_slot","target_slot":"example"}
```

```json
{"operation":"acquire_slot","target_slot":"example"}
```

An acquired lease has exactly four fields: `id`, `slot`, `generation`, and
`artifact`. Preserve the entire value returned by acquisition. In particular,
the artifact reference identifies the retained generation and does not mean
“whatever is currently active.”

```json
{"operation":"invoke_lease","lease":{"id":"lease-<32 lowercase hex digits>","slot":"example","generation":"1","artifact":{"id":"a-<32 lowercase hex digits>","sha256":"<64 lowercase hex digits>","uri":"hia://artifacts/<32 lowercase hex digits>"}},"function":"transform","arguments":[250]}
```

```json
{"operation":"release_slot","lease":{"id":"lease-<32 lowercase hex digits>","slot":"example","generation":"1","artifact":{"id":"a-<32 lowercase hex digits>","sha256":"<64 lowercase hex digits>","uri":"hia://artifacts/<32 lowercase hex digits>"}}}
```

The angle-bracket values above explain fields; they are not valid literal
references. Use the actual returned lease.

The JSON convenience form is bounded by 8 MiB and uses nonempty slot names of
at most 192 UTF-8 bytes. The typed form below preserves the complete native Store
scalar domain, including empty strings, embedded NUL, non-string lookup values,
and slot values larger than the JSON convenience frame.

## Operation results and ordering

JSON success replies are `{"ok":true,"value":...}`. Domain rejections are
`{"ok":false,"error":...}`, with `code`, `message`, `phase`,
`retry_action`, and `details_artifact`. A process failure or incomplete
response is not a domain reply and is not evidence that a transaction committed.

### Inspect

`inspect_slot` first performs the actual Store lookup. An absent slot returns
an empty snapshot with generation and epoch `"0"`, no active artifact or
context, and zero in-flight leases. It echoes the original lookup value.
A present slot returns the active retained artifact, its context, the generation
and epoch, and the count of active leases.

Every snapshot says `snapshot_is_adoption_authority:false`. Inspection is an
authorized local observation; possession of its reply does not authorize a
publication or supply native execution authority.

### Acquire

Acquisition observes the slot and retained generation within the actual Store
transaction, validates the retained native artifact, creates a new random lease
identity, and writes the lease row. A successful reply follows the actual
acknowledgement and commit.

An absent slot yields `E_HIA_SLOT`. A non-string Store lookup is not rejected
before the lookup. If such a value matches a row, the retained artifact is
validated first; the selected native ledger then rejects the non-text lease slot
with `E_HIA_SLOT_NATIVE_CUSTODY` before lease insertion.

The lease pins the observed generation. Moving the active slot later does not
retarget an existing lease.

### Invoke

Invocation authenticates the issued lease against the actual retained row,
including its active flag, slot, generation, and full artifact reference.
Unknown, released, or modified leases yield `E_HIA_LEASE`.
A wrong outer lease field set yields `E_HIA_FIELDS`. Row identity and activity
checks precede decoding a retained artifact document. Valid retained TEXT and
BLOB documents are consumed from the captured row.

The function must exist in the retained public signature table. Arguments are
captured once before validation and execution. The real retained executable and
frozen call limits feed one disposable native invocation. The Store peer used
for lease admission is closed and reaped before this invocation starts.

The result reports `generation`, `artifact`, `status`, and
`termination_confirmed`. A returned call also reports `values`. Borrowed
buffer signatures additionally report `buffers`; each item identifies its
argument, buffer kind, byte length, and a real Store artifact containing the
post-exit bytes. Read buffers and mutable buffers retain their distinct kinds.

Captured buffers are processed for returned, trapped, faulted, invalid-report,
and timed-out invocations once the physical terminal evidence permits capture.
Buffer publication uses real acknowledged Store writes and commits. A
post-commit confirmation read starts a separate transaction, then ends that
read transaction. It does not reuse a closed transaction.

The native execution budget is the captured Context budget. It starts after
argument parsing and before loan backing and the actual launch. The native
supervisor retains the existing 8 MiB callee file-size limit. The larger
Service transport frame does not enlarge the callee's limits.

A physical running timeout can report a real signal such as SIGKILL with the
supervisor's stopped flag. It is not limited to a special numeric timeout code.
A budget exhausted before launch remains a distinct no-launch result; the
original captured buffers are still returned for publication.

The process transport envelope is separate from the native execution budget.
An interrupted or incomplete transport cannot be called `budget_exceeded`
without the required physical evidence. Once an actual reap is known,
subsequent buffer or Store failure retains that termination fact in a complete
error response. An incomplete response provides no such guarantee. Recovery requires a failure
observation to reach the HIA policy. A startup or EOF refusal handled directly
by the fixed transport can end the process without a domain reply.

### Failure after the native call

When native termination has been validated but publication of captured buffers
fails, the JSON reply remains `ok:false`. It includes `execution` with
`termination_confirmed:true`, the retained `generation` and `artifact`,
and the ordered prefix of buffers whose acknowledgement, commit, confirmation
read, and result construction all completed. The original physical reply's
buffer count is unchanged. An omitted buffer is not claimed as a successful
publication. Data can already be committed when a later confirmation or
response-construction step fails; the caller must not infer that an omitted
item was rolled back.

An ordinary artifact-file failure preserves these original error fields:

```json
{"code":"E_HIA_ARTIFACT_FILE","message":"native artifact file operation refused; no request issuance or replay","phase":"admission","retry_action":"correct_input","details_artifact":null}
```

Other failures in native postprocessing use a diagnostic specific to this
local command:

```json
{"code":"E_HIA_SERVICE_POSTPROCESS","message":"native invocation postprocessing did not complete; no automatic replay","phase":"postprocessing","retry_action":"stop","details_artifact":null}
```

The latter is a local transport diagnostic, not a claim that an earlier hosted
exception had the same type or fields. The command does not replay the native
invocation or a failed transaction automatically.

The additional `postprocessing` object reports the actual state, operation,
and observed status at failure. These numeric fields are opaque diagnostic
facts. A status is the original unsigned 64-bit transport word, including a
negative native error's two's-complement representation; it is `null` when
unavailable. `cleanup_status` follows the same convention.

`cleanup_confirmed:true` means that the relevant Store peer was actually
reaped, or that no Store peer remained to be closed. A nonzero exit status can
still establish that the peer was reaped. `cleanup_confirmed:false` means
that cleanup could not be confirmed. It does not assert that a retryable peer
or retained process identifier still exists. Native termination and Store-peer
cleanup are independent facts.

A complete postprocessing error has this shape:

```json
{
  "ok": false,
  "error": {
    "code": "E_HIA_ARTIFACT_FILE",
    "message": "native artifact file operation refused; no request issuance or replay",
    "phase": "admission",
    "retry_action": "correct_input",
    "details_artifact": null
  },
  "execution": {
    "termination_confirmed": true,
    "generation": "1",
    "artifact": {"id":"a-<32 lowercase hex digits>","sha256":"<64 lowercase hex digits>","uri":"hia://artifacts/<32 lowercase hex digits>"},
    "buffers": []
  },
  "postprocessing": {
    "cleanup_confirmed": true,
    "cleanup_status": 0,
    "operation": 1,
    "state": 533,
    "status": 2
  }
}
```

The example's identifiers and diagnostic numbers illustrate the shape; actual
replies use the captured artifact and actual failure facts. If construction or
publication of this error response also fails, the process can still return an
incomplete transport. It does not fabricate a completed error reply or append a
second reply after a partially published output.

### Release

Release authenticates the same complete lease, marks its row inactive, and
commits the actual Store transaction. Success reports `released:true`,
`artifact_retained:true`, and its generation. Releasing a lease does not remove
the generation's artifact. A later invocation or repeated release of an inactive
lease is rejected.

## Typed request: HIASLT01

All integer header words are unsigned 64-bit little-endian unless explicitly
described as a signed scalar payload. The header is 128 bytes.

| Byte offset | Meaning |
| --- | --- |
| 0 | Eight ASCII bytes `HIASLT01` |
| 8 | Operation: 1 inspect, 2 acquire, 3 invoke, 4 release |
| 16 | Slot scalar kind |
| 24 | Field count, exactly 6 |
| 32 + 16i | Offset of payload field i |
| 40 + 16i | Byte length of payload field i |

The six fields, in order, are:

| Field | Content |
| --- | --- |
| 0 | Slot scalar payload |
| 1 | Lease id, UTF-8 |
| 2 | Lease generation, UTF-8 |
| 3 | Full artifact reference, UTF-8 JSON |
| 4 | Function value, UTF-8 JSON |
| 5 | Arguments value, UTF-8 JSON |

Present fields form one contiguous sequence starting at byte 128, without
padding. Every absent field has offset and length zero. A present empty field
still has the current contiguous offset. The last field ends exactly at the
captured file extent; trailing bytes are rejected.

Inspect and acquire have only field 0. Invoke has all six fields. Release has
fields 0 through 3 and has empty directory entries for fields 4 and 5.
Invoke and release require slot kind 4.

| Slot kind | Payload |
| --- | --- |
| 0 | None; zero bytes |
| 1 | Boolean; exactly eight bytes, value 0 or 1 |
| 2 | Signed 64-bit integer; exactly eight bytes |
| 3 | IEEE-754 binary64; exactly eight original bytes, including NaN and infinities |
| 4 | UTF-8 string, including empty text and embedded NUL |
| 5 | Raw bytes, including empty bytes |

Text and raw byte payloads have a maximum of 999,999,976 bytes. This follows
from the original single-parameter Store frame: 1,000,000,032 bytes minus its
56-byte header and cell directory. The typed request maximum is 1,025,166,312
bytes. This includes the 128-byte request header, the maximum slot payload,
two 192-byte lease text fields, and three 8 MiB JSON fields. The actual field
combination and exact extent are independently validated.

The JSON artifact, function, and arguments fields each retain their 8 MiB
bound. The typed transport preserves the slot's type rather than reconstructing
it from a Store encoding: Boolean and signed integer remain distinguishable.

## Typed reply: HIASLTR1

A typed request receives a typed reply with a 256-byte header.

| Byte offset | Meaning |
| --- | --- |
| 0 | Eight ASCII bytes `HIASLTR1` |
| 8 | Kind: 1 lease, 2 release, 3 snapshot, 4 domain error, 5 invocation result |
| 16 | Domain error code, or zero |
| 24 | Original slot scalar kind for lease or snapshot; otherwise zero |
| 32 | Generation fact |
| 40 | Epoch for snapshot; otherwise zero |
| 48 | Active lease count for snapshot; otherwise zero |
| 56 | Present flag, 0 or 1 |
| 64 + 16i | Offset of reply field i |
| 72 + 16i | Length of reply field i |
| 160 through 255 | Reserved; zero |

The six payload fields are slot, lease id, generation text, artifact JSON,
context text, and public-result JSON. Payloads are contiguous from byte 256.
Lease and snapshot replies preserve the scalar payload and type directly.
Release, domain error, and invocation results carry their public JSON in field 5.
The two postprocessing errors also use reply kind 4: code 21 identifies the
original artifact-file error and code 22 identifies the local postprocessing
diagnostic. Their public JSON preserves the additional execution and cleanup
facts described above.

An absent snapshot has zero generation, epoch, count, and present flag, while
still preserving the original lookup scalar. A typed domain error is a complete
reply, not a malformed transport. Private helper frames such as `HIASLTV1`
and `HIASLRO1` are internal component inputs and are not user request formats.

## Native composition and retained behaviour

The local consumer uses six ordinary native products: the fixed Service flow,
request filter, Store transport, invocation filter, buffer publication filter,
and single-call executor. Its installed carrier receives a fixed set of 39
roles from the captured native installation profile. It cannot choose an
arbitrary role or executable from a request.

The policies are ordinary source-built HIA algorithms. Construction keeps the
existing per-body limits: at most 128 functions, 1,536 blocks, and 8,192
operations, fewer than 256 blocks in each function, and at most 16 block
parameters. Individual native compilation retains its 30-second limit.

The retained behaviour review has four distinct obligations:

| Original behaviour | Native consumer responsibility | Qualification evidence |
| --- | --- | --- |
| A captured observation is consumed once in its owning call | The immutable request, retained row, installation identity, and native artifact are the fixed inputs of one process state machine | Actual observation, rejection, and complete-call records |
| Typed Store plans preserve lease lookup, retain, and release | Fixed plans 39–42 consume actual Store rows and acknowledgements; the other plans retain their meanings | Native lookup, typed and BLOB rows, insertion, commit, restart, release, and concurrent-call records |
| Activation and attempt references become observable only after the relevant acknowledgement | The public-tool transaction and publication paths retain their acknowledgement and cleanup order | Separate public-tool records; a local lease test does not establish this obligation |
| A failed artifact reader releases its held descriptor | The captured-descriptor owner and enclosing process retire actual descriptors on failure | Actual fault, descriptor, and process-retirement records |

The release qualification identifies the actual native products and records
that establish each behaviour. Removing an older implementation does not
discharge these obligations.
