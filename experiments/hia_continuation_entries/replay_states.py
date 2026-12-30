"""Replay control continuations only on the fixed object and ledger fixtures."""
from collections import Counter
from contextlib import contextmanager
from functools import lru_cache
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import argparse
import ctypes
import json
import os
import platform
import struct
import sys
import tempfile

BRIDGES={
    'hia_core_lowering_native':'1318348b9c435dd8481281f7616ca5f33b498ddcd59f864e8beea1c07d9712d6',
    'hia_core_emitter_native':'7823b44924666a31ddc60fc8fa67da10ac98bc5ea575863dc9b8c53f63bd0a1a',
    'hia_machine_object_native':'3dbde86e89e1fd3202d209cca9cb0e3c07b9fd0e55c43cf0bfc2178e5d742d59',
    'hia_byte_wrapper_native':'a090a59b49296aa5ab94cc90a2e61f01e91d452350c3cb6a08c66480d1dc3368',
    'hia_execution_observation_native':'3e0256ce0a4cc80ce8d1331db531894f7b1ab2744a1d7f2b9e831a82f6732858',
    'hia_machine_elf':'c577ec1ef6cb1fb1e0bf58db2df66ae1b29c0685d40477c7d6d1a0ff37b09e31',
    'hia_machine_plan':'9d79d2a80d474af87b1ba77fb1087b92b7e0f5167e3ffe9e633fdcb873cd95b1',
    'hia_native_byte_abi':'65393efd9d0fee950b45e06976f07c917e77843ad6ba151e39f20c763e54be39',
    'hia_program_native':'a2f8a0cd2bb9e70e2f8604be0b4a1cfd4915a5f57678b392c458d97fe4530d72',
    'hia_program_runtime':'db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0',
    'hia_agent_assembly':'2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7',
    'hia_opcodes':'89b65445d62f2b2c1476a8b70bb7dddf432aedba9bc021793c66cdcb5e705a75',
    'hia_host_import':'f58b477c044929b8228fc7dc30f66ba33c377654c521098c2f2bdbfe9a93af93',
    'hia_native_helpers':'9c70153d11a86b2d1cb9f5c97627fd04a335ed76ae2c8713aecc8099a2f49dc5',
}
SUPPORT={
    'replay.py':'22fa841e2f860ec4ce8dc5a0b2c933065539868e671e7f8bb06126f18f6bf4ea',
    'samples.py':'4a04f8d42a7f753dacc7bf089545967388dcaf1893585722e179859b47c2b304',
    'units.py':'7ee4c1084cac853e164d613bbd66ed80b494150f0535c8ac649e2fbdcecb0b59',
    'packing.py':'38af388858fff590ccb83841524f2fb672b4ea93733315b9ad6108eeab2c18f4',
    'author.py':'f320748921a8bab4034c10c6232bfede30477c64215533bf6bf839865db8d6e4',
    'remaining.jsonl':'b9429b80f838008d32f72707ba24be2f6993346faaec16924f95b816487fe40c',
}
OWNER={
    'core_lowering':('NativeCoreLowering','hia_program_native'),
    'core_emitter':('NativeCoreEmitter','hia_program_native'),
    'machine_object':('NativeMachineObject','hia_machine_elf'),
    'execution_observation':('NativeExecutionObservation','hia_opcodes'),
    'byte_wrapper':('NativeByteWrapper','hia_native_byte_abi'),
}
MIB=1<<20


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok,why):
    if not ok:
        raise ValueError(why)


def pin(file,sha):
    raw=file.read_bytes()
    need(digest(raw)==sha,str(file))
    return raw


@contextmanager
def setup(args):
    global e,replay,root
    root=args.root
    for name,sha in SUPPORT.items():
        pin(args.tests/name,sha)
    for name,sha in BRIDGES.items():
        pin(root/'hepta'/(name+'.py'),sha)
    pin(args.allocator/'limits.py','f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    pin(root/'tools/generate_hia_native_filter.py','28ab8964f5ff1531cdf035abdc1eae1466b7297a563931f2925b602ca0aec480')
    sys.path.insert(0,str(args.tests))
    import replay
    e=replay.load(args.entries)
    ledger={r['path']:r for r in map(json.loads,pin(args.ledger,e.LEDGER).splitlines())}
    prior={r['path']:r['elf'] for r in map(json.loads,pin(args.entries/'entries.jsonl',replay.PRIOR).splitlines())}
    missing={r['path'] for r in map(json.loads,pin(args.tests/'remaining.jsonl',SUPPORT['remaining.jsonl']).splitlines())
             if r['purpose']=='object-state'}
    need(len(ledger)==441 and len(prior)==420 and len(missing)==42,'inventory')
    sys.path.insert(0,str(args.allocator))
    with tempfile.TemporaryDirectory(dir=args.scratch) as tmp,patch.dict(os.environ,{},clear=True):
        stage=Path(tmp)
        compiler=e.private(stage/'compiler',pin(args.compiler,e.COMPILER))
        pack=pin(root/'examples/hia_bootstrap/native_filter_packer.hepta',
                 '63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d')
        pack=pack.replace(b' native_filter_packer\n',b' selfhost_exec\n',1)
        wire=pin(args.tests/'wire.hepta',replay.WIRE)
        need(wire==replay.author.source().encode(),'adapter source')
        for name,source,sha in [('packer',pack,e.PACKER),('observer',pin(args.entries/'observe.hepta',e.SOURCE),e.OBSERVER),
                                ('wire',wire,replay.WIRE_IMAGE)]:
            result=e.build(compiler,source)
            need(digest(result)==sha,name)
            e.private(stage/name,result)
        replay.initialize(args.entries,root,args.allocator,stage)
        yield ledger,prior,missing


@lru_cache(maxsize=10)
def decoded(image):
    # Cache the immutable decoded instructions. No registers, counters or objects carry over.
    from hepta.hia_program_runtime import _Machine
    raw=pin(root/image.path,image.pair['v1_sha256'])
    core=e.admit(raw,image.pair['command']==['exec-wide'])
    machine=_Machine(core,3_000_000,MIB,None,128)
    return machine


def reference(image,packet,state):
    from copy import copy
    from hepta.hia_program_runtime import _View,_Owner
    machine=copy(decoded(image))
    machine.owners={}
    machine.chains={}
    src=_Owner(-1,bytearray(packet))
    out=_Owner(-2,bytearray(image.out))
    work=_Owner(-3,bytearray(state))
    result,=machine.invoke(next(iter(machine.functions.values())),[_View(src,False),_View(out,True),_View(work,True)])
    need(src.data==packet and not any(machine.resources().values()),'fixture resources')
    return bytes(out.data)+bytes(work.data)+struct.pack('<I',result),machine.steps


class Image:
    def __init__(self,name,out,work,inventory):
        ledger,prior,missing=inventory
        self.path='examples/hia_bootstrap/'+name+'.hepta'
        self.name=name
        self.pair=ledger[self.path]
        self.original=prior[self.path]
        self.missing=self.path in missing
        self.out=out
        self.work=work
        self.exe=None
        self.trace=sha256()
        self.steps=self.calls=0
        self.results=Counter()
        self.labels=Counter()
        self.first=None

    def prepare(self):
        source=pin(root/self.path,self.pair['v1_sha256'])
        ordinary,raw=e.package(self.pair,source,self.pair['command']==['exec-wide'])
        need(digest(ordinary)==self.original,'ELF mismatch')
        o,w=self.out,self.work
        need(w+o+4<65536 and w<65536,'adapter bound')
        frame=struct.pack('<6Q',w,o,w,o,w,w+o+4)+raw
        code=e.build(e.SCRATCH/'wire',frame)
        need(code==replay.author.assemble(w,o,w,o,w)+raw,'observability adapter')
        image=e.filtered(code)
        self.exe=e.private(e.SCRATCH/self.name,image)
        self.sha=digest(image)
        pin(self.exe,self.sha)

    def _entry(self,source,size,output,output_size,workspace,workspace_size):
        need((size,output_size,workspace_size)==((128 if self.work else 0),self.out,self.work),'ABI')
        packet=ctypes.string_at(source,size)
        state=ctypes.string_at(workspace,workspace_size)
        expected,ticks=reference(self,packet,state)
        if self.exe is None:
            self.prepare()
        child=e.limited_entry(self.exe,state+packet,False)
        need(child.returncode==0 and not child.stderr and child.stdout==expected,(self.name,'native mismatch'))
        result,=struct.unpack_from('<I',child.stdout,len(expected)-4)
        need(result in (0,1,2) if self.work else result==self.out,'unexpected status')
        # The complete prior workspace is an input. Each output buffer starts zeroed.
        ctypes.memmove(output,child.stdout[:self.out],self.out)
        if self.work:
            ctypes.memmove(workspace,child.stdout[self.out:-4],self.work)
        self.calls+=1
        self.results[result]+=1
        self.steps+=ticks
        self.labels[fixture]+=1
        self.trace.update(state+packet+child.stdout)
        if not self.first:
            self.first=dict(fixture=fixture,input=digest(packet),state=digest(state),reply=digest(child.stdout[:self.out]),
                            final=digest(child.stdout[self.out:-4]),status=result)
        return result

    def report(self):
        return dict(path=self.path,prior_gap=self.missing,calls=self.calls,results=dict(self.results),
                    vm_steps=self.steps,fixtures=dict(self.labels),trace=self.trace.hexdigest(),
                    input_bytes=128 if self.work else 0,workspace_bytes=self.work,output_bytes=self.out,
                    first=self.first,adapter=getattr(self,'sha',None),elf=self.original,object=self.pair['sha256'])


def owners(inventory,images):
    global fixture
    from units import ABI
    fixture='pool'
    table={}
    for key,(owner,module) in OWNER.items():
        packet=pin(root/('docs/HIA_'+key.upper()+'_ABI.json'),ABI[key])
        abi=json.loads(packet)
        units=[Image(n,abi['output_bytes'],abi['workspace_bytes'],inventory) for n in abi['units']]
        literal=Image(key+'_pool',abi['pool_bytes'],0,inventory)
        images.extend([literal,*units])
        cls=getattr(import_module('hepta.hia_'+key+'_native'),owner)
        namespace=vars(import_module('hepta.'+module)).copy()
        table[key]=cls(units,literal,abi,namespace)
    need(len(images)==72 and {i.path for i in images if i.missing}==inventory[2],'coverage inventory')
    return table


def execution(owner):
    global fixture
    from hepta import hia_opcodes as ops
    empty=dict.fromkeys(sorted(ops.EXECUTION_RESOURCE_FIELDS),0)
    live={**empty,'allocation_attempts':1,'allocations':1,'owners_created':1,'live_owners':1,
          'live_bytes':4,'peak_bytes':4,'loans_started':1,'live_local_loans':1}
    chains={**empty,**dict.fromkeys(sorted(ops.EXECUTION_CHAIN_FIELDS),0)}
    for name,status,ledger,steps,error,valid in [
        ('clean-return','returned',chains,4,None,True),
        ('live-trap','trapped',live,3,'bounds',True),
        ('tick-stop','budget_exceeded',empty,11,'steps',True),
        ('invalid-return','returned',live,3,None,False)]:
        fixture=name
        options=(steps,10,64,error,ledger is chains,False,0)
        outcomes=[]
        for run in [lambda:ops._reference_validate_execution_observation(status,ledger,steps=steps,max_steps=10,
                        max_heap_bytes=64,error_code=error,with_chains=ledger is chains),
                    lambda:owner.invoke('validate_execution_observation',(status,ledger,options))]:
            try:
                need(run() is None,'unexpected ledger return')
                outcomes.append('accepted')
            except ops.ExecutionObservationRejected as ex:
                outcomes.append(str(ex))
        need(outcomes[0]==outcomes[1] and (outcomes[0]=='accepted')==valid,'ledger predicate')
        yield dict(name=name,result=outcomes[0])


def render(table,source,manifest):
    from hepta import hia_program_native as backend,hia_native_byte_abi as byte
    from hepta.hia_agent_assembly import assemble_program
    program=assemble_program(source)
    doc=program.as_dict()
    exports=program.scalar_entrypoints
    normalized=byte._reference_normalize_exports(manifest,program)
    native=table['byte_wrapper'].invoke('normalize_exports',(manifest,program))
    need(normalized==native,'export contract')
    ref=backend._Emitter(doc,exports,None,normalized)
    expected=ref.render()
    lower=table['core_lowering']
    emitter=table['core_emitter']
    object_writer=table['machine_object']

    def write(text,symbols,relocations,*,text_alignment=16):
        return object_writer.invoke('write_elf_object',(text,symbols,relocations,text_alignment))

    def wrapper(current,fn,extent):
        return table['byte_wrapper'].invoke('emit_wrapper',(current,fn,extent))

    emitter.namespace.update(lower._helpers)
    emitter.namespace.update(_Function=lower.function_class(backend._Function),write_elf_object=write)
    cls=emitter.emitter_class(backend._Emitter)
    # Make the reference helper imports in the byte wrapper enter HIA as well.
    with patch.object(byte,'emit_wrapper',wrapper),patch.multiple(backend,**lower._helpers):
        current=cls(program.as_dict(),exports,None,native)
        actual=current.render()
    need(expected==actual and (current.symbols,current.exports,current.frames)==(ref.symbols,ref.exports,ref.frames),
         'reference emission differs')
    text,obj=actual
    need(obj[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',obj,16)==(1,62) and text in obj,'object format')
    return dict(name=fixture,source=digest(source),core=digest(program.canonical_bytes),
                text=digest(text),elf=digest(obj),bytes=[len(text),len(obj)],exports=current.exports,frames=current.frames)


SCALAR=b"""hia-asm.v1 hepta.hia.program.v9 arithmetic
fn add(x:i32,y:i32) -> (i32) effects(trap) entry(b0)
block b0(x:i32,y:i32)
  s:i32 = int.add.checked(x,y)
  d:i32 = int.div.checked(s,y)
  c:bool = compare.lt(d,x)
  z:i32 = select(c,d,x)
  ret(z)
end
"""

BYTES=b"""hia-asm.v1 hepta.hia.program.v9 memory
fn copy(src:readbuf,dst:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(src:readbuf,dst:mutbuf)
  zero:usize = const() {"value":0}
  count:usize = buffer.len(src)
  _ = buffer.copy_range(dst,src,zero,zero,count)
  _ = buffer.swap(dst,zero,zero)
  val:u64 = buffer.load.u64.be(src,zero)
  _ = buffer.store.u64.le(dst,zero,val)
  size:u32 = int.cast(count) {"mode":"checked"}
  ret(size)
end
"""

CHAIN=b"""hia-asm.v1 hepta.hia.program.v9 heap
fn push(n:usize) -> (bool) effects(alloc,trap) entry(b0)
block b0(n:usize)
  c:chain = chain.empty()
  payload:buffer = buffer.new(n)
  h:chain,unused:buffer,ok:bool = chain.try_push(c,payload)
  _ = owner.drop(unused)
  t:chain,item:buffer,popped:bool = chain.pop(h)
  _ = owner.drop(item)
  _ = owner.drop(t)
  ret(popped)
end
"""


def run(args):
    global fixture
    with setup(args) as inventory:
        images=[]
        table=owners(inventory,images)
        def checkpoint(row):
            print(json.dumps(row,sort_keys=True,separators=(',',':')),flush=True)
            print(row.get('name'),sum(im.calls for im in images),[im.name for im in images if im.missing and not im.calls],
                  file=sys.stderr,flush=True)
        for result in execution(table['execution_observation']):
            checkpoint(result)
        for fixture,source,manifest in [('scalar',SCALAR,()),('bytes',BYTES,(('copy',256),)),('chain',CHAIN,())]:
            checkpoint(render(table,source,manifest))
        for im in images:
            print(json.dumps(im.report(),sort_keys=True,separators=(',',':')),flush=True)
        need(all(im.calls for im in images if im.missing),'missing paths')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for option in ('root','compiler','allocator','ledger','entries','tests','scratch'):
        p.add_argument('--'+option,type=lambda n:Path(n).resolve(strict=True),required=True)
    args=p.parse_args()
    need(sys.platform=='linux' and platform.machine()=='x86_64' and os.sysconf('SC_PAGESIZE')==4096,'x86-64 Linux')
    run(args)


if __name__=='__main__':
    main()
