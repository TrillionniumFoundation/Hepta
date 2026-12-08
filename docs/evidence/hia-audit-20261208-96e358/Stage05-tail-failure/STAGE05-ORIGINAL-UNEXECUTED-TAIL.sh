python -B -m tests.test_hia_sqlite_pager_runtime \
  --executable "$installed/hia-sqlite-pager" \
  --component-root "$installed" --test-root "$package" --migration-publisher
python -B -m tests.test_hia_nominal_packet_runtime "$installed/hia-nominal-packet"
HEPTA_HIA_VERIFIED_LINKER_EXECUTABLE="$installed/hia-elf-link-shared" \
  python -B -m unittest -v tests.test_hia_elf_verified_linker_native.StandaloneVerifiedLinkerTests
HEPTA_HIA_DIRECT_SHARED_LINKER_EXECUTABLE="$installed/hia-elf-link-direct-shared" \
HEPTA_HIA_DIRECT_SHARED_CORE_CLI="$installed/hia" \
  python -B -m tools.run_hia_unittest_gate tests.test_hia_elf_linker.StandaloneDirectSharedLinkerTests
python -B -m tests.test_hia_nominal_constructor_runtime "$installed/hia-nominal-constructor" \
  --oracle-images "$RUNNER_TEMP/core-edit/nominal-constructor" --ordinary "$installed/hia"
