"""Extend the 491-file comparison by a strict superset. Run only seven pinned tools."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from canonical import authoring,asm,ROOT
from compare_views import DIRECT,COMPILER,emit,files_at,fixed,need,pin,REF,QEMU,REFERENCE

NEXT='03e98186f73dcb61712ba0cb001b44bf012439a7'
PINS={
    'examples/hia_selfhost_capacity/functions/bind.hepta':(
        'dfd4a9c57a4584b43b3bd2a95c1232a05e83b0873f6cfe51916b8f6cbb431231',
        '316dca3f23050bab854e27e0a56f2d8e488132474b3c263b899876b2ed31412b'),
    'examples/hia_selfhost_capacity/functions/resize.hepta':(
        'a1af44db1cc8220daf644301031ed03a6d5c7e340ef58a71df198c55c514d013',
        '36885f183dd2ee30ef6c541260d335dba046710d6cf0f635730503de4fcc17e7'),
    'examples/hia_selfhost_capacity/parameters/resize.hepta':(
        '963508dd5b4d80424ce852a35f980fa9b4ae135d78889e8a58144b69be0a745a',
        '9d1851de770dc868ff31c11f4cce18d4bc1a8880a16230add76d45950b12b07d'),
    'experiments/hia_a64_leaf/link.hepta':(
        '1c0201aedcbb06766e26cb4bfc2704daa65556e13b6f76feec40202c3508c9ee',
        '9495043ca09a4ae5a1736e4fe316f93617d1fdd73da27d85d43689ae2012026c'),
    'experiments/hia_a64_leaf/object.hepta':(
        '29eb2326a9ec86378a90adf024c2028ef66c51f01fd8cb7dae9cf65c44c298c9',
        '21b85545cc605fad8cc144e5df65f1e34b49e89621b83e22ead9aed9cb8cf5af'),
    'experiments/hia_a64_wide/workspace.hepta':(
        'f22dbeb68e23048aae37c124b2d673b34c10cab20adc87a3e2bdbb95ee8baa26',
        'd5176ff293a6b4de1f99f2a8a02971c49fa275869289cc76048c526e02a5612c'),
    'experiments/hia_compact/compact.hepta':(
        '7b53a7a73e2e77ec79071e06731db0418a56cc117d79586e11bc7a7c9284c02c',
        '9566a13e0e6cdb64b65dd1d21dd4f5b030e1b37786efb7b3aad1b89462c2e999'),
}


def run(x,arm,qemu):
    for path,h in ((x,COMPILER),(arm,DIRECT),(qemu,QEMU)):
        fixed(path,h)
    past=json.loads(fixed(HERE/'source.json',REFERENCE))
    before=files_at(REF)[1]
    total,now=files_at(NEXT)
    need(before.items()<=now.items() and set(now)-set(before)==set(PINS),'input changes')
    need({r['path']:r['source'] for r in past['rows']}=={p:pin(raw) for p,raw in before.items()},'base')
    results={}
    logs=[]
    with TemporaryDirectory() as tmp:
        programs={}
        for path,digests in PINS.items():
            raw=now[path]
            need(raw.splitlines()[0].endswith(b' selfhost_exec'),path)
            core=asm.assemble_program(raw)
            orig,short,forms=authoring(core,asm)
            commands=[]
            for i,cmd in enumerate(([x],[qemu,arm])):
                images=[emit(cmd,text,tmp) for text in (raw,orig.encode(),short.encode())]
                rc,image=images[0]
                need(rc==0 and pin(image)==digests[i] and images==[images[0]]*3,path+' machine')
                tool=Path(tmp)/(str(len(programs))+'-'+str(i))
                tool.write_bytes(image)
                tool.chmod(0o500)
                commands.append(cmd[:-1]+[tool])
            name='/'.join(path[:-6].split('/')[-2:])
            need(name not in programs,path)
            programs[name]=commands
            results[name]=dict(path=path,source=pin(raw),core=core.sha256,products=digests,
                               normal=pin(orig.encode()),compact=pin(short.encode()),forms=forms)
        def trial(key,body,want=None):
            p,q=[emit(cmd,body,tmp) for cmd in programs[key]]
            need(p==q and p[0]==0 and p[1],key)
            value=p[1]
            if want:
                need(pin(value)==want,key+' independent result')
            logs.append(dict(name=key,request=pin(body),response=pin(value),bytes=len(value)))
            return value
        author=now['examples/hia_selfhost_capacity/borrowed/author.hepta']
        trial('parameters/resize',author,'64df1893647e2759450d7767c1b4cd9f16fe28374af5c32a7c1e27a37d826eee')
        trial('functions/resize',author,'10a0c33963d2484dfd39a1fbdb21770db5f8336d806c1a0b144072258497a0f6')
        source=ROOT/'examples/hia_selfhost_capacity/functions'
        packet=b''.join((source/(k+'.hia.inc')).read_bytes() for k in ('payload','registry','dispatch'))
        packet+=trial('functions/bind',(source.parent/'parameters/task.hia.inc').read_bytes())
        for key in ('function_admit','outer_owner'):
            packet+=trial('functions/bind',now['examples/hia_bootstrap/composite_'+key+'.hepta'])
        need(pin(packet)=='714d1afc2582539c45824b834a5fa927115dea81bc40cd3c0c200887b18b4b04','admission')
        wide=json.loads((HERE.parent/'hia_a64_wide/observation.json').read_bytes())
        for key in ('bounded','wide'):
            trial('hia_a64_wide/workspace',now['experiments/hia_wide_direct/'+key+'.hepta'],
                  wide['programs'][key]['explicit_arm']['sha256'])
        leaf=json.loads((HERE.parent/'hia_a64_leaf/observation.json').read_bytes())
        for row in leaf['rows']:
            result=trial('hia_a64_leaf/object',(row['plan']+':combine').encode(),row['fold']['object_sha256'])
            trial('hia_a64_leaf/link',result,row['fold']['image_sha256'])
        for name,r in results.items():
            original=asm.render_assembly(asm.assemble_program(now[r['path']])).encode()
            trial('hia_compact/compact',original,r['compact'])
    need(set(x['name'] for x in logs)==set(results),'all tools called')
    return dict(schema='hia.experimental.compact-delta.v1',prior=REF,head=NEXT,paths=total,hia=len(now),
                results=results,calls=logs,prior_manifest=REFERENCE,source=pin(Path(__file__).read_bytes()),
                cumulative_assembly=491+len(results),cumulative_explicit=120+len(results),
                comparisons=4*len(results),arm=DIRECT,x86=COMPILER,qemu=QEMU,physical=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),indent=2,sort_keys=True))
