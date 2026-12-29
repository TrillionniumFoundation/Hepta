# From a private M3 installation to a rebuilt Agent

Clean Linux x86-64 installations used independent evidence for each revision.
All rebuilt the same compiler, Agent, release installer, selector and packages.
The cold measurements use the original 180 second wall limit.

| Revision and Agent replay | Cold run (s) | Installation |
| --- | ---: | --- |
| [0833b58](0833b58.json) | 63.43 | [14 steps](../../docs/evidence/hia-native-0833b58/m3.json) |
| [c462f37](c462f37.json) | 74.67 | [14 steps](../../docs/evidence/hia-native-c462f37/m3.json) |
| [c415ccc](c415ccc.json) | 67.46 | [14 steps](../../docs/evidence/hia-native-c415ccc/m3.json) |
| [57627c2](57627c2.json) | 178.13 | [14 steps](../../docs/evidence/hia-native-57627c2/m3.json) |
| [135c62a](135c62a.json) | 69.76 | [14 steps](../../docs/evidence/hia-native-135c62a/m3.json) |
| [e24519b](e24519b.json) | 76.70 | [14 steps](../../docs/evidence/hia-native-e24519b/m3.json) |
| [399323c](399323c.json) | 86.16 | [14 steps](../../docs/evidence/hia-native-399323c/m3.json) |
| [6b03eb1](6b03eb1.json) | 90.05 | [14 steps](../../docs/evidence/hia-native-6b03eb1/m3.json) |
| [d4d84c5](d4d84c5.json) | 81.23 | [14 steps](../../docs/evidence/hia-native-d4d84c5/m3.json) |
| [0daf438](0daf438.json) | 79.20 | [14 steps](../../docs/evidence/hia-native-0daf438/m3.json) |
| [7d5a2e5](7d5a2e5.json) | 121.12 | [14 steps](../../docs/evidence/hia-native-7d5a2e5/m3.json) |
| [630afeb](630afeb.json) | 112.09 | [14 steps](../../docs/evidence/hia-native-630afeb/m3.json) |
| [0bb03a5](0bb03a5.json) | 75.86 | [14 steps](../../docs/evidence/hia-native-0bb03a5/m3.json) |
| [eab6106](eab6106.json) | 142.28 | [14 steps](../../docs/evidence/hia-native-eab6106/m3.json) |
| [9874cb6](9874cb6.json) | 71.44 | [14 steps](../../docs/evidence/hia-native-9874cb6/m3.json) |
| [42c18dc](42c18dc.json) | 106.43 | [14 steps](../../docs/evidence/hia-native-42c18dc/m3.json) |
| [6234595](6234595.json) | 158.72 | [14 steps](../../docs/evidence/hia-native-6234595/m3.json) |
| [439ec91](439ec91.json) | 129.76 | [14 steps](../../docs/evidence/hia-native-439ec91/m3.json) |
| [c3c4409](c3c4409.json) | 142.42 | [14 steps](../../docs/evidence/hia-native-c3c4409/m3.json) |
| [e1c140d](e1c140d.json) | 97.07 | [14 steps](../../docs/evidence/hia-native-e1c140d/m3.json) |
| [bb85818](bb85818.json) | 93.41 | [14 steps](../../docs/evidence/hia-native-bb85818/m3.json) |
| [550254a](550254a.json) | 69.63 | [14 steps](../../docs/evidence/hia-native-550254a/m3.json) |
| [4a93725](4a93725.json) | 140.43 | [14 steps](../../docs/evidence/hia-native-4a93725/m3.json) |
| [b348e7a](b348e7a.json) | 103.55 | [14 steps](../../docs/evidence/hia-native-b348e7a/m3.json) |
| [38c94fa](38c94fa.json) | 121.56 | [14 steps](../../docs/evidence/hia-native-38c94fa/m3.json) |
| [79a31d3](79a31d3.json) | 86.98 | [14 steps](../../docs/evidence/hia-native-79a31d3/m3.json) |
| [9f8f164](9f8f164.json) | 74.64 | [14 steps](../../docs/evidence/hia-native-9f8f164/m3.json) |
| [7601d11](7601d11.json) | 107.47 | [14 steps](../../docs/evidence/hia-native-7601d11/m3.json) |
| [699955c](699955c.json) | 71.41 | [14 steps](../../docs/evidence/hia-native-699955c/m3.json) |
| [e61e613](e61e613.json) | 94.88 | [14 steps](../../docs/evidence/hia-native-e61e613/m3.json) |
| [e99f317](e99f317.json) | 91.45 | [14 steps](../../docs/evidence/hia-native-e99f317/m3.json) |
| [7ceaa79](7ceaa79.json) | 78.92 | [14 steps](../../docs/evidence/hia-native-7ceaa79/m3.json) |
| [9c71ac0](9c71ac0.json) | 73.42 | [14 steps](../../docs/evidence/hia-native-9c71ac0/m3.json) |
| [d133a71](d133a71.json) | 87.65 | [14 steps](../../docs/evidence/hia-native-d133a71/m3.json) |
| [67e4f77](67e4f77.json) | 72.03 | [14 steps](../../docs/evidence/hia-native-67e4f77/m3.json) |
| [5765a0b](5765a0b.json) | 83.91 | [14 steps](../../docs/evidence/hia-native-5765a0b/m3.json) |
| [e031b90](e031b90.json) | 111.82 | [14 steps](../../docs/evidence/hia-native-e031b90/m3.json) |
| [7c10082](7c10082.json) | 109.16 | [14 steps](../../docs/evidence/hia-native-7c10082/m3.json) |

The sums of the 14 step timings were 9c71ac0 (938.595 s), d133a71 (935.665 s), 67e4f77 (926.702 s), 5765a0b (1074.017 s), e031b90 (1245.386 s), 7c10082 (1109.942 s).
Each independent private installation passed the interrupted-install and
negative controls, the M3, native Core and JSON Worker paths and the
389-launch Agent rebuild. The private compiler matched the seed exactly.

On 7ceaa79 the 14 timed steps took 1,067.873 seconds in total. The rebuilt
compiler matched the original seed byte for byte. The private Agent replay
checked 389 child launches, four positive controls and 19 refusals.
The public projection used a fresh clean checkout of the identical Git tree
after archives went missing from the original checkout. The original chain
digest still binds the Agent report to this installation.

The e99f317 run used the stricter driver that checks cold time before
M0. The 14 steps took 1,023.024 seconds in total. The installed compiler
then passed the separate 389-launch Agent replay. This source predates
the [registry and author refresh](https://github.com/TrillionniumFoundation/Hepta/commit/c2e3ac8b1ed335c5fb2eaf2eb4afa3226bac8685).
The installation results do not certify the separate source gate on that
older revision.

Two earlier attempts on 57627c2 and 135c62a exhausted a temporary
filesystem quota. A subsequent 135c62a generation stage exceeded its
20 second owner limit and was reaped. These runs did not pass. The
replacement installations used fresh directories and unmodified limits.
On 7d5a2e5 the first cold replay reached the 180 second limit. The owner
reaped it and recorded 181.31 seconds including cleanup. Its cold receipt
has SHA-256 6cad189cfbac137a3fb252a33d0dbadff2547afd0c29922d43877021a1a72ae1.
The listed rerun used CPUs 0, 1, 2, 4, 5 and 7 with the original limits.
On 630afeb one m3-modules attempt reached its 20 second limit and was
reaped. Its receipt hash was 358e3af2f86a7953c48c77240aaabb50ad7619f3fc88dce591877652acec77eb.
The successful run used the same six CPUs and unchanged time limits.
On eab6106 two earlier JSON Worker owners reached the deadline. Both were reaped.
The failed chain hashes were 06ac17a8c17476394633b447dcb07f30cf22536bcd005f107460b4960003f4af
and e469b8a921c57b8d0d6cfdb655671d275d19df1d2ffa725c864b604f3df7b371.
The third run used private temporary storage with the same deadlines.
On 6234595 the initial cold run reached its 180 second deadline.
The cold receipt had digest d8ea99201b8c0eef01c2868edfaa914289dd97313bbfbac161f033296069d0fd.
The rerun used CPUs 0 to 3 with the same limits.
The first 439ec91 run exhausted a temporary file quota and left an empty final receipt.
Its log digest was 074efd877f3f2d2ff0b4182f237c165944544369b3ae56d4e7f7bb54d7d59e2e.
The rerun used a clean private workspace on disk with unchanged limits.
The 178.13 second cold pass leaves less than two seconds of margin.
These runs reproduce the artifacts. Timing varied across runs.

The observer reopens the original installation with
`ModuleV9GenerationSelection` and verifies all 14 receipt digests.
It compares the 628,030 bytes preceding the eight public scalar wrappers
in each Worker object with the same function bodies after the 78-byte
entry wrapper of M3. All bodies match. The Worker retains its original
refusal of a public borrowed-buffer export. None of the Worker objects
are modified, linked or run.

The selected private M3 compiler builds two independent source profiles.
The ELF object has a private `f0` entry and its entire text matches M3.
The executable compiler has its own fixed digest. A source modification
also reproduces all three corresponding cold successor digests.

Starting with that executable, [standalone.sh](standalone.sh) runs three
compiler generations. Each generates an identical executable and flat
image and rejects a malformed input. The third builds the original
Agent parts, HIA framing program and native packer. Its assembled Agent
then [rebuilds itself](../hia_agent_rebuild/README.md) three times and
installs, switches and rolls back two private releases. The two construction
paths must agree on all four component records, compiler, framer, packer
and final Agent. The separate framing oracle checks four positive cases
and nineteen refusals.

The standalone process tree recorded 389 program launch attempts per
run. Bash and ordinary file utilities coordinate HIA producers. No Python,
C compiler, Rust compiler or external linker ran in that tree. Each trace
has six failed local Bash name-service lookups and no connections. An
earlier observer rejected those missing local sockets. Only a Bash lookup
of that exact UNIX socket returning ENOENT is allowed in the final observer.
The outer source, M3 and release checks use Python. The result concerns
the stdio Agent and its private release tools. It leaves service deployment,
the module workspace adapter and the initial cold bootstrap separate.

## Replay

Use the original checkout and physical evidence from a successful
[local M3 chain](../../tools/qualify_hia_m3_chain.py). Give the observer
an independently recorded chain SHA-256, absolute canonical paths,
an unused output directory, Python, strace and executable storage.
The observer can live outside that earlier checkout.

```sh
python3 -IB experiments/hia_m3_agent/qualify.py --root "$CHECKOUT" \
    --head "$HEAD_SHA" --chain "$CHAIN" --digest "$CHAIN_SHA256" --output "$FRESH"
python3 -IB experiments/hia_m3_agent/audit.py
```

The second command checks the published records and both script hashes.
To replay the native portion alone after verifying the first command,
use a fresh directory and the checked executable from that run.

```sh
bash experiments/hia_m3_agent/standalone.sh "$CHECKOUT" "$FRESH/compiler-exec.exe" "$NEW"
```
