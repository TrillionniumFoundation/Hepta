"""Exact narrow ordinary 2-u64 scalar closed call graph source profile."""
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly,assemble_program
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
def p(n,t='u64'):return {'name':n,'type':t}
def op(k,args,out,t='u64',attrs=None):return {'op':k,'args':args,'out':[p(out,t)],'attrs':attrs or {}}
def ret(v):return {'op':'ret','values':[v]}
def leaf(n,k):return {'kind':'leaf','op':k}
def call(target,post,imm):return {'kind':'call','target':target,'post':post,'imm':imm}
def diamond(kind,f,t):return {'kind':'branch','condition':kind,'false':f,'true':t}
def cases():
    out=[]
    for i in range(6):
        base=f'chain{i}';entry,mid,lf=(base+'_'+n for n in ('entry','mid','leaf'))
        out.append((base,entry,{entry:call(mid,0 if i%3==0 else (i+1)%6+1,0 if i%3==0 else i+3),lf:leaf(lf,i+1),mid:call(lf,0 if i%2==0 else 6,0 if i%2==0 else i+7)}))
    for k in (1,2,3):
        for i in range(4):
            base=f'diamond{k}_{i}';entry,lt,rt,lf=(base+'_'+n for n in ('entry','left','right','leaf'))
            out.append((base,entry,{entry:diamond(k,call(rt,0 if i%2==0 else 2,0 if i%2==0 else i+2),call(lt,0 if i<2 else 4,0 if i<2 else i+5)),rt:call(lf,6,i+2),lf:leaf(lf,(k+i-1)%6+1),lt:call(lf,1,i+1)}))
    return out
def call_arm(d,args,prefix):
    n=prefix+'v';ops=[op('call',args,n,attrs={'function':d['target']})];post=d['post']
    if post:
        const=prefix+'k';out=prefix+'r';ops.extend([op('const',[],const,attrs={'value':d['imm']}),op(OP[post],[n,const],out)]);n=out
    return ops,ret(n)
def source(case):
    name,entry,ds=case;fs=[]
    for n,d in ds.items():
        ps=[p('a'),p('b')];args=['a','b'];k=d['kind']
        if k=='leaf':blocks=[{'id':'entry','params':ps,'ops':[op(OP[d['op']],args,'r')],'term':ret('r')}]
        elif k=='call':
            ops,t=call_arm(d,args,'');blocks=[{'id':'entry','params':ps,'ops':ops,'term':t}]
        else:
            kind=d['condition'];v=[];a,b=args
            if kind==2:v=[op('int.cast',[a],'sa','i64',{'mode':'wrap'}),op('int.cast',[b],'sb','i64',{'mode':'wrap'})];a,b='sa','sb'
            v.append(op('compare.eq' if kind==3 else 'compare.lt',[a,b],'cond','bool'))
            blocks=[{'id':'entry','params':ps,'ops':v,'term':{'op':'branch','cond':'cond','then':{'target':'true_arm','args':args},'else':{'target':'false_arm','args':args}}}]
            for label,h,prefix in (('true_arm',d['true'],'t'),('false_arm',d['false'],'f')):
                names=[prefix+'a',prefix+'b'];ops,t=call_arm(h,names,prefix);blocks.append({'id':label,'params':[p(x) for x in names],'ops':ops,'term':t})
        fs.append({'name':n,'params':ps,'returns':['u64'],'effects':[],'entry':'entry','blocks':blocks})
    doc={'schema':'hepta.hia.program.v8','module':'a64_pure_graph_'+name,'exports':[entry],'functions':fs};c=verify_program(doc);raw=render_assembly(doc).encode();assert assemble_program(raw).canonical_bytes==c.canonical_bytes;return c,raw

def rank_graph(ds,entry):
    ranks={};active=set()
    def rank(n):
        assert n in ds and n not in active
        if n not in ranks:
            active.add(n);d=ds[n];kind=d['kind']
            targets=[] if kind=='leaf' else [d['target']] if kind=='call' else [d['false']['target'],d['true']['target']]
            ranks[n]=max((rank(x)+1 for x in targets),default=0);active.remove(n)
        return ranks[n]
    assert rank(entry)==2 and set(ranks)==set(ds)
    assert len(ds) in (3,4)
    e=ds[entry]
    if e['kind']=='call':
        assert len(ds)==3 and ds[e['target']]['kind']=='call';m=ds[e['target']];assert ds[m['target']]['kind']=='leaf'
    else:
        assert len(ds)==4 and e['kind']=='branch';f,t=e['false']['target'],e['true']['target'];assert f!=t and ds[f]['kind']==ds[t]['kind']=='call' and ds[f]['target']==ds[t]['target'] and ds[ds[f]['target']]['kind']=='leaf'
    return ranks

def extract(c):
    """Read exact admitted Core independently, not source producer descriptors."""
    doc=c.as_dict();assert len(doc['exports'])==1;entry=doc['exports'][0];fs=doc['functions'];ds={}
    def req(o,k,args,t='u64',attrs=None):
        assert o['op']==k and o['args']==args and len(o['out'])==1 and o['out'][0]['type']==t and o['attrs']==(attrs or {});return o['out'][0]['name']
    def arm(block):
        assert [x['type'] for x in block['params']]==['u64']*2 and len(block['ops']) in (1,3);a,b=[x['name'] for x in block['params']];o=block['ops'][0];target=o['attrs']['function'];v=req(o,'call',[a,b],attrs={'function':target})
        post=imm=0
        if len(block['ops'])==3:
            x,y=block['ops'][1:];imm=x['attrs']['value'];assert type(imm)==int and 0<=imm<=65535;m=req(x,'const',[],attrs={'value':imm});post=next(k for k,n in OP.items() if n==y['op']);v=req(y,OP[post],[v,m])
        assert block['term']==ret(v);return call(target,post,imm)
    for f in fs:
        n=f['name'];assert n not in ds and f['effects']==[] and f['returns']==['u64'] and [x['type'] for x in f['params']]==['u64']*2
        blocks={b['id']:b for b in f['blocks']};b=blocks[f['entry']];assert b['params']==f['params'];a,bb=[p['name'] for p in b['params']]
        if len(blocks)==1:
            o=b['ops'][0]
            if o['op']=='call':ds[n]=arm(b)
            else:
                assert len(b['ops'])==1;k=next(k for k,v in OP.items() if v==o['op']);v=req(o,OP[k],[a,bb]);assert b['term']==ret(v);ds[n]=leaf(n,k)
        else:
            assert n==entry and len(blocks)==3 and len(b['ops']) in (1,3);ops=b['ops'];cmp=ops[-1]
            if len(ops)==3:
                x,y=ops[:2];sa=req(x,'int.cast',[a],'i64',{'mode':'wrap'});sb=req(y,'int.cast',[bb],'i64',{'mode':'wrap'});cond=req(cmp,'compare.lt',[sa,sb],'bool');k=2
            else:
                assert cmp['op'] in ('compare.lt','compare.eq');cond=req(cmp,cmp['op'],[a,bb],'bool');k=3 if cmp['op']=='compare.eq' else 1
            t=b['term'];assert t['op']=='branch' and t['cond']==cond and t['then']['args']==t['else']['args']==[a,bb];x,y=t['then']['target'],t['else']['target'];assert set(blocks)=={f['entry'],x,y}
            ds[n]=diamond(k,arm(blocks[y]),arm(blocks[x]))
    ranks=rank_graph(ds,entry)
    return entry,ds,ranks
