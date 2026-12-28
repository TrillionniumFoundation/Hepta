# Direct x86-64 code generation for all 62 MCP sources

A separate development compiler built all 62 original files at
[eab6106](https://github.com/TrillionniumFoundation/Hepta/commit/eab610672a3c2e3ffeea5ffa07544adba51693a0).
They cover 2,112 functions and 64 roles. Each complete source produced a
flat image and a relocatable ELF object whose text section matched that
image. GNU ld linked each object with undefined symbols forbidden.
The [inventory](direct.json) covers 9,339,872 flat bytes and 9,375,768
object bytes. Its admission flag records success in this experiment only.

The original CLI still rejects the four previously unsupported programs.
The [58 earlier successes](../hia_partition_qualify/owners.json) retained
every flat, object and linked-library digest. The four additions use the following profiles.

| Original file stem | Original limitation | New calling profile | Flat bytes |
| --- | --- | --- | ---: |
| agent_response_schema | 186 functions, 2,404 blocks | Wider ordinary | 743,133 |
| mcp_input_diagnostic | Non-tail self calls and mutual recursion | HBR1 | 457,229 |
| mcp_sdk_request | Non-tail self calls and mutual recursion | HBR1 | 365,229 |
| mcp_service_setup | Cyclic calls between five functions | HBR1 | 318,452 |

## Compiler and memory invariants

[generate.py](generate.py) first checks the source text and regenerates the
unchanged compiler assembly. An entry-only shim extends the private input,
output and scratch mapping to 5 MiB. Input and output keep their 1 MiB
ceilings. The new 3 MiB scratch holds 192 function records, 3,072 blocks
with at most 256 per function, 4,096 SSA slots per function, 16,384 operations
and 24,000 fixups. A relocation bound of 22,914 covers two sets of 192
entry edges, one per operation, two per block and two helper calls.
The graph has 192 rows and a separate 192-word readiness array. Admission
of scalar exports stays at 128.

A pinned executable compiler produces the shim. The shim produces the first
wider command, whose next two generations match it byte for byte. The wider
command then builds the first budgeted command. Its next two generations
also match. All three variants produce the original flat compiler digest
`b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
The Python author produces assembly and checks results. HIA emits the
machine code. The installed compiler, public Core contract and default
Worker configuration are unchanged.

## Native build from assembly

The [standalone run](native.sh) uses the original compiler seed, the
[shim](shim.hepta), [wider](wide.hepta) and [budgeted](bounded.hepta) HIA
sources, a [source selector](selector.hepta) and the 62 original programs.
The shell copies files, supplies mode bytes, verifies hashes, compares
results and enforces deadlines. All source framing and machine code
generation run as HIA commands. This path needs no Python author, host
compiler, assembler or linker to produce the 62 flat and 62 ELF files.
Its [ordered input and output hashes](native.list) are checked against
the independent build. GNU ld verification is a separate step.

The HIA selector changes only the module name for an ELF request,
retaining the v8 or v9 declaration. Uppercase F and O explicitly request
HBR1. Lowercase f and o are ordinary flat and object requests.
The first verification expected the selector executables built by the
old and new compilers to match. It stopped at two differences. The new
wrapper maps 5 MiB instead of 3 MiB and passes 3 MiB instead of 1 MiB
as scratch. The corrected run pins each executable and checks these two
bytes at offsets 244 and 387. Both executables gave identical output on
all 124 requests. All 124 compiled products matched the independent run.
The intermediate wider compiler is necessary. The shim refused the
budgeted source which exceeds the earlier 1,536-block limit.

## Explicit recursive calls

The budgeted command accepts a four-byte ASCII HBR1 prefix on the original
assembly. Only a tagged request can use the additional calling convention.
Unframed calls retain the cycle and tail-call rules of the wider command.
The tagged parser still checks graph targets, argument types, returns,
ownership, effects and reachability. It requires trap permission on every
function. It refuses executable wrappers and scalar export lists.

Each call starts with the parent’s remaining byte allowance in EDX. A
callee charges its exact frame plus 16 bytes for the return address and
saved frame pointer before the first stack probe. Unsigned underflow
triggers UD2. The remaining allowance occupies the eight bytes at
`[rbp-16]` between the saved result pointer and SSA slot zero. Calls reload
that value, so siblings reuse the same allowance. Of 4 MiB total, the
entry reserves 80 bytes for the wrapper and 16 for entry to a refused
callee. The host must still provide sufficient stack for the caller and
runtime. The isolated test children used the original 8 MiB stack limit.

The [boundary probe](controls.json) charged 704 bytes for the outer frame
and 768 for each recursive frame, including both pushes. At input n, the
counter takes n+1 recursive frames. Input 5,459 returned correctly and
5,460 triggered SIGILL in both flat and linked forms. Fourteen depth
observations accompany 28 admission, capacity and malformed-input cases.
The [six original self and mutual recursion fixtures](behavior.json)
returned the expected u32, u64 and bool observations on 300 calls. The
checker compared all 32 output bytes and 32 scratch bytes on every return.
The twelve 200,000-depth calls all produced SIGILL with unchanged output.
A segmentation fault fails this profile. The test measures resource use. Termination remains unproved.

## Packaging and installed behavior

[pack.py](pack.py) supplies a separate [direct lineage](lineage.json)
to the original application packers. The producer binds each flat image
to the verified compilation record. The original process owner executes
and reconciles 4 bridge, 27 audit and 4 service packer cases. Those
[35 observations](package.json) do not confer the separate modular
predecessor attestation.

| HIA product | Bytes |
| --- | ---: |
| Job bridge | 2,347,851 |
| Request audit | 2,215,967 |
| MCP service | 9,586,525 |

The direct service was copied to a separate Linux development machine.
The receiver verified all bytes before execution and used the original
19-role private controller and [response reference](../../docs/evidence/hia-native-f94386a/discovery.json).
[Seven launches](observation.json) checked three refusals, discovery,
restart and two local readbacks. The [private release trial](swap.json)
kept the compiler, Agent and five other release members fixed. Only the
MCP service changed. The HIA writer, installer and selector first installed
the modular service, then the direct service, then rolled back. Package
size went from 12,873,038 to 11,803,057 bytes and returned to the original.
Every installation reproduced its complete package from installed files.
All 21 launches matched the seven reference replies and exit statuses.
The three wrong-package, stale-selection and wrong-rollback controls were
refused. These discovery and empty-state runs made zero network connections.
Live Worker execution and state migration remain outside this experiment.

## Reproduction

From the current checkout, replay retained hashes and counts with
`python3 -IB experiments/hia_wide_direct/audit.py`. A fresh run requires
Linux x86-64, GNU ld, the project dependencies, the original executable
seed and a separate clean checkout at eab6106. Set ROOT to that checkout
and SEED to the pinned G3 compiler. Use absolute paths.

~~~sh
set -eu
umask 077
D="$PWD/experiments/hia_wide_direct"
W=$(mktemp -d)
bash "$D/native.sh" "$ROOT" "$SEED" "$W/native"
python3 -IB "$D/selector.py" "$ROOT" | cmp - "$D/selector.hepta"
python3 -IB "$D/qualify.py" "$ROOT" "$SEED" "$W/direct"
python3 -IB "$D/controls.py" "$ROOT" "$W/direct/bounded3" "$W/controls"
python3 -IB "$D/behavior.py" "$ROOT" "$W/direct/bounded3" "$W/behavior"
python3 -IB "$D/pack.py" "$ROOT" "$W/direct" "$W/package"
~~~

The compiler, object and link comparisons require the recorded GNU
toolchain output. The new packaging receipts bind paths, times and
physical files, so fresh digests vary. The recorded deployment scripts
accept the exact original evidence only. On the receiving host, CONFIG
is the clean f94386a checkout, CONTROLLER is the original controller
directory, and BASE is the executable-Agent installation whose name
starts with 7e9676f. REF is the absolute path to the reference
`experiments/hia_mcp_release` directory with its sibling experiments
and evidence. ARTIFACT points to the original direct service file
verified against the retained package. Run only in private test storage.

~~~sh
W=$(mktemp -d)
python3 -IB "$D/observe.py" "$CONFIG" "$REF/qualify.py" "$CONTROLLER" \
  "$D/package.json" "$ARTIFACT" "$W/handoff"
python3 -IB "$D/swap.py" "$CONFIG" "$REF" "$CONTROLLER" \
  "$BASE" "$W/handoff" "$W/selection"
~~~
