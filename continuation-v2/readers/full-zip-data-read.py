"""Read official CI ZIP bytes as data; never import or execute artifact content."""
import hashlib
import json
from pathlib import Path
import time
import zipfile


def read_all(root):
    root = Path(root)
    archive = root / 'original.zip'
    started = time.monotonic()
    inventory = []
    selected = []
    with zipfile.ZipFile(archive) as source:
        names = [item.filename for item in source.infolist()]
        if len(names) != len(set(names)):
            raise ValueError('duplicate original ZIP member')
        for item in source.infolist():
            name = item.filename
            retain = (item.file_size <= 2 * 1024 * 1024 and
                      (name.endswith(('.receipt', '.json', '.log', '.stdout', '.stderr'))
                       or 'observer/' in name))
            retained = []
            digest = hashlib.sha256()
            count = 0
            with source.open(item) as stream:
                while True:
                    chunk = stream.read(1024 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
                    count += len(chunk)
                    if retain:
                        retained.append(chunk)
            if count != item.file_size:
                raise ValueError('incomplete original ZIP member')
            record = {'path': name, 'bytes': count,
                      'sha256': digest.hexdigest(), 'crc32': f'{item.CRC:08x}',
                      'crc_verified': True}
            inventory.append(record)
            if retain:
                target = root / 'selected' / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b''.join(retained))
                selected.append(record)
    raw = archive.read_bytes()
    report = {'schema': 'hepta.original-ci-full-zip-data-read.v1',
              'archive': {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()},
              'member_count': len(inventory),
              'decoded_bytes': sum(row['bytes'] for row in inventory),
              'elapsed_seconds': time.monotonic() - started,
              'all_members_full_crc_and_sha256': True,
              'artifact_content_executed': False,
              'inventory': inventory, 'selected': selected}
    (root / 'full-read.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({key: value for key, value in report.items()
                      if key not in ('inventory', 'selected')}, sort_keys=True), flush=True)


if __name__ == '__main__':
    read_all('/tmp/hia-fu16-source48-a0c846c577cc-v2')
    read_all('/tmp/hia-fu17-verified-a0c846c577cc-v2')
