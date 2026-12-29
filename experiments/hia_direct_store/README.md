# Agent Store from HIA compiler generations

Two Linux x86-64 hosts rebuilt the original 1,025,895-byte Store executable
and four original modules. Both started with the outputs of the
[combined service and controller build](../hia_direct_controller/README.md).
All source hashes, raw images, framed requests, transformed images,
modules and the final executable are checked. The historical compiler is
rebuilt from its retained source. No stored v95 binary is an input.

The current seed compiles the historical source and a version with an
executable header. The resulting G0 compiler builds G1. G1 builds G2 and
G2 builds G3. G1 through G3 agree in both flat and command form. G0 is
different. Each command ends with its matching flat image.

The direct compiler builds two HIA programs. One binds the three original
Store tools as commands. The second frames the 25 original units for the
word filter, four bundles for the module packer and the payload for the
root packer. It writes a 544-byte HIAMSI01 manifest from measured lengths
and HIA-computed digests. The shell copies files, supplies sizes, supervises
children and checks pins. The registered plan fixes the permitted inputs.
The Python author only regenerates the two checked-in HIA sources and lists.

Each [first](trace-40e.json) and [second](trace-40f.json) build trace
records 110 native command invocations, shell and file utilities, zero
connect calls and zero execveat calls. The [build log](build.log) matched
exactly. Each host separately replayed 31 valid frames and 82 refusals,
including one-byte changes to lengths and incorrect module digests.

## Original tests

On revision 623459582c4c929197faf9c386c4088382e7019a the original
qualification passed with the historical-v95-source profile and a fresh
B3 cold receipt. The [replay](runtime.json) substituted the rebuilt engine
and modules and used that qualification's three companion programs.
All three original test methods passed. Of 33 checked native calls, 12
returned zero and 21 returned their expected errors. They exercise
initialization conflicts, the direct CLI and batch migration. The observer
checks each call's own input, output and status. Independent fresh runs
can have different output bytes. The first inventory reader looked up an
incorrect metadata field and stopped before replay. The recorded run uses
the original expected_returncode field.

## Reproduction

Use absolute paths, a private executable filesystem, GNU userland and
strace. ROOT names the repository, COLD a completed combined build and
FRESH a new working path. REF names a successful full original Store
qualification. Production ends after build.sh. Observation requires Python.

```sh
D="$ROOT/experiments/hia_direct_store"
mkdir -m 700 "$FRESH"
mkdir -m 700 "$FRESH/driver"
cd "$FRESH/driver"
cp "$D"/{build.sh,store_frame.hepta,store_filter.hepta,inputs.sha256,units.list,modules.list} .
strace -f -qq -s 192 -e trace=execve,execveat,connect -o processes.log \
  /bin/bash build.sh "$ROOT" "$COLD" "$FRESH/out" >build.log 2>err
bash "$D/bounds.sh" "$FRESH/out" "$FRESH/controls"
python3 -IB "$D/observe.py" "$FRESH/driver" "$FRESH/out"
python3 -IB "$D/runtime.py" "$ROOT" "$FRESH/out" "$REF" "$FRESH/replay"
bash "$D/historical.sh"
```

Keep the output outside the directory containing the build script.
The [companion build](../hia_store_companions/README.md) also replaces
the three reference programs in the original suite with HIA-built copies.

The [historical verifier](historical.sh) requires the tree of commit
`550254a42baed3b9da2c8b09e1392a9324a01387` in the local Git object store.
It checks the original qualifier bytes alongside the current test source,
assembly inputs and recorded results. A later change added selection of
the HIA transaction and cost builders. Those results have [separate
evidence](../hia_native_store_cost_build/README.md).

The original SQLite default, deployment selection and Worker authority
are unchanged. A complete self-hosted runtime still needs separate
verification of the companion programs and host responsibilities.
