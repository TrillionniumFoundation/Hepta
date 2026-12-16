"""Check the actual f70/f71 source paths used by the selected-path Lean model.

This performs finite symbolic substitution of source data. It does not run HIA,
interpret a target image, or prove the source parser/compiler correct.
"""
from pathlib import Path
import hashlib
import json
import re
import time

ROOT=Path(__file__).resolve().parent
SOURCE=Path('/workspace/scratch/38b49c2e4241/platform-private-offset-001/recovered/inputs/source/examples/hia_bootstrap/current_budgeted_core_object.hepta')
MODULUS=2**64

def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}

def physical(p):
    s=p.stat();return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def function(source,name):
    hits=re.findall(r'^fn '+name+r'\(.*?^end\n',source,re.M|re.S);assert len(hits)==1
    text=hits[0];blocks={};current=None
    for line in text.splitlines()[1:-1]:
        m=re.fullmatch(r'block (b[0-9]+)\(([^()]*)\)',line)
        if m:
            name,args=m.groups();assert name not in blocks
            args=[tuple(x.split(':')) for x in args.split(',')] if args else []
            assert all(len(x)==2 for x in args)
            current={'params':args,'lines':[]};blocks[name]=current
        else:
            assert current is not None and line.startswith('  ') and line.strip()
            current['lines'].append(line.strip())
    return text,blocks

def expr(op,*args):
    return (op,*args)

def substitute(blocks,path,parameters):
    assert len(path)==len(set(path)) and 1<=len(path)<=8
    assert len(parameters)==len(blocks[path[0]]['params'])
    env={p[0]:v for p,v in zip(blocks[path[0]]['params'],parameters)}
    types={p[0]:p[1] for p in blocks[path[0]]['params']}
    calls=[];stores=[];loads=[];guards=[];last=None
    for pos,name in enumerate(path):
        lines=blocks[name]['lines'];assert lines
        for line in lines[:-1]:
            m=re.fullmatch(r'(v[0-9]+:[a-z0-9]+|_) = ([a-z0-9.]+)\(([^()]*)\)(?: (\{.*\}))?',line)
            assert m,line
            dest,op,raw,attributes=m.groups();attrs=json.loads(attributes) if attributes else {}
            argnames=raw.split(',') if raw else []
            assert all(a in env for a in argnames)
            args=[env[a] for a in argnames]
            target,typ=dest.split(':') if dest!='_' else ('_','unit')
            assert target=='_' or target not in env
            if op=='const':
                assert typ=='u64' and not args and set(attrs)=={'value'}
                value=attrs['value'];assert type(value) is int and 0<=value<MODULUS
            elif op=='int.cast':
                assert len(args)==1 and attrs=={'mode':'wrap'}
                if typ=='usize':
                    assert types[argnames[0]]=='u64'
                    value=args[0]%MODULUS if type(args[0]) is int else expr('cast64',*args)
                elif typ=='u64':
                    assert types[argnames[0]] in ('u8','usize')
                    value=args[0]  # unsigned byte/length natural view
                else:
                    assert typ=='u8' and types[argnames[0]]=='u64'
                    value=expr('cast8',*args)
            elif op=='buffer.load':
                assert len(args)==2 and not attrs and typ=='u8'
                value=expr('byte',*args);loads.append((name,*args))
            elif op=='buffer.len':
                assert len(args)==1 and not attrs and typ=='usize'
                value=expr('length',*args)
            elif op=='buffer.store':
                assert len(args)==3 and not attrs and target=='_'
                stores.append((name,*args));value=None
            elif op=='call':
                assert set(attrs)=={'function'}
                calls.append((name,attrs['function'],tuple(args)))
                value=expr({'f53':'get32','f52':'put32'}.get(attrs['function'],attrs['function']),*args)
            else:
                assert not attrs and len(args)==2
                names={'int.add.wrap':'add64','int.sub.wrap':'sub64','int.shl.checked':'shl64',
                       'int.shr.checked':'shr64','bit.and':'and','bit.or':'or',
                       'compare.eq':'eq','compare.le':'le','compare.lt':'lt'}
                assert op in names,op
                if op in ('int.shl.checked','int.shr.checked'):assert type(args[1]) is int and 0<=args[1]<64
                value=expr(names[op],*args)
            if target!='_':env[target]=value;types[target]=typ
        term=lines[-1]
        jump=re.fullmatch(r'jump (b[0-9]+)\(([^()]*)\)',term)
        branch=re.fullmatch(r'branch (v[0-9]+) (b[0-9]+)\(([^()]*)\) (b[0-9]+)\(([^()]*)\)',term)
        ret=re.fullmatch(r'ret\((v[0-9]+)\)',term)
        assert sum(x is not None for x in (jump,branch,ret))==1,term
        if ret:
            assert pos+1==len(path);last={'kind':'return','value':env[ret[1]]};break
        if jump:
            target=jump[1];names=jump[2].split(',') if jump[2] else []
            values=tuple(env[n] for n in names)
            last={'kind':'jump','target':target,'values':values}
        else:
            yes=tuple(env[n] for n in branch[3].split(','))
            no=tuple(env[n] for n in branch[5].split(','))
            last={'kind':'branch','condition':env[branch[1]],'yes':(branch[2],yes),'no':(branch[4],no)}
            if pos+1==len(path):break
            target=path[pos+1]
            assert target in (branch[2],branch[4]) and branch[2]!=branch[4]
            taken=target==branch[2];values=yes if taken else no
            guards.append((name,env[branch[1]],taken))
        formals=blocks[target]['params'];assert len(formals)==len(values)
        if pos+1<len(path):
            assert path[pos+1]==target
            env={p[0]:v for p,v in zip(formals,values)}
            types={p[0]:p[1] for p in formals}
    return {'calls':calls,'stores':stores,'loads':loads,'guards':guards,'terminator':last}

def main():
    start=time.monotonic_ns();before=physical(SOURCE);raw=SOURCE.read_bytes()
    assert pin(raw)['git_blob']=='0c6bcb83bd05cb1aceb4ac8f896ca919627108c3'
    f20,b20=function(raw.decode(),'f20');f70,b70=function(raw.decode(),'f70');f71,b71=function(raw.decode(),'f71')
    assert set(b20)=={'b0'} and set(b70)=={'b0'} and set(b71)=={'b0','b1','b2','b3','b4','b5','b6','b7','b9','b10','b11','b13','b14','b16'}
    o,w,value,count,cursor,index='output','workspace','word','count','cursor','index'
    mode=expr('byte',w,48);current=expr('get32',w,56);length=expr('length',o)
    call70=substitute(b70,['b0'],[o,w,value])
    assert call70['calls']==[('b0','f71',(o,w,value,8))]
    assert call70['terminator']=={'kind':'return','value':expr('f71',o,w,value,8)}
    mode0=substitute(b71,['b0','b2','b3'],[o,w,value,count])
    assert mode0['calls']==[] and mode0['stores']==[] and mode0['terminator']=={'kind':'return','value':0}
    assert mode0['guards']==[('b0',expr('eq',count,0),False),('b2',expr('eq',mode,0),True)]
    mode1=substitute(b71,['b0','b2','b4','b6','b9','b16'],[o,w,value,count])
    assert mode1['calls']==[('b4','f53',(w,56)),('b16','f52',(w,56,expr('add64',current,count)))]
    assert mode1['stores']==[] and mode1['terminator']=={'kind':'return','value':0}
    assert mode1['guards']==[('b0',expr('eq',count,0),False),('b2',expr('eq',mode,0),False),
      ('b4',expr('eq',mode,1),True),('b6',expr('eq',mode,1),True),('b9',expr('eq',mode,2),False)]
    mode2=substitute(b71,['b0','b2','b4','b5','b7','b6','b9','b11'],[o,w,value,count])
    assert mode2['calls']==[('b4','f53',(w,56))] and not mode2['stores']
    assert mode2['terminator']=={'kind':'jump','target':'b13','values':(o,w,value,count,current,0)}
    assert mode2['guards']==[('b0',expr('eq',count,0),False),('b2',expr('eq',mode,0),False),
      ('b4',expr('eq',mode,1),False),('b5',expr('le',current,length),True),
      ('b6',expr('le',count,expr('sub64',length,current)),True),('b9',expr('eq',mode,2),True)]
    loop=substitute(b71,['b13'],[o,w,value,count,cursor,index])
    assert loop['calls']==[] and loop['stores']==[]
    assert loop['terminator']=={'kind':'branch','condition':expr('lt',index,count),
       'yes':('b14',(o,w,value,count,cursor,index)), 'no':('b16',(o,w,count,cursor))}
    body=substitute(b71,['b14'],[o,w,value,count,cursor,index])
    assert body['calls']==[] and body['stores']==[('b14',o,expr('cast64',expr('add64',cursor,index)),expr('cast8',expr('and',value,255)))]
    assert body['terminator']=={'kind':'jump','target':'b13','values':(o,w,expr('shr64',value,8),count,cursor,expr('add64',index,1))}
    end=substitute(b71,['b16'],[o,w,count,cursor])
    assert end['calls']==[('b16','f52',(w,56,expr('add64',cursor,count)))]
    assert end['stores']==[] and end['terminator']=={'kind':'return','value':0}
    name,section,hidden='name','section','hidden'
    symbol=substitute(b20,['b0'],[o,w,name,section,'value','size',hidden])
    header=expr('or',expr('or',expr('or',name,expr('shl64',18,32)),expr('shl64',hidden,40)),expr('shl64',section,48))
    assert symbol['calls']==[('b0','f70',(o,w,header)),('b0','f70',(o,w,'value')),('b0','f70',(o,w,'size'))]
    assert symbol['terminator']=={'kind':'return','value':0} and not symbol['loads'] and not symbol['stores']
    result={'schema':'hepta.emitter.selected-source-paths.v2','passed':True,'elapsed_ns':time.monotonic_ns()-start,
      'source_commit':'e3b71fa442da4b67fffe3ef33875f86c86098b13','producer_source':pin(raw),
      'physical_before':before,'physical_after':physical(SOURCE),
      'reader_source':pin(Path(__file__).read_bytes()),
      'functions':[{'name':'f20','source':f20,**pin(f20.encode())},{'name':'f70','source':f70,**pin(f70.encode())},{'name':'f71','source':f71,**pin(f71.encode())}],
      'source_paths':{'f20':symbol,'f70':call70,'mode0':mode0,'mode1':mode1,'mode2_entry':mode2,'loop_guard':loop,'loop_body':body,'loop_finish':end},
      'selected_count':8,'required_32_bit_cursor_bound':'cursor + 8 < 2^32',
      'failure_recursion_b10_not_modeled':True,'unknown_modes_not_modeled':True,
      'new_hia_or_native_calls':0,'source_parser_formally_proved':False,'compiler_refinement_proved':False}
    assert result['physical_before']==result['physical_after']
    (ROOT/'EMITTER_PATHS_V2.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('functions','source_paths','physical_before','physical_after')},indent=2))

if __name__=='__main__':main()
