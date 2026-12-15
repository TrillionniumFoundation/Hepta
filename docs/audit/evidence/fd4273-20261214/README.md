# Original evidence for the December 14 architecture audit

This directory accompanies the [architecture report](../../HIA_ARCHITECTURE_AUDIT_20261214_FD4273_ZH.md)
and [result ledger](../../HIA_ARCHITECTURE_AUDIT_20261214_FD4273_RESULTS.json).
Each observation retains its original source, environment and scope. Later
success does not replace a failed or incomplete original observation.

| Material | Subject and scope |
| --- | --- |
| `baseline-bootstrap.tar.xz` | Original 167e21a positive B1/B2/B3 and modified-source chains, images, receipts and source identity; 47 files. Not full cold qualification. |
| `baseline-verification.tar.xz` | Original 167e21a Lean/Z3 and selected artifact validation evidence, including its manifest; 306 files. The manifest checks 305 non-self members. |
| `baseline-archive-manifest.json` | Archive SHA-256, lengths and byte-for-byte member verification. |
| `verification-summary.json` | Exact commands, versions, counts, source scopes, original paths and hashes; also records separate independent static code review. |
| `cold-initial-summary.json` | First f9d7009 local full cold: original 180+3 budget, timeout, complete cleanup, unchanged sources. |
| `cold-prepared-summary.json` | Separate f9d7009 local cold after unchanged stdlib preparation and a different evidence filesystem: timeout, complete cleanup, unchanged sources. |
| `cold-environment-comparison.json` | Per-stage and loader observations; not a controlled whole-run causal speedup. |
| `cold-*-archive-receipt.json` | Complete large original archives were retained separately for the owner. Sizes, hashes and full inventory checks are recorded here; summaries do not replace original bytes. |
| `runtime-70ff-original-phase-analysis.json` | Read-only analysis of original Runtime run49418260662, using Hepta dafd797f rather than 167e21a or f9d7009. No archived program was executed. |
| `exact-pair-workflow-review.md`, `exact-pair-workflow-validation.json` | Pre-publication review of the independent f9d7009 / 70ff592 pairing workflow. Static review is separate from its actual run. |
| `fresh-agent-f9d7009.tar.xz` | Original exploratory public-CLI session, assembly and four target objects, commands and failures. No machine-code execution or shared linking. |
| `fresh-agent-summary.json`, `fresh-agent-archive-manifest.json` | Twelve CLI calls and retained scope deviation: an extra public methodology document was read. Not a strict blinded-input trial or general learning proof. |
| `local-const-analysis.tar.xz`, `local-const-capacity.json` | Read-only Core and independent text scans. Both compilers already share identical same-block integer constants; no new candidate or capacity improvement was invented. |
| `newpair-qualification-summary.json`, `newpair-qualification-summary.md` | Original run49455054684 passed all eight stages for Hf9/R70ff with orchestration162; bounded qualification, no deployment. |
| `newpair-artifact-verification.json` | Original archive digest, exact three identities, actual native MCP/SSH lifecycle and original Typed compile-only artifacts. |
| `pair-49455054684-cold-language-readback.json` | Independent original cold, 38-phase, source-export and six-generation chain verification; language evidence retains its own counts. No archived code was executed. |
| `newpair-source-export-github-binding.json` | All 1,143 original exported source files matched the exact Hf9 GitHub tree and manifest; no source drift. |
| `newpair-cold-report.original.json`, `newpair-stage-outcomes.original.json`, `newpair-terminal-github-observation.json` | Compact original cold/stage records and the terminal GitHub observation, preserved separately from analysis summaries. |
| `original-core-ci-summary.json` | Both original f9 push/PR Core runs completed successfully on attempt 1; exact checkouts, tree, every step outcome, CLI counts, original artifact metadata and raw-log hashes. |
| `original-core-ci-records.tar.xz`, `original-core-ci-records-manifest.json` | Four complete original job logs, two final API snapshots, summary and file inventory; all eight retained member bytes rechecked. This archive does not contain the two approximately 1 GB native artifact ZIPs. |

The small archives were reopened and every file's content checked against its
original before publication. Original execution paths and monotonic timestamps
remain in the raw records; archiving is not another test execution.

Lean theorem counts, unittest counts, ARM object reports and historical artifact
checks have different denominators and must not be added into a purported
whole-repository proof count. Object production, object proof, final-image proof,
actual loading, target execution and release qualification remain separate facts.

GitHub runs linked in the result ledger supply corresponding original CI status
and artifacts. Local failures remain failures when a separately identified
GitHub-hosted run passes.
