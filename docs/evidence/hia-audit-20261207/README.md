# HIA audit observations — 2026-12-07

This is an in-progress evidence checkpoint for implementation `809b04af236c87807db6ed648e3c0b0d21baadfe`, tree `d9df7b99f9f0a742fd903debca0611012192cd64`. The audit document and this archive are added on a separate documentation branch. They do not change the executed implementation or restamp historical qualifications.

## Contents and scope

- `execution-summary.json`: a whitelist projection of the original local cold replay and matching-cold JSON-wire caller reports, 539 source controls, exact generator checks and current Lean execution.
- `cold-replay.*` and `json-wire-callers.*`: complete local outer reports/stdout/stderr; the cold report binds its separate inner qualification by hash.
- `independent-host-progress.json`: a separate observation of the same implementation on a usable Linux host. Its entire native workflow is still running. Private raw process records, host paths and job identities are retained separately and are not published here.
- `verifier/`: the completed 94-test verifier and 7-test safety regression execution, including actual kernel seal controls, source identity and prior environment refusal.
- `formal/`: original selected-Core/register-safety/initialization-prefix qualification inputs and outputs, six rejected mutations, exact current capability modules, their freshly compiled outputs, all 85 capability theorem dependencies and the 5 NDU theorem dependencies. This does not rerun the historical 1,100-witness capability campaign or prove production checker correspondence.
- `runtime-independent-*.json`: independent standard-library checks of exact source relations and preimages, not a claim of complete runtime/native replacement.
- `performance-readback.json` and `recheck_public_perf.py`: independent arithmetic verification of the published performance samples, not new timing samples or independently observed target ISA.
- `live-cold-metrics.json`, `live-original-jobs-summary.json`, `launch-failure-replay-summary.json`: failed cold-agent discovery and bounded recovery/replay observations. Original unknown requests remain unknown.

The archive contains the complete listed public records. `MANIFEST.json` records bytes and SHA256. The repository publishes the document, this README, the execution summary, the manifest and `observations.tar.gz`; extract the archive to inspect individual files. Public summaries are observations, never production authority.

## Reproduction

Check out the exact implementation commit above. Use the original `.github/workflows/hia-core.yml` run bodies, in their original order and budgets. The source-controls and generator invocations are also retained here. Install the pinned optional Lean with `tools/bootstrap_verification.py --lean-only --directory <fresh-tools-dir>` and run the three commands in `formal/README.md` of that source checkout; use fresh output directories. `formal/process-results.json` retains the exact actual invocations used in this audit. The capability modules are compiled in dependency order, then `CapabilityAxiomInventory.lean` prints the complete named theorem inventory.

A pass on an admitted environment does not delete a prior environment refusal. A fixed-point self-bootstrap does not establish whole-language semantics, all targets, absolute safety, universal performance superiority, current production activation, or complete native runtime replacement.
