"""Extend the raw/v1/v2 comparison with the equal-word AArch64 backend."""
from collections import Counter
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from canonical import authoring,asm,ROOT
from compare_views import COMPILER,emit,files_at,fixed,need,pin,REFERENCE
COST=HERE.parent/'hia_agent_costs'
sys.path.insert(0,str(COST))
import horizon,confirmation

NEXT='7d96c9e54585fd892b5c29338acd584831f9af23'
DIRECT='e3f454af4e76421b3d3a9013b083d52c3658aec2cce435ab0781054e455441fe'
QEMU='532b2c75f44749d4c6db3e5f578a76488bfcd7a261289a89675d2ced24a0bd3c'
ANCESTOR='9bbbb280f8d7d32bfd81b16146c3ab3b5775d558d3e21d93f914216bb7287576'
PINS={
  "examples/hia_selfhost_capacity/advance/extract.hepta": [
    "1f6024fe54e34197805cb3b4d48d59ad23d00fc9a68d37884c09cfa6bfb06e8e",
    "0263f2e6d6df2b2077a805e44e33e4cb393b433de5443f2912997ee502257bec"
  ],
  "examples/hia_selfhost_capacity/advance/resize.hepta": [
    "f133726552683599a2753c2b37a6d2ce19db5f3146e7d017bdbc1563ab678d3e",
    "4ffb5742e46167c924cf7e2aa78f06698d0a361648108b901b56df12d4bfd65f"
  ],
  "examples/hia_selfhost_capacity/calls/body.hepta": [
    "dbad5a29779cbdf7780172bd37f07c4f6ce6785905e86fc0e353a9047bebf361",
    "930cfd35cfd3040ef058def7b40f67d68432626a2c0ef611f7dec572f9235b00"
  ],
  "examples/hia_selfhost_capacity/calls/resize.hepta": [
    "e2c6679dc251bcd8a22cc9f0e90ae84e62e49393946c09e8763bab8b2323c448",
    "3c39c9142a2017871e26b9e54bf83d5c618bb540e53007133d11be1e65a52a97"
  ],
  "experiments/hia_a64_apple_kit/apple.hepta": [
    "cd8cd4e4fbc77fd756356d5979f5027838eb797c2c1597e45e1d916f06cd18e4",
    "204d96510bce7932fff6f1dbe7e4ddbc879182c33e77d6e0a5b6fb56b89e7ee5"
  ],
  "experiments/hia_a64_jni/shared.hepta": [
    "0652441fca95a82735e4c15dd2097fd363887ab49d6f0aa0200d81a27f81f291",
    "b7556877a90070e0387dcac9ec81e4a444d3ad25cc3474131ac591e72f34bb96"
  ],
  "experiments/hia_agent_costs/horizon.hepta": [
    "ce2ca1de421c83d3fff75bf6d9a57a093e9dc4866a88ba050dc92331c1c3d40c",
    "92f45b47d40e206df6c1bef2e48991aebb788b41d06a68f847a1f8d60f4f97e1"
  ],
  "experiments/hia_agent_costs/paired.hepta": [
    "02b723a1188b0f6a99fe17768629379e82b576b24dcc62a0f36c12b2ba6c25c0",
    "79be3775837da1bc8a359ecc503b1e57568052bc76f947d0b8af93b5b3c9b8f4"
  ],
  "experiments/hia_windows_kit/windows.hepta": [
    "54d356959b328c499ca2cb37dc0f6c407644512d994f807cc98b0f02061c8d17",
    "22f2b32e1beff880b8a57894ef1ed98aff33d8cc826eca54694a90efaed65c9f"
  ]
}


def run(x,arm,qemu,flat):
    for path,h in ((x,COMPILER),(arm,DIRECT),(qemu,QEMU)):
        fixed(path,h)
    past=json.loads(fixed(HERE/'source.json',REFERENCE))
    prior=json.loads(fixed(HERE/'additions.json',ANCESTOR))
    total,now=files_at(NEXT)
    old={r['path']:r['source'] for r in past['rows']}
    old.update({r['path']:r['source'] for r in prior['results'].values()})
    need(len(old)==554 and set(now)-set(old)==set(PINS),'input changes')
    need(all(old[path]==pin(now[path]) for path in old),'base')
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
        def published(d,identity):
            return json.loads(fixed(HERE.parent/d/'observation.json',identity))
        adv=ROOT/'examples/hia_selfhost_capacity/advance'
        def sums(file):
            return {name:val for val,name in (s.split() for s in file.read_text().splitlines())}
        meta=sums(adv/'input.sha256')
        want=sums(adv/'output.sha256')
        author=now['examples/hia_selfhost_capacity/borrowed/author.hepta']
        for k in ('table','registry','constructor'):
            trial('advance/resize',fixed(adv/(k+'.len'),meta[k+'.len'])+author,want[k+'.author.hepta'])
        trial('calls/resize',author,'9224f4fa213b99f5f6ba63ee5b29b6eb391012d83b786f56fc2a2385d6b6448c')
        for prefix,alias in zip(('nominal_json','composite_constructor_owner','composite_constructor_render',
                'composite_types','composite_function_admit','composite_outer_owner','composite_outer_render',
                'composite_function_render'),('f0','c0','r0','t0','a0','b0','x0','y0'),strict=True):
            f=prefix+'.hepta.flat'
            body=fixed(flat/f,meta[f])
            trial('advance/extract',body,want[alias])
            if alias in ('a0','b0'):
                trial('calls/body',body,want[alias])
        ios=published('hia_a64_apple_kit','e2aa65dc792a883b5f3641a2bb3446e2300b0a3b3f47260b3177c9d9e30627ab')
        jni=published('hia_a64_jni','19376720487863c34a0f3855994a6d9e91deab9bce51b426fc83ef88b347651f')
        win=published('hia_windows_kit','910db7871346cc7e84d420a333ce53f4dae2ccee0380b1cefd7766d1bba7df86')
        bridge={(r['plan'],r['mode']):r for r in jni['rows']}
        objkey='hia_a64_leaf/object'
        objpath=prior['results'][objkey]['path']
        for i,cmd in enumerate(([x],[qemu,arm])):
            rc,image=emit(cmd,now[objpath],tmp)
            need(not rc and pin(image)==prior['results'][objkey]['products'][i],'object producer')
            tool=Path(tmp)/('obj-'+str(i))
            tool.write_bytes(image)
            tool.chmod(0o500)
            programs.setdefault(objkey,[]).append(cmd[:-1]+[tool])
        for a,w in zip(ios['rows'],win['rows'],strict=True):
            plan=a['plan']
            j=bridge[plan,'fold']
            need(w['plan']==plan and a['fold']['elf_object']==j['object'],'same plan')
            request=(plan+':combine').encode()
            elf=trial(objkey,request,j['object'])
            trial('hia_a64_jni/shared',elf,j['library']['sha256'])
            for target,(name,*_) in ios['targets'].items():
                for kind,field in enumerate(('object','archive')):
                    trial('hia_a64_apple_kit/apple',pack('<QQ',int(target),kind)+elf,
                          a['fold']['targets'][name][field])
            for machine,(name,*_) in win['targets'].items():
                for kind,field in enumerate(('object','library')):
                    trial('hia_windows_kit/windows',pack('<QQ',int(machine),kind)+request,w[name][field])
        rates=horizon.batch.freeze()
        jobs=horizon.examples()
        cases=json.loads(fixed(COST/'paths.json','6436ed1e07daa8ae7cba5a04eac7766320f649816bf681022164ecdc7ab92c4b'))
        samples,_=confirmation.observations()
        for row in cases['cases']:
            calls=[horizon.batch.frame(dict(jobs[k],proposal_mask=0),rates) for k in row['periods']]
            body=b''.join(horizon.MAGIC+f[8:] for f in calls)
            need(pin(body)==row['request'],'old request')
            trial('hia_agent_costs/horizon',body,pin(pack('<Q'+'Q'*len(calls),row['projected_ns'],*row['path'])))
            pairs=samples[row['name']]['pairs']
            for fee in (0,25597225,25597226,confirmation.LIMIT):
                trial('hia_agent_costs/paired',confirmation.encode(pairs,fee),
                      pin(pack('<5Q',*confirmation.predicted(pairs,fee))))
    need(set(x['name'] for x in logs)==set(results)|{objkey},'all tools called')
    return dict(schema='hia.experimental.compact-platform.v1',prior=prior['head'],head=NEXT,paths=total,hia=len(now),
                results=results,counts=Counter(item['name'] for item in logs),calls=len(logs),
                ordered=pin(json.dumps(logs,sort_keys=True,separators=(',',':')).encode()),
                prior_manifest=ANCESTOR,source=pin(Path(__file__).read_bytes()),
                cumulative_assembly=prior['cumulative_assembly']+len(results),
                cumulative_explicit=prior['cumulative_explicit']+len(results),
                comparisons=4*len(results),arm=DIRECT,x86=COMPILER,qemu=QEMU,physical=False)


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve() for p in sys.argv[1:])),indent=2,sort_keys=True))
