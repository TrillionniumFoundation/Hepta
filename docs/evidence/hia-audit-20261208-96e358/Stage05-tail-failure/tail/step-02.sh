set -euo pipefail
HEPTA_HIA_VERIFIED_LINKER_EXECUTABLE="$installed/hia-elf-link-shared" \
  python -B -m unittest -v tests.test_hia_elf_verified_linker_native.StandaloneVerifiedLinkerTests
