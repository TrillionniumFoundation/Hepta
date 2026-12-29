"""Validate the HIA scalar linker independently before any measured calls."""
import _ctypes
import ctypes
from itertools import product
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE)]
from check import OBJECT, FUSED, PIN, POLICY, core_for, read, require, digest, invoke, verify, link, _explicit_selection
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_safe_core import SELFHOST_MULTI_U8_LAYOUT
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact

LINKER = '9f5cd35da1c19efbf50177905a029cc5da446aed94c8f049a20e553ec113fb78'
LINK_SOURCE = '5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418'


def observe(obj, image, policy, plan, work):
    path = work/'tested.so'
    path.write_bytes(image)
    raw, _, fd = _pin_native_artifact(path)
    n = (len(plan)+1)//2
    library = None
    try:
        require(raw==image,'incorrect sealed input')
        library=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL | os.RTLD_NOW)
        fn=library.combine
        fn.argtypes=[ctypes.c_uint64]*n
        fn.restype=ctypes.c_uint64

        def bind():
            r=bind_loaded_safe_core_artifact(obj,image,'combine',fd,fn,artifact_layout=policy['artifact_layout'])
            require(r['exact_sealed_file_bytes_observed'] and r['exact_live_executable_bytes_observed'],
                    'different mapping')
            return r

        prior=bind()
        calls=0
        # Exhaust both u8 pairs, then one set of five edge values per independent input.
        inputs=range(256) if n==2 else (0,1,127,128,255)
        signs=[1]+[1 if c=='+' else -1 for c in plan[1::2]]
        for values in product(inputs,repeat=n):
            want=sum(x*k for x,k in zip(values,signs,strict=True)) & 255
            for high in (0,0xffffffffffffff00):
                require(fn(*(x | high for x in values))==want,'RAX or argument position')
                calls+=1
        require(bind()==prior,'live image changed')
        return dict(calls=calls,rx=prior['loaded_executable_sha256'],bytes=prior['loaded_executable_bytes'])
    finally:
        try:
            if library is not None:
                _ctypes.dlclose(library._handle)
        finally:
            os.close(fd)


def run(classic,fused,root):
    _explicit_selection()
    seeds=read(classic),read(fused)
    require([digest(t) for t in seeds]==[PIN,FUSED],'compilers')
    program=read(HERE/'link.hepta')
    require(digest(program)==LINK_SOURCE,'changed HIA source')
    core=assemble_program(program)
    ld=Path(shutil.which('ld') or '').resolve(strict=True)
    pin=digest(ld.read_bytes())
    a,b=[invoke(c,program,root) for c in seeds]
    require(a==b and digest(a)==LINKER,'different linker')
    producer=invoke(seeds[1],read(HERE/'object.hepta'),root)
    require(digest(producer)==OBJECT,'object generator')
    prior=json.loads(read(HERE/'observation.json'))
    require(len(prior['rows'])==62 and pin==prior['linker'],'comparison inventory')
    rows=[]
    total=0
    controls=[]
    for i,r in enumerate(prior['rows']):
        plan=r['plan']
        n=(len(plan)+1)//2
        fn=core_for(plan)
        wire=render_assembly(fn).encode()
        require(fn.sha256==r['core'] and assemble_program(wire).sha256==fn.sha256,'source changed')
        row=dict(plan=plan,core=fn.sha256)
        for label,raw,policy in [('ordinary',invoke(seeds[1],wire,root),dict(artifact_layout=SELFHOST_MULTI_U8_LAYOUT)),
                                 ('fold',invoke(producer,(plan+':combine').encode(),root),POLICY)]:
            stamp=label+str(i)
            image=invoke(a,raw,root)
            ref=link(root,stamp,ld,raw)
            require(image==ref,'different GNU ld output for '+stamp)
            proof=verify(fn,root,stamp,raw,image,n,policy)
            if label=='fold':
                require(digest(image)==r['elf'] and proof['queries']==r['queries'],'changed optimized product')
            live=observe(raw,image,policy,plan,root)
            total+=live['calls']
            row[label]=dict(object=digest(raw),image=digest(image),queries=proof['queries'],live=live)
            if not i:
                controls.append(raw)
        rows.append(row)
    require(digest(ld.read_bytes())==pin,'changed reference')
    tool=root/'checked-link'
    tool.write_bytes(a)
    tool.chmod(0o500)
    wrong=[]
    for obj in controls:
        sh=len(obj)-448
        sym=(64+int.from_bytes(obj[sh+96:sh+104],'little')+7)&~7
        def change(offset):
            return obj[:offset]+bytes([obj[offset]^1])+obj[offset+1:]
        packets=[b'',obj[:-1],obj+b'\0',obj[:sym+73]+b'0'+obj[sym+74:]]
        packets.extend(change(i) for i in (0,16,18,40,62,sym+24,sym+48,sym+54,sym+64,
                                            sym+72,sh,sh+72,sh+88,sh+96,sh+128,sh+256,len(obj)-1))
        for packet in packets:
            r=subprocess.run([tool],input=packet,capture_output=True,cwd=root,env={'PATH':''},timeout=10)
            require(r.returncode==2 and not r.stderr and not r.stdout,'unexpected object admission')
            wrong.append(digest(packet))
    return dict(schema='hia.experimental.single-export-linker.v1',compiler=[PIN,FUSED],
        driver=digest(read(Path(__file__))),source=LINK_SOURCE,core=core.sha256,linker=LINKER,
        linker_bytes=len(a),reference_ld=pin,reference_calls=len(rows)*2,plans=len(rows),
        queries=len(rows)*10,malformed_inputs=wrong,observed_calls=total,rows=rows,
        production_activated=False,whole_linker_correctness_proved=False)


if __name__=='__main__':
    with TemporaryDirectory() as directory:
        print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]),Path(directory)),
                         indent=2,sort_keys=True))
