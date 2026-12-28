# Running the remaining 58 original HIA service programs on Android

Two trials on a physical Android API 36 ARM64 device built, linked
and called each of the 58 original programs left after the
[previous four](../hia_a64_exec/README.md). The [per-program table](ROLES.md)
lists calls, observed actions, state changes, return codes, readback
sizes and timings. Combining these trials with the previous four
gives observed entry calls for all 62 historical roles.

These are isolated service components. Several return an operation
plan or advance a state machine. Others implement a complete local
calculation. Calls to code that plans I/O, job control, process
startup or system operations produce inert data. No such plan is
submitted for execution. End-to-end behavior for all possible service
requests remains unqualified.

## Phone build and observation

The same four plain texts as the [bare compiler](../hia_a64_cli/README.md)
boot the first generation via Android shell utilities and awk. The
three subsequent native generations and a plain self-build agree with
the full 327,680-byte ARM64 compiler. Each trial then transfers 250
files totaling 7,648,479 bytes. This includes HIA source, a test
driver and synthetic inputs. The driver checks every transferred file
and the complete compiler and application image before use. No native
ELF or support object is uploaded.

The phone compiles a [new HIA linker](role_link.hepta) and 58
unmodified [service sources](subjects.json). Those 58 alone comprise
7,338,682 source bytes and 7,832,104 bytes of HIA machine code. Each
source digest, Core digest, body size and digest, and original CLI
image exactly matches the previously observed build. The linker takes
a profile byte and the actual local CLI image, verifies layout, size
and padding, and retains the service text at offset 8,192. The
[entry assembler](role_link.py) adds a bounded state interface. The
58 resulting applications total 10,158,080 ELF bytes.

The linker is itself 121,352 bytes of HIA with a 151,720-byte native
body. Its 196,608-byte standalone image has SHA-256
`fd699410d8b97930ee7d613a0f36daf5e9db299414cc1f205cf53b06e0b0b8ac`.
The shell verifies complete expected identities in addition to the
linker's structural checks. Host Python still admits the numbered HIA
sources, prepares fixtures, independently emits comparison bytes and
evaluates reference Core. Only the admitted sources, calling convention
and private workspace were tested. The ELF structural checks alone
give no safety assurance for arbitrary code.

## What each service saw

A fresh process has an initially zeroed, sparse 440 MiB writable ELF
mapping. Its original entry sees three disjoint buffers. The private
test protocol carries a payload, exact capacities, initial memory
patches and a list of memory ranges for observation. The observer
uses 64-bit little-endian fields.

1. Five words give input size, output capacity, workspace capacity,
   patch count and readback count. The input bytes follow immediately.
2. Each patch has three words giving region (0 for output, 1 for
   workspace), offset and size, followed by that many bytes.
3. Readback requests use the same three words. The process returns
   the original service's u32 status widened to a u64 followed by
   the selected ranges in request order.

Each frame and result is at most 1 MiB. Output capacity is bounded to
32 MiB and workspace to 384 MiB. Each list is limited to 4,096 entries.
The caller checks offsets before subtracting them from capacities,
checks remaining space and trailing bytes, and tests sentinels at
both ends of each internal buffer. It retains the bare CLI input,
integer ABI, stack, outer guard and full RX body checks. The writable
mapping sizes describe virtual address space. Resident memory was
not measured.

The [reference](role_reference.py) records byte, little-endian word and
fill operations in the original typed Core interpreter. For every call
the observer returns all reference-touched 64-byte lines of both mutable
buffers, initial patch windows and both boundary lines. The compact
[case receipts](checks.json) contain capacities, ranges, changed-line
counts, step counts and full input and readback identities. All 79
calls per trial changed at least one observed line. These observations
do not exclude writes outside the projected ranges.

Thirteen continuations copy nonzero state directly from the preceding
verified process output on the phone, with explicit synthetic event
results where required. The host checks the assembled packet before use.
The reference sees the corresponding state independently. This covers
selected process restarts and explicitly supplied responses. It does
not establish durable production restart recovery.

## Semantics and controls

The [fixture definitions](role_cases.py) and [action checks](expected_states.py)
record expected operations, phase and module changes, refusal reasons,
JSON documents and typed outputs. Examples include all five terminal
receipt classifications, a typed SDK ping, synthetic configuration
projection and admission, a catalog mismatch, positive and negative
read input and output contracts, and seven-node JSON decoding.
The SDK ping uses a host reference descriptor for the previously
qualified SDK decoder. The streamed digest uses two data updates and
must match an independent SHA-256 calculation. Three original x86
packers consume inert labelled segments and return images with checked
ELF sizes and payloads. Their returned bytes are data only.

The work includes explicitly handled error states. For example, the
isolated audit root and records entries yield procedure errors 11 and
6, and the audit transport sets its unsuccessful flag. These verify
the error transitions. They do not count as successful audit writes.
The synthetic client configuration is only parsed in memory. It has
no connection to any live user, host or account.

The 214 audited processes in each trial comprise 59 builds, 58 links,
79 service calls, 16 malformed observation frames and two malformed
link requests. All 18 invalid inputs returned process exit 75 and no
published output. A separate 138 plain reruns matched the expected
payload with empty standard error. Incorrect compiler and application
pins were refused in separate processes with exits 91 and 92.
Each trial also confirmed cleanup and rechecked the device binding.

## Measurements

| Per trial | [First](first.json) | [Second](second.json) |
| --- | ---: | ---: |
| Cold text boot, ms | 22,004.896 | 22,236.096 |
| 59 builds, ms | 1,993.694 | 1,988.421 |
| 58 links, ms | 171.289 | 169.704 |
| 79 service calls, ms | 10.975 | 12.573 |
| Second-stage suite, ms | 35,271.788 | 35,704.459 |
| Reference Core steps | 2,618,094 | 2,618,094 |
| Readback regions | 401 | 401 |
| Readback bytes including status words | 493,304 | 493,304 |
| Changed 64-byte lines over calls | 1,164 | 1,164 |

Boot and suite intervals are host wall times. The other time rows sum
Android monotonic intervals including the bounded observer. Plain
repeats are outside the sums. The [second trace](trace.json) records
one Python, 60 read-only Git and 93 ADB launches, with only two pushes.
Source-assisted verification reconstructs all 2,948,143 boot bytes
and 94,507,666 suite bytes in each trial. An initial replay compared
Python range tuples directly with arrays decoded from JSON. The
corrected comparison uses their canonical bytes and retains both
original physical receipts unchanged.

## Reproduction

Run these offline checks from the integrated experiment tree. They
cover the original roster, both trials, 5,844 altered receipt and case
fields, and the full per-program table.

```sh
D=experiments/hia_a64_roles
python3 -IB "$D/verify_roles.py"
python3 -IB "$D/test_roles.py"
python3 -IB "$D/role_table.py"
```

Set `$ROOT` to a separate clean Git checkout of
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. The first command below
reconstructs both trials without hardware. A new physical trial uses
the previously authorized, private device and ADB binding in
`$MANIFEST`, Linux and strace. Select a fresh directory outside the
historical checkout. Both runs use only the temporary test directory
on the phone. No system setting, app, user data or production route
is changed.

```sh
python3 -IB "$D/verify_roles.py" --root "$ROOT"
umask 077
work=$(mktemp -d)
python3 -IB "$D/trace_roles.py" --root "$ROOT" --manifest "$MANIFEST" --output "$work/phone"
python3 -IB "$D/verify_roles.py" --root "$ROOT" --compare "$work/phone/results.json"
```
