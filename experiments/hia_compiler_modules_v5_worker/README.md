# Explicit repository-installed module compiler worker

The R5 worker accepts the administrator option
`--selfhost-module-profile module-built-classic-object-development-v1`
with an exact module manifest path and SHA-256. Selection is explicit,
repository-installed, Linux x86-64, Core v8, and object-only. It is a
**development** producer with `cold_report_sha256: null`. It does not replace
the ordinary compiler's cold build gate, enable shared delivery or execution,
select a default backend, or qualify the whole worker as self-hosted.

The existing selector still handles an omitted module option. Native helper,
ARM, Typed workspace, shared delivery, and execution selections cannot be
combined with the new module option. MCP tool arguments cannot select it.
The module image and bridge are checked against the same exact bytes retained
by R3; the new installation binds 58 current source files. The original
45-file module observation is retained as historical evidence. Its support
contract differs only by six explicit source-inventory entries; the contract
generator's remaining code and the declared compiler semantics must match.
The installed worker's ordinary source identity additionally binds its actual
Python and catalog bytes.

## Actual R5 observations

The current base was `21328c9acefd6edc105cf92106026b15758ca11c`: all 3,491
base Git blobs were checked, then the 25 existing v5 experimental files and
the frozen R3/R4 files were included. The catalog remained
`96718468897a64b9518bb886ce846f23319c9f446d4f87f97e67d57607abe771`.

A fresh source-bound installation completed 16 native calls under the original
20-second owner, 10-second CPU, and three-second cleanup bounds. The parent
checked physical owned storage after ECHILD. Eight administrator-selection
controls passed without executing a native artifact.

A separate tool-only observer started the actual standard
`hepta.hia_agent_worker` in 20 separate owned processes. Ten checks passed:
the worker issued and consumed the new profiles, admitted the Core, emitted
an object, completed an encoding re-emission, and returned the original receipt
from another worker for the same request. Shared output, a public argument
attempting to choose the administrator profile, and an unissued backend profile
were rejected. Both native compiler receipts bind the module-built sealed
executable. The generated object was not invoked in R5.

This local worker observation **does not exercise Rust MCP or SSH**. Those
transport observations are a separate pending stage. The encoding check is
same-implementation re-emission equality and does not establish independent
Core-to-machine refinement.

| R5 identity | SHA-256 |
| --- | --- |
| Module installation manifest | `331149a37956dec72845f17193c763d1d2a0fdc93444959e6c8b51922036f79c` |
| Actual worker | `a960f85c06d0f28a48bd9e285203ae1311c9226039f7cd6e73da881dbfaedb81` |
| Selected backend | `6bfd777ac9defaec155afc81d5066c50b324fedb0bfc02d318a1922f1b21766f` |
| Original worker report | `df8832c9a8d77fe915fc5a0d6bd806d2f30c984f83233393fc1bcf01ee6ce770` |

The complete 16-call installation and source snapshot are in
[Hepta_Module_Worker_New_Source_Installation_R5_Checkpoint_20261217.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-ca436c108f608191a0b2e1ee7ae30bbe_8da960a3c0b48191a74898256d846263&account_id=personal):
160 members, 3,513,852 bytes, SHA-256
`64eb228597b855836890dea4c86febc03456005cf17fc361182fc4a063638d41`.

The 20 actual worker requests, outputs, owner records, closed service state,
current source snapshot and executed observer are in
[Hepta_Module_Installed_Worker_Actual_Tool_Path_R5_20261217.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-013e57e7e02c8191ae9c0e45bae98b36_8da960a3c0b48191a74898256d846263&account_id=personal):
293 members, 1,187,270 bytes, SHA-256
`bc9f5181834f72f1bcbe3878097a9d9074ec94a626cbf4665200edae82c34f1e`.
Copied archives retain bytes and observations; they do not restore the original
physical file identity or grant execution authority.

## Reproduce the bounded local worker path

The builder requires the exact original backend reproduction archive
(SHA-256 `d543527385a6eb7c66ef46402e6826d289157cebd528918933df6a2990337123`)
and its two exact archived historical contract copies. Use fresh private output
directories, preserve failures, and read the newly generated manifest digest.

```sh
python -B experiments/hia_compiler_modules_v5_worker/build_worker_installation.py \
  --archive /absolute/retained-backend-reproduction.zip \
  --historical /absolute/historical-contract-copies \
  --output /absolute/new-installation
python -B experiments/hia_compiler_modules_v5_worker/run_worker_qualification.py \
  --manifest /absolute/new-installation/installation/module-manifest.json \
  --manifest-sha256 <new-exact-digest> \
  --output /absolute/new-worker-observation
```

## R4 correction and actual-return control

R3's control named `actual_returned_build_identity_detached` mutated
`report['compiler_calls'][0]`, which `tracked_build` had populated with
`deepcopy(result)`. It tested a detached log copy. R3 source and results remain
unchanged; the separate returned-description control was valid.

R4's `check_returned_receipt.py` kept the direct return reference from
`producer.build`. Four nested identity/type mutations were each rejected;
the producer's description and internal canonical preimage stayed unchanged
after each mutation. The original receipt was restored and accepted. One
ordinary compiler process ran, no generated object was executed, and the
previous 258-input run was not repeated.

[Hepta_Module_Actual_Returned_Receipt_Control_R4_20261217.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-f167ffde280c8191a38b7db33f0a513e_8da960a3c0b48191a74898256d846263&account_id=personal)
retains the original report, object, executed source and correction record.
It has four members, 7,764 bytes, SHA-256
`e8d694413aeded61632e821482cb5fa89f045715d14d82a8169335d16dfa0eda`.
The independent reviewer checked 17 conditions on the original archive and
Git blobs without executing code. R4 evidence is not relabeled as R5 execution.
