"""Cross-check every supported needle on a real host. Only pinned tool inputs run."""
from ctypes import CDLL, c_uint64, c_void_p, create_string_buffer, addressof
from pathlib import Path
import runpy
import sys
import tempfile
import subprocess
import json
import os
import random
import struct

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check import digest, need, request, native, PIN


def library(path, data):
    path.with_suffix('.o').write_bytes(data)
    subprocess.run(['gcc','-nostdlib','-shared','-Wl,-z,defs,-z,noexecstack,-z,now',
                    '-o',path,path.with_suffix('.o')], check=True, timeout=20)
    f = CDLL(str(path)).both
    f.argtypes = [c_void_p,c_uint64]
    f.restype = c_uint64
    return f


def test(assembler, directory, scan):
    flags = [set(s.split()) for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('flags')]
    need(flags and all({'avx512f','avx512bw','popcnt'} <= f for f in flags), 'unsupported CPU')
    seed = '21b29fee067e4f9b6d88c1f8a52c8a2396fcc11919a80e11f541aaa3832d1cdc'
    need(digest(assembler.read_bytes()) == seed, 'seed')
    base = runpy.run_path(str(scan/'propose.py'))['candidate'](1).encode('ascii')
    need(digest(base)=='00226eacc72933da08b0562669e3b70e6ee5fa152f9d5cb659b9fc8bc801a4b4', 'input')
    products = json.loads((HERE/'products.json').read_bytes())
    image = native(assembler, (HERE/'mask.hepta').read_bytes())
    need(digest(image) == PIN, 'emitter')
    emit = directory/'mask'
    emit.write_bytes(image)
    emit.chmod(0o500)
    rows, emitted, original = [], {}, {}
    for n in (1,2,4):
        for byte in range(256):
            packet = request(base,n,byte)
            obj = native(emit,packet)
            rows.append([n,byte,digest(packet),digest(obj),digest(obj[64:64+products['samples'][{1:0,2:1,4:2}[n]]['text_bytes']])])
            emitted[n,byte] = obj
            if n == 1:
                framed = b'HBE1' + struct.pack('<I',65535) + b'exports(both)\n' + packet[10:]
                original[byte] = native(assembler,framed)
    need(digest(json.dumps(rows, separators=(',',':')).encode()) == products['ledger'], 'object binding')
    originals = [digest(d) for d in original.values()]
    need(len(set(originals)) == 256 and originals[10]=='dad17aa3aa2c06b28ca89d37a70436404fbf0306754be66f9ff571c2e8e2aed7', 'baseline')
    rng = random.Random(781249)
    result = bytearray()
    calls = 0
    for needle in range(256):
        funcs = [library(directory/f'plain-{needle}.so',original[needle])]
        funcs.extend(library(directory/f'v{n}-{needle}.so',emitted[n,needle]) for n in (1,2,4))
        data = bytes(range(256))*3 + bytes([needle])*512 + rng.randbytes(66000)
        buf = create_string_buffer(data)
        for i in range(64+7):
            start = (needle+i*17)%64
            n = 64*((needle+i)%9)+i if i < 64 else (0,1,255,256,257,4095,65535)[i-64]
            block = data[start:start+n]
            counts = block.count(needle) | (sum((b & 192)!=128 for b in block)<<16)
            result.extend(struct.pack('<I',counts))
            need(all(f(addressof(buf)+start,n)==counts for f in funcs), (needle,start,n))
            calls += len(funcs)
    return dict(seed=seed, baseline_objects=256, vector_objects=768, calls=calls, bytes_checked=256,
                results=digest(result), originals=digest(json.dumps(originals).encode()), ledger=products['ledger'])


if __name__=='__main__':
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp:
        result = test(Path(sys.argv[1]).resolve(),Path(tmp),Path(sys.argv[2]).resolve())
    print(json.dumps(result,indent=2,sort_keys=True))
