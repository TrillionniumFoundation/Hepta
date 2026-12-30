"""Pinned 60-file extension of the original 502-file Hepta inventory."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack_from
from unittest.mock import patch
import argparse
import json
import os
import platform
import resource
import sys
import tempfile
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
MIB=1<<20
MASK=(1<<64)-1
EXTRA='06e2ff908893c2faa072259c0b4e09dc2f0b50f723c78bc628d00b622e953c98'
ORIGINAL='271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
MORE='f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1'
PINS={
 'hia_dispatch_release/cross.py':'353a5adb0591e74792c3cba138e7daf7f7dafebb9f306db184fd4286057f0fed',
 'hia_x64_allocator/limits.py':'f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26',
 'hia_x64_allocator/check_link.py':'c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e',
 'hia_complete_entries/replay_entries.py':'c6303adaae5df83ad5a36f8f75452ede9e12d6792e8d2d6f47cb5eb9b3fa7c6c',
}
GUARD=bytes(range(17,33))


def need(ok,why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def pin(path,expected):
    raw=path.read_bytes()
    need(digest(raw)==expected,'identity: '+str(path))
    return raw


def q(*values):
    return pack('<'+'Q'*len(values),*(v&MASK for v in values))


def word(data,at=0):
    return unpack_from('<Q',data,at)[0]


def u(x):
    return pack('<I',x)


def inventory(root):
    exp=root/'experiments'
    primary=pin(exp/'hia_complete_nominal/native-pairs.jsonl',ORIGINAL)
    more=pin(exp/'hia_x64_additional/products.json',MORE)
    baseline={r['path']:r['v1_sha256'] for r in map(json.loads,primary.splitlines())}
    baseline.update({r['path']:r['source_sha256'] for r in json.loads(more)['products']})
    rows=json.loads(pin(exp/'hia_dispatch_release/additional.json',EXTRA))['additional']
    paths={r['path'] for r in rows}
    need(len(baseline)==502 and len(paths)==len(rows)==60 and not paths.intersection(baseline),'inventory')
    need(sorted(paths)==[r['path'] for r in rows],'order')
    for path,sha in baseline.items():
        pin(root/path,sha)
    need(sum(bool(row['header']) for row in rows)==23,'explicit buffer exports')
    for row in rows:
        pin(root/row['path'],row['source'])
    return rows


def parse(optional=False):
    p=argparse.ArgumentParser(description=__doc__)
    names=['root','compiler','scratch']
    if optional:
        names+=['extended','help-source','coff','source64']
    for key in names:
        p.add_argument('--'+key,type=lambda p:Path(p).resolve(strict=True),required=True)
    return p.parse_args()


@contextmanager
def setup(args):
    global root,exp,rows,entry
    root=args.root
    exp=root/'experiments'
    need(sys.platform=='linux' and platform.machine()=='x86_64' and os.sysconf('SC_PAGESIZE')==4096,'Linux ABI')
    for limit,target in [(resource.RLIMIT_CORE,0),(resource.RLIMIT_AS,1536*MIB),(resource.RLIMIT_CPU,900)]:
        n=min(x for x in (target,*resource.getrlimit(limit)) if x>=0)
        resource.setrlimit(limit,(n,n))
    rows=inventory(root)
    for path,sha in PINS.items():
        pin(exp/path,sha)
    pin(root/'tools/generate_hia_native_filter.py','28ab8964f5ff1531cdf035abdc1eae1466b7297a563931f2925b602ca0aec480')
    pin(root/'hepta/hia_agent_assembly.py','2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7')
    pin(root/'hepta/hia_program_runtime.py','db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0')
    pin(root/'hepta/hia_program.py','be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11')
    pin(root/'hepta/hia_program_composite.py','937e76e8c77622120cb0851a1535198e04e28eb91dbb9d53a0650dc073d50a8c')
    sys.path[:0]=[str(exp/'hia_x64_allocator'),str(exp/'hia_complete_entries'),str(root)]
    import replay_entries
    entry=replay_entries
    with tempfile.TemporaryDirectory(dir=args.scratch) as folder,patch.dict(os.environ,{},clear=True):
        scratch=Path(folder)
        compiler=entry.private(scratch/'compiler',pin(args.compiler,entry.COMPILER))
        packer=pin(root/'examples/hia_bootstrap/native_filter_packer.hepta',
                   '63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d')
        compiled=entry.build(compiler,packer.replace(b' native_filter_packer\n',b' selfhost_exec\n',1))
        need(digest(compiled)==entry.PACKER,'trusted packer')
        entry.private(scratch/'packer',compiled)
        observer=entry.build(compiler,pin(exp/'hia_complete_entries/observe.hepta',entry.SOURCE))
        need(digest(observer)==entry.OBSERVER,'trusted observer')
        entry.private(scratch/'observer',observer)
        entry.init(root,exp/'hia_x64_allocator',scratch)
        yield


def compile_only(row,raw):
    from hepta.hia_agent_assembly import assemble_program
    need(digest(raw)==row['source'],'fixed source')
    program=assemble_program(raw)
    obj=entry.build(entry.COMPILER_PATH,bytes.fromhex(row['header'])+raw)
    need(digest(program.canonical_bytes)==row['core'] and digest(obj)==row['output'] and
         len(obj)==row['output_bytes'],'compiler difference')
    return program,obj


def source(i):
    row=rows[i]
    return pin(root/row['path'],row['source'])


def entry_raw(i):
    return compile_only(rows[i],source(i))[1]


class Trial:
    def __init__(self,i):
        from check_link import parts
        self.idx=i
        self.row=rows[i]
        self.path=self.row['path']
        self.raw=source(i)
        self.program,obj=compile_only(self.row,self.raw)
        doc=self.program.as_dict()
        fn=doc['functions'][0]
        self.symbols={}
        if self.row['header'] or doc.get('exports'):
            body,self.symbols,relocations=parts(obj)
            need(not relocations and self.symbols and all(0<x<len(body) for x in self.symbols.values()),'leaf object')
            self.kind='relocatable'
        else:
            need([p['type'] for p in fn['params']]==['readbuf','mutbuf','mutbuf'] and
                 fn['returns']==['u32'],'three buffers')
            self.symbols={fn['name']:0}
            if doc['module']=='selfhost_exec':
                need(digest(obj[:96]+bytes(16)+obj[112:542])==entry.PREFIX and
                     unpack_from('<QQ',obj,96)==(len(obj),len(obj)),'startup')
                self.kind='exec'
                body=obj[542:]
            else:
                self.kind='flat'
                body=obj
            need(body.startswith(entry.PROLOGUE),'entry prologue')
        self.body=body
        self.checks=[]
        self.abi={f['name']:[p['type'] for p in f['params']]+f['returns'] for f in doc['functions']
                  if f['name'] in self.symbols}
        need(self.abi.keys()==self.symbols.keys(),'export names')
        if self.row['header']:
            symbol,=self.symbols
            need(bytes.fromhex(self.row['header'])==b'HBE1'+u(65535)+b'exports('+symbol.encode()+b')\n',
                 'explicit buffer declaration')

    def reference(self,name,args,budget):
        from hepta.hia_program_runtime import _Machine,_Owner,_View
        need(0<budget<=90_000_000 and name in self.symbols,'budget')
        machine=_Machine(self.program,budget,MIB,None,128)
        call=[]
        buffers=[]
        for kind,arg in zip(self.abi[name][:-1],args,strict=True):
            if kind in ('readbuf','mutbuf'):
                data=bytearray(arg)
                call.append(_View(_Owner(-1-len(buffers),data),kind=='mutbuf'))
                buffers.append(data)
            else:
                need(kind in ('u8','u32','u64') and type(arg) is int and 0<=arg<1<<int(kind[1:]),'argument')
                call.append(arg)
        value,=machine.invoke(machine.functions[name],call)
        facts=machine.resources()
        need((not buffers or buffers[0]==args[0]) and facts.pop('loans_started')==facts.pop('loans_ended')
             and not any(facts.values()),'VM memory')
        return value,buffers,machine.steps

    def compare(self,adapter,data,expected,label,name,steps,budget,denied):
        target=entry.filtered(adapter+self.body)
        path=entry.SCRATCH/('case-'+str(self.idx)+'-'+str(len(self.checks)))
        entry.private(path,target)
        pin(path,digest(target))
        result=entry.limited_entry(path,data,False)
        need(result.returncode==0 and not result.stderr and result.stdout==expected,
             ('native readback',self.path,label,result.returncode,len(result.stdout),len(expected)))
        item=dict(case=label,symbol=name,denied=denied,initial=digest(data),readback=digest(result.stdout),
                  bytes_sent=len(data),bytes_compared=len(expected),steps=steps,budget=budget,adapter=digest(target))
        self.checks.append(item)
        return item

    def buffers(self,label,data,o=65536,w=65536,*,budget=3_000_000,denied=False):
        need(self.kind in ('exec','flat') and len(data)<=8*MIB and o+w+4<=8*MIB and min(o,w)>0,'shape')
        name,=self.symbols
        status,(_,out,work),steps=self.reference(name,[data,bytes(o),bytes(w)],budget)
        # Forward the read-only slice, declare the two exact caller buffers,
        # preserve the call alignment, and return all output and scratch bytes.
        hx=bytes.fromhex
        end=hx('48 83 c4 08 5e 5f 48 81 c7')+u(o)+hx('b9')+u(w)+hx('f3 a4 ab b8')+u(o+w+4)+hx('c3')
        code=hx('b9')+u(o)+hx('41 b9')+u(w)+hx('52 41 50 48 83 ec 08 e8')+u(len(end))+end
        check=self.compare(code,data,bytes(out)+bytes(work)+u(status),label,name,steps,budget,denied)
        check.update(capacity=[o,w],result=status,output=digest(out),state=digest(work))
        return status,out,work,check

    def report(self):
        need({r['symbol'] for r in self.checks if not r['denied']}==set(self.symbols) and
             len({r['case'] for r in self.checks})==len(self.checks),'untested export')
        return dict(index=self.idx,path=self.path,source=self.row['source'],image=self.row['output'],
                    core=self.row['core'],header=self.row['header'],format=self.kind,text=digest(self.body),
                    abi=self.abi,checks=self.checks)


def main():
    with setup(parse()):
        import samples_extra
        failed=[]
        for i in (53,54,*(k for k in range(60) if k not in (53,54))):
            test=None
            try:
                test=Trial(i)
                samples_extra.run(test)
                row=test.report()
            except Exception as exc:
                failed.append(i)
                row=dict(index=i,error=repr(exc)[:340],checks=[] if test is None else test.checks)
            print(json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
        need(not failed,failed)


if __name__=='__main__':
    sys.modules['extension']=sys.modules[__name__]
    main()
