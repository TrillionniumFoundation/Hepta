"""Rebuild the five new .hepta inputs since the original checkout."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

if not __debug__:
    raise RuntimeError("assertions required")
ROOT, BIN = (Path(p).resolve(strict=True) for p in sys.argv[1:])
HERE = Path(__file__).resolve().parent
sys.argv[:] = [sys.argv[0],str(ROOT),str(BIN.parent)]
sys.path.insert(0,str(HERE.parent/'hia_native_byte_exports'))
from check import load_shorten
from hepta.hia_agent_assembly import assemble_program

shorten=load_shorten()
rows=[]
for key,mode in [('hia_a64_start_native/start.hepta','flat'),
                 ('hia_a64_runtime_native/runtime.hepta','flat'),
                 ('hia_x64_additional/version.hepta','exec-wide'),('hia_x64_allocator/emit.hepta','exec-wide'),('hia_x64_allocator/size.hepta','elf')]:
    raw=(HERE.parent/key).read_bytes()
    v2,_=shorten(raw)
    expected=assemble_program(raw)
    assert expected.canonical_bytes==assemble_program(v2).canonical_bytes
    x,y = (subprocess.run([BIN/'hia-x64',mode],input=b,capture_output=True,
                          timeout=95,check=True,env={'LC_ALL':'C','PATH':'/usr/bin:/bin'})
           for b in [raw,v2])
    assert not x.stderr and not y.stderr and x.stdout and x.stdout==y.stdout
    rows.append(dict(path='experiments/'+key,command=[mode],bytes=len(x.stdout),
                     v1_sha256=sha256(raw).hexdigest(),v2_sha256=sha256(v2).hexdigest(),
                     sha256=sha256(x.stdout).hexdigest()))
print(json.dumps(rows,indent=2,sort_keys=True))
