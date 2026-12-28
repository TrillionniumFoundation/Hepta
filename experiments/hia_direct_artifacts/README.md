# HIA artifact publication, file capture and Worker request admission

Two Linux x86-64 hosts extended their [single-seed installs](../hia_direct_companions/README.md)
with a publisher and a capture program. The same 6,206,186-byte package
installed and activated in each new private directory. Native selection
verified all ten members. The rebuilt directory packer recovered the
same bytes before and after the compatibility tests.

The source checkout for the historical protocol is
`27549d17f7603646caacb91298291e1c3ff8c7e7`, tree
`36b436848ba5ccdaf2b76b0e8964144a91728e54`. The driver checks twelve
input hashes, compiles [eight HIA units](units.list) using the rebuilt G3
and compiles [two](artifact_frame.hepta) [commands](helper.hepta)
using the direct compiler. The publisher packer receives the policy and
streaming hash components. Two adapter requests return objects from
existing templates. The frame command verifies each 72-byte record header.
The shell checks the actual objects against separate expected hashes.
The HIA embedder and static linker assemble the capture program. No
general assembly translation of the three pinned assembly inputs is claimed.

A separate Worker request image is 507,832 bytes. Native hash commands
supply the compiler, image and source hashes. The helper verifies all
96 bytes and writes the 359-byte manifest, including hexadecimal conversion.
The auxiliary image and manifest stay outside the ten-file package.

## Evidence

| Run | Suite time | Native extension calls | Shell and utility calls |
| --- | ---: | ---: | ---: |
| [Reference](reference.log) | 64.208 s | — | — |
| [Intel](runtime-40e.json) | 92.726 s | [40](trace-40e.json) | 131 |
| [AMD](runtime-40f.json) | 57.740 s | [40](trace-40f.json) | 131 |

The times describe separate runs under different loads. The two process
inventories cover the extension build through package recovery. Neither
observed a Python interpreter, host compiler, external assembler, execveat
or connect call. The seed build, independent Python observers and
Python Agent tests ran outside this trace. The reference products used
the original cold replay and builders. The historical compiler image hash
was `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9`.
The reference cold report had SHA-256
`0c1622e496ad3a9887593fa03a48326588bf206a4b35b529962821ca63c3a24a`.
The original Python build API accepted the Worker request candidate.
Its historical command-line argument choices omit that candidate.

Each installed trial passed the original nine methods from
`tests/test_hia_agent_store_runtime.py`. These include the no-SQLite
public tool lifecycle, typed operation checks, Worker restart and
replay, helper profile, concurrent first use and namespace replacement.
The tests run in the **historical Python host**. The current default
Agent continues to use SQLite. No running service or registered Worker
changed. Each host also passed eight frame comparisons and 265 refusals.
These cover truncation, excess length, wrong tags, every adapter header
byte, the command input limit and every raw manifest pin byte.

A first cold reference run failed to write a report on temporary storage.
The disk rerun used the original 180 second limit. An earlier reference
test printed success for eight methods but the enclosing command exited
with failure. Only the fresh nine-method zero-exit run counts. The first
extension script attempt selected an output below its input directory and
was refused. All recorded builds used separate fresh outputs.

## Reproduce

Set ROOT to the checkout with these scripts, OLD to a clean checkout of
the historical commit, BASE to the completed companion `cold` directory,
and WORK to a fresh absolute path outside all three. Use Linux x86-64,
GNU userland, executable temporary space and strace.

```bash
set -euo pipefail
umask 077
D=$ROOT/experiments/hia_direct_artifacts
mkdir "$WORK" "$WORK/trace"
cd "$WORK/trace"
export TMPDIR=$PWD
cp "$D"/{build.sh,artifact_frame.hepta,helper.hepta,inputs.sha256,units.list} .
strace -f -qq -s 192 -e trace=execve,execveat,connect -o processes.log \
  /bin/bash build.sh "$OLD" "$BASE" "$WORK/build" >build.log 2>err
python3 -IB "$D/observe.py" "$PWD" "$WORK/build" "$BASE"
bash "$D/bounds.sh" "$WORK/build" "$WORK/controls"
python3 -IB "$D/runtime.py" "$OLD" "$BASE" "$WORK/build" "$WORK/check"
python3 -IB "$D/audit.py"
mkdir "$WORK/authored"
python3 -IB "$D/generate.py" "$ROOT" "$WORK/authored"
for name in artifact_frame.hepta helper.hepta; do cmp "$D/$name" "$WORK/authored/$name"; done
```
