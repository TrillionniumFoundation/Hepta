"""Compare a fixed scalar caller against the source VM on Linux x86-64."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path.cwd()))
from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program

CALLER = 'bf79bee9e1524d8e49b0df738207f716507442cb83063b31bcb869eef14abc57'
OBJECT = 'e304b4e2ce2ea8f47f06c23fa2badb0d605ebeb109f52f932ab91a1e813c8fd4'
COMPILER = 'a65737305209059cdac6bf5a6d4cb92f6ef55c89c191fbb3b65d605a195f1d08'


def need(ok,message):
    if not ok:
        raise ValueError(message)


def pinned(path,pin):
    raw = path.read_bytes()
    need(sha256(raw).hexdigest()==pin,path.name)
    return raw


def run(out):
    source = pinned(Path(__file__).parent/'caller.v4.fixture',CALLER)
    need(source==pinned(out/'caller.v4.fixture',CALLER),'source')
    name = 'length_after_forward'
    verified = verify_program(source)
    need(verified.as_dict()['exports']==[name],'public scalar entry')
    command = out/'second/compiler'
    pinned(command,COMPILER)
    image = pinned(out/'caller.o',OBJECT)
    fresh = subprocess.run([command],input=b'composite\n'+source,capture_output=True,
                           check=True,timeout=180,env={'PATH':''})
    need(not fresh.stderr and image==fresh.stdout,'current object')
    sizes = list(range(257))+[1023,1024,1025,4095,4096,4097,65535,65536]
    with TemporaryDirectory() as td:
        workspace = Path(td)
        obj = workspace/'caller.o'
        so = workspace/'caller.so'
        obj.write_bytes(image)
        subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',so,obj],
                       cwd=td,check=True,timeout=20,env={'PATH':'/usr/bin:/bin'})
        binary = ctypes.CDLL(str(so))
        need(not hasattr(binary,'view'),'no public view')
        invoke = getattr(binary,name)
        invoke.restype = ctypes.c_size_t
        invoke.argtypes = [ctypes.c_size_t]
        for size in sizes:
            reference = execute_program(verified,name,[size])
            need(reference['status']=='returned' and list(reference['values'])==[size],
                 'source execution '+str(size))
            need(invoke(size)==size,'object execution '+str(size))
    return dict(schema='hepta.hia.selfhost-capacity.origins-behavior.v1',
                compiler_sha256=COMPILER,object_sha256=OBJECT,source_sha256=CALLER,
                canonical_sha256=verified.sha256,entry=name,cases=len(sizes),
                sizes=sizes,helper_exported=False,
                driver_sha256=sha256(Path(__file__).read_bytes()).hexdigest())


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
