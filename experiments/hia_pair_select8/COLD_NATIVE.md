# Cold B3 to the eight-byte encoder

The ordinary checked build uses a bounded HIA Core VM for the encoder. This stand-alone
experiment supplies the instruction bytes from an actual HIA-emitted Linux x86-64 executable.
It leaves that ordinary build, the installed Worker and MCP unchanged.

## Run

Use the trusted source checkout, Python environment and GNU ld 2.44 described in the
[experiment notes](README.md). Use a complete, newly successful same-source cold replay.
Keep the report and its sibling evidence directory in their original locations. Supply the
digest recorded for that report at qualification time. The pin identifies the trusted local
report and does not attest to its origin.

```sh
python -I -B experiments/hia_pair_select8/test_cold_native.py -v
python -I -B experiments/hia_pair_select8/cold_native.py \
  --cold "$COLD" --cold-sha256 "$COLD_SHA256"
```

The first command runs isolated rejection controls. The second emits a JSON receipt on
success. It requires the qualified paths derived from the report stem, the original process deadline
and the report, manifest and image identities below. No path for
a caller-supplied compiler, observer, source or encoder is accepted.

## What is checked

1. Intake rechecks the 11 outer checks and ownership cleanup, current support manifest,
   the pinned inventory of 5,157 successful nested checks, all six generation files
   and their parent relationships. B1, B2 and B3 agree. With the modified source the
   first generation changes, the second and third agree and differ from B3. For each
   of 19 families, both variants need successful process receipts, a matching report
   and the original archive digest. The previous qualification attests to archive
   contents. This consumer hashes archives as files and does not extract them.
2. Two separately sealed observer processes load the same pinned B3 and compile the
   repository encoder with different scratch fills. The observed source and untouched
   output tail must agree. Both results must be the reviewed 2,291-byte static executable.
3. A new sealed encoder process handles each of the 12 actual Core descriptors and
   eight malformed inputs. Accepted bytes must match the selected Lean literal exactly.
   A malformed input must return exit 2 with empty stdout and stderr.
4. A hosted object writer and GNU ld link each accepted result. The object and final ELF
   must match the prior fixture identities. Independent Safe Core validation must discharge
   five obligations for each linked subject. Source and identity checks run again before
   returning a receipt.

## Recorded result

The [receipt](cold_native.json) was reproduced twice on the same cold input at
[Hepta e34644b](https://github.com/TrillionniumFoundation/Hepta/commit/e34644b877621cb6e549c15f2cfd2f894d1b24ae).
The pinned HIA encoder belongs to the cold support inventory. The experimental
consumer lives outside it and records its own digest. A fresh cold replay has
different process, timing, path and receipt identities. Compare the output bytes,
subject identities and proof results across runs. The original local cold files
are required to reproduce the recorded outer digest.

The compiler reads v1/v8 selfhost_exec source. The host parses the v2/v9 input
functions, checks their Core graphs and extracts two-byte descriptors. For each
of twelve final images, one satisfiable caller assumption and four unsatisfiable
difference or error predicates are required. This checks the specified two-u32
function and the stated calling convention.

The harness uses Python for orchestration, input checks, object framing and proofs.
The native encoder stage uses no Core VM. It runs trusted fixed images with a sealed
file descriptor in a fresh subprocess, without a service sandbox or installed-runner
qualification. This run neither calls Lean nor loads a generated leaf, and grants no
publication, deployment or execution authority. It gives no timing or full-language
correctness guarantee. All reference and compiler pins are intentionally fixed.
