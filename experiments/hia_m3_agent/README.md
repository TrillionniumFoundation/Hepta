# From a private M3 installation to a rebuilt Agent

Three clean Linux x86-64 runs used the retained installations at
[0833b58](0833b58.json), [c462f37](c462f37.json) and
[c415ccc](c415ccc.json). All rebuilt the same compiler, Agent,
release installer, selector and packages. Their chain and manifest
digests differ. All started without a prebuilt Agent.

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
