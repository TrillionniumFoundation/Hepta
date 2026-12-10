# Native compatibility DAG capacity repair

The actual ordinary release from commit `a2b18ab121ec3c955cb6bdbe87cf4f18d857b9f7`
(tree `a5ff5918a820c3bd50cc008bc6b912b3a4f2da37`) failed while compiling
`worker_install_v1_dag.hepta`. The retained native protocol 01 and 02 DAGs each
contained 1539 blocks, above the original compiler's 1536-block limit. Protocol
03 already applied the exact artifact-header compaction; the compatibility
protocols did not.

## Actual failure and scope

The independent ai395 run retained its evidence under
`/var/tmp/hia-compiler-closure-20261210-e732e96a36fb`.
The native export contained all 1924 admitted source files. The complete cold
run passed all 60 phases, 19 original/modified families, 479890 nodes, and the
original checks, with native elapsed time 83.179180224 seconds inside the
unchanged 180-second work budget. Post-bootstrap produced all nine tools.

The following ordinary release exited 74 after 708.061442577 seconds, inside
its original 1800-second budget. Its last native `hia-source-build sources`
child exited 18 with empty output. The outer driver retained the failure in
`native-chain-v1/qualification.json` and the complete execution trace in
`native-chain-v1/ordinary-release.exec.trace`. No installation or installed
rebuild was reached.

An ordered diagnostic of the actual release's unique `sources` inputs compiled
the first 688 inputs successfully. Input 689, at node 117 of the
`worker_compat` DAG, reproduced the failure in 0.061 seconds. Its protocol 02
counterpart has the same capacity defect. Both files are also unchanged in
commit `0a598951989a468b44848a0ac87f049488045e26`.

## Exact change

The existing `compact_artifact_header()` transformation now applies to every
retained Worker protocol. Each guard reads only fixed, valid offsets in its
already required 4 MiB workspace. The transformation names those total,
read-only field reads before that guard's comparisons. It retains the eight
guards, every comparison and return, their order, the complete remaining
program, and each protocol's own constants. The uncompacted author remains
explicitly available to the equivalence and failure controls.

| Complete compatibility DAG | Before | After | Original limit |
| --- | ---: | ---: | ---: |
| Functions | 81 | 81 | 128 |
| Blocks | 1539 | 1503 | 1536 |
| Instructions | 7507 | 7518 | 8192 |
| Source bytes | 445330 | 443263 | 1048576 |
| Native image bytes | Rejected | 640837 | 1048576 |

The source SHA-256 values are:

| Protocol | Original source | Repaired source |
| --- | --- | --- |
| 01 | `1886f9e639236ac44a03cf900a7cd514841cc36dde1f5f8ce85787e79f8b143b` | `f6298c5fd53fb2d868544b806076c02e58dc91bc5686c2628ebc653b9a6fef54` |
| 02 | `bb68509867f1f73fb9cbcdb47003a5bce78451c118f1759f826064350bf1ae72` | `81d48f180059993b9b1594a9cad997e29c76553554121cfabf2733c8930bcb57` |

The protocol 03 DAG remains byte-identical, SHA-256
`4b03245c98bfbe89f9f3c2e764908ab07cc8a216b3200e616c93e57cff8439d0`.
The compatibility release recipe remains byte-identical at 72901 bytes,
SHA-256 `4e6731f01d2b4ed6aa1a334b46affc0bcd3abd36eaca75dba45673862cc9c292`.
All five compatibility products remain registered.

## Native evidence

`HIA_NATIVE_WORKER_COMPAT_CAPACITY_20261210.json` retains the component report.
The same source builder produced by the successful B cold/post-bootstrap run
(SHA-256 `a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb`)
rejected both original complete sources with exit 18, then compiled both
repaired complete sources with exit 0. It used the unchanged compiler, source,
output and per-compilation limits and an empty `PATH`.

The original header and both repaired headers were compiled and executed
against an independent field-layout specification. All 1483 cases passed:
every single-bit change in all 184 observed field bytes, the valid control,
and the ten size controls. All 4449 native calls matched the independent
result; complete request, answer and workspace buffers were unchanged.
The case-stream SHA-256 is
`a7fdbaf8aeb1b774017fc919b0a675df9ab2d9f7ad46901039e56faaffc1b634`.

Five source generation, exact inverse-transformation and complete-capacity
tests also passed. The inverse control reconstructs the original header AST
and retains the exact predecessor source pins; it does not compare the repair
with itself. The earlier alias qualifier likewise continues to compile the
explicit uncompacted header as its independent predecessor.

The diagnostic resumed at input 689 with the two repaired sources and compiled
all remaining 46 unique release `sources` inputs successfully. Together with
the first 688, all 734 unique inputs now have actual native compilation
evidence. This checks the identified source-capacity failure; the complete
release execution remains a separate successor gate.

Reproduce the native component gate with the supplied cold source builder:

```sh
python -I -B tools/qualify_hia_worker_compat_capacity.py \
  --source-builder /absolute/path/to/hia-source-build \
  --expected-source-builder-sha256 a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb \
  --output /new/private/component-evidence
```

## Binding and remaining qualification

The executable source domain changes at exactly the two compatibility DAG
paths. Their new pins must enter the successor's actual source capture,
contract, export, complete cold, ordinary release, installation, and installed
rebuild. The completed B cold remains evidence for B. This component repair
does not transfer B qualification to its successor and does not establish an
installed typed request or complete native delivery.
