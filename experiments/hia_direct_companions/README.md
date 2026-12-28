# Single-seed build and installed Store qualification

Two private Linux x86-64 runs start with one previously verified compiler
and text inputs. The [driver](install.sh) runs the [combined build](../hia_direct_controller/README.md),
the [Store build](../hia_direct_store/README.md) and the [companion build](build.sh).
The installed service supplies the release installer and selector. The
controller build supplies the directory packer. Both runs built and
activated the same 6,006,711-byte package in fresh private directories.

| Installed Store member | Bytes | Provenance |
| --- | ---: | --- |
| Engine | 1,025,895 | Rebuilt v95 source and original plan |
| Modules 0 to 3 | 1,037,597 / 1,019,733 / 1,038,055 / 1,028,382 | Original word filter and module packer |
| Initializer | 147,614 | Namespace policy and original initializer packer |
| Batch commit | 659,932 | Writer, stager, producer and original batch packer |
| Cost sequence | 49,152 | HIA adapter templates, image embedder and static linker |

The HIA framer constructs four requests for the packers, embedder and
linker. Two role requests select the original adapter records. Two
more verify their source hashes, object hashes and extents before
returning object bytes. The driver pins the actual object bytes before
linking. Each host checked eight frames and 170 refusals, including every
byte of both 72-byte record headers. A first control expected status 2
for 1 MiB plus one byte. Both commands returned 3 with empty streams at
the outer size limit. The revised test requires 2 for an invalid 1 MiB
frame, and 3 for the overlong input.

## Evidence and scope

* The separate [first](trace-40e.json) and [second](trace-40f.json)
  companion builds used 38 native commands each and matched the same
  [transcript](build.log). The [pre-install test](runtime.json) replaced
  the three reference companions and retained the original 33-call inventory.
* Each [complete](chain-40e.json) [trace](chain-40f.json) records 1,252
  HIA and 3,751 host execution attempts. The latter are the shell and file
  utilities. The traced build used no Python process, external compiler,
  assembler or linker. The [log](cold.log) includes all three standalone
  transcripts. The first integration attempts on both hosts reached the
  Store staging directory and failed to locate the packer. It belongs
  to the controller build tools and is absent from the 20-member release.
  Both successful runs used fresh directories and the corrected path.
* A different package was refused before installation. The installed
  selector rejected stale activation and verified the unchanged state.
  The packer reproduced the original bytes. The separate installed tests
  verified and repacked the same files before and after running all three
  direct tests against the selected executable paths.
* [First installed run](installed-40e.json) uses the original qualification
  on 6234595. [Second installed run](installed-40f.json) uses 439ec91.
  Both fresh cold receipts produced the same compiler. Each original
  qualification and each installed run passed three test methods with
  33 direct calls, including rollback, commit, WAL corruption refusal,
  migration and initialization conflicts.

The host supervises and checks the build. The Python evidence readers
run separately. The installed tests exercise the native argv interface.
The five additional installed Agent tests need a typed connection,
artifact publisher and capture program. They are outside this trial.
The default Agent database, production service and Worker remain unchanged.

## Reproduce

Use a clean checkout at ROOT, an absolute compiler path at SEED, a fresh
absolute WORK path outside ROOT and the original Store qualification
directory at REF. Use an executable filesystem, GNU userland and strace.
The observed workspaces had private source exports. A symlink to the
reviewed checkout also supplies the source path to the evidence readers.

```bash
set -euo pipefail
umask 077
mkdir "$WORK"
cd "$WORK"
ln -s "$ROOT" source
D=$ROOT/experiments/hia_direct_companions
export TMPDIR=$WORK
strace -f -qq -s 256 -e trace=execve,execveat,connect -o processes.log \
  /bin/bash "$D/install.sh" "$ROOT" "$SEED" "$WORK/cold" >cold.log 2>err
bash "$D/bounds.sh" "$WORK/cold/companions" "$WORK/controls"
python3 -IB "$D/chain.py" "$WORK"
python3 -IB "$D/installed.py" "$ROOT" "$WORK/cold" "$REF" "$WORK/replay"
python3 -IB "$D/audit.py"
```

To reauthor the four HIA commands run `generate.py ROOT EMPTY_DIRECTORY`.
The separate trace reader takes the build.sh working directory with
processes.log, build.log, err and the copied build sources, followed by
the fresh companion output path.
