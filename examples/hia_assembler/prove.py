"""Check the bytes emitted by the standalone assembler against a separately parsed Core."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_selfhost import _sealed_executable, _run, _inspect_executable
from hepta.hia_selfhost_scalar_shared import _admit, _explicit_selection, MAX_OBJECT_BYTES
from hepta.hia_safe_core import validate_safe_core_artifact
from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT

PIN='6fad199ad6e0f7b7c0e1bc3cc893d4c6b04146bf83995b8cea0f0fa2feec9cd4'
FLAGS=['-m','elf_x86_64','-shared','-z','defs','-z','noexecstack','-z','relro','-z','now',
       '--build-id=none','--hash-style=both']


def require(ok,label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    with path.open('rb') as stream:
        data=stream.read((1<<20)+1)
    require(0<len(data)<=(1<<20),'input size')
    return data


def prove(assembler,source):
    _explicit_selection()
    code=read(assembler)
    require(digest(code)==PIN,'unrecognized assembler')
    _inspect_executable(code)
    raw=read(source)
    checked,fn=_admit(assemble_program(raw))
    require(checked.as_dict().get('exports')==[fn['name']],'one explicit u8 export required')
    tool=Path(shutil.which('ld') or '').resolve(strict=True)
    version=subprocess.check_output([tool,'--version'],timeout=5).splitlines()[0].decode()
    require(version.startswith('GNU ld '),'GNU ld required')
    tool_pin=digest(tool.read_bytes())
    with tempfile.TemporaryDirectory() as directory:
        tmp=Path(directory)
        fd,seals=_sealed_executable(code)
        try:
            obj,receipt=_run(fd,raw,30,tmp)
        finally:
            os.close(fd)
        require(receipt['stdin_sha256']==digest(raw) and receipt['stdout_sha256']==digest(obj)
                and receipt['leader_reaped'] and 0<len(obj)<=MAX_OBJECT_BYTES,'native capture')
        (tmp/'program.o').write_bytes(obj)
        subprocess.run([tool,*FLAGS,'program.o','-o','program.so'],check=True,cwd=tmp,
                       timeout=30,env={'PATH':'','LC_ALL':'C'},stdin=subprocess.DEVNULL)
        elf=read(tmp/'program.so')
        queries=tmp/'queries'
        proof=validate_safe_core_artifact(checked,obj,elf,artifact_layout=SELFHOST_SCALAR_LAYOUT,
                                         timeout_ms=15000,query_directory=queries)
        require(proof['status']=='smt_validated' and proof['complete'] is True and
                len(proof['obligations'])==5,'incomplete proof')
        checks=[]
        for r in proof['obligations']:
            require(r['result']==r['expected'] and digest((queries/r['query_file']).read_bytes())==r['query_sha256'],
                    'missing or different query')
            checks.append({k:r[k] for k in ('name','result','expected','query_sha256')})
        require(read(tmp/'program.o')==obj and read(tmp/'program.so')==elf and
                read(source)==raw and read(assembler)==code and digest(tool.read_bytes())==tool_pin,
                'source, tool or output changed')
    return dict(assembler=PIN,driver=digest(HERE.joinpath('prove.py').read_bytes()),
                source=digest(raw),core=checked.sha256,entry=fn['name'],artifact_layout=SELFHOST_SCALAR_LAYOUT,
                object_sha256=digest(obj),object_bytes=len(obj),shared_sha256=digest(elf),shared_bytes=len(elf),
                linker=dict(sha256=tool_pin,version=version,flags=FLAGS),sealed=seals,
                captured=receipt['execution'],obligations=checks,
                generated_program_executed=False,adoption_authorized=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assembler',type=Path)
    parser.add_argument('source',type=Path)
    args=parser.parse_args()
    print(json.dumps(prove(args.assembler,args.source),sort_keys=True,indent=2))
