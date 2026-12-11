# Current constructor inputs at the source-compiler gate

This is a source consistency gate. It does not build or execute a native
compiler, qualify a cold release, install a wheel, or reuse an earlier native
qualification for changed sources.

## Live inputs repaired

The five-stage compiler-binding domain is `value`, `llvm_engine`, `llvm_budget`,
`llvm_public`, and `proof`. The current proof constructor added eight metadata
nodes to the complete proof graph. The unchanged u64 profile still describes
the preceding 935-node graph, while the physical current graph has 943 nodes.
The gate now checks the complete physical proof graph through the existing
proof-constructor inverse, runs all original u64 and retained-author checks on
that exact predecessor, and replays the proof constructor forward to the
physical current graph. The generation-root graph is outside this five-stage
domain and has its own separate current-depot relation.

The NDU constructor also changes two inputs observed by this gate. The borrowed
reader grows from 18,227 to 19,072 bytes, and the complete strict rank contract
grows from 18,186 to 18,235 bytes. `hia_current_compiler_binding_history.py`
declares a separate five-edit, complete-source inverse for the reader. The old
17,011-to-18,227 reader relation, its `READER_SUCCESSORS` declaration, all old
authority pins, and both eleven-method test modules remain unchanged.

The new rank contract is selected through the already published constructor
relation in `hia_ndu_constructor_successor.py`. Its seven complete source
preimages, 89 actual source hashes, whole construction evidence and declared
qualification boundaries are checked before the old strict rank reader sees
the old rank data. No constructor contract is reconstructed from a hand-written
hash map.

The complete old u64 loader is retained unchanged on disk. A private copy runs
all its original assertions with one explicitly selected rank-data read. The
executing original function body, complete loader source, unique replacement
span and reverse reconstruction are checked. Actual file capture continues to
read the current bytes; historical buffers are separately named data.

## Two test scopes

The normal combined entry is
`tools/qualify_hia_constructor_source_compiler_binding.py`.

1. It runs `qualify_hia_current_source_compiler_binding.qualify` on the actual
   current physical source. This checks all five current graphs, their actual
   authors and all original eleven native-source-compiler methods.
2. It copies every current tracked Git file and the two declared generated
   host-custody inputs into a private physical fixture. Only the seven complete
   constructor preimages and the separately declared reader preimage change.
   The unchanged eleven current-control methods then execute in an isolated
   Python child against that explicitly named eight-input history. Their full
   source pin, every method ID, exact count and zero-anomaly result are checked.
3. It fences the current source and historical fixture, then replays the actual
   current binding again. Failure in either scope fails the combined gate.

For the exact pre-constructor reader/rank pair, the named history contains zero
replacements. This preserves the prior domain explicitly. Unknown reader/rank
combinations are rejected. The historical test report always marks current
source qualification false, even when all historical methods pass.

Each copied current file must match its complete Git blob and executable mode.
The complete current tree and physical file identities are verified before and
after the original controls. The fixture is not an alternative current source
authority, and its passing results are not installation or native evidence.

## Generated prerequisite and normal commands

A clean checkout does not contain the two generated host-custody files. The
original author must prepare them before this gate. Their source capture
remains tied to the six actual host Git objects, and the combined gate checks
the resulting archive and decoder against that original author.

```sh
python -B -m tools.generate_hia_core_host_custody
python -I -B tools/run_hia_unittest_gate.py \
  tests.test_hia_constructor_source_compiler_binding
python -I -B tools/qualify_hia_constructor_source_compiler_binding.py \
  --source . --output /absolute/path/outside-source/compiler-binding
```

The Core and native-CLI workflows select this combined gate. The two new test
methods are ordinary source controls; the original eleven native methods and
eleven current-control methods retain their own inventories and reports.

## Observation scope

The proof-only repair passed the unchanged eleven current methods after the
original host-custody preparation. The first attempt without those generated
inputs is retained as a failure. The later history-selection implementation
passed those original eleven methods and both new controls on the exact
pre-constructor domain; that run included the complete combined fixture and
mandatory actual-current gate. Additional integration observations identify
their own source commit and tree and remain source-only evidence.

Central development-input registration and a fresh native source-contract
producer belong to the final integration. This change does not edit the
central manifest, native source-file authority, old profiles or old methods.
