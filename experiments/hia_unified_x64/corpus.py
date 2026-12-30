"""Paired rerun from the frozen v2 ledger. The CLI invokes one HIA emitter."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise RuntimeError("assertions required")
HERE = Path(__file__).resolve().parent
ROOT, BIN, LEDGER = (Path(s).resolve(strict=True) for s in sys.argv[1:4])
args = sys.argv[4:]
sys.argv[:] = [sys.argv[0], str(ROOT), str(BIN.parent), *args]
SIBLING = HERE.parent
sys.path.insert(0,str(SIBLING/'hia_native_byte_exports'))
from check import load_shorten

shorten = load_shorten()
foreign = json.loads((SIBLING/'hia_native_byte_exports/exports.json').read_text())
edge = {x['path']:x['flat']['sha256'] for x in json.loads(
    (SIBLING/'hia_a64_x86_replay/replay.json').read_text())['products']}
v6 = {x['name']:x['native_v1_v2_same_sha256'] for x in json.loads(
    (SIBLING/'hia_v6_native_bridge/result.json').read_text())['programs']}


def digest(b):
    return sha256(b).hexdigest()


def run(opts, data):
    p = subprocess.run([BIN/'hia-x64',*opts],input=data,capture_output=True,
                       timeout=140,env={"LC_ALL":"C","PATH":"/usr/bin:/bin"})
    assert p.returncode == 0 and p.stdout and not p.stderr, (opts,p.returncode,p.stderr[:140])
    return p.stdout


def examine(row):
    path = row['path']
    file = ROOT/path
    original = file.read_bytes()
    short, edits = shorten(original)
    assert (len(original),len(short),edits)==(row['v1'],row['v2'],row['edits']),path
    old = row['route']
    expected = row['sha256']
    if path in foreign:
        desc = foreign[path]
        assert old=='host' and digest(original)==desc['source_sha256']
        opts = ['exports',str(desc['limit']),','.join(desc['exports'])]
        expected = desc['object_sha256']
    elif path in edge:
        assert old=='host'
        opts, expected = ['flat'],edge[path]
    elif file.name in v6:
        assert old=='host'
        opts, expected = ['v6-elf'],v6[file.name]
    elif old=='wide3':
        opts = ['exec-wide'] if original.splitlines()[0].endswith(b' selfhost_exec') else ['flat']
    else:
        opts = [{'exec':'exec-wide','flat':'flat','elf':'elf','HBR1':'bounded-flat'}[old]]
    try:
        a,b = [run(opts,data) for data in (original,short)]
        assert a==b
        if old == 'exec':
            # Compare the two explicit resource settings in the tool prologue.
            # Construct the old digest in memory only. Never edit an artifact.
            assert a[244]==80 and a[387]==48
            assert digest(a[:244]+b'\x30'+a[245:387]+b'\x10'+a[388:])==expected
            status = 'expanded_scratch'
        else:
            assert digest(a)==expected
            status = 'dedicated_native_match' if old=='host' else 'legacy_match'
    except Exception as error:
        raise ValueError(path) from error
    return dict(path=path,prior=old,command=opts,status=status,bytes=len(a),sha256=digest(a),
                v1_sha256=digest(original),v2_sha256=digest(short))


if __name__ == '__main__':
    ledger = LEDGER.read_bytes()
    assert digest(ledger)=='519b1e87d79d27df0530d8fede100823a2077041c90ff63e551ff6a3ce31f666'
    rows = list(map(json.loads,ledger.splitlines()))
    assert len(rows)==len({x['path'] for x in rows})==441
    assert subprocess.check_output(['git','-C',ROOT,'rev-parse','HEAD']).strip()==b'13127fddfeb53bae9c595f2df8f5b1cc92237fd9'
    assert not subprocess.check_output(['git','-C',ROOT,'status','--porcelain','--untracked-files=no'])
    rows.sort(key=lambda x:(x['route']!='host',-x['v1'],x['path']))
    counts = Counter()
    with ThreadPoolExecutor(max_workers=3) as pool:
        for record in pool.map(examine,rows):
            counts[record['status']]+=1
            print(json.dumps(record,sort_keys=True,separators=(',',':')),flush=True)
    assert counts==dict(legacy_match=347,expanded_scratch=74,dedicated_native_match=20)
    print('441 pairs validated',file=sys.stderr)
