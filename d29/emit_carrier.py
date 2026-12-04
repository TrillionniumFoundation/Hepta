#!/usr/bin/env python3
"""Materialize a deterministic carrier for subsequent full Git byte equality."""
import importlib.util
import json
from pathlib import Path
import sys

root = Path('/workspace/scratch/a0c846c577cc/d29-original-delivery-custody-v1')
spec = importlib.util.spec_from_file_location('custody_packet_author', root / 'build_packet.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
index = json.loads((root / 'INDEX.json').read_bytes())
label, ordinal = sys.argv[1], int(sys.argv[2])
payload = index['payloads'][label]
row = payload['carriers'][ordinal]
with (root / 'original' / payload['path']).open('rb') as stream:
    stream.seek(row['offset'])
    decoded = stream.read(row['decoded']['bytes'])
assert module.pin(decoded) == row['decoded']
raw = module.carrier(label, row['offset'], decoded)
assert module.pin(raw) == row['carrier']
directory = Path('/tmp/d29-original-delivery-custody-a0c846c577cc-v1/fresh-git')
path = directory / row['path']
path.parent.mkdir(parents=True, exist_ok=True)
if path.exists():
    assert path.read_bytes() == raw
else:
    with path.open('xb') as stream:
        stream.write(raw)
# This existing file is admitted only after the caller fetches the complete
# immutable Git blob and compares every character with these exact bytes.
sys.stdout.buffer.write(raw)
