"""Re-encode the baseline contract as bounded canonical JSON and verify its identity."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


if __name__ == '__main__':
    os.umask(0o077)
    original, compact = map(Path,sys.argv[1:])
    raw = original.read_bytes()
    if sha256(raw).hexdigest() != '4042b0e06e2600b0ae5828779a97e5b1ca57c5b7b601c66e663fcdab3b98d016':
        raise ValueError('expected the original pinned baseline')
    value = json.loads(raw)
    data = json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False).encode()
    if (len(data) > 2*1024*1024 or sha256(data).hexdigest() !=
            '2879afddda15215f420ad8085ddfcc5d55d4a8152d2398c6c97b5150d12779f1' or json.loads(data) != value):
        raise ValueError('bounded contract identity')
    with compact.open('xb') as out:
        out.write(data)
    print(sha256(data).hexdigest())
