# Exact-input qualification status

`tools/hia_qualification_status.py` runs an original qualification command once
and produces a JSON/HTML index bound to the same Git source trees, compiler,
checker, opcode/tool catalog and installed image files. It creates no schedule
and does not choose work on behalf of an agent.

## Freeze the reviewed plan

A plan uses schema `hepta.hia.qualification-plan.v1` and has exactly three
inventories: `sources`, `files` and `gates`. Names are stable identifiers; paths
are explicit absolute paths. Keep the plan and evidence outside all source
checkouts so writing evidence does not dirty its own inputs.

```json
{
  "schema": "hepta.hia.qualification-plan.v1",
  "sources": {
    "hepta": {"root": "/absolute/frozen/Hepta", "head": "FULL_40_CHARACTER_COMMIT"},
    "runtime": {"root": "/absolute/frozen/hepta-runtime", "head": "FULL_40_CHARACTER_COMMIT"}
  },
  "files": {
    "compiler": {"role": "compiler", "path": "/absolute/compiler.image", "sha256": "FULL_SHA256"},
    "checker": {"role": "checker", "path": "/absolute/frozen/Hepta/hepta/hia_safe_core.py", "sha256": "FULL_SHA256"},
    "catalog": {"role": "catalog", "path": "/absolute/frozen/Hepta/docs/hia-opcode-catalog.v8.json", "sha256": "FULL_SHA256"},
    "installed": {"role": "installed_image", "path": "/absolute/installed/runtime", "sha256": "FULL_SHA256"}
  },
  "gates": {
    "original_cold": {
      "cwd_source": "hepta",
      "argv": ["/absolute/python", "-B", "tools/replay_hia_selfhost_cold.py", "--output", "/absolute/new-evidence/cold.json"],
      "executable_sha256": "FULL_SHA256",
      "timeout_seconds": 240,
      "max_output_bytes": 1048576
    }
  }
}
```

Replace the placeholders with independently observed identities. `timeout_seconds`
is the additional **outer command limit** in the reviewed plan, not permission
to increase the original gate's internal budget. The example does not change
the cold command's existing 180-second qualification and 3-second cleanup
policy. Preserve the original input domain, refusal controls, argv and internal
budgets. The log byte bound is also explicit: exceeding it fails the run and
preserves the bounded prefix; it cannot produce a passing truncated receipt.

Use immutable new evidence directories for each attempt. A changed command,
output path, budget, source or bound artifact constitutes a changed plan and
cannot inherit a previous plan's green status.

## Execute and render

```sh
python -B tools/hia_qualification_status.py run \
  --plan /absolute/plan.json --gate original_cold \
  --output-directory /absolute/new-evidence/cold-observation

python -B tools/hia_qualification_status.py status \
  --plan /absolute/plan.json \
  --receipt /absolute/new-evidence/cold-observation/report.json \
  --output /absolute/new-evidence/status.json \
  --html /absolute/new-evidence/status.html
```

Add every required gate to the plan and one receipt per gate. A missing gate,
nonzero exit, timeout, changed source, changed image, ambiguous duplicate,
missing log, altered log, or different budget prevents
`all_required_gates_passed`. Raw Git tree/blob/mode validation detects changes
hidden by `assume-unchanged`, `skip-worktree`, replacement refs or disabled
file-mode reporting. It does not mutate or reset a source checkout.

The status page is generated from current bytes and original bounded receipts.
It never copies a historical success into a new source/image identity. Outputs
include explicit compiler/checker/catalog/image SHA-256 identities, source
commits and trees, file-inventory digests, observer implementation identities,
the actual gate executable, argv/contract identity, exit status and elapsed time.

## Trust and scope

This is an execution/custody index. A gate's zero exit has only the meaning
established by that gate's reviewed implementation. Use the original
fail-on-skip qualification commands; a plan containing an arbitrary `exit 0`
does not establish language correctness. Historical reports without this
execution envelope remain historical evidence and must be rerun for this index.

Explicit files and tracked source trees are bound. An inherited environment,
ignored files, undeclared dynamic dependencies, remote services, the OS and
hardware are not an automatically discovered execution closure. Bind any extra
dependencies required by a gate as `dependency` files and use its original
isolation controls. Serialized JSON is not signed attestation and does not
defend against a hostile host or authorize adoption.

`installed_image` means the identified file bytes. It is not evidence of the
image mapped by a running process: the status explicitly keeps
`running_process_image_observed=false`. Actual loaded-entry identity and runtime
recovery still require their independent original gates. This index also keeps
`whole_language_soundness_proved=false`; it is not a substitute for a proof
kernel, final-artifact translation validation or domain-complete acceptance.
