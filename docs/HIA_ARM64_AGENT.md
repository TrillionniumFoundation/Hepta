# Install the ARM64 HIA tools for an agent

The source checkout offers one command to build and check a local eight-tool MCP server. It produces objects for AArch64 Linux, Android, macOS, iOS devices and Windows. It also checks explicit edits to pure arithmetic functions and can replay paired timing evidence for a small set of exact Apple M5 inputs. It never launches a submitted program.

Use a trusted, complete Hepta tree, the matching [Runtime tree](https://github.com/TrillionniumFoundation/hepta-runtime/tree/27d59ce1f5a782c557491d6177f4e163c477e4d3) and an existing private parent directory. Use Linux x86-64, Python 3.12, patch, `/usr/bin/qemu-aarch64`, Lean 4.19.0 and a Python environment containing z3-solver 4.15.4.0. Keep the path to the Python executable inside that environment. All inputs are local. No download, network registration, service deployment or wheel change is part of installation.

```bash
set -euo pipefail
umask 077
export HIA_RUNTIME=/path/to/hepta-runtime
export HIA_PYTHON=/path/to/venv/bin/python
export HIA_LEAN=/path/to/lean-4.19.0/bin/lean
export HIA_OUTPUT=/path/to/private/new-kit
make arm64-agent PYTHON=python3.12
```

The output path must be unused. The [installer](../tools/hia_arm64_agent.py) stages a copy of the 46 specified Runtime files in a temporary directory. It builds the assembler, frontend, binding tool, register assembler and timing checker. It checks the complete file inventory before and after the following tests.

- Recheck [trial arithmetic](../experiments/hia_arm64_trial_gate/Trial.lean) and the [register proofs](../experiments/hia_arm64_leaf_proofs/Leaves.lean). Reassemble all 160 registered objects, read back their instruction words and match the [proof declarations](../experiments/hia_arm64_leaf_proofs/bindings.json).
- Recompute the paired timing decisions and reject invalid inputs. Compare with the fixed [289-case replay](../experiments/hia_arm64_trial_gate/results.json).
- Run the stdio tests from both the profile and native profile packages, including the original baseline fallback. The tests check the object bytes returned to clients.

On success, the last JSON line provides the exact `mcp.command` and `mcp.args` for a local stdio client. The output directory can be moved as one unit. After moving it, run the check below with its new path to print an updated command. This check does not reinstall files.

```bash
make check-arm64-agent PYTHON=python3.12
"$HIA_PYTHON" -ISB "$HIA_OUTPUT/client.py" describe > describe.json
python3.12 -ISB -c 'import json,sys;print(json.dumps(json.load(sys.stdin)["profile"]["example"]))' < describe.json > request.json
"$HIA_PYTHON" -ISB "$HIA_OUTPUT/client.py" profile < request.json
```

## Agent workflow

1. Read `hia_cross_describe` for target names, HIA syntax, a complete sample request and proof limits. Choose the target explicitly, using the calling convention of the intended consumer.
2. Use `hia_arm64_target_object` for plain assembly. For an explicit proposal use `hia_arm64_compare_sources` or `hia_arm64_compare_leaf`. Provide the baseline and request the objective you care about. A smaller text section alone says nothing about speed.
3. Only for an exact match to the recorded context, `hia_arm64_profile_choice` can check two register plans against the measurement tables. Read the decision, proof status and reason. A threshold of 50000 requests at least 5% less elapsed time per counted win. Raising the threshold recomputes both original and fresh group decisions. The tool cannot infer a new device or workload from these results.
4. Read pages with `hia_cross_read` in the same session and generation before asking for another object. Verify the object digest. Object generation, OS linking, device authorization and deployment are separate steps.

## Scope of the checks

The ordinary `make check` path includes eight inexpensive source and failure-handling tests. These inspect the [source pins](../tools/hia_arm64_agent_sources.json) and structural consistency without requiring Lean, Runtime, QEMU or Z3. The two explicit targets run the full workflow.

The Lean word-list results concern 18 distinct arithmetic bodies. Each proof has a hand-written arithmetic specification and a bounded instruction model. The host and solver still belong to the trust assumptions for other programs. Neither an installer pass nor an object for a target implies that an application is safe to execute or that it has run on that device. See the [two-repository audit](audit/HIA_DUAL_AND_AGENT_ZH.md) for the larger scope.
