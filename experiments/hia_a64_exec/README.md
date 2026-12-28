# Building and using standalone HIA applications on physical Android

A phone running Android API 36 (arm64-v8a) booted the HIA compiler
from four text files. It used the compiler, four original HIA scalar
tools and a new [HIA linker](exec_link.hepta) to create eleven runnable
scalar programs. The same linker made independent command-line
executables from four unmodified MCP service sources. Each of
[two](first.json) [trials](second.json) ran all fifteen products from
two fresh installations in a private shell directory.

The [earlier experiment](../hia_a64_cli/README.md) checked the bytes
of the scalar objects and 62 service builds. This experiment executes
the scalar code and four service owners. The service results include
the complete original catalog, its canonical form and a JSON-RPC
response containing that exact canonical payload.

## From source to process

The existing [source boot](../hia_a64_cli/boot.sh) uses Android's shell,
awk and file utilities. Its four inputs total 237,203 bytes. The
327,680-byte compiler agrees byte for byte after interpretation, three
native generations and a separate plain build. Its SHA-256 is
`eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f`.

The second transfer contains 122 files totaling 2,257,466 bytes.
These are sources, trial inputs, data fragments, checks and shell
drivers. Neither transfer includes an ELF, runtime object or external
linker. The phone builds [nine subjects](subjects.json) comprising
1,246,540 bytes of numbered HIA. The 135,040-byte linker source itself
becomes a 196,608-byte static ELF with SHA-256
`6a31b27562555140de3a547c0488f4817785e4c61ee1f37c56fc46cd9199919e`.
The [authoring code](exec_link.py) reuses the HIA entry assembler and
the existing ELF layout. All runtime instructions, fixups, headers and
final executable bytes are produced on the phone.

The linker reads a one-byte profile followed by an actual local product.

* Profile 0 consumes the length-prefixed AArch64 relocatable ELF from
  `arm64_object_container`. It reconstructs the complete object layout,
  including the symbol name, sections, sizes, alignment and padding, and
  compares every byte. It embeds the original scalar instructions.
* Profiles 1 through 4 consume static executables from the bare compiler.
  The linker verifies the header, lengths and trailing padding, preserves
  the entire compiled service body at offset 8,192 and emits a new entry
  with the original buffer sizes.

The image has a private 52 MiB writable mapping. The runtime checks
sentinels at both ends of each internal service buffer. It retains
the existing integer register, stack, input and outer buffer guards.
Audited calls also return the entire RX body before and after the call.
Plain successful calls must reproduce the exact output with empty
standard error. Standard input and published output remain bounded
to 1 MiB per process.

The shape checks do not authenticate arbitrary object instructions
or the startup of an input executable. The [driver](run_exec.py)
accepts only preverified sources and checks complete input and
executable hashes before use. Host-side Python still authors the
programs, checks Core, sets up the trials and computes independent
reference results. This path assumes a private workspace and the
bounded [numbered assembly profile](../hia_a64_native/README.md#bounded-implementation).

## Computation and service semantics

Each [scheduled row](tasks.json) gives the label, producing program,
input length and digest, cursor capacity, process status, HIA return
value, published length and digest, and plain-rerun flag. Of the 159
rows, the first 115 cover generation and rejection controls. The final
44 are run once per installation. A trial has 203 audited workload
processes plus 147 separate successful plain reruns.

The 72 scalar preparation calls cover packet generation, lowering,
31 original instruction requests across ten encoder commands,
object construction and eight refusals. Generated data feed the next
stage directly. All 11 resulting objects are linked and installed.
Nineteen malformed object, service ELF, profile and length cases fail
to link. The linker emits no result for these inputs.

Each scalar application reads a nonempty sequence of 48-byte records
holding six little-endian u64 arguments, with unused slots zero in
the tests. It writes one u64 per result. The [Core oracle](exec_cases.py)
checks all 868 original cases including every u8 input for three
programs. It adds 1,024 deterministic SHA-256-derived vectors per
program for six u32 and u64 arithmetic cases and a six-register case.
Each installation thus compares 8,036 results totaling 64,288 bytes.
Batches of 0, 47, 49 and 49,583 bytes fail with exit 75 and empty
standard output. The two longer failures had already changed private
output memory when the short tail was encountered.

| Original service source | Internal output bytes | Scratch bytes | Calls per installation |
| --- | ---: | ---: | ---: |
| `mcp_catalog_wire.hepta` | 8,389,120 | 33,554,432 | 1 |
| `mcp_canonical.hepta` | 8,388,608 | 23,085,120 | 6 |
| `mcp_sdk_request.hepta` | 160 | 32,768 | 16 |
| `mcp_service_reply.hepta` | 8,389,120 | 28,311,616 | 6 |

The [service checks](service_cases.py) compare 29 calls per installation
with the typed Core reference over 342,533,746 steps. They independently
check decoded IDs, methods, notifications, tool ordinals, structured
and textual results, modern metadata, errors, duplicate decoded keys,
integer and decimal formatting, UTF-8 and key order. Malformed JSON,
invalid UTF-8 and an invalid tool reply are refused. The 26 successful
calls produce 470,904 bytes.

The 451,950-byte source catalog yields 155,883 bytes containing its
12 public entries. The canonical version has 155,882 bytes. The final
JSON-RPC reply has 155,917 bytes. A preflight corrected a mistaken
expectation of 15 catalog entries. The three local tools are added
separately by the dispatcher and their names are recognized by the SDK.
An early driver import also required deferral until the historical
checkout was available. Both corrections preceded hardware execution.

## Which instructions were exercised

The [operator census](opcodes.json) checks 176,293 static operators
and terminators across the 62 historical service programs. All 31
operator names in this bounded ARM64 profile occur in that corpus.
The compiler, linker, four scalar owners and four executed services
together have 30,368 static occurrences covering 29 names.

The [path counter](opcodes.py) inserts one visit counter at each
checked reference block. Every return or refusal must match the actual
physical schedule and expected output. Independent budget debits
agree with all 492,180,232 operations and terminators for 145 reference
calls. These include one compiler self-build, nine subject builds, 72
scalar preparation calls, 34 linker requests and the 29 service inputs.
The reference entered 3,180 of 5,032 blocks and used all 29 names.
These counts describe corresponding reference paths. Native text and
results were observed on the phone. No hardware instruction tracing
or exhaustive path coverage is claimed.

The two missing names, `int.div.checked` and `int.rem.checked`, occur
44 and 29 times in the historical service sources. Each of [two](math.json)
[additional trials](math2.json) starts with the same four texts and
compiles [eight short numbered programs](arithmetic.py) for u8,
u32, u64 and usize. Each width has one program computing division
first and another computing remainder first. Each pair of inputs
produces both a quotient and a remainder. Their order is observable
in the output. The Core evaluator and a separate `divmod` calculation
agree with all 2,898,432 returned bytes.

* The u8 case covers all 65,280 numerator and nonzero denominator pairs.
* Each other width covers a 240-pair boundary grid and 8,192 deterministic
  cases, including the sign-bit boundary and maximum unsigned value.
* Together the two instruction orders cover 90,576 input positions
  per order, or 181,152 paired evaluations per trial. Eight cases reach
  the zero guard after two valid records. Narrow widths receive a value
  that becomes zero on cast. Eight more truncate a final word. All 16
  exit with status 86, one pre-call text observation, no completion
  record and no published result. The zero timer and return fields for
  those guards are placeholders.

This supplies execution examples for all 31 profile names across the
two suites. A single trial does not cover every service or every
operation at every type. The original four services have no division
or remainder instructions.

## Interrupted installation and recovery

The [installer](install.py) stages 15 files totaling 1,900,544 bytes
including 1,031,400 bytes of application code. Each action uses a fresh
shell invocation. An incorrect compiler pin and an incorrect product
pin cause exits 91 and 92. A controlled interruption after seven files
exits 101. A new process refuses to publish the incomplete directory
with exit 102. Another process checks the retained files, copies the
remainder, verifies the package and renames it to `active` within the
same parent.

A second staging pass deliberately appends a byte to one test-owned
file and restores its mode. Verification exits 103. All active
applications still run. A new process restores the damaged file,
checks the whole directory and publishes it as `replay`. Every path is
compared to its active counterpart with `cmp`. Both banks are verified
before and after execution. Checks cover current ownership, directory
mode 0700, exact file count, file mode 0500, a single link per file,
absence of symlinks and full SHA-256 identities.

Both trials rechecked the bound device and confirmed cleanup. This is
a private development installation. The interruption is a deliberate
process exit. Power loss, competing publishers, arbitrary untrusted
inputs, complete network services, APK installation, release registration
and iOS execution are outside these results. No production route, app
or system setting changed.

## Measurements and replay

| Milliseconds | Trial 1 | Trial 2 |
| --- | ---: | ---: |
| Cold start with native self-compiles | 19,048.910 | 22,546.814 |
| Nine subject builds | 337.824 | 336.562 |
| Fifteen links | 22.364 | 19.701 |
| 29 service calls from active | 784.520 | 773.809 |
| 29 service calls from replay | 775.028 | 778.761 |
| Second-stage suite | 37,432.742 | 37,442.768 |
| Separate arithmetic cold start | 22,259.688 | 22,604.498 |
| Eight arithmetic builds | 13.276 | 13.218 |
| Eight successful arithmetic batches | 7.264 | 6.817 |
| Separate arithmetic suite | 4,297.556 | 4,353.350 |

Cold start and suite are host wall times for the two stages including
transfers. Inner rows sum Android monotonic intervals for audited calls
including ABI observation. Plain reruns are outside those sums.
The [trial 2 trace](trace.json) records one Python, 60 read-only Git
and 110 ADB launches. For each trial the source-assisted verifier
reconstructs all 2,948,143 cold bytes, 28,315,169 build bytes and
18,174,124 bytes from each installation, including native text,
diagnostic records and returned payloads. For each supplementary
arithmetic trial it also reconstructs the cold stream and the complete
7,822,816-byte arithmetic stream.

From the integrated experiment tree, check all four receipts and 3,290
negative schedule, package and observation cases offline.

```sh
D=experiments/hia_a64_exec
python3 -IB "$D/verify_exec.py"
python3 -IB "$D/test_exec.py"
```

For a full reconstruction point `$ROOT` at a clean Git checkout of
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. Keep the experimental
drivers separate from that checkout. The first two commands below
run without a device. A fresh hardware trial additionally needs Linux,
strace and the private, previously authorized ADB binding in
`$MANIFEST`. Use a new directory outside the checkout.

```sh
python3 -IB "$D/verify_exec.py" --root "$ROOT"
python3 -IB "$D/opcodes.py" --root "$ROOT"
umask 077
work=$(mktemp -d)
python3 -IB "$D/trace_exec.py" --root "$ROOT" --manifest "$MANIFEST" --output "$work/phone"
python3 -IB "$D/run_math.py" --root "$ROOT" --manifest "$MANIFEST" --output "$work/math"
python3 -IB "$D/verify_exec.py" --root "$ROOT" --compare "$work/phone/results.json" --compare-math "$work/math/results.json"
```
