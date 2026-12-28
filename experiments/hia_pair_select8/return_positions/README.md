# Proving scalar returns by result position

[The connected Worker](../live_mcp/README.md) answered unknown for
`select(x != y, x, y)` versus `x`. The previous checker in this
research tree independently reproduced that answer. Both first
removed pure instructions and compared the names in the remaining
return terminators. They stopped before constructing a solver query.
The connected installation and this tree have distinct source identities.

The [change](../../../hepta/hia_optimization.py) applies only to two
admitted primitive scalar programs of the same v8 or v9 schema. In
the structural comparison only the local names of return operands
are abstracted. Arity, argument names, order of result types, blocks,
branches, jump arguments, calls, traps and signatures still match.
Calls still share symbolic results only after proof of equal operands.
Legacy and resource-bearing programs keep the old comparison.

For each terminal segment the checker pairs operands by position.
It requires both local values to exist with the declared result type.
Each side is evaluated in its own symbolic environment. The mismatch
formula includes unequal first traps or, when both sides return normally,
any different returned value. Merely ignoring the return names in the
skeleton would have missed `ret(x)` versus `ret(y)`. Different names
are recorded in `observed` and `candidate_observed` on the obligation.

## Checks and replay

Two separate processes with CPython 3.12.3 and Z3 4.15.4 generated
the same [result](results.json). For each version the oracle is the
[14-program order partition](../order_classes/README.md). All 50 equal
ordered pairs yielded verified and 146 unequal ones yielded rejected
with a satisfiable distinguishing query. Each matrix has 50 cases with
different return names. The query inventory digest covers the status
and SMT2 hash of every ordered pair. The two matrices have equal formula
digests because they have the same scalar expressions. They are
separate program admissions.

Twenty-two additional controls include repeated, swapped and mixed
returns, unit, boolean and signed values, aliasing a call output, an
incorrect callee, reordered call arguments, reachable dead-code traps,
first-trap order, resource profiles, legacy behavior, profile mismatches,
timeouts and budget exhaustion. The original attempted exported resource
fixture was invalid. The retained control uses a private v8 resource
function that passes Core admission.

```sh
set -eu
d=experiments/hia_pair_select8/return_positions
python3 -I -B "$d/check_returns.py" | cmp - "$d/results.json"
python3 -B -m unittest \
  tests.test_hia_optimization.OptimizationPolicyAdmissionTests \
  tests.test_hia_optimization.OptimizationVerificationTests \
  tests.test_hia_optimization_scalar_cfg.ModernScalarOptimizationTests \
  tests.test_hia_optimization_v89.OptimizationResourceSourceTests \
  tests.test_hia_optimization_v89.V89OptimizationTests \
  tests.test_hia_optimization_source_inventory.OptimizationSourceInventoryTests
```

All 49 tests in the six existing classes passed without skips in a
separate temporary checkout of their source dependencies. The source
inventory of the tested checker was
`8c10912f6cc09739046652b54d115c50842aab162e472ddeb67c6b24cbdd4933`.
The support contract changes one file digest. The expected new default
Worker identity computed from its 516 source and asset entries is
`faf3af5a26d60784362c08640606f24e68704ee39e54b81fbcb3a093f5a3f4f3`.
This is a source calculation. The checks here do not establish an
installation, full cold qualification, Rust provider consumption or
machine-code refinement. Keep old installation receipts with their
original source pair.

## Pinned Worker acceptance

Two fresh source-layout runs at the d69bb17 installation identity produced
the same [summary](worker.json). Each used a clean private state directory,
a separate process to obtain the installation manifest, and 27 one-request
Worker processes. The existing PinnedWorker adapter checks the Worker envelope,
request and installation. ToolClient validates both schemas. The driver checks
the service request ID and verifies every artifact page through Session.
The published summary omits ephemeral paths, receipt identifiers and times.

The temporary root had the 516 verified source and asset files plus the
matching pyproject.toml for source layout, ten support modules for the test
driver and the pinned online observation. The running Worker reported the
predicted identity. The observed program and candidate retained their Core
digests. Direct return of x was proved using the same distinguishing query
as the independent test, while direct return of y was refuted. The test
required a behavior proof in addition to admission and encoding. Supplying
only admission and encoding for the right candidate failed evaluation with
`E_HIA_CLAIM_REQUIRED`. With all three claims the evaluation completed.
The eight cases gave matching results on both VMs and both native paths.
Both shared artifacts were 13,720 bytes, so the size decision was unchanged.
No adoption, rollback, production endpoint or Rust transport was used.

On Linux x86-64 with the repository dependencies, jsonschema, pinned Z3,
GNU ld, libc development inputs and executable sealed memfd support, run
from a matching checkout. The script intentionally rejects a different
Worker identity. Compare the request sequence and claims as well as the
per-host sizes. The host linker can affect sizes.

```sh
python3 -I -B experiments/hia_pair_select8/return_positions/worker.py
```

These are separate executions of the Worker protocol. The earlier connected
MCP observations and their original installation identity remain historical.
The test grants no deployment authority or machine-refinement proof.

## Coverage correction at 8476a26

The original finite enumeration used the native single-result ABI to select
its inputs. In v8 and v9 a module can expose both an unchanged single-result
entry and a second entry that returns two swapped words. Counting only 256
inputs of the first entry produced and accepted an incorrect whole-program
proof. This affected the earlier installation. Reverify old finite results
with the corrected checker before relying on them.

The [fix](https://github.com/TrillionniumFoundation/Hepta/commit/8476a26e6890ff57d5525af0154adc89d94c57b6)
uses the Core export inventory, supports unit arguments, and requires a
per-entry count at consumption. The two-u8-input entry exceeds the finite
limit, so the complete pair goes to structural checking. The returned
permutation is refuted by an actual public input replayed in both VMs.
Abstract call results and unreachable loop states that cannot be confirmed
yield unknown. The proof consumer reconstructs observation order and names
from both programs and checks the complete report and query digests.

The [previous driver](https://github.com/TrillionniumFoundation/Hepta/blob/41176ad44c34bbbf8e59f9c8d19e46176e97d13e/experiments/hia_pair_select8/return_positions/worker.py)
goes with worker.json. The [8476a26 Worker driver](https://github.com/TrillionniumFoundation/Hepta/blob/e12b89b4d68dc9329f24d93d5bffef12dce3e58d/experiments/hia_pair_select8/return_positions/worker.py) produced [worker-coverage.json](worker-coverage.json) twice with the
same 27 requests and outcomes. The earlier 8-case comparison used only a
single u32 output and the solver path. Its measured result remains unchanged.
These runs used the direct Worker protocol on Linux, independently of the
Rust SSH transport. For tests run the following in a matching checkout.

```sh
python3 -B -m unittest tests.test_hia_optimization_scalar_agent
python3 -I -B experiments/hia_pair_select8/return_positions/worker.py
```

## Pair8 command build at 83d2284

The [new installation](worker-pair.json) uses the same catalog and backend
as the preceding coverage run. The Worker pin changed after adding the
pair8 build and recheck commands. The [83d2284 driver](https://github.com/TrillionniumFoundation/Hepta/blob/b8347d6cd6bffb768e93e4073341d243301156d7/experiments/hia_pair_select8/return_positions/worker.py) ran twice in a checkout
of 83d2284 with identical reports. Each run launched 27 Worker processes.
The new CLI commands have their own tests. This replay exercises ordinary
Worker behavior and does not select the specialized emitter through MCP.

## Bootstrap punctuation revision

The current driver pins the installation after updating the bootstrap
punctuation generator and exercising the actual shared seed in three
native frontend suites. Two runs reproduced [worker-lexer.json](worker-lexer.json).
Compared with the pair8 run only the driver and Worker pins changed.
All 27 tool results and the observed program, solver and candidate evidence
were unchanged.
