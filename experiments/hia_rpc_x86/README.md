# Direct x86-64 replay of the physical Android JSON-RPC workload

[The aligned run](aligned.json) returned **all 469,973 bytes** of the
21 Android results exactly, including both controllers' numeric reports
and rejected continuations. Two additional x86-64 runs used a deeper
directory. All three runs matched the inputs, statuses, payloads,
10,965 JSON-RPC response bytes, and two sets of eight file observations
from [the physical Android runs](../hia_a64_rpc/README.md).

The 25 HIA sources, their verified Core, 840 functions and 59,000
operations are identical across the two architectures. Each process
reopens the real files in a private directory. Each run includes
four double publications, thirteen four-line metadata sessions,
one double terminal update, two contradictory updates and a direct
read of the updated record after both refusals. The service performs
all JSON handling and file decisions in HIA.

## Native compilation

The measured M3 compiler and the rebuilt Agent must yield identical
shim executables. The [direct x86-64 experiment](../hia_wide_direct/README.md)
supplies its three reviewed HIA compiler sources and artifact pins.
The shim produces the wide compiler. The wide compiler produces the
bounded compiler. Three generations of each of these last two tools
match their respective pins.

For 23 of the 25 programs, stock M3 and the untagged bounded compiler
produce equal flat code and equal relocatable objects. The SDK request
program and inner audit router have cyclic calls. Both ordinary
compilers reject both of these sources. Only the explicit HBR1
profile accepts them with the checked recursive stack budget.
The stock compiler must refuse the tagged forms as well. Every
object's inspected text equals the flat body. All 23 original MCP
programs also match the preexisting independent x86-64 inventory.
The two new routers come from the Android qualification.

The Linux x86-64 test uses GNU objcopy to give each object's f0
symbol a distinct name. GCC and GNU ld build the [observer](observe.c)
and link the objects. HIA emits all service and router bodies. The
observer applies page guards and read-only input, checks the bounds
and disjointness of the three buffer views, and dispatches calls
from the reviewed HIA controllers. It maps the Android syscall names,
pointer positions, open flags and stat field offsets to Linux x86-64.
The same no-replace, archive, hot-store, inotify and sync operations
execute through the original controllers.

| Measured product | Value |
| --- | --- |
| Total x86 HIA text | 3,716,182 bytes |
| Loaded text in numeric role order | `ea3cfffa4ddc4990fde2f02e4561d7d6abdcdbba8dd3cef0401d9fd17a32f485` |
| Linked x86 observer | `167c807b1221b242054046d657b99aa7cfbffca5c5e1473fcb41071d8b49e838` |
| Child observation bytes per run | 156,550,121 |

Every process returns all loaded HIA code before and after execution,
plus a clock record and the full result. The verifier checks the
measured body bytes against both HIA compiler products. It also
independently reconstructs each complete stream when given the
historical checkout and the pinned native tools.

## Differences observed on the real filesystem

The first [pilot](pilot.json) timed out after 20 seconds in its first
publication. A separate 12-second [diagnostic](diagnostic.json)
traced that request with extra progress logging. Seven sync calls
returned successfully, one taking over 2.5 seconds. The trace ended
during the eighth sync. These incomplete attempts contribute no
successful observations. The summary retains the trace digest and
sync durations. The private raw trace was deleted.

The observer now counts and times every sync. The outer launch
timeout allows up to 120 seconds for the five direct publications.
The original 20-second threshold remains a reported flag for each
native call. All other launch timeouts and application deadlines
are unchanged. None of the 63 completed calls exceeded 20 seconds.
No sync was removed or emulated.

| Native intervals | [First](first.json) | [Second](second.json) | [Aligned](aligned.json) |
| --- | ---: | ---: | ---: |
| Median metadata batch, ms | 93.011 | 92.463 | 93.148 |
| All 21 executions, ms | 9,921.038 | 18,059.661 | 10,614.402 |
| Five writes combined, ms | 8,643.909 | 15,664.146 | 8,958.648 |
| 24 sync calls within those writes, ms | 7,002.912 | 13,024.681 | 7,571.726 |

The Android metadata medians were 580.403 and 581.640 ms for the
same request batches. These intervals include catalog parsing, four
lines per metadata session and the actual filesystem calls. They
exclude build, process startup, code readback and parent verification.
The hosts have different processors, scheduling loads, filesystems
and observers. These numbers compare complete runs and do not isolate
processor or compiler speed.

In the first two x86 runs the working directory had one extra
component. Each extra root walk added four calls to the root owner,
one open, one close and one stat. The number of inner steps grew by
seven per walk. Hot history walks twice. Rejected operations also
retain the latest state-machine steps in a circular buffer. The
verifier checks the exact retained control hashes for these two
runs and separately checks every counter delta outside this buffer.
The aligned directory produced complete byte equality including
the diagnostic buffer. No recorded result has been edited to remove
the depth difference.

## Reproduction

Use this experiment tree alongside a clean independent checkout at
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. The producer paths
come from the [M3 Agent qualification](../hia_m3_agent/README.md).
The first two commands need only the integrated experiment sources
and records. The rebuild requires the original tools, GNU compiler
and binutils, a Linux x86-64 host with 4 KiB pages, at least an
8 MiB stack and a private executable temporary directory.

```sh
D=experiments/hia_rpc_x86
python3 -IB "$D/verify_x86.py"
python3 -IB "$D/test_x86.py"
python3 -IB "$D/verify_x86.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native"
```

Use a fresh output directory on a filesystem that supports the tested
operations. An absolute output path four components below the root
gives the aligned six-component store after two private child directories.
Five components reproduces the deeper profile. The pinned comparison
also requires the same toolchain and observed traversal sequence.
A different filesystem can change iteration order or operating costs.

```sh
python3 -IB "$D/run_x86.py" --root "$ROOT" --compiler "$NATIVE/compiler-3" --agent "$NATIVE/hia-native" --output "$OUT"
python3 -IB "$D/verify_x86.py" --compare "$OUT/results.json"
```

The observer is a test harness for these fixed, trusted HIA inputs.
This comparison neither installs a service nor changes a production
ABI. It retains the Android test's synthetic identities, sequential
two-file publication and local-only scope. Remote Worker transport,
real authentication and crash recovery are separate tests.
