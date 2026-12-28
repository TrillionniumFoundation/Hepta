"""Read-only verification of a quiescent private Worker database, no service imports."""
import collections
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import sqlite3
import sys


def need(test, message):
    if not test:
        raise ValueError(message)


def wire(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      allow_nan=False, separators=(',', ':')).encode()


def digest(raw):
    return sha256(raw).hexdigest()


def check(root):
    root = root.absolute()
    db = root / 'state.sqlite3'
    need(root.resolve(strict=True) == root and root.stat().st_uid == os.getuid()
         and (root.stat().st_mode & 0o077) == 0, 'private root')
    need(db.is_file() and not db.is_symlink() and db.stat().st_uid == os.getuid(), 'database')

    def snapshot():
        for suffix in ('-wal', '-journal'):
            extra = Path(str(db) + suffix)
            need(not extra.exists() or (extra.is_file() and extra.stat().st_size == 0),
                 'journal not empty')
        return digest(db.read_bytes())

    initial = snapshot()
    con = sqlite3.connect(db.as_uri() + '?mode=ro&immutable=1', uri=True)
    try:
        need(con.execute('PRAGMA integrity_check').fetchall() == [('ok',)], 'integrity')
        seen = []
        for key, body, tool, state, raw in con.execute(
                'SELECT key,digest,tool,state,response FROM requests ORDER BY key'):
            answer = json.loads(raw)
            need(state == 'completed' == answer['status'] and answer['request_id'] == 'r-' + body
                 and wire(answer) == raw.encode(), 'incomplete or changed durable request')
            seen.append([key, body, tool, digest(wire(answer))])
        costs = []
        for tool, owner, wall_ns, status in con.execute(
                'SELECT tool,request_id,wall_ns,status FROM costs ORDER BY sequence'):
            need(status == 'completed' and int(wall_ns) > 0, 'attempt')
            costs.append([tool, owner])
        contexts = con.execute('SELECT attempts FROM contexts').fetchall()
        need(contexts == [(1,)], 'candidate count')
        for table in ('leases', 'slots', 'versions'):
            need(con.execute('SELECT count(*) FROM ' + table).fetchone() == (0,), table)
        counts = collections.Counter(row[2] for row in seen)
        need(counts == dict(hia_artifact=4, hia_context=1, hia_candidate=1, hia_verify=2,
                            hia_emit=1), 'request counts')
        need(sum(tool == 'hia_emit' for tool, key in costs) == 1, 'duplicate emit cost')
        objects = 0
        hashes = set()
        for h, kind in con.execute('SELECT sha256,kind FROM artifacts'):
            need(re.fullmatch('[0-9a-f]{64}', h), 'artifact digest format')
            if h in hashes:
                continue
            path = root / 'artifacts' / h
            need(path.resolve(strict=True) == path and path.is_file(), 'artifact file')
            raw = path.read_bytes()
            need(digest(raw) == h, 'stored artifact hash')
            hashes.add(h)
            if h == '6af2c2c76e9db504a7545068e84e25592cd984ecfae55b0e587cd79c00503b99':
                need(len(raw) == 7496, 'stored object')
                objects += 1
        need(objects == 1, 'stored word')
    finally:
        con.close()
    need(initial == snapshot(), 'database changed')
    return {'schema': 'hepta.audit.hia-private-store-check.v1',
            'os': platform.system(), 'arch': platform.machine(),
            'python': list(sys.version_info[:3]), 'sqlite': sqlite3.sqlite_version,
            'requests': len(seen), 'requests_sha256': digest(wire(seen)),
            'costs': len(costs), 'costs_sha256': digest(wire(costs)),
            'database_sha256': initial, 'verified_hashes': len(hashes),
            'mutations': dict(counts), 'candidate_attempts': 1, 'emit_charges': 1,
            'published_slots': 0, 'leases': 0, 'versions': 0}


if __name__ == '__main__':
    print(wire(check(Path(sys.argv[1]))).decode())
