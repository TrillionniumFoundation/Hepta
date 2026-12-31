# Current-source native MCP readmission and private discovery

These two explicit checkout tools admit one complete current-source MCP build. They keep the historical `readmit.py` and `discovery.py` fixed to their original product identities. The new tools do not turn an older build or a source test into a current native qualification.

## Source and product identities

`readmit_current.py` requires an explicit full product commit and tree, the original `build.json`, `manifest.json` and `products/package.json` SHA256 values, the three complete-case native report hashes and the three final ELF hashes. It checks raw Git objects, all tracked bytes and executable modes, original file identities, all 64 roles and all 62 complete source files. The original `CurrentG3` and `p.admit_package` checks remain mandatory.

The admitted product source may be an older, unchanged checkout. The qualifier may be a newer independent checkout. Their identities are recorded separately. Readmission captures its own source and `current_contract.py` before preflight; every later prepared-state check includes those original files. Discovery additionally captures its own source and rechecks all three qualifier files before executing the samples and before reporting success. Neither tool rewrites the product's original Git identity.

Use the complete original evidence directories. A copied or unpacked archive preserves bytes for review but does not recreate the original inode custody required by these tools. Keep new output outside the original source, build, predecessor, controller and prior readmission trees.

## Readmission

The tool is launched with isolated Python and bytecode writes disabled:

```sh
python -I -B experiments/hia_mcp_native_rebuild/readmit_current.py \
  --root PRODUCT_SOURCE_CHECKOUT --build ORIGINAL_BUILD_DIRECTORY \
  --expected-head PRODUCT_COMMIT --expected-tree PRODUCT_TREE \
  --build-sha256 BUILD_SHA256 --manifest-sha256 MANIFEST_SHA256 \
  --package-sha256 PACKAGE_SHA256 \
  --bridge-call-report-sha256 BRIDGE_COMPLETE_CASE_SHA256 \
  --audit-call-report-sha256 AUDIT_COMPLETE_CASE_SHA256 \
  --service-call-report-sha256 SERVICE_COMPLETE_CASE_SHA256 \
  --bridge-sha256 BRIDGE_ELF_SHA256 --audit-sha256 AUDIT_ELF_SHA256 \
  --service-sha256 SERVICE_ELF_SHA256 --output FRESH_READMISSION_DIRECTORY
```

Uppercase arguments above are placeholders for independently retained actual identities and absolute original paths. They are not sample hashes. The complete-case reports are the three original `products/<family>/case-000/native-result.json` files. The original package admission still validates every package case: four bridge, 27 audit and four service calls, plus all 62 consumer and bridge predecessors.

Success writes `reconciled.json`, the raw product commit/tree and the complete product source identity record. It means complete readmission without service execution. It starts zero new HIA native calls, zero Worker tools and zero deployments.

## Private discovery

`discovery_current.py` takes all readmission identity arguments plus:

- `--admission` and `--admission-sha256` for the original successful readmission record.
- `--controller`, `--controller-package-id`, `--controller-manifest-sha256` and `--catalog-sha256` for the complete original 19-file controller package.
- `--allow-private-local-discovery` as explicit selection of this limited profile.
- A fresh `--output` on a filesystem that permits executing the admitted ELF.

It performs a new complete package admission, rechecks the original readmission record and binds the controller files. On Linux x86-64 with `strace`, it retains the original seven transport rounds and 55-second per-round limit: three bad-argument/hash refusals, discovery, restart, readbacks and reopen. The local methods are `request_history`, `request_archive` and `usage_stats`. The trace checks the expected service/audit executions and zero connections. The twelve advertised HIA tools are inspected; they are not exercised as Worker lifecycle operations.

A timeout or transport failure is a failure with its original evidence retained. It is not proof that no child ran or that cleanup completed. Use the authoritative outer process owner and original traces to determine the actual terminal state.

## Validation and remaining work

The v3 source suite has 24 distinct methods. The same 24 passed through direct unittest and the unchanged repository unittest gate; this is two executions of one test set. Four added tests cover content drift and same-byte inode replacement in the discovery/readmission/contract qualifier roles. Existing tests cover raw Git identity, hidden dirty files, symlinks, modes, hard links, relocation, report/product pins, complete role counts and mandatory original package admission.

Package headers and the seven-round discovery transport in this suite are test doubles. They execute no HIA image or native service. The actual current-source full build, complete independent readmission, real discovery and subsequent Worker lifecycle each require their own original successful observation.

The source gate is:

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_mcp_native_current
```

The original v3 source observations are recorded in [HIA_CURRENT_MCP_READMISSION_SOURCE_V3.json](audit/HIA_CURRENT_MCP_READMISSION_SOURCE_V3.json). They do not change the ordinary compiler, runtime selection, native budgets or target support matrix.

## File replacement before opening

The current contract opens captured regular files with O_NONBLOCK as well as
O_NOFOLLOW. A path that becomes a FIFO after its initial metadata check must
reach the descriptor identity check immediately; opening it must not wait for
an unrelated writer. The complete original identity comparison and descriptor
close on refusal remain in place.

Two additional source controls replace a real temporary file immediately before
the operating-system open: one uses a real FIFO and the other a regular file
with identical bytes and a new inode. Each uses an isolated Python child with a
five-second regression deadline, checks the original identity refusal and
verifies that the actual opened descriptor was closed. The original 24 controls,
complete package admission and seven-round discovery scope remain unchanged.

The complete current source module passed all 26 controls with no skips on
Python 3.14.10, using the exact source blobs from commit
`c3130835eb50863fb6ecec50ddd02ab818496c50`. Running the two new controls against
the parent contract reproduced the real FIFO blockage as one expected regression
failure, while the same-byte/new-inode control still refused the replacement.
The original v3 observations above continue to describe their original 24 tests.

The [observed source-control record](audit/HIA_CURRENT_MCP_NONBLOCKING_SOURCE_20261231.json)
retains the source identities, complete-module result and original log hashes.
These are source controls. Full manifest regeneration, integrated native
qualification and Worker lifecycle remain separate required observations.
