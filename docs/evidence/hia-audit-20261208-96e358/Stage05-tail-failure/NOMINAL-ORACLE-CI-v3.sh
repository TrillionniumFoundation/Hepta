python -B - "$compiler" "$RUNNER_TEMP/hia-cold.json" "$RUNNER_TEMP/core-edit" <<'PY'
import json
import os
from hashlib import sha256
from pathlib import Path
import stat
import sys
from tools.build_hia_core_edit import ROOT, build
from tools.build_hia_nominal_constructor import COMPONENTS

compiler, cold, output = (Path(value).resolve() for value in sys.argv[1:])
roles = {COMPONENTS[role]: role for role in ('owner', 'render', 'types')}
assert len(roles) == 3
captured = {}

def retain(source, body):
    if source not in roles:
        return
    assert type(body) is bytes
    previous = captured.setdefault(source, body)
    assert previous == body, source

built = build(output, compiler, cold, release_only=True,
              retain_compiled_image=retain)
assert built == output
assert set(captured) == set(roles)
receipt = json.loads((output / 'build.json').read_bytes())
compiler_sha256 = sha256(compiler.read_bytes()).hexdigest()
assert receipt['compiler_sha256'] == compiler_sha256
assert receipt['cold_report_sha256'] == sha256(cold.read_bytes()).hexdigest()
for source, body in captured.items():
    assert receipt['compile_receipts'][source] == {
        'source_sha256': sha256((ROOT / source).read_bytes()).hexdigest(),
        'compiler_sha256': compiler_sha256,
        'produced_sha256': sha256(body).hexdigest(),
        'produced_bytes': len(body),
    }, source
oracle = output / 'nominal-constructor'
directory = oracle.lstat()
assert stat.S_ISDIR(directory.st_mode) and stat.S_IMODE(directory.st_mode) == 0o700
assert directory.st_uid == os.getuid()
for source, role in roles.items():
    with (oracle / (role + '.image.bin')).open('xb') as stream:
        stream.write(captured[source])
        os.fchmod(stream.fileno(), 0o400)
for source, role in roles.items():
    path = oracle / (role + '.image.bin')
    mode = path.lstat().st_mode
    assert stat.S_ISREG(mode) and stat.S_IMODE(mode) == 0o400
    assert path.read_bytes() == captured[source]
print(output)
PY
