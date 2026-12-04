"""Restore pinned original data to a new directory; never executes an artifact."""
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


source = Path(__file__).resolve().parent
index = json.loads((source / 'INDEX.json').read_bytes())
destination = Path(sys.argv[1]).resolve()
destination.mkdir(exist_ok=False, parents=True)
packet = bytearray()
for part in index['parts']:
    carrier = (source / part['path']).read_bytes()
    assert pin(carrier) == part['carrier']
    assert carrier.endswith(b'\n') and b'\n' not in carrier[:-1]
    raw = base64.b64decode(carrier[:-1], validate=True)
    assert pin(raw) == part['raw'] and len(packet) == part['offset']
    packet.extend(raw)
assert pin(packet) == index['archive']
target = destination / 'f24-root/original-failures'
target.mkdir(parents=True)
with tarfile.open(fileobj=io.BytesIO(packet), mode='r:gz') as archive:
    actual = archive.getmembers()
    assert [m.name for m in actual] == [m['path'] for m in index['members']]
    for member, expected in zip(actual, index['members']):
        rel = PurePosixPath(member.name)
        assert member.isfile() and not rel.is_absolute() and '..' not in rel.parts
        raw = archive.extractfile(member).read()
        assert pin(raw) == {k: expected[k] for k in ('bytes','sha256','git_blob')}
        path = target.joinpath(*rel.parts)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
supplemental = json.loads((source / 'SUPPLEMENTAL.json').read_bytes())
raw = (source / 'construction-build-plan.json').read_bytes()
assert pin(raw) == supplemental['construction_build_plan']
meta = destination / supplemental['original_decoder_metadata_path']
meta.parent.mkdir(parents=True, exist_ok=True)
with meta.open('xb') as stream:
    stream.write(raw)
print(json.dumps({'restored_members': len(actual), 'all_complete_member_pins_equal': True,
                  'data_root': str(target), 'decoder': str(target / 'decode_original_journals.py'),
                  'native_artifacts_executed': False}, indent=2))
