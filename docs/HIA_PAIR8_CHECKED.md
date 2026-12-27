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
encoding. The build therefore also checks the requested literal against the
reviewed table. Publication rechecks the source identities, solver, linker and
file. A failed post-publication check withdraws its own link. A receipt grants
no right to load, execute or adopt code.

## Reproduction

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_pair8_encoder tests.test_hia_pair8_x64 tests.test_hia_pair8_checked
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
