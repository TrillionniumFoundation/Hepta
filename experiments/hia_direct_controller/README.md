# Native v26 controller and installed service from a single compiler seed

Two Linux x86-64 machines started from HIA text, a checked catalog and
one compiler executable. [combined.sh](combined.sh) rebuilt the compiler
and Agent through G3, built the service, installed two eight-member service
packages and rolled back to the first. The script then built the v26
controller and installed its 20 files. The selected service release used
its own installer to reproduce the controller in a second empty directory.
All three package streams matched at **7,040,461 bytes** with SHA-256
`2fa9a1555c83ef0a483d7776b3cf57a856e9a95a509f472d9717a262c2c94d5e`.

[First process census](trace-40e.json) · [Second census](trace-40f.json) ·
[Identical build output](combined.log) · [Independent verification](audit.py)

The traced build on each machine made 1,096 native tool execution attempts
and 3,199 attempts by Bash and standard file, timing and comparison utilities.
Both runs used the same programs and counts. No Python interpreter, host
compiler, assembler, linker or network connection appeared in the traced
build. [trace.py](trace.py) checks executable names and the original output
pins. The census counts execve attempts, including utility invocations.
The independent test harness runs separately after the traced process exits.

## What the controller path exercises

1. [build.sh](build.sh) uses the [direct compiler](../hia_wide_direct/README.md)
   for all 41 original bodies. [frame.hepta](frame.hepta) prepares 13 standalone
   packer sources and 22 packets. Each source, flat image, executable command,
   packet and final product must match the [independent inventory](products.json).
   The packers emit 18 controller programs, the installer, its subprocess
   runner, the directory packager and the release installer.
2. [release.sh](release.sh) runs the HIA hash command on 19 staged members.
   [manifest.hepta](manifest.hepta) checks every digest in order and emits
   the v26 JSON. The direct and original compilers generate different
   executable encodings that must agree on the complete output. The original
   compiler and the reconstructed Agent produce identical executables.
   The build checks 54 framing refusals and 21 manifest refusals per encoding.
3. The HIA directory packager, installer and re-packager must agree on the
   package bytes. Every installed file and mode is checked. The two
   [standalone](first.log) [runs](second.log) precede the combined replay.
4. A separate test invoked the original capability-based v26 installer and
   its exact 36 refusal cases on each freshly built Store directory.
   The [first](install-40e.json) and [second](install-40f.json) receipts
   bind all roles, tool digests, 87 execution records per installation,
   the installed manifest and the private logs. No refusal published an entry.
   Both routes returned the same installed package and manifest.

Fifteen of the 18 controller programs match the earlier package. All three
MCP schema executables changed. On the [first machine](schema-40e.json)
the old and new programs gave identical outcomes on 362 cases. The
[second machine](schema-40f.json) independently reproduced that transcript.
The corpus includes 60 positive examples validated against the original
catalog with JSON Schema 2020-12, missing fields, unexpected properties,
incorrect catalog and role bindings, truncation and retained proof checks.
It establishes agreement on this corpus.

The original 58 stateful cases and 26 stdio cases passed with the installed
members. [681 calls](stdio.json) include input and output hashes.
The [service observer](service.json) reproduced seven discovery, restart,
readback and refusal launches with the installed controller. These are local
queries with no remote Worker connection. The first stateful run on the
second host had four errors and two failures in supervisor timing and
cancellation tests. The failed log digest was
`90b7760b8ac53fea21099ba04d02522a592cba2fe9b5ddf1f17a201094f2ae8f`.
The retry used a private temporary directory and unchanged time limits.
A first attempt to copy a compiler into a separate build reached the
filesystem quota. The complete build was repeated in a fresh directory
after storing and comparing earlier evidence archives.

## Replay

Run from the source root with an absolute path `SEED` to the reviewed
compiler in the [seed release instructions](../hia_seed_release/README.md).
Use a new owner-only directory on a filesystem that permits execution.
The example keeps all private raw outputs in that directory.

```bash
set -euo pipefail
umask 077
ROOT=$PWD
D=$ROOT/experiments/hia_direct_controller
WORK=$(mktemp -d)
cd "$WORK"
export TMPDIR=$WORK
strace -f -qq -s 256 -e trace=execve,execveat,connect -o processes.log \
    /bin/bash "$D/combined.sh" "$ROOT" "$SEED" "$WORK/cold" >cold.log 2>err
C=$WORK/cold/repro/2fa9a1555c83ef0a483d7776b3cf57a856e9a95a509f472d9717a262c2c94d5e
S=$WORK/cold/service/releases/3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d
python3 -IB "$D/service.py" "$ROOT" "$ROOT/experiments/hia_mcp_release/qualify.py" \
    "$C" "$S/hia-mcp-service" "$WORK/observe"
python3 -IB "$D/schemas.py" "$ROOT" "$C" "$WORK/compare.json"
python3 -IB "$D/originals.py" "$ROOT" "$C" "$WORK/cold/control/native" "$WORK/actual"
python3 -IB "$D/audit.py"
```

The trace verifier expects the observed sources under `WORK/source` as
in the two trials. Supply that source root to the build or link the
reviewed directory before running `python3 -IB "$D/trace.py" "$WORK"`.
To exercise the separate v26 owner use the following commands after the build.

```bash
B=$WORK/cold/control/native
for kind in install install_refusals; do
    python3 -IB "$ROOT/tools/qualify_hia_controller_$kind.py" --source "$ROOT" \
        --release "$B/store" --component "$B/store/hia-controller-install" \
        --runner "$B/store/hia-subprocess" --output "$WORK/$kind"
done
python3 -IB "$D/receipt.py" "$ROOT" "$B" "$WORK/install" "$WORK/install_refusals" \
    "$WORK/actual" "$WORK/compare.json" "$WORK/observe/service.json"
```

[reference.py](reference.py) independently constructs the comparison
packets from original sources, the compiled input inventory and the
previous [controller manifest](original.json). [frame.py](frame.py) and
[manifest.py](manifest.py) are development-time authors. They each take
the source root and an existing output directory. [samples.py](samples.py)
takes the catalog path and uses Python jsonschema to regenerate the fixtures.
These tools stay outside the standalone production path.

The scope is a private, fixed Linux x86-64 service and controller release.
The build still relies on a trusted compiler seed, shell transport and a
reviewed catalog. Complete Worker and Store production, remote execution
and any change to the active installation remain separate.
