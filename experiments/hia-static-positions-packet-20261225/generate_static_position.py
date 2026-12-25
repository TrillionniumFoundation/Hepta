"""Source-only prospective HIAPOS03. No source generation/compile during timing."""
import ast
from pathlib import Path
from hashlib import sha256
import argparse
from hepta.hia_agent_assembly import _parse_assembly_document,render_assembly
from tools.generate_hia_selfhost import Builder
from tools.hia_selfhost_names import profile_source
PRIOR_SHA='74c25f683478f544b9e263f64da2d170d2f9a71284f29434eb8d8147734e97c2'
MAGIC=int.from_bytes(b'HIAPOS03','little')
SOURCE=r'''
def envelope(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)>1048576 or length(o)<72 or length(o)>1048576:
        return 4294967294
    if length(w)<65536 or length(w)>1048576:
        return 4294967294
    store_word(w,136,1)
    result=widen_u32(parse_original(s,o,w))
    emitted=load_word(w,0)
    line=load_word(w,112)
    phase=load_word(w,48)
    version=load_word(w,208)
    reason=load_word(w,240)
    count=load_word(w,144)
    # Original 8MiB API might observe later syntax after standalone output
    # saturation. Do not infer an authoritative parser result when capped.
    if emitted>=length(o):
        return 4294967294
    if version!=3 or reason>6 or phase>4 or line>length(s)+1 or count>length(s)+1 or count*128>length(w)-65536:
        return 4294967295
    payload=0
    core_size=0
    rows=0
    if result==4294967295 or result==4294967294:
        # Full record bank means a private smaller workspace may have stopped
        # before the original full-domain parser; decline transport.
        if count>=length(s)+1 or (count+1)*128>length(w)-65536:
            return 4294967294
        if reason==1:
            if result!=4294967295 or phase<2 or phase>4 or line==0:
                return 4294967295
        elif reason>=2:
            if phase!=0:
                return 4294967295
            if reason==4 or reason==5:
                if result!=4294967294:
                    return 4294967295
            else:
                if result!=4294967295:
                    return 4294967295
            if reason<=4:
                if line!=0:
                    return 4294967295
            else:
                if line==0 or line>16384:
                    return 4294967295
    else:
        if result==0 or result!=emitted or reason!=0:
            return 4294967295
        core_size=result
        rows=count
        payload=count*128
        if payload>length(o)-72:
            return 4294967294
        at=0
        while at<payload:
            store(o,at+72,byte(w,65536+at))
            at=at+1
    store_word(o,0,PACKET_MAGIC)
    store_word(o,8,result)
    store_word(o,16,version)
    store_word(o,24,reason)
    store_word(o,32,phase)
    store_word(o,40,line)
    store_word(o,48,length(s))
    store_word(o,56,core_size)
    store_word(o,64,rows)
    return payload+72
'''
def generate(prior):
    old=Path(prior).read_bytes()
    if sha256(old).hexdigest()!=PRIOR_SHA:raise ValueError('exact original v3 source pin required')
    if old.count(b'fn f0(')!=1 or b'"function":"f0"' in old or b'fn f41(' in old:
        raise ValueError('original parser f0 is not a private rename-safe entry')
    doc=_parse_assembly_document(old)
    functions=doc['functions']
    if [f['name'] for f in functions]!=['f'+str(i) for i in range(41)]:
        raise ValueError('exact original function roster required')
    if doc.get('exports'):raise ValueError('original parser must not have exports')
    functions[0]['name']='f41'
    node=ast.parse(SOURCE.replace('PACKET_MAGIC',str(MAGIC))).body[0]
    names={'envelope':'f0','parse_original':'f41'}
    signatures={key:(['readbuf','mutbuf','mutbuf'],'u32') for key in names}
    class EnvelopeBuilder(Builder):
        def expr(self,e):
            if isinstance(e,ast.Call) and isinstance(e.func,ast.Name) and e.func.id=='widen_u32':
                if len(e.args)!=1:raise ValueError('exact widening arity')
                value=self.expr(e.args[0])
                if value[1]!='u32':raise ValueError('expected native u32 result')
                return self.cast(value,'u64')
            return super().expr(e)
    b=EnvelopeBuilder(node,names,signatures);b.statements(node.body)
    wrapper={'name':'f0','params':[b.param(v) for v in b.params],'returns':[b.returns],
             'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks}
    doc['module']='assembly_positions_packet';doc['functions']=[wrapper]+functions
    raw=render_assembly(doc).encode()
    # Exact original assembly body suffix except private entry rename.
    body=old.split(b'\n',1)[1].replace(b'fn f0(',b'fn f41(',1)
    if not raw.endswith(body):raise ValueError('rendering changed original parser assembly body')
    return raw,profile_source(raw,'selfhost_exec')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--prior',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.mkdir()
    for name,raw in zip(('positions-envelope-flat.hepta','positions-envelope-exec.hepta'),generate(a.prior)):
        (a.output/name).write_bytes(raw);print(name,len(raw),sha256(raw).hexdigest())
