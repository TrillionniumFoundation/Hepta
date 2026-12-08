set -euo pipefail
HEPTA_HIA_DIRECT_SHARED_LINKER_EXECUTABLE="$installed/hia-elf-link-direct-shared" \
HEPTA_HIA_DIRECT_SHARED_CORE_CLI="$installed/hia" \
  python -B -m tools.run_hia_unittest_gate tests.test_hia_elf_linker.StandaloneDirectSharedLinkerTests
