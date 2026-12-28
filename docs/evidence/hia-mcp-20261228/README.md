# HIA Worker through Rust MCP and SSH, 2026-12-28

The measured pair consists of [Hepta f94386a](https://github.com/TrillionniumFoundation/Hepta/commit/f94386a753e5812a18f73afab68d749010ac271d) and [hepta-runtime da8f1cf](https://github.com/TrillionniumFoundation/hepta-runtime/commit/da8f1cf2ec674b5a88358a9191de2671d075231c).
The [matrix](matrix.json) pins both trees, the Runtime binary, the cold report, the local M3 chain and each SSH report. The results apply to that exact source pair. The explicit source arguments selected this Hepta revision for qualification. The Runtime default pairing manifest still points to Hepta `e8e4620c` and production settings are unchanged.

## Environment and scope

The Linux x86-64 development host ran a Rust stdio MCP controller and a separate OpenSSH server on loopback. The existing owner launched installed Python HIA Workers. The private SSH workspace lived in a mode 0700 directory below the user's runtime directory. The initial attempt to place that workspace below a world-writable temporary ancestor failed the SSH policy check. The successful runs retained strict mode and the existing 180-second MCP, 120-second Worker and 45-second installation discovery bounds. The cold and generation workspaces used private tmpfs directories.

The paired Runtime checkout also contained the reviewed catalog checker from `02c390876d4681ddfb90bb9dd6269bbf4e6f6419`. A preliminary checkout without that object timed out in the catalog comparison. The successful run fetched the object before qualification. The private daemons exited normally, removed their ephemeral credentials and left existing SSH configuration untouched. Raw reports stay on the development host because they contain local paths and operation identifiers.

## Development profiles

The default native-helper scenario exercised eleven tools in 39 calls, including evaluation, adoption, lease acquisition, rollback and release refusal. Assembly v2 exercised all twelve tools in 42 calls. Candidate and slot reads survived controller restart. An incorrect helper digest stayed bound to the original failed job and returned `unknown` on repeat and after restart.

A keyed `hia_describe` now retains `observation_key` on native-owner errors. Two distinct keys produced two jobs. Identical retries returned the original responses. Reusing a key with a different section produced a conflict bound to that key. After restart the controller recovered both Worker receipts without creating replacement jobs.

The five module selections below were qualified independently. Their target is object emission. A controller restart retained the old owner, while a fresh Worker reproduced the original receipt and retained build bytes. Each module explicitly refused target invocation, adoption, rollback and slot access. The generated compiler object contains 126 functions, 1,520 blocks and 8,057 operations. The five profiles agreed on both object hashes. Target invocation count was zero on all five paths.

| Profile | Local Worker processes | MCP checks | MCP calls | Original jobs | Fresh jobs |
| --- | ---: | ---: | ---: | ---: | ---: |
| M0 | 49 | 19 | 106 | 67 | 29 |
| M0 + Core | 51 | 23 | 109 | 69 | 30 |
| M3 | 49 | 21 | 106 | 67 | 29 |
| M3 + Core | 51 | 26 | 109 | 69 | 30 |
| M3 + JSON + Core | 73 | 30 | 155 | 90 | 32 |

The Runtime source selector confirmed the explicit revision. Its module, Core and JSON selectors also accepted all five manifest and object pairs, including the original M3, Core and JSON interruption records. The local Worker process counts include setup and refusal probes. MCP call counts refer to each report's domain call list. The two job columns are distinct terminal inventories for the original and fresh controllers. Every counted job had a confirmed terminal publication and a successful exit.

All five child gates returned success. The outer terminal wrapper recorded exit 1 after its explicit shell exit. A three-command control that printed an aggregate shell status of zero reproduced this terminal discrepancy. The independent matrix reader exited zero on both the live reports and the retained copies, producing byte-identical JSON. The retained archive index verified all 230 file digests.

The separate cold-built scalar run passed 44 checks. It evaluated all 256 unsigned byte inputs on both execution paths. A lease held across rollback kept generation 1. The next lease saw generation 0 at epoch 2. Both releases were durable and invoking a released lease returned `E_HIA_LEASE`. Four native slot observations covered absence, the live lease before and after rollback, and release. Restart replay preserved the original snapshot. The scalar execution profile was selected separately from object emission.

The Typed workspace passed three installed-pipeline tests, five Agent tests and 18 joint checks. The workspace-specific MCP trace contained 71 calls. It used three individually pinned components for graph processing, module objects and ELF linking. The original and restarted controller observed the same successful emission job. Machine proof and execution requests for that workspace were refused.

For each of macOS arm64 and Android arm64, the Linux Worker emitted a target object, checked a supplied object from an installed wheel, and exercised three native component selections both with and without a requested proof. The 16 ARM cases covered 570 domain calls in addition to the common loop. All 90 checks passed. No target objects ran. These tests provide cross-compilation and Worker evidence only. Physical device acceptance remains separate.

## Later default-profile replay

A separate cold replay on [Hepta 0b93a7c](https://github.com/TrillionniumFoundation/Hepta/commit/0b93a7c147a06e6ff8022f5e40049ca9d9973be5) passed all 11 controls. With the same Runtime, the default plus Assembly v2 and keyed discovery run passed 16 checks across 4 transport sessions. The cold report SHA-256 was `06ffd8a592e15c96a326b615287fde6a43faed926f03fe9fe34c8170edb6b1fa` and the SSH report SHA-256 was `46ff5a4eb92d083213ab25f4a2766d53f797bd5e3b4dd6740d05b4f428723ed8`. This follow-up covered the default profile only. The five module results above remain specific to `f94386a`.

## Separate source-pipeline CI result

The [complete-pipeline job](https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/52236182107/job/161534884233) on the same Runtime commit used the default [Hepta e8e4620c](https://github.com/TrillionniumFoundation/Hepta/commit/e8e4620c38ddad64a57a8fc54aed027fb85b82b7). The source producer passed six checks over MCP and SSH, preserving the original jobs, results and terminal records after restart. Its prepared-context SHA-256 was `c0b1fafcc17b134351b43d5bbea3abcb8c0a68f4c5963c4c9c1635749fbc9e09`. The separate reviewed consumer passed nine checks including same-source HIA static linking and three native results. These observations belong to that job and source revision only.

## Regression tests

The Runtime tree passed 159 HIA provider tests, five HIA server tests, 120 Python native-helper integration controls and ten Python native slot controls. The two Rust filters were `mcp::hia_provider::` and `server_tests::hia_`. These tests used the same four-file change and Git tree as the published Runtime. The paired SSH measurements used the exact published commit. Additional controls passed for source pipeline integration (28), existing SSH selection (13) and the object consumer (15). The same cold report also passed the public source-pipeline API test and the isolated Agent fresh-process replay test.

The report reader passed seven unit tests. It also rejected 14 in-memory changes to the retained default, Core and execution reports. These included a substituted discovery key, a different restart owner, missing terminal publication, a mismatched object hash, a changed lease generation and a stale slot snapshot. The original reports still passed after each group of controls.

## Reproduction

Use a clean checkout of each measured revision, a Linux x86-64 development account with private loopback SSH support, and isolated Python 3.12 with jsonschema 4.26.0 and z3-solver 4.15.4.0. Package controls additionally used pip 26.3.1, setuptools 78.1.1 and wheel 0.46.3. The Runtime was built using Rust 1.99.1 and `CARGO_PROFILE_DEV_DEBUG=0 cargo build --locked --offline --bin hepta-runtime` with a populated Cargo cache.

Use [the local M3 chain](../../../tools/qualify_hia_m3_chain.py) from the measured Hepta revision. Set `CHAIN` to a fresh absolute output path, `MODULES` to a fresh private directory for the two additional profiles, and `SSH_ROOT` to a distinct empty private directory under the user's runtime directory. Use a fresh output for every attempt. Set `P`, `H`, `R` and `BIN` to the absolute Python, Hepta checkout, Runtime checkout and built executable paths. The commands below use Bash.

```bash
set -euo pipefail
umask 077
cd "$H"
hepta=$(git rev-parse HEAD)
runtime=$(git -C "$R" rev-parse HEAD)
digest() { sha256sum "$1" | cut -d' ' -f1; }
"$P" -I -B tools/qualify_hia_m3_chain.py --root "$H" --expected-head "$hepta" --output "$CHAIN"
worker=experiments/hia_compiler_modules_v9_worker
m0="$CHAIN/m0/installation-files/module-manifest.json"
"$P" -I -B "$worker/build_core_profile.py" --expected-head "$hepta" \
  --module-manifest "$m0" --module-manifest-sha256 "$(digest "$m0")" --output "$MODULES/m0core"
m0core="$MODULES/m0core/installation-files/module-core-manifest.json"
"$P" -I -B "$worker/run_worker_qualification.py" --manifest "$m0" \
  --manifest-sha256 "$(digest "$m0")" --output "$MODULES/m0-worker"
"$P" -I -B "$worker/run_worker_qualification.py" --native-core --manifest "$m0core" \
  --manifest-sha256 "$(digest "$m0core")" --output "$MODULES/m0core-worker"
pair=(--runtime "$BIN" --runtime-source "$R" --expected-runtime-source "$runtime"
      --hepta "$H" --expected-hepta-source "$hepta" --environment-profile private-local-ssh-v1
      --allow-private-local-sshd --private-local-root "$SSH_ROOT")
tests_dir="$R/tests"
joint="$tests_dir/hia_native_helper_mcp_integration.py"
"$P" -I -B "$joint" "${pair[@]}" --keyed-discovery --assembly-v2 \
  --cold-report "$CHAIN/cold.json" --output "$SSH_ROOT/default"
"$P" -I -B "$joint" "${pair[@]}" --keyed-discovery --selfhost-object-producer \
  --selfhost-scalar-shared-producer --selfhost-scalar-shared-execution \
  --selfhost-scalar-leaf-execution --native-slot-status \
  --cold-report "$CHAIN/cold.json" --output "$SSH_ROOT/extended"
"$P" -I -B "$joint" "${pair[@]}" --keyed-discovery --hosted-arm64-objects \
  --hosted-arm64-object-proofs --hosted-arm64-native-owners --hosted-arm64-native-core-owners \
  --hosted-arm64-native-json-core-owners --cold-report "$CHAIN/cold.json" --output "$SSH_ROOT/arm64"
HEPTA_HIA_TYPED_WORKSPACE_INSTALLED_COLD_REPORT="$CHAIN/cold.json" \
HEPTA_HIA_TYPED_WORKSPACE_INSTALLED_FIXTURE_EVIDENCE="$SSH_ROOT/typed-installed" \
  "$P" -I -B tools/run_hia_unittest_gate.py \
  tests.test_hia_typed_workspace_installed_pipeline.TypedWorkspaceInstalledNativeTests
HEPTA_HIA_TYPED_WORKSPACE_AGENT_COLD_REPORT="$CHAIN/cold.json" \
HEPTA_HIA_TYPED_WORKSPACE_AGENT_FIXTURE_EVIDENCE="$SSH_ROOT/typed-agent" \
  "$P" -I -B tools/run_hia_unittest_gate.py \
  tests.test_hia_typed_workspace_agent.TypedWorkspaceAgentNativeTests
typed=(--typed-scalar-workspace-profile hepta.hia.agent.typed-scalar-workspace-elf.v1)
for role in graph object linker; do
  file="$SSH_ROOT/typed-agent/build-$role/manifest.json"
  typed+=("--typed-scalar-workspace-$role-manifest" "$file"
          "--typed-scalar-workspace-$role-manifest-sha256" "$(digest "$file")")
done
"$P" -I -B "$joint" "${pair[@]}" --keyed-discovery "${typed[@]}" \
  --cold-report "$CHAIN/cold.json" --output "$SSH_ROOT/typed"

observe_module() {
  local label=$1 manifest=$2 suffix=$3 folder="$4/$1-worker"
  "$P" -I -B "$worker/run_mcp_qualification.py" "${pair[@]}" --manifest "$manifest" \
    --expected-manifest-sha256 "$(digest "$manifest")" \
    --worker-profile "module-built-classic-v9-${suffix}object-development-v1" \
    --expected-word-object-sha256 "$(digest "$folder/candidate.o")" \
    --expected-word-object-bytes "$(stat -c %s "$folder/candidate.o")" \
    --expected-complete-object-sha256 "$(digest "$folder/complete-compiler.o")" \
    --expected-complete-object-bytes "$(stat -c %s "$folder/complete-compiler.o")" \
    --output "$SSH_ROOT/$label-mcp"
}
observe_module m0 "$m0" "" "$MODULES"
observe_module m0core "$m0core" native-core- "$MODULES"
observe_module m3 "$CHAIN/m3/installation-files/module-generation-manifest.json" generational- "$CHAIN"
observe_module core "$CHAIN/core/installation-files/module-generation-core-manifest.json" \
  generational-native-core- "$CHAIN"
observe_module json "$CHAIN/json/installation-files/module-generation-json-core-manifest.json" \
  generational-native-json-core- "$CHAIN"
```

Keep the report reader from this documentation revision outside both measured checkouts. Set `READER` to its absolute [script path](../../../tools/summarize_hia_mcp_matrix.py). It cross-checks the retained reports and emitted files, with no effect on installed profiles. Repeated runs have different elapsed times, paths, operation IDs and raw report hashes.

```bash
"$P" -I -B "$READER" --chain "$CHAIN" --modules "$MODULES" --ssh "$SSH_ROOT" \
  --hepta "$hepta" --runtime "$runtime" --binary "$(digest "$BIN")" --extended --arm64 --typed
```
