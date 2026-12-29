"""Rebuild 12 typed HIA producers and compare every output to a fixed reference."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from hepta import hia_agent_assembly as asm

BASE='2a3041aed4440beca6ba8e26febfd737043f50bbb9d150840de2ee63e42913d5'
COMPILER='f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a'
SUMMARY='2f97712215efd0eb04cff412e900541aea829b4f6d9793dc19b7bd10901629bc'


def pin(data):
    return sha256(data).hexdigest()


def need(test,what):
    if not test:
        raise ValueError(what)


def prefix(tag,mode,buf):
    return struct.pack('<QQ',tag,mode)+buf


def emit(path,buf,cwd,invalid=False):
    run=subprocess.run([path],input=buf,cwd=cwd,env={'PATH':''},timeout=60,capture_output=True)
    need(not run.stderr and run.returncode==(2 if invalid else 0) and bool(run.stdout)!=invalid,
         (path.name,len(buf),run.returncode,invalid))
    return run.stdout


def run(x86,source_dir,out):
    need(pin(x86.read_bytes())==COMPILER,'compiler')
    baseline=HERE.parent/'hia_multi_leaf/native/links.json'
    need(pin(baseline.read_bytes())==BASE,'prior source')
    plans=sorted(v['plan'] for v in json.loads(baseline.read_bytes())['rows'])
    prior=json.loads((HERE/'typed_experiment.json').read_bytes())['interpreted_derived_emitters']
    need(len(set(plans))==len(plans)==62 and prior['ordered_records_sha256']==SUMMARY,'plans')
    out.mkdir(mode=0o700)
    producers={}
    issued={}
    counts=[0,0]
    rows=[]
    with TemporaryDirectory() as tmp:
        for w in (32,64):
            tools={}
            for kind in ('x86','xlink','arm','jni','apple','win'):
                k=kind+str(w)
                raw=(source_dir/(k+'.hepta')).read_bytes()
                need(pin(raw)==prior['source_sha256'][str(w)][kind],k)
                doc=asm.assemble_program(raw)
                normal=asm.render_assembly(doc).encode()
                need(asm.assemble_program(normal).canonical_bytes==doc.canonical_bytes,'canonical')
                image=emit(x86,raw,tmp)
                need(image==emit(x86,normal,tmp),'representation')
                tools[kind]=Path(tmp)/k
                tools[kind].write_bytes(image)
                tools[kind].chmod(0o500)
                producers[k]=dict(source=pin(raw),image=pin(image),core=doc.sha256,bytes=len(image))
                print(k,doc.sha256,file=sys.stderr,flush=True)
            issued[w]=tools
        for i,plan in enumerate(plans):
            for w in (32,64):
                t=issued[w]
                p=(plan+':combine').encode()
                x=emit(t['x86'],p,tmp)
                a=emit(t['arm'],p,tmp)
                built=dict(x86=x,xlink=emit(t['xlink'],x,tmp),arm=a,jni=emit(t['jni'],a,tmp))
                for tag,k in [(1,'macos'),(2,'ios'),(7,'simulator'),(0x8664,'winX64'),(0xaa64,'winArm')]:
                    apple=tag<8
                    for mode in (0,1):
                        built[k+('Lib' if mode else '')]=emit(t['apple' if apple else 'win'],
                                                             prefix(tag,mode,a if apple else p),tmp)
                summaries={}
                for name,data in built.items():
                    summaries[name]=[len(data),pin(data)]
                    (out/f'{i}-{w}-{name}').write_bytes(data)
                    counts[0]+=1
                rows.append([plan,w,summaries])
                other=issued[96-w]
                changed=a[:64]+bytes([a[64]^1])+a[65:]
                bad=p[:1]+b'*'+p[2:]
                for tool,buf in [(other['jni'],a),(other['apple'],prefix(2,1,a)),(t['jni'],changed),
                                 (t['apple'],prefix(1,1,changed)),(t['x86'],bad),(t['arm'],bad),
                                 (t['win'],prefix(0x8664,1,bad)),(t['win'],prefix(0xaa64,1,bad))]:
                    emit(tool,buf,tmp,True)
                    counts[1]+=1
    serialized=json.dumps(rows,separators=(',',':')).encode()
    need(pin(serialized)==SUMMARY and counts==[1736,992],'independent interpreter')
    (out/'index.json').write_bytes(serialized)
    return dict(schema='hia.experimental.typed-native.v1',compiler=COMPILER,plans=len(plans),
                producer_core_checked=True,producer_host='linux-x86_64',producers=producers,outputs=counts[0],
                refused=counts[1],ordered_records_sha256=SUMMARY,driver=pin(Path(__file__).read_bytes()),
                final_payload_executed=False,wide_mcp=False,default_changed=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),sort_keys=True,indent=2))
