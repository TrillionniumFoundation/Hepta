set -euo pipefail
python -B -m tests.test_hia_sqlite_pager_runtime \
  --executable "$installed/hia-sqlite-pager" \
  --component-root "$installed" --test-root "$package" --migration-publisher
