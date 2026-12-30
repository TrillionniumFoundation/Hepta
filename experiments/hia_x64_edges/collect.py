"""Rebuild a pinned collection of machine outputs, without running them."""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

LEDGER = "271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681"
if not __debug__:
    raise RuntimeError("assertions required")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(ledger):
    data = ledger.read_bytes()
    assert digest(data) == LEDGER
    rows = list(map(json.loads, data.splitlines()))
    assert len(rows) == len({row['path'] for row in rows}) == 441
    return rows


def build(root, cli, out, row):
    data = (root / row['path']).read_bytes()
    assert digest(data) == row['v1_sha256']
    product = subprocess.run([cli, *row['command']], input=data, capture_output=True,
                             check=True, timeout=150, env={'LC_ALL':'C', 'PATH':'/usr/bin:/bin'})
    assert not product.stderr and digest(product.stdout) == row['sha256']
    assert len(product.stdout) == row['bytes']
    with (out / digest(data)).open('xb') as destination:
        destination.write(product.stdout)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ['root', 'cli', 'ledger', 'out']:
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    args.out.mkdir(mode=0o700, exist_ok=False)
    rows = load(args.ledger)
    unique = {}
    for row in rows:
        prev = unique.setdefault(row['v1_sha256'], row)
        assert (row['sha256'], row['command']) == (prev['sha256'], prev['command'])
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda r: build(args.root, args.cli, args.out, r), unique.values()))
    print(f'{len(unique)} distinct sources for {len(rows)} files')
