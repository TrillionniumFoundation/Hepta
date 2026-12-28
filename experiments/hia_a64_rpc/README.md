# Android JSON-RPC backed by persistent HIA request records

Two physical Android 36 ARM64 runs each loaded a fresh native process
**21 times**. Eight direct operations set up, update and inspect private
records. Thirteen metadata sessions read these files via JSON-RPC. Both
runs returned the expected protocol bytes and the same two snapshots of
eight files. All device test directories were removed.

## Request path

The [service test](../hia_a64_service/README.md) exercised native HIA
JSON-RPC and the [persistence test](../hia_a64_persistence/README.md)
exercised real archive files. This experiment connects them. Twenty-three
HIA programs are byte-identical to the originals from commit
`c462f377d6c8da77b61e2f1ede73a70ddd1b59a4`. [join.py](join.py)
authors two HIA controllers for this explicit test profile. One routes
stream, catalog, session, request and reply operations. The other
runs the original hot history, archive, index and file owners against
real Android directory descriptors. It retains the prior AArch64
syscall adapter, same-directory no-replace publication and fsync checks.

Each metadata input carries the original catalog, a synthetic owner,
lengths and four request lines. It carries no receipt or projection.
The sequence initializes the protocol, sends an initialized notification,
calls one of `request_history`, `request_archive` and `usage_stats`,
then pings. [The independent reply model](cases.py) checks all three
response lines, including quoting, status and the absence of a notification
reply. [The state verifier](rpc_stream.py) also decodes the outer HIA
continuations and inner audit report. Successful archive and usage
queries require actual page writes and directory watches.

1. Four direct 288-byte fixture submissions create four synthetic
   records across two owners. Each write goes first to the v11 archive
   and then to the hot store. Eight file digests are read back.
2. Fresh RPC processes return two pages each for history and archive.
   Each rejects the other owner's cursor. The second owner sees its
   own record. Both owners receive their own usage summaries.
3. Another direct submission completes the pending third record.
   Attempts to change a terminal result or transfer its owner fail
   without publication. A separate direct read checks all record bytes.
4. Three fresh RPC processes see the updated history, archive and
   usage totals. The final eight digests show that only the third
   record changed in each namespace.

A test owner selects a scope and provides no authentication. The
direct fixture submissions exercise the write boundary independently
of RPC. The two publications are sequential, with no cross-store
transaction guarantee. The experiment covers process exit within a run.
It makes no assertion about simultaneous writers, power loss, a device
reboot, a production scheduler, live Worker operations, or authentication.
It uses no app installation, personal files or system configuration.

## Build and observations

Each run repeats the four-text-file [source bootstrap](../hia_a64_awk/README.md),
including three byte-identical Android-native compiler generations. A
second upload contains 50 source, test, digest and driver files totaling
9,382,661 bytes. The host sends no native artifact. The phone compiles
the checksum and layout tools and all 25 service fragments, hashes every
fragment using HIA and computes the checked static ELF prefix using HIA.
An invalid length and a changed digest must each leave output untouched.
Independent pins also stop a wrong seed and wrong service before launch.

| Fixed product | Value |
| --- | ---: |
| Service source bytes | 3,279,940 |
| Functions / Core operations | 840 / 59,000 |
| AArch64 fragment bytes | 3,564,544 |
| Static ELF bytes | 3,604,480 |
| Observed suite bytes per run | 170,959,581 |

The ELF SHA-256 is
`fac29dd9017ae52b5cf23a1977bec8e957809c6d826c49c02845a0977bdc6e77`.
The suite returns the actual loaded bytes before and after native calls.
The inherited observer checks memory permissions, guards, ABI preservation
and input stability. The host independently regenerates the expected
image, request wires and output streams. These are local custody checks.

| Interval | First | [Traced](trace.json) |
| --- | ---: | ---: |
| Bootstrap wall seconds | 26.906 | 26.798 |
| Upload, build, execution and return wall seconds | 27.269 | 27.244 |
| 25 HIA digest calls combined, native ms | 7,935.747 | 7,926.141 |
| 21 service processes combined, native ms | 7,643.271 | 7,631.035 |
| Median of 13 metadata batches, native ms | 580.403 | 581.640 |

Each native metadata interval includes catalog processing and all four
request lines, as well as filesystem access. It excludes process launch,
loader checks, ADB and host verification. The second run traces one
host Python process, 60 Git and 68 ADB commands.

## Reproduction

Use this integrated experiment tree with an independent clean checkout
at the commit above for `ROOT`. The verifier joins
[first.json](first.json) with [first.sessions.json](first.sessions.json)
and [second.json](second.json) with
[second.sessions.json](second.sessions.json) before checking each original
result digest. Each session retains a compressed numeric control header
and full response digests. With the checkout, the verifier reconstructs
both complete observation streams byte for byte.

```sh
D=experiments/hia_a64_rpc
python3 -IB "$D/verify_rpc.py"
python3 -IB "$D/test_rpc.py"
python3 -IB "$D/verify_rpc.py" --root "$ROOT"
```

A physical replay uses a previously authorized device and the same
pinned local manifest as the source bootstrap. Choose a fresh private
`OUT` outside the source checkout. The traced version requires Linux
strace. The ordinary equivalent is `run_rpc.py`.

```sh
python3 -IB "$D/trace_rpc.py" --root "$ROOT" --manifest "$MANIFEST" --output "$OUT"
python3 -IB "$D/verify_rpc.py" --root "$ROOT" --compare "$OUT/results.json"
```

The comparison pins this device profile and its observed control headers,
including directory traversal counts. Other layouts or device profiles
can legitimately differ and require a separate qualification.
