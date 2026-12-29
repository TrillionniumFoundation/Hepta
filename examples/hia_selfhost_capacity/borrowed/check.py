"""Build and exercise the 17 pinned direct entry objects from 12 unchanged modules."""
from collections import Counter
import ctypes as ct
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
HISTORY = HERE.parent/'residual'
sys.path[:0] = [str(HERE), str(HISTORY)]
from corpus import NEW, OLD, ROOT, asm, authoring, need, digest, verify_program
from exercise import controls, buffers, trap
from hepta.hia_program_native import IMPORTS, inspect_object_symbols


def snapshot(build):
    def git(*args):
        return subprocess.check_output(['git','--no-optional-locks',*args]).decode().strip()
    head = git('rev-parse','HEAD')
    need(head=='12e3f4f69129d92593fc5a3c87b5bb4a3cd3e992' and not git('status','--porcelain'),'snapshot')
    pins = {
        build/'tuples':OLD,
        build/'borrowed':NEW,
        HERE/'corpus.py':'403b585d7f0d5229dc3a0c78fe0fbff6e402560b5da380abbd28f65491a99c2b',
        HERE/'plans.json':'8811dd3a3569bb7671799ae5da1333d37b93fd71f13a71148fd08ac074a7a25d',
        HISTORY/'audit.json':'de912b7332fc55ccebf8a024ac3b2e1eaf5a90de3f7db8811aa4f479a7490665',
        HISTORY/'execution.json':'5faa0d788d4f0e556b8584a7bc07f254338744b804a061f95dd5928253505706',
        HISTORY/'exercise.py':'4a45ef1bb7414093fdf670afae84d896f3a42cf54c1a4f2bc703d7a6f9dabfd0',
    }
    for path,pin in pins.items():
        need(digest(path.read_bytes())==pin,'changed input '+path.name)
    return head


def compile_object(tool, data, code, directory):
    p = subprocess.run([tool],input=data,cwd=directory,capture_output=True,env={'PATH':''},timeout=20)
    need(not p.stderr and p.returncode==code and bool(p.stdout)==(code==0),
         'unexpected admission '+tool.name+' '+str(p.returncode)+' '+digest(data))
    if code==0:
        symbols = inspect_object_symbols(p.stdout,'ELF64',62)
        need(symbols['defined']=={'f0'} and symbols['undefined']<=IMPORTS,'ELF symbols')
    return p.stdout


def link(directory, stem, data):
    obj = Path(directory)/(stem+'.o')
    image = obj.with_suffix('.so')
    obj.write_bytes(data)
    subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,obj],
                   cwd=directory,check=True,timeout=20,env={'PATH':'/usr/bin:/bin'})
    return image


def compare_text(directory, data, adapted, core, wrapper, entry):
    """Check function order, the encoded call target and all original function bytes."""
    names = [f['name'] for f in core.as_dict()['functions']]
    prior = asm.assemble_program(wrapper).as_dict()['functions']
    need(prior[-len(names):]==core.as_dict()['functions'],'historical body')
    target = names.index(entry)
    def decode(raw, extra):
        obj = Path(directory)/'compare.o'
        obj.write_bytes(raw)
        def run(*args):
            return subprocess.check_output(args,cwd=directory,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'},timeout=20)
        run('/usr/bin/objcopy','-O','binary','--only-section=.text',obj,'compare.bin')
        body = obj.with_suffix('.bin').read_bytes()
        decoded = run('/usr/bin/objdump','-d','--no-show-raw-insn',obj).decode()
        starts,calls = [],[]
        for line in decoded.splitlines():
            fields = line.split()
            if len(fields)<3 or not fields[0].endswith(':'):
                continue
            if fields[1:]==['push','%rbp']:
                starts.append(int(fields[0][:-1],16))
            elif fields[1]=='call':
                site = int(fields[0][:-1],16)
                dest = int(fields[2],16)
                need(body[site]==0xe8 and site+5+int.from_bytes(body[site+1:site+5],'little',signed=True)==dest,
                     'direct displacement')
                calls.append((site,dest))
        need(starts[0]==0 and len(starts)==1+extra+len(names),'function map')
        first = starts[1+extra]
        selected = [d for s,d in calls if s<first<=d]
        need(selected==[starts[1+extra+target]],'selected function')
        return body[first:],first,selected[0]
    direct,start,address = decode(data,0)
    earlier,old_start,old_address = decode(adapted,len(prior)-len(names))
    need(direct==earlier and address-start==old_address-old_start,'changed machine body')
    return dict(body_sha256=digest(direct),body_bytes=len(direct),entry_index=target,
                call_target=address,wrapper_bytes=start,adapted_wrapper_bytes=old_start)


def run(build, historical):
    head = snapshot(build)
    old,new = build/'tuples',build/'borrowed'
    plans = {r['stem']:r for r in json.loads((HERE/'plans.json').read_bytes())}
    tests = {r['stem']:r for r in json.loads((HISTORY/'execution.json').read_bytes())['trials']}
    rows = [r for r in json.loads((HISTORY/'audit.json').read_bytes())['rows']
            if r['error']==5 and not any(p['key']=='scalar' for p in r['products'])]
    counts,observed = Counter(),[]
    with tempfile.TemporaryDirectory() as cwd:
        for r in rows:
            raw = (ROOT/r['name']).read_bytes()
            core = verify_program(raw) if r['kind']=='json' else asm.assemble_program(raw)
            v1,v2,_ = authoring(core,asm)
            source = v1.encode() if r['kind']=='json' else raw
            need(core.sha256==r['core'] and digest(raw)==r['sha256'] and source==v1.encode(),'source')
            counts[r['kind']+'_modules'] += 1
            for tool in (old,new):
                compile_object(tool,source,2,cwd)
            for p in r['products']:
                stem = p['stem']
                plan = plans.pop(stem)
                header = (plan['mode']+'('+plan['entry']+')\n').encode()
                print(stem,plan['entry'],file=sys.stderr,flush=True)
                compile_object(old,header+source,2,cwd)
                data = compile_object(new,header+source,0,cwd)
                need(digest(data)==plan['sha256'] and compile_object(new,header+v2.encode(),0,cwd)==data,
                     'direct object')
                wrapper = (historical/(stem+'.hepta')).read_bytes()
                need(digest(wrapper)==p['source'],'adapted source')
                adapted = compile_object(new,wrapper,0,cwd)
                need(digest(adapted)==p['sha256'] and len(adapted)==p['size']>len(data),'adapted object')
                check = compare_text(cwd,data,adapted,core,wrapper,plan['entry'])
                image = link(cwd,stem,data)
                if r['profile']=='existing':
                    result = dict(cases=controls(ROOT,r['name'],p['key'],image,None),traps=0)
                else:
                    result = buffers(ct.CDLL(str(image)),p['kind'])
                need(tests[stem]==dict(name=r['name'],stem=stem,sha256=p['sha256'],**result),
                     'historical workload')
                counts.update(objects=1,calls=result['cases'],traps=result['traps'],
                              adapted_bytes=len(adapted),direct_bytes=len(data))
                observed.append(dict(name=r['name'],source_sha256=r['sha256'],wire_sha256=digest(header+source),
                                     adapted_sha256=p['sha256'],bytes=len(data),saved=len(adapted)-len(data),
                                     **plan,**check,**result))
    need(not plans and len(rows)==12 and len(observed)==17,'coverage')
    need(head==snapshot(build),'changed snapshot')
    return dict(schema='hepta.hia.selfhost-capacity.borrowed-execution.v1',head=head,
                counts=counts,observations=observed,compiler_sha256=NEW,previous_sha256=OLD,
                timing_measured=False,release_default_changed=False,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
