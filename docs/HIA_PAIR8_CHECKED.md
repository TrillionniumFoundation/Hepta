# Checked eight-byte unsigned pair selection

A local Agent can explicitly select `u32-pair-select8.v1` through the checked
direct build API on Linux x86-64. This changes neither the default instruction
set nor MCP permissions. It requires GNU ld, the pinned Z3 and a fresh output
path. From a source checkout, run the following from the repository root.

```python
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_direct

src = Path("benchmarks/hia_checked_plan/minimum.hepta").read_text()
base = assemble_program(src.replace("compare.lt(x,y)", "compare.gt(y,x)"))
candidate = assemble_program(src)
receipt = build_optimized_core_direct(
    base, candidate, Path("minimum.so"), kind="shared", machine_validation="safe-core",
    instruction_profile="u32-pair-select8.v1",
)
print(receipt["binding"]["text_sha256"], receipt["machine_validation"]["model_counts"])
```

## Local Agent commands

The source-checkout reference CLI accepts both programs on one explicit
route. Use `agent-assembly` for HIA assembly or `standalone-hia` for actual
Core JSON bytes, including candidate snapshots obtained with `hia_read`.
The following example rewrites a comparison of reversed operands.

```sh
set -eu
work=$(mktemp -d)
after=benchmarks/hia_checked_plan/minimum.hepta
sed 's/compare.lt(x,y)/compare.gt(y,x)/' "$after" > "$work/before.hepta"
python -B -m tools.hia_core_reference build-pair8 "$work/before.hepta" \
  --candidate "$after" --route agent-assembly \
  -o "$work/minimum.so" > "$work/build.json"
python -B -m tools.hia_core_reference recheck-pair8 "$work/before.hepta" \
  --candidate "$after" --route agent-assembly \
  --object-from "$work/build.json" --image "$work/minimum.so" \
  --query-directory "$work/queries" > "$work/recheck.json"
```

The first command fixes the instruction profile, shared output, GNU ld
and independent Safe Core verification. It returns the exact relocatable
object in `native.object_bytes_hex` alongside its hash. The second command
extracts only that byte string from bounded JSON. It also accepts a raw
ET_REL via `--object` in place of `--object-from`. It takes the actual linked
bytes from the explicit image path. It runs Core equivalence and all five
machine checks afresh, without invoking the producer or linker. The optional
query directory must be new. A failed verification can leave diagnostic
files, so require a successful exit and a complete validation report.

Rechecking concerns the supplied snapshots. It does not authenticate the
build history, certify other fields of the old JSON, check a live mapping or
grant execution rights. In particular, only the Worker owns its own candidates
and issuer records. The Agent chooses this local build separately after
reading the two Core artifacts. Existing MCP capabilities stay unchanged.

## Package and recheck supplied artifacts

The hosted operator entry accepts two explicit commands. The same commands
are available through `python -B -m tools.hia_core_reference` without the
`--bootstrap` prefix. Use the verification extra with Z3 4.15.4 on Linux
x86-64. With the files from the build example above, run the following.

```sh
hia --bootstrap package-pair8 "$work/before.hepta" --candidate "$after" \
  --route agent-assembly --object-from "$work/build.json" \
  --image "$work/minimum.so" -o "$work/minimum.package.json"
```

The returned `package_sha256` covers the complete new file. Deliver that digest
through a trusted channel. A reviewer with the same checker sources and solver
can verify the file independently. Set `PIN` to the trusted lowercase digest.

```sh
hia --bootstrap recheck-pair8-package "$work/minimum.package.json" \
  --expected-sha256 "$PIN"
```

For two Worker-issued Core snapshots select `--route standalone-hia`. For a
raw ET_REL select `--object` in place of `--object-from`. The latter reads
only the object hex from JSON. Neither command uses an old verification verdict,
invokes the encoder or linker, or loads either ELF. Both support the existing
`--timeout-ms` machine-proof budget. A native CLI manifest keeps priority.
The ordinary Agent actions and Worker contract are unchanged.

The separate `u32-pair-select8.supplied-package.v1` profile accepts all six
comparison conditions, both selection directions and valid user export names
under the existing Pair8 rules. It uses the default unconditional Core policy.
The package stores canonical primitive Core, the exact object and image bytes,
checker and solver identities, proof queries, assumptions and unresolved
obligations. Review checks the external digest, re-admits the four subjects,
regenerates and solves every obligation, and compares the entire reconstructed
package byte for byte. Supplied query text is never submitted to the solver.

Use bounded, singly linked ordinary input files owned by the caller or root,
without group or other write access. Avoid symbolic links and parent traversal.
The Core inputs and package are bounded to 1 MiB each, the object and image to
64 KiB each, and the optional build report to 8 MiB. The output must be new in
an existing directory. Subsequent edits require fresh review. Successful review
grants no execution authority or deployment approval and makes no assertion
about who issued the snapshots.

## Eligibility and proof

The candidate must be a single primitive v9 function with two u32 arguments,
one u32 result, no effects and a single block. The comparison uses both
original arguments in order. The select uses that comparison and both
arguments in either order, and its result is returned directly. An explicit
empty export set is refused. No machine plan, alternative linker, other
producer selection, unchecked proof or relocatable-only output is allowed.

The optimization checker first checks original and candidate Core equivalence.
A bounded HIA VM evaluates the pinned HIA encoder on the two-byte request.
The host writes an ELF object and GNU ld links it. The producer supplies
untrusted immutable bytes. The verifier consumes the candidate, ET_REL and
final ET_DYN bytes independently. The compact profile admits exactly MOV,
CMP, CMOVcc and RET in eight bytes. The checker models 32-bit subtraction,
CF, ZF, and zero extension even when the move is untaken. It checks a
nonempty caller contract, memory, SysV preservation, coverage and result
refinement for every modeled ABI input. An earlier 32-byte profile remains
separate.

A correct minimum using another condition could still differ from the selected
encoding. Both commands derive the requested literal independently from the
admitted Core operands and compare it with the complete bound text. Publication
rechecks the source identities, solver, linker and
file. A failed post-publication check withdraws its own link. A receipt grants
no right to load, execute or adopt code.

## Reproduction

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_pair8_encoder tests.test_hia_pair8_x64 tests.test_hia_pair8_checked tests.test_hia_pair8_package
python -I -B tools/qualify_hia_pair8_matrix.py --output /tmp/new-pair8-matrix.json
```

The tests load only the fresh checked fixtures, bind the sealed mapping before
and after 147 calls per encoding, and include invalid proof and publication
controls. The separate [matrix](evidence/hia-pair8/matrix.json) checks 144
source/image pairs. Four functions can arise here, returning x, y, min or max.
The class sizes are 2, 2, 4 and 4. This gives 40 equivalent pairs and 104
counterexamples. For each counterexample the tool compares both Core executions,
the concrete instruction trace and arithmetic reference. It requires pinned
[Lean literals](../experiments/hia_pair_select8/PairSelect8.lean) and recorded
ELF identities. Exact rebuilding uses the original GNU ld 2.44 environment.
The matrix does not execute native code or invoke Lean. For the separate Lean
4.19.0 checks, follow the [proof replay](../experiments/hia_pair_select8/README.md).

The Lean result stops at RET. The Safe Core result additionally assumes the
documented host, caller and loader contracts and trusted Python models and SMT.
Neither establishes complete compiler correctness or a speed advantage.
