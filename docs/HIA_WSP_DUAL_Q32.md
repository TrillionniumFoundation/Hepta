# Dual-borrow Q32 supplied-ELF proof path

The new proof path models an explicit `readbuf, mutbuf -> u32` primitive-v9 function over one shared caller byte array. It supports the unsigned checked multiplication and checked right shifts used by the proposed single-step NDU kernel. It preserves the existing scalar admission rules.

## Source structure

| Module | Responsibility |
| --- | --- |
| `hia_safe_core_dual_memory.py` | Ordered extent/null/wrap/alias guards; exact one-range access containment; byte-array effects and stack-separation premises |
| `hia_safe_core_dual_arithmetic.py` | Unsigned 128-bit product, checked 64-bit multiplication, checked shifts, masked CL shifts and architecturally undefined ZF |
| `hia_safe_core_x64.py` | Explicit optional `dual_q32_forms=True` decoding; the default instruction domain remains closed |
| `hia_safe_core_dual_source.py` | A separate bounded primitive-Core profile with two loans and path-preserving abort effects |
| `hia_safe_core_dual_x64.py` | Foreign-memory bridge and the full five-obligation inventory |
| `hia_safe_core_dual_validation.py` | Independent validation of supplied object/final ELF bytes with checker, solver and query identities |

The exact profile bounds are one function, two borrowed ranges, four ABI words, extent 88, 24 Core blocks and 256 operations. It excludes loops and recursion. The checker treats alias rejection as observable wrapper behavior over raw arguments, rather than assuming non-overlap before checking the wrapper.

The supplied-ELF validator does not invoke the producer or re-emit code. Each validation uses one original deadline, at most 60 seconds, across Core/ELF preparation, solver queries, retained witnesses and final identity checks. External serialization and the Agent context deadline are separate. A new checker identity cannot reuse an old proof receipt.

## Actual verification

The four test suites were run in an isolated checkout of `17a779bd834e64f50acdef296e2813e9d23daea1`, using Python 3.14.4 and the repository-pinned `z3-solver==4.15.4.0` (Z3 reports 4.15.4). All tested source files retained their exact bytes.

| Suite | Actual tests | Observed unittest time |
| --- | ---: | ---: |
| dual memory | 12 passed | 0.063 s |
| dual arithmetic | 11 passed | 0.169 s |
| dual source bridge | 12 passed | 0.143 s |
| supplied-ELF validation | 10 passed | 3.681 s |

The first three suites contain 50, 41 and 20 solver calls after their fixed loops expand; these are source-derived counts. The supplied-ELF suite retained **37 actual query/result pairs**. It made **13 validation calls**: nine entered SMT and four were structural rejections (one cyclic image and three mutable/malformed-input controls).

Three compiled fixtures (copy, checked multiplication and variable checked shift) passed all five ordered obligations:

1. Nonvacuous caller contract: SAT.
2. Machine memory bounds: UNSAT for a violating access.
3. SysV stack/register preservation: UNSAT for a violation.
4. Complete terminal coverage: UNSAT for an uncovered input.
5. Core/final-image return, abort and caller-byte refinement: UNSAT for a mismatch.

Six paired object/final-byte mutations produced retained SAT counterexamples: a read-only store, callee-saved register corruption, a wrong return, an omitted alias guard, unsigned MUL replaced by NOT, and deletion of a variable-count shift guard. Removing a redundant fixed 32/63 shift guard is not asserted to be inequivalent.

The engineering run retained 127 files (1,166,828 bytes), including nine validation reports, 37 SMT payloads and their result records. The complete archive adds its manifest and contains 128 members. The archive SHA-256 is `5e5f8536d5fc3899bf8923ed5828a0e2eb2ad9fab4da5b007e9d6455cba9b8da`.

The artifact producer/linker was used only to construct test inputs. No generated function was loaded or invoked. These tests do not establish a fixed NDU-kernel proof, native execution authority or a model-quality improvement.

## Integration boundary

The raw receipt uses `hepta.hia.dual-borrow-q32-machine-validation.v1` and profile `hia.safe-core.unsigned-acyclic-dual-borrow-q32.supplied-elf.x86_64.v1`. A separately admitted Agent consumer must bind the original retained Core, object, final image, checker, solver and SMT payloads before any required lowering-refinement claim can be satisfied.

No new Agent profile or owner is registered by these four stages. The existing installed scalar owner retains its original schema behavior. The fixed NDU step, complete recursive utility, real weight edits and end-to-end quality require their own validation.

## Reproduction

Install the existing optional verification dependency in an isolated environment, then run the relevant suite:

```text
python -B -m unittest tests.test_hia_safe_core_dual_memory -v
python -B -m unittest tests.test_hia_safe_core_dual_arithmetic -v
python -B -m unittest tests.test_hia_safe_core_dual_source -v
python -B -m unittest tests.test_hia_safe_core_dual_validation -v
```

To retain the supplied-ELF suite's complete evidence, set `HIA_DUAL_Q32_EVIDENCE` to a fresh directory whose parent exists. Missing prerequisites, unknown solver results and timeouts fail; a skipped test is not counted as a successful proof.

The complete proof queries and observed reports are retained with the WSP research evidence in the organization's research repository. They preserve positive and negative cases together.

## Agent consumer and fixed NDU follow-up

The explicit Agent integration is documented in [HIA_SAFE_CORE_DUAL_Q32_AGENT_V1.md](HIA_SAFE_CORE_DUAL_Q32_AGENT_V1.md). Its corrected 12-method suite and the existing historical contract check passed; the regenerated wire report contains 366 checks. The earlier test-layer failure is retained separately.

The unchanged recursive NDU n=1 artifact reached the existing 4096 machine-path bound in its one 60000 ms raw proof attempt. Its original Core/object/final bytes and rejection are retained. The five raw obligations for that artifact and its new owner are still open.
