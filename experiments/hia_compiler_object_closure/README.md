# Private complete compiler object execution fixture

This experiment connects one complete compiler object emitted through the original ordinary M0 Worker to an explicit owned execution fixture. It does not alter the object-only Worker, MCP tools, public export verifier, native slots or adoption policy.

The complete compiler retains 126 functions, 1,520 blocks and 8,057 operations. Its resource-taking compiler entry is internal. The original eight public scalar wrappers remain present: f32, f66, f67, f92, f96, f97, f98 and f99. An explicit public export of f0 must still be rejected.

## Inputs and authority

Run the existing cold qualification, M0 module builder and ordinary M0 Worker qualification at the exact clean source commit containing this experiment. Their budgets, complete subjects, controls and original reports are unchanged. The fixed original observer requires all 15 named checks, 49 ordered Worker owners and 47 logged tool request/result pairs. Each logged pair is compared with the original Worker stdin/stdout, including the complete compiler import, admission, emission, replay and resource-export refusal. In-memory truncations of the actual report are rejected before native entry. The fixture takes the operator-pinned M0 manifest and full original Worker report. It checks their source identity, actual owner receipts, stdin/stdout digests, complete compiler producer receipt, encoding result and original resource-export refusal.

A fixed HIA packer copies every byte of the original object's text, including the eight scalar wrapper suffixes. It prepends the existing 78-byte classic selfhost ABI wrapper. The observer independently requires that every complete compiler function body equals the fresh qualified classic compiler body. There is no linker, imported symbol, supplied pointer, configurable entry offset or public loader API.

The operator pin is a byte-selection constraint, not a correctness proof. Python still owns source and receipt admission, process isolation, allocations, physical custody and publication. The HIA packer validates its bounded ELF geometry and performs the actual copy.

## Fixed experiment

| Stage | Actual native calls | Product admitted after cleanup |
| --- | ---: | --- |
| Compile the HIA packer | 1 | Packer image |
| Pack the complete object and four refusal controls | 5 | Whole object text plus classic entry |
| Compile the complete object, then deliberate SIGTERM | 1 | None |
| Execute the object compiler against six paired cases | 12 | Complete ELF object and flat compiler |
| Pack that actual candidate object output | 1 | Second object-derived compiler |
| Execute the second object compiler against four paired cases | 8 | Complete ELF object and flat compiler |
| Execute that actual flat successor against three paired cases | 6 | Complete flat compiler |

The total is 34 native calls: 14 trusted reference compiler calls, six HIA packer calls, 11 object-derived complete compiler calls (including the call whose owner is deliberately interrupted), and three actual flat successor compiler calls. These counts include malformed input, short buffers and recovery; they are not 34 successful self-compilations.

Each child retains wall 20 seconds, CPU 10 seconds, 256 MiB address space, 8 MiB stack and cleanup 3 seconds. The complete controller retains wall 180 seconds and cleanup 3 seconds. Every call owns separate bounded source, output and workspace allocations. Original redzones, complete output and workspace bytes, immutable RX bytes and full-width result checks remain in force. Candidate products are published only from the actual output prefix after complete owner cleanup and ECHILD reconciliation. Reference products are never substituted as candidate products.

The four packer negative controls cover malformed ELF identity, an oversized text extent, a nonempty relocation section and insufficient output. They must preserve the full output and workspace preimages. Compiler pairs cover the complete object and flat inputs, malformed input, zero output/workspace, and fresh recovery. The interrupted output is not admitted. Recovery is compared with its complete original backing bytes.

## Run

Use an isolated Python without ambient HIA or HEPTA selectors:

```sh
python3 -I -S -B experiments/hia_compiler_object_closure/run.py \
  --expected-head FULL_COMMIT \
  --module-manifest /absolute/m0/installation-files/module-manifest.json \
  --module-manifest-sha256 FULL_SHA256 \
  --worker-report /absolute/original-m0-worker/report.json \
  --worker-report-sha256 FULL_SHA256 \
  --output /absolute/fresh-object-closure
```

The output is external to the source checkout. All input paths, source and installation identities, requests, original owner receipts, backing files, admissions and counts are retained. A failed or interrupted stage remains HOLD, and its files do not become an eligible compiler.

The original Worker report continues to state zero generated-object executions. A successful separate fixture supplies new execution evidence; it does not rewrite that report, qualify arbitrary user objects, prove all-input machine refinement, make the full runtime self-hosted or activate production.

## Explicit private Worker compiler installation

The opt-in `complete-object-regenerated-v9-object-development-v1` profile consumes
a fresh whole 34-call closure and its original 49 Worker owners. Admission reads
all seven original stages, their retained output/workspace backings, the complete
126-function object, and the source-bound interruption/recovery observations. It
never reruns the fixture or republishes a retained product during selection.

`build_worker_installation.py` runs three native calls under the existing
20-second/10-CPU-second/256-MiB owner: the actual object-derived compiler rebuilds
the JSON frontend and HIA CLI packer, then that packer emits the complete ELF
containing the same object-derived compiler image. The parent reconciles every
byte after ECHILD. A controlled `--interrupt-after-native` run retains evidence
and publishes no installation; fresh recovery uses a distinct output directory.
The controller first writes a closed set of prepared files without a manifest.
Only its parent may publish, after the original 180-second controller and
3-second cleanup report completion and ECHILD. Selection binds that completed
owner, its unchanged report, and the original prepared files. Both owners also
bind their retained supervisor request, exact command/cwd/environment/output
paths, caller PID, current owner implementation SHA256 and original deadline.
The native caller must be the completed controller's qualification process; a
self-consistent receipt for another operation is refused. A separate
`--interrupt-controller-after-prepare` control retains all three completed
native calls but returns HOLD and publishes no manifest. The complete manifest
is installed last, with directory/inode checks and fsync; failure withdraws only
its own publication marker.

```sh
python3 -I -S -B experiments/hia_compiler_object_closure/build_worker_installation.py \
  --expected-head FULL_COMMIT \
  --module-manifest /absolute/m0/installation-files/module-manifest.json \
  --module-manifest-sha256 FULL_SHA256 \
  --closure-root /absolute/fresh-object-closure \
  --closure-result-sha256 RESULT_SHA256 \
  --worker-report /absolute/original-m0-worker/report.json \
  --worker-report-sha256 FULL_SHA256 \
  --output /absolute/new-object-worker-installation

python3 -I -B experiments/hia_compiler_object_closure/run_object_worker_qualification.py \
  --manifest /absolute/new-object-worker-installation/installation-files/object-compiler-manifest.json \
  --manifest-sha256 FULL_SHA256 \
  --output /absolute/new-object-worker-observation
```

Use distinct output directories for both interruption controls and the fresh
successful installation. The common v9 Rust MCP observer accepts the same
explicit profile and manifest pins; it retains the original subjects, refusal
requests, restart/replay, SSH policy and context budgets.

The separate `run_object_worker_qualification.py` uses the ordinary Worker entry
for every request, retaining the original word64 and full 126-function subjects,
encoding re-emission, replay, unknown-profile and public resource-export refusals.
It binds the actual sealed compiler executable to the new lineage in emitted
receipts. Its 45-second request owners and 600000/10000-ms context budgets are
unchanged. A local Worker PASS is not a Rust MCP result.

This private selector accepts primitive Core v8/v9 and emits scalar-export ELF
objects only. It does not enable public f0/resource exports, arbitrary object
loading, generated-target execution, shared output, evaluation or adoption. The
default and five earlier module profiles retain their previous selectors. The
manifest cold digest is null: inherited source and construction receipts do not
become an independent cold proof of the delivered ELF.
