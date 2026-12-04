# First frozen-source CI and original ordinary-gate failure

This evidence-only child retains the complete first source CI for candidate commit `1653b57c808afc73c4f641a6aa2d3f9031dde049`, tree `538ecdab9c33563e9d3916a80739d9a94b77de78`. It changes no author, product, test, workflow, source pin or budget.

## Actual finite source result

GitHub run [47353696063](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47353696063), job `145112496743`, attempt 1 completed successfully. Its original source-control step reported **23 tests passed, 0 failures, 0 errors, 0 skips**. The unittest interval was 35.357 seconds; the runner's larger observed interval, which includes complete source readback and bookkeeping, was **36.866352937 seconds**. The 120-second wall / 3-second cleanup, 120 CPU-second and 512 MiB address-space limits were unchanged.

The original report contains **334 Core reference VM calls**, **5,944 complete before/after source hashes**, and **100 loaded repository-source records**. The before/after inventories are exactly equal, and all 25 candidate source/test pins match the frozen manifest. No prohibited operation was attempted. The controls interpreted checked HIA and compared x86 bytes as data; no target native image, provider, model or private heldout task ran.

The report is [CONTROL.json](CONTROL.json): 1,849,914 bytes, SHA256 `d66391b31f09702cc5e68d4863b9f750c062bf42311715b299223a8480aada8a`, Git blob `0607bb80ad70b3417ada57c7155bb9a614eda406`. The complete original job log is [ORIGINAL-JOB.log](ORIGINAL-JOB.log). The actual job/run/artifact API responses are retained as unmodified text bodies in [ORIGINAL-API.json](ORIGINAL-API.json).

Artifact `15852655039` is **608,742 bytes**, SHA256 `44382900e2d87676af5ce33d1acee372db71caa07040c74c25445cb639234af4`. Its complete six-member archive was downloaded once, every member was fully decompressed and CRC/size/SHA checked, and its report and streams were cross-checked. [ORIGINAL-ZIP.base64.json](ORIGINAL-ZIP.base64.json) retains those exact ZIP bytes. The binary Git blob was created as `03ea4707e86aff311294868a03fe23ac46949bdc`; the Git text reader refused binary UTF-8, so full durable readback was performed on the exact base64 wrapper instead. No successful binary-text read is claimed. [READBACK.json](READBACK.json) records the actual archive/member and candidate-pin comparison.

This new original CI episode **does not resume, repair or replace local session 7341**. That earlier session remains UNKNOWN with no recovered terminal or complete original output. The earlier failed 22-test development run and all retained authoring failures remain under their original identities.

## Ordinary verified workflow still failed

The independently triggered ordinary verified workflow, run [47353695604](https://github.com/TrillionniumFoundation/Hepta/actions/runs/47353695604), job `145112495566`, attempt 1, failed in **Check source identity**.

Its exact candidate checkout, tree and clean-worktree checks passed. The complete original 303-byte `verified-source-identity.json` is retained inside [VERIFIED-ORIGINAL-ZIP.base64.json](VERIFIED-ORIGINAL-ZIP.base64.json), along with all 355 original ZIP bytes from artifact `15852385406` (SHA256 `1239d9038c10c96e2b71d1dddf9d5b2831b7300e7ffff0370571a5973d752770`).

The subsequent existing command `python -B tools/generate_hia_selfhost_contract.py --check` raised:

```text
ValueError: release source contract differs from the current source closure
```

[VERIFIED-ORIGINAL-JOB.log](VERIFIED-ORIGINAL-JOB.log) retains the complete traceback and original log; [VERIFIED-ORIGINAL-API.json](VERIFIED-ORIGINAL-API.json) retains the full observed run/job/artifact response bodies.

The inherited contract has the **native** source domain. The original generator explicitly refuses to overwrite such a contract with the hosted author. Updating these product sources therefore requires the original native inventory/contract producer and normal source derivation. This evidence child neither patches the gate nor rewrites an identity JSON from a guessed expected hash.

The dedicated source-control pass does not supersede this ordinary failure. No actual selected native producer/linker/proof receipt, new installed package or whole qualification is granted. Complete economic cost remains null; the source control interval excludes its own final serialization/process exit and the rest of the CI job.

## Publication continuity

[SOURCE-PUBLICATION.json](SOURCE-PUBLICATION.json) retains the earlier complete source publication/readback observation, including its then-current in-progress CI statuses. It is historical evidence and is not edited to insert the later outcome. All source bytes remain bound to the original `1653b57` candidate. Any later identity repair must produce a separately frozen candidate and preserve this failure.
