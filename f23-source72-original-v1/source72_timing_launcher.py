"""Create-only staging of this reviewed source diagnosis and immutable data."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tarfile

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-source72-timing-a0c846c577cc-v1')
DRIVER_SHA = '14fbc61ac23550e203d830f722bcff8c2e17c587e07f6ecebe4a52a0871ef792'
DATA_SHA = '340234ecf2e735266fca936c83ceeae9946fb0cf2100622067c00eb5d48c40f9'
ALLOWED = {'complete-inputs.json', 'source-before.json', 'input-manifest.json',
           'expected-observations.jsonl', 'expected-case-terminals.jsonl',
           'expected-raw-tracebacks.jsonl'}
request = json.load(sys.stdin)
assert set(request) == {'driver_utf8', 'payload_base64'}
driver = request['driver_utf8'].encode()
data = base64.b64decode(request['payload_base64'], validate=True)
assert len(driver) == 16076 and hashlib.sha256(driver).hexdigest() == DRIVER_SHA
assert len(data) == 161776 and hashlib.sha256(data).hexdigest() == DATA_SHA
with tarfile.open(fileobj=io.BytesIO(data), mode='r:xz') as tar:
    members = tar.getmembers()
    assert len(members) == 6 and {row.name for row in members} == ALLOWED
    assert all(row.isfile() and Path(row.name).name == row.name for row in members)
    assert sum(row.size for row in members) < 20 << 20
    BASE.mkdir(mode=0o700, exist_ok=False)
    inputs = BASE / 'input'
    inputs.mkdir(mode=0o700, exist_ok=False)
    for row in members:
        raw = tar.extractfile(row).read()
        assert len(raw) == row.size
        with (inputs / row.name).open('xb') as f:
            os.fchmod(f.fileno(), 0o600)
            f.write(raw)
        assert (inputs / row.name).read_bytes() == raw
path = BASE / 'source72_timing_driver.py'
with path.open('xb') as f:
    os.fchmod(f.fileno(), 0o600)
    f.write(driver)
assert path.read_bytes() == driver
manifest = json.loads((inputs / 'input-manifest.json').read_bytes())
for name, expected in manifest['files'].items():
    raw = (inputs / name).read_bytes()
    assert expected == {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
os.execv(sys.executable, [sys.executable, '-I', '-B', str(path), '--role', 'owner'])
