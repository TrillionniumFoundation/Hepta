set -euo pipefail
compiler=$(python -B -m tools.hia_cold_compiler --cold-report "$RUNNER_TEMP/hia-cold.json")
test -n "$compiler"
for candidate in sqlite-wal-snapshot sqlite-rowid-lookup sqlite-record-layout sqlite-agent-row-import sqlite-agent-import-batch sqlite-agent-cost-sequence sqlite-agent-artifact-catalog sqlite-agent-catalog; do
  python -B -m tools.build_hia_json_preflight --candidate "$candidate" \
    --compiler "$compiler" --cold-report "$RUNNER_TEMP/hia-cold.json" \
    --output "$RUNNER_TEMP/$candidate"
done
python -B -m tools.build_hia_sqlite_pager --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/sqlite-pager"
python -B -m tools.build_hia_sqlite_components --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/sqlite-components"
python -B -m tests.test_hia_sqlite_pager_runtime \
  --executable "$RUNNER_TEMP/sqlite-pager/hia-sqlite-pager" \
  --component-root "$RUNNER_TEMP/sqlite-components" --test-root "$RUNNER_TEMP"
python -B -m tools.build_hia_agent_batch_commit --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/agent-batch-commit"
python -B -m tools.build_hia_agent_batch_commit --kind sealed --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/agent-sealed-commit"
python -B -m tools.build_hia_agent_batch_commit --kind initialize --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/agent-store-init"
python -B -m tools.build_hia_agent_store --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/agent-store"
python -B -m tools.build_hia_agent_artifact_capture --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/agent-artifact-capture"
python -B -m tools.build_hia_artifact_publication --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/agent-store-artifact"
python -B -m tools.build_hia_sqlite_migration_publish --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --artifact "$RUNNER_TEMP/agent-store-artifact" \
  --writer "$RUNNER_TEMP/agent-batch-commit" --output "$RUNNER_TEMP/sqlite-publisher"
python -B -m tools.build_hia_sqlite_migrate --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --pager "$RUNNER_TEMP/sqlite-pager" \
  --staging "$RUNNER_TEMP/sqlite-components" --initializer "$RUNNER_TEMP/agent-store-init" \
  --publisher "$RUNNER_TEMP/sqlite-publisher" --output "$RUNNER_TEMP/sqlite-migrate"
python -B -m tests.test_hia_agent_store_runtime \
  --executable "$RUNNER_TEMP/agent-store/hia-agent-store" \
  --module-root "$RUNNER_TEMP/agent-store/module-root" \
  --initializer "$RUNNER_TEMP/agent-store-init/hia-agent-store-init" \
  --batch "$RUNNER_TEMP/agent-batch-commit/hia-agent-batch-commit" \
  --cost-sequence "$RUNNER_TEMP/sqlite-components/hia-sqlite-agent-cost-sequence" \
  --test-root "$RUNNER_TEMP"
