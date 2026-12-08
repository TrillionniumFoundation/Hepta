set -euo pipefail
compiler=$(python -B -m tools.hia_cold_compiler --cold-report "$RUNNER_TEMP/hia-cold.json")
test -n "$compiler"
package="$RUNNER_TEMP/agent-store-package"
mkdir -m 0700 "$package" "$package/stage" "$package/installed"
python -B -m tools.build_hia_release_install --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$package/installer"
python -B -m tools.build_hia_release_install --kind directory --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$package/packager"
python -B -m tools.build_hia_release_selection --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$package/selector"
python -B -m tools.build_hia_core_admission_cli --suite --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/core-suite"
python -B -m tools.build_hia_core_admission_cli --totality --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/core-totality"
python -B -m tools.build_hia_proof_cnf --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/proof-cnf"
python -B -m tools.build_hia_agent_stdio --output-profile portable --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/agent-stdio"
python -B -m tools.build_hia_source_build --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/source-build"
python -B -m tools.build_hia_elf_linker --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/elf-linker"
python -B -m tools.build_hia_elf_linker --kind verified-shared --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/elf-verified-linker-cli"
python -B -m tools.build_hia_elf_linker --kind direct-shared --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/elf-direct-linker-cli"
python -B -m tools.build_hia_core_workspace_pipeline --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/workspace-pipeline"
python -B -m tools.build_hia_core_patch_result_cli --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/patch-result"
python -B -m tools.build_hia_worker_prepare --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/worker-prepare"
python -B -m tools.build_hia_worker_request_cli --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/worker-request"
python -B -m tools.build_hia_core_edit --release-only --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/core-edit"
python -B -m tools.build_hia_core_json_cli --output-profile elf --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/public-selfhost"
python -B -m tools.build_hia_nominal_json --standalone --compiler "$compiler" \
  --cold-report "$RUNNER_TEMP/hia-cold.json" --output "$RUNNER_TEMP/nominal-packet"
agent_helpers=(agent-schema agent-response-schema agent-verify-response-schema agent-discovery agent-inspection agent-identity elf-shared-linker scalar-reference)
for profile in "${agent_helpers[@]}"; do
  python -B -m tools.build_hia_json_preflight --candidate "$profile" \
    --compiler "$compiler" --cold-report "$RUNNER_TEMP/hia-cold.json" \
    --output "$RUNNER_TEMP/$profile"
  install -m 0400 "$RUNNER_TEMP/$profile/$profile.image.bin" "$package/stage"
  install -m 0400 "$RUNNER_TEMP/$profile/manifest.json" "$package/stage/$profile-manifest.json"
done
source_roles=(selfhost.hepta source_build_policy.hepta source_build_packer.hepta)
install -m 0500 "$package/installer/hia-release" \
  "$package/packager/hia-directory-package-build" \
  "$package/selector/hia-select" \
  "$RUNNER_TEMP/core-suite/hia-core" \
  "$RUNNER_TEMP/core-totality/hia-totality-core" \
  "$RUNNER_TEMP/proof-cnf/hia-proof-cnf" \
  "$RUNNER_TEMP/agent-stdio/hia-native" \
  "$RUNNER_TEMP/source-build/hia-source-build" \
  "$RUNNER_TEMP/elf-linker/hia-elf-link" \
  "$RUNNER_TEMP/elf-verified-linker-cli/hia-elf-link-shared" \
  "$RUNNER_TEMP/elf-direct-linker-cli/hia-elf-link-direct-shared" \
  "$RUNNER_TEMP/workspace-pipeline/hia-workspace-compile" \
  "$RUNNER_TEMP/patch-result/hia-patch-result" \
  "$RUNNER_TEMP/worker-prepare/hia-worker-prepare" \
  "$RUNNER_TEMP/worker-request/hia-worker-admit" \
  "$RUNNER_TEMP/worker-request/hia-worker-terminal" \
  "$RUNNER_TEMP/core-edit"/hia* \
  "$RUNNER_TEMP/core-edit/supplied-proof/hia-safe-core-prove" \
  "$RUNNER_TEMP/agent-store/hia-agent-store" \
  "$RUNNER_TEMP/agent-store-init/hia-agent-store-init" \
  "$RUNNER_TEMP/agent-batch-commit/hia-agent-batch-commit" \
  "$RUNNER_TEMP/agent-sealed-commit/hia-agent-sealed-commit" \
  "$RUNNER_TEMP/agent-store-artifact/hia-artifact" \
  "$RUNNER_TEMP/agent-artifact-capture/hia-agent-artifact-capture" \
  "$RUNNER_TEMP/sqlite-pager/hia-sqlite-pager" \
  "$RUNNER_TEMP/sqlite-publisher/hia-sqlite-migration-publish" \
  "$RUNNER_TEMP/sqlite-migrate/hia-sqlite-migrate" \
  "$RUNNER_TEMP/nominal-packet/hia-nominal-packet" \
  "$RUNNER_TEMP/core-edit/nominal-constructor/hia-nominal-constructor" \
  "$RUNNER_TEMP"/sqlite-components/hia-sqlite-* "$package/stage"
install -m 0400 "$RUNNER_TEMP"/agent-store/module-root/module-*.bin "$package/stage"
for role in "${source_roles[@]}"; do
  install -m 0400 "examples/hia_bootstrap/$role" "$package/stage"
done
install -m 0400 "$RUNNER_TEMP/public-selfhost/hia-core-json" \
  "$RUNNER_TEMP/public-selfhost/compiler-manifest.json" \
  examples/hia_bootstrap/core_json_frontend.hepta \
  examples/hia_bootstrap/core_json_cli_packer.hepta \
  docs/HIA_SELFHOST_CORE_SUPPORT.json "$package/stage"
for profile in mcp-request mcp-reply mcp-terminal mcp-negotiation mcp-catalog mcp-uri mcp-connection; do
  python -B -m tools.build_hia_json_preflight --candidate "$profile" \
    --compiler "$compiler" --cold-report "$RUNNER_TEMP/hia-cold.json" \
    --output "$RUNNER_TEMP/$profile-image"
  python -B -m tools.build_hia_agent_read_page --kind "$profile" \
    --compiler "$compiler" --cold-report "$RUNNER_TEMP/hia-cold.json" \
    --manifest "$RUNNER_TEMP/$profile-image/manifest.json" --output "$RUNNER_TEMP/$profile-stdio"
  install -m 0500 "$RUNNER_TEMP/$profile-stdio/hia-agent-$profile" "$package/stage"
done
for pair in mcp-input-schema:agent-schema mcp-response-schema:agent-response-schema mcp-proof-schema:agent-verify-response-schema; do
  profile="${pair%%:*}"
  source="${pair#*:}"
  python -B -m tools.build_hia_agent_read_page --kind "$profile" \
    --compiler "$compiler" --cold-report "$RUNNER_TEMP/hia-cold.json" \
    --manifest "$RUNNER_TEMP/$source/manifest.json" --output "$RUNNER_TEMP/$profile-stdio"
  install -m 0500 "$RUNNER_TEMP/$profile-stdio/hia-agent-$profile" "$package/stage"
done
install -m 0400 docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json "$package/stage"
env -i PATH= "$package/packager/hia-directory-package-build" "$package/stage" \
  > "$package/store.hiapack" 2> "$package/store.sha256"
read -r digest < "$package/store.sha256"
[[ "$digest" =~ ^[0-9a-f]{64}$ ]]
env -i PATH= "$package/installer/hia-release" install "$package/installed" "$digest" \
  < "$package/store.hiapack" > "$package/install.json"
installed="$package/installed/$digest"
test "$(stat -c '%a' "$installed")" = 500
test ! -e "$installed/hia-emit-object"
env -i PATH= "$installed/hia-directory-package-build" "$installed" \
  > "$package/repacked.hiapack" 2> "$package/repacked.sha256"
cmp "$package/store.hiapack" "$package/repacked.hiapack"
cmp "$package/store.sha256" "$package/repacked.sha256"
mkdir -m 0700 "$package/reinstalled"
env -i PATH= "$installed/hia-release" install "$package/reinstalled" "$digest" \
  < "$package/repacked.hiapack" > "$package/reinstall.json"
installed="$package/reinstalled/$digest"
env -i PATH= "$installed/hia-release" verify "$package/reinstalled" "$digest" \
  < "$package/repacked.hiapack" > "$package/verify.json"
env -i PATH= "$installed/hia-select" activate "$package/reinstalled" 0 - "$digest" \
  < "$package/repacked.hiapack" > "$package/activate.json"
env -i PATH= "$installed/hia-select" verify "$package/reinstalled" 1 "$digest" \
  < "$package/repacked.hiapack" > "$package/selected.json"
mkdir -m 0700 "$package/compiler-sources"
for role in "${source_roles[@]}"; do
  install -m 0400 "$installed/$role" "$package/compiler-sources"
done
env -i PATH= "$installed/hia-directory-package-build" "$package/compiler-sources" \
  > "$package/compiler-sources.hiapack" 2> "$package/compiler-sources.sha256"
env -i PATH= "$installed/hia-source-build" build < "$package/compiler-sources.hiapack" \
  > "$package/compiler-sourcekit.hiapack"
env -i PATH= "$installed/hia-source-build" pack < "$package/compiler-sourcekit.hiapack" \
  > "$package/rebuilt-source-build"
cmp "$installed/hia-source-build" "$package/rebuilt-source-build"
chmod 0500 "$package/rebuilt-source-build"
env -i PATH= "$package/rebuilt-source-build" build < "$package/compiler-sources.hiapack" \
  > "$package/rebuilt-compiler-sourcekit.hiapack"
cmp "$package/compiler-sourcekit.hiapack" "$package/rebuilt-compiler-sourcekit.hiapack"
env -i PATH= "$installed/hia-native" assemble < examples/hia_bootstrap/selfhost.hepta \
  > "$package/installed-compiler.image.bin"
cmp "$compiler" "$package/installed-compiler.image.bin"
env -i PATH= "$installed/hia-native" assemble < examples/hia_bootstrap/core_inspect_json.hepta \
  > "$package/installed-core-inspector.image.bin"
cmp "$RUNNER_TEMP/core-suite/core-inspect-json.image.bin" "$package/installed-core-inspector.image.bin"
env -i PATH= "$installed/hia-native" assemble < examples/hia_bootstrap/core_structural_totality.hepta \
  > "$package/installed-core-totality.image.bin"
cmp "$RUNNER_TEMP/core-totality/core-structural-totality.image.bin" "$package/installed-core-totality.image.bin"
env -i PATH= "$installed/hia-native" assemble < examples/hia_bootstrap/sqlite_migration_plan.hepta \
  > "$package/installed-migration-plan.image.bin"
cmp "$RUNNER_TEMP/sqlite-components/sqlite-migration-plan/sqlite-migration-plan.image.bin" \
  "$package/installed-migration-plan.image.bin"
for profile in elf exec; do
  sed "1s/ selfhost$/ selfhost_$profile/" examples/hia_bootstrap/bytesum.hepta \
    > "$package/bytesum-$profile.hepta"
  env -i PATH= "$installed/hia-native" assemble "--output-profile=$profile" \
    < "$package/bytesum-$profile.hepta" > "$package/bytesum-$profile.bin"
done
readelf -h "$package/bytesum-elf.bin" | grep -E 'Type: +REL'
readelf -h "$package/bytesum-exec.bin" | grep -E 'Type: +EXEC'
env -i PATH= "$installed/hia-native" assemble \
  < examples/hia_bootstrap/components.hepta > "$package/bootstrap-components.image.bin"
env -i PATH= "$installed/hia-native" assemble --output-profile=elf \
  < tests/fixtures/hia_host_region/scalars.hepta > "$package/region-scalars.o"
readelf --syms --wide "$package/region-scalars.o" > "$package/region-scalars.symbols"
grep -E 'GLOBAL.*hia_region_fold$' "$package/region-scalars.symbols"
grep -E 'GLOBAL.*hia_region_byte$' "$package/region-scalars.symbols"
python -B - "$package/bootstrap-components.image.bin" <<'PYBOOTSTRAP'
from ctypes import create_string_buffer
from hashlib import sha256
from pathlib import Path
import sys
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tests.test_hia_bootstrap_components import constant_source

image = Path(sys.argv[1]).read_bytes()
bootstrap = NativeHiaJsonImage(image, sha256(image).hexdigest())
for value in (37, 0xfedcba9876543210):
    wire = constant_source(value)
    source = create_string_buffer(wire)
    result = create_string_buffer(b'\xa5' * 32, 32)
    scratch = create_string_buffer(1)
    size = bootstrap._entry(source, len(wire), result, len(result), scratch, len(scratch))
    assert size == 11
    assert result.raw == b'\x48\xb8' + value.to_bytes(8, 'little') + b'\xc3' + b'\xa5' * 21
print('installed HIA compiler built and ran the original bootstrap component')
PYBOOTSTRAP
cat > "$package/link-entry.hepta" <<'HIA'
hia-asm.v1 hepta.hia.program.v8 linker_entry
exports(entry)
fn entry() -> (u64) effects() entry(b0)
block b0()
  status:u64 = const() {"value":37}
  ret(status)
end
HIA
env -i PATH= "$installed/hia-native" assemble --output-profile=elf \
  --input-file "$package/link-entry.hepta" > "$package/link-entry.o"
env -i PATH= "$installed/hia-elf-link" entry "$package/link-entry.o" \
  > "$package/linked-entry"
chmod 0500 "$package/linked-entry"
exit_status=0
env -i PATH= "$package/linked-entry" || exit_status=$?
test "$exit_status" -eq 37
python -B - "$installed" "$package" <<'PYWORKSPACE'
import json
from pathlib import Path
import subprocess
import sys
from tests.test_hia_core_workspace_pipeline import executable_project

installed, package = map(Path, sys.argv[1:])
environment = {'PATH': ''}
workspaces = package / 'workspaces'
workspaces.mkdir()
for version, increment in ((6, 1), (7, 7), (8, 1), (8, 7)):
    source = workspaces / f'project-v{version}-{increment}.json'
    source.write_text(json.dumps(executable_project(increment, version)))
    with source.open('rb') as input_stream:
        compiled = subprocess.run([installed / 'hia-workspace-compile'],
                                  stdin=input_stream, capture_output=True,
                                  env=environment, timeout=20, check=True)
    assert not compiled.stderr
    obj = source.with_suffix('.o')
    obj.write_bytes(compiled.stdout)
    linked = subprocess.run([installed / 'hia-elf-link', 'start', obj],
                            capture_output=True, env=environment, timeout=20, check=True)
    assert not linked.stderr
    binary = source.with_suffix('.elf')
    binary.write_bytes(linked.stdout)
    binary.chmod(0o500)
    outcome = subprocess.run([binary], capture_output=True, env=environment, timeout=5)
    assert (outcome.returncode, outcome.stdout, outcome.stderr) == (41 + increment, b'', b'')
    print(f'{source.name}: native executable exit {outcome.returncode}')
invalid = executable_project(1)
invalid['modules'][1]['exports'] = []
refused = subprocess.run([installed / 'hia-workspace-compile'],
                         input=json.dumps(invalid).encode(), capture_output=True,
                         env=environment, timeout=20)
assert (refused.returncode, refused.stdout, refused.stderr) == (2, b'', b'')
print('unexported import: refused without object output')
PYWORKSPACE
python -B - "$installed" "$package" <<'PYPATCH'
from pathlib import Path
import subprocess
import sys
from tests.test_hia_core_patch_native import four_kinds, request_wire
from tests.test_hia_core_patch_result_cli import expected_result, split_result

installed, package = map(Path, sys.argv[1:])
patches = package / 'patches'
patches.mkdir()
base, requests = four_kinds()
for index, request in enumerate(requests):
    version = request['schema'].rsplit('.', 1)[-1]
    raw = request_wire(base, request)
    command = [installed / 'hia-patch-result', version]
    result = subprocess.run(command, input=raw, capture_output=True,
                            env={'PATH': ''}, timeout=20, check=True)
    assert (result.stdout, result.stderr) == (expected_result(base, request), b'')
    (patches / f'request-{index}.json').write_bytes(raw)
    (patches / f'result-{index}.bin').write_bytes(result.stdout)
    candidate, _ = split_result(result.stdout)
    subprocess.run([installed / 'hia-core', 'verify'], input=candidate,
                   env={'PATH': ''}, timeout=20, check=True)
    stale = {**request, 'expected_sha256': '0' * 64}
    refused = subprocess.run(command, input=request_wire(base, stale),
                             capture_output=True, env={'PATH': ''}, timeout=20)
    assert (refused.returncode, refused.stdout, refused.stderr) == (2, b'', b'')
print(f'{len(requests)} installed patch results matched, and stale requests produced no output')
PYPATCH
python -B - "$installed/hia-worker-admit" <<'PYWR'
from pathlib import Path
import struct
import subprocess
import sys
from hepta.hia_agent_store import wire
from tests.test_hia_worker_request_native import request

executable = Path(sys.argv[1])
catalog = '2' * 64
value = request({'name': '汉字', 'negative_zero': -0.0, 'decimal': 1.25}, catalog=catalog)
raw = wire(value)
digest_input = wire({key: item for key, item in value.items() if key != 'request_sha256'})

def run(header, raw):
    return subprocess.run([executable], input=header + raw, capture_output=True,
                          env={'PATH': ''}, timeout=20)

header = struct.pack('<8sQ64s', b'HIAWRA01', 4300, catalog.encode())
exact = raw.ljust(8 << 20, b' ')
for payload in (raw, exact):
    accepted = run(header, payload)
    assert (accepted.returncode, accepted.stdout, accepted.stderr) == (0, digest_input, b'')
invalid = (
    (header, wire({**value, 'request_sha256': '0' * 64}), 2),
    (header[:16] + b'a' * 64, raw, 2),
    (header[:8] + struct.pack('<Q', 639) + header[16:], raw, 2),
    (b'bad' + header[3:], raw, 2),
    (header[:64], b'', 2),
    (header, exact + b' ', 3),
)
for bad_header, payload, status in invalid:
    refused = run(bad_header, payload)
    assert (refused.returncode, refused.stdout, refused.stderr) == (status, b'', b'')
print('installed worker admission: exact digest input, full 8 MiB, invalid inputs suppressed')
PYWR
HIA_TEST_WORKER_PREPARE_EXE="$installed/hia-worker-prepare" \
  python -B -m unittest tests.test_hia_worker_prepare
HIA_TEST_CORE_TOTALITY_EXE="$installed/hia-totality-core" \
  python -B -m unittest tests.test_hia_core_admission_cli.CoreTotalityExecutableTests
env -i PATH= "$installed/hia-native" assemble < examples/hia_bootstrap/mcp_connection.hepta \
  > "$package/installed-mcp-connection.image.bin"
cmp "$RUNNER_TEMP/mcp-connection-image/mcp-connection.image.bin" "$package/installed-mcp-connection.image.bin"
HIA_TEST_MCP_CONNECTION_EXE="$installed/hia-agent-mcp-connection" \
  python -B -m unittest -v tests.test_hia_mcp_connection_native
HEPTA_HIA_PROOF_CNF_EXECUTABLE="$installed/hia-proof-cnf" \
  python -B -m unittest tests.test_hia_cnf_native.CnfStandaloneTests
python -B -m tests.test_hia_worker_terminal_runtime "$installed/hia-worker-terminal"
(
  # The native-only cold export excludes this Python observation harness.
  cd "$GITHUB_WORKSPACE"
  unset PYTHONPATH
  python -B -m tests.test_hia_core_edit_runtime "$installed"
  python -B -m tests.test_hia_core_publication_runtime "$installed"
  python -B - "$installed" "$package" <<'PYPRIVATE'
from pathlib import Path
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from tests.test_hia_program_tools import scalar_program

release, package = map(Path, sys.argv[1:])
root = package / 'private-role-directory-control'
root.mkdir(mode=0o700)
roles = root / 'public-readable-roles'
roles.mkdir(mode=0o755)
roles.chmod(0o755)
for name in ('hia', 'hia-build-object'):
    shutil.copy2(release / name, roles / name)
    assert (roles / name).read_bytes() == (release / name).read_bytes()
    assert stat.S_IMODE((roles / name).stat().st_mode) == 0o500
assert {path.name for path in roles.iterdir()} == {'hia', 'hia-build-object'}
program = scalar_program()
program['schema'] = 'hepta.hia.program.v8'
source = root / 'source.hepta'
source.write_text(json.dumps(program, sort_keys=True, separators=(',', ':')))
target = root / 'refused.so'
trace = root / 'directory-admission.strace'
result = subprocess.run([
    '/usr/bin/strace', '-f', '-s', '256', '-o', str(trace),
    '-e', 'trace=process,file,desc', str(roles / 'hia'),
    'build', str(source), '--kind', 'shared', '-o', str(target),
], capture_output=True, env={'PATH': ''}, timeout=20, check=False)
assert (result.returncode, result.stdout, result.stderr) == (4, b'', b'')
assert not os.path.lexists(target)
events = trace.read_text()
assert len(re.findall(r'(?m)^\d+\s+execve\(', events)) == 1, events
assert not re.search(r'\b(?:clone3?|fork|vfork|execveat)\(', events), events
assert re.search(r'fstat\([^\n]*st_mode=S_IFDIR\|0755', events), events
assert 'hia-build-object' not in events, events
print('Core companion directory 0755 refused before child execution and artifact publication')
PYPRIVATE
)
core_fixture=examples/hia_program/parameter_loan_return_v8.hepta
env -i PATH= "$installed/hia-core" verify < "$core_fixture"
for action in normalize inspect verify-report; do
  reference_action="$action"
  if [[ "$action" == verify-report ]]; then reference_action=verify; fi
  python -B -c 'from hepta.cli import hia_main; raise SystemExit(hia_main())' \
    "$reference_action" "$core_fixture" > "$package/core-$action-expected.json"
  env -i PATH= "$installed/hia-core" "$action" "$core_fixture" > "$package/core-$action.json"
  cmp "$package/core-$action-expected.json" "$package/core-$action.json"
done
python -B -m tests.test_hia_agent_artifact_capture_runtime \
  --executable "$installed/hia-agent-artifact-capture" --test-root "$package" \
  --manifest "$RUNNER_TEMP/agent-artifact-capture/build.json"
python -B -m tests.test_hia_agent_store_runtime \
  --executable "$installed/hia-agent-store" --module-root "$installed" \
  --initializer "$installed/hia-agent-store-init" \
  --batch "$installed/hia-agent-batch-commit" \
  --worker-request-manifest "$RUNNER_TEMP/worker-request/worker-request/manifest.json" \
  --cost-sequence "$installed/hia-sqlite-agent-cost-sequence" --test-root "$package"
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
