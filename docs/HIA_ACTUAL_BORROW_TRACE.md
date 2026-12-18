# Actual accepted-Core borrow trace replay

This profile connects concrete accepted Core programs to the retained
`HiaCapabilityBorrow` model. It records the production reference checker's
capability state before and after every instruction, constructs the corresponding
model transitions, and asks the pinned Lean kernel to check the generated proof.
The qualification command succeeds only after the kernel accepts all selected
programs and source/toolchain identities remain unchanged.

## Scope

The explicit profile is `reference-core-single-block-borrow-trace-v1`:

- Primitive `hepta.hia.program.v6`; one function and one straight-line block.
- Scalar parameters and returns; normal `ret`.
- Locally allocated buffers with read or mutable loans, including nested
  reborrowing and multiple simultaneous loans.
- At most 64 instructions and 16 capability declarations.
- `const`, `int.add.wrap`, `int.sub.wrap`, `buffer.new`,
  `borrow.read`, `borrow.mut`, `loan.end`, `owner.drop`,
  `buffer.load`, `buffer.store`, and `buffer.len`.

Every instruction is retained in the trace. A supported scalar operation has an
explicit unchanged resource state; its arithmetic meaning is outside this proof.
Unsupported operations, resource transitions, calls, loops, CFG edges, chains,
external/resource-bearing interfaces and selected native helpers are refused.
The qualifier does not switch a selected native installation to a reference
implementation.

## Actual implementation connection

`tools/hia_capability_trace.py` first calls the production
`hepta.hia_program.verify_program` on the original bytes. Only accepted,
canonical primitive Core enters the selected trace profile. It then constructs
the real production `_BlockCheck`, calls its `instruction` method for every
retained instruction, records all capability fields, and calls its `finish`
method. Neither capability transitions nor acceptance are supplied by a second
Python checker.

An injective numeric name map preserves capability identity, root identity and
parent links. The complete before/after records are retained, including kind,
external and origin fields. The renderer independently re-captures the original
Core and requires the supplied trace to match exactly before producing Lean.

The generated proof uses the existing reviewed model's `Step` constructors,
including their pre-state permission and ancestry premises. It does not assume
that an after-state is safe. The kernel checks allocation freshness, permission
and ancestry guards for each borrow, access to childless views, and local
loan/owner discharge. No instruction can be omitted merely because the model
does not support it.

The three final theorems state:

| Theorem | Exact claim |
| --- | --- |
| `actual_prefix_safe` | Every observed capability state is closed, has unique names, and satisfies the model's compatibility relation. |
| `actual_access_exclusive` | Two distinct simultaneously accessible views with the same root cannot include a mutable view. |
| `actual_all_local_resources_discharged` | The recorded normal-return capability state is empty. |

The first two theorems use the existing model's preservation and exclusion
theorems applied to the concrete generated traces.

## Retained positive programs

| Program | Instructions | Combination exercised |
| --- | ---: | --- |
| `shared_siblings.core.json` | 11 | Two read loans from one owner, accesses through both, loan termination and owner drop. |
| `nested_reborrow.core.json` | 21 | Three nested mutable loans, two simultaneous read children, transitive ancestry, and restored mutable access after each child is ended. |
| `parallel_roots.core.json` | 13 | Mutable loans to two distinct owners, accesses and complete independent resource discharge. |

The Python tests also execute these normal programs through the actual Core
interpreter. Each returns 7 with zero live owners, local loans and bytes. These
are finite execution observations, kept separate from the static Lean claim.
The tests exercise accepted operations outside this profile and require explicit
refusal rather than an incomplete trace.

## Reproduction and evidence

From an exact clean checkout, with the repository's pinned proof checker
installed:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_capability_trace
python -B tools/qualify_hia_capability_trace.py \
  --expected-head "$(git rev-parse HEAD)" \
  --lean /absolute/path/to/lean-4.19.0-linux/bin/lean \
  --output-directory /absolute/path/to/new-borrow-evidence
```

An explicit `--core /absolute/path/to/program.core.json` can be repeated for up
to sixteen selected source programs. The output directory must be new.
The ordinary formal workflow runs the tests and qualifier using its existing
pinned Lean installation and retains the evidence on success or failure.

Evidence binds:

- Original input bytes and canonical accepted Core.
- Every actual instruction and capability state, together with the numeric name map.
- The complete reviewed Core-admission source inventory and the exporter,
  qualifier and formal sources.
- The raw expected Git HEAD/tree and verified tracked file inventory.
- The generated Lean input, pinned Lean executable, retained Lean support-file
  identities, process exit status, stdout/stderr and exact theorem axiom lists.

The three model files are admitted only at their explicitly reviewed Git blob
identities. No caller-provided Lean text is evaluated. The axiom check permits
only the existing standard Lean dependencies `propext`, `Quot.sound` and
`Classical.choice`; missing theorems, unexpected axioms, a placeholder or any
kernel failure prevents a passing receipt.

## What remains outside this result

This is proof-producing replay of **particular observed checker states**.
The Python implementation and exporter have not been universally proved to
implement the Lean relation. Source hashes and a fresh trusted Python process
bind the observation; they do not establish correctness of arbitrary Python,
import machinery or a hostile host.

The capability model does not establish allocation success, bounds,
initialization, concrete heap contents, runtime trap behavior, native code
refinement, ABI behavior, concurrency or side-channel properties. Runtime
execution semantics and static checker state are different subjects.
Calls, loops, resource-bearing interfaces and CFG transfers require their own
implementation-correspondence profiles and composed proof obligations.
A serialized report never authorizes execution, installation or adoption.
