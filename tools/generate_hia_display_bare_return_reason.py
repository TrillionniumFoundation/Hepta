"""Closed canonical-prefix display-only grammar reason; source design only."""
import ast
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions

SOURCE=r'''
def classify(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)>1048576:
        return 4294967295
    if length(o)<40:
        return 4294967294
    if lexical_ok(s)==False:
        return unknown(o)
    n=length(s)
    start=0
    row=1
    phase=0
    comments=False
    authoring=False
    active=True
    while active:
        stop=start
        while stop<n and byte(s,stop)!=10:
            stop=stop+1
        physical=stop
        if physical>start and stop<n:
            if byte(s,physical-1)==13:
                physical=physical-1
        a=start
        b=physical
        while a<b and hspace(byte(s,a)):
            a=a+1
        while b>a and hspace(byte(s,b-1)):
            b=b-1
        if a<b:
            if byte(s,a)==35:
                if phase==0:
                    comments=True
                elif authoring==False:
                    return unknown(o)
            elif phase==0:
                k=header(s,a,b)
                if k==0 or (k==1 and comments):
                    return unknown(o)
                authoring=k==2
                phase=1
            elif phase==1:
                if function(s,a,b)==False:
                    return unknown(o)
                phase=2
            elif phase==2:
                if block(s,a,b)==False:
                    return unknown(o)
                phase=3
            else:
                if bare_return(s,a,b):
                    # Entire chosen row is ASCII (trimmed body and only
                    # horizontal ASCII space outside it), so column is bytes+1.
                    return emit(o,6,row,start,physical,physical-start+1)
                if operation(s,a,b)==False:
                    return unknown(o)
        if stop==n:
            active=False
        else:
            start=stop+1
            row=row+1
    return unknown(o)

def lexical_ok(s:readbuf) -> bool:
    if global_reason(s)!=0:
        return False
    n=length(s)
    at=0
    start=0
    while at<n:
        ch=byte(s,at)
        if ch==10:
            if at-start>16384:
                return False
            start=at+1
        elif ch==13:
            if at+1>=n:
                return False
            if byte(s,at+1)!=10:
                return False
        at=at+1
    return n-start<=16384

def hspace(ch:u64) -> bool:
    return ch==32 or ch==9

def initial(ch:u64) -> bool:
    return (ch>=65 and ch<=90) or (ch>=97 and ch<=122) or ch==95

def rest(ch:u64) -> bool:
    return initial(ch) or (ch>=48 and ch<=57)

def name(s:readbuf,at:u64,end:u64) -> u64:
    begin=at
    if at>=end or initial(byte(s,at))==False:
        return 1048577
    at=at+1
    while at<end and rest(byte(s,at)):
        at=at+1
    if at-begin>128:
        return 1048577
    return at

def typed(s:readbuf,at:u64,end:u64) -> u64:
    at=name(s,at,end)
    if at>=end or byte(s,at)!=58:
        return 1048577
    return name(s,at+1,end)

def header(s:readbuf,at:u64,end:u64) -> u64:
    x=lit_header1(s,at,end)
    if x<=end:
        if name(s,x,end)==end:
            return 1
        return 0
    x=lit_header2(s,at,end)
    if x<=end and name(s,x,end)==end:
        return 2
    return 0

def function(s:readbuf,at:u64,end:u64) -> bool:
    at=lit_fn(s,at,end)
    at=name(s,at,end)
    at=lit_open(s,at,end)
    at=typed(s,at,end)
    at=lit_arrow(s,at,end)
    at=name(s,at,end)
    at=lit_effects_entry(s,at,end)
    at=name(s,at,end)
    at=lit_loan_null(s,at,end)
    return at==end

def block(s:readbuf,at:u64,end:u64) -> bool:
    at=lit_block(s,at,end)
    at=name(s,at,end)
    at=lit_open(s,at,end)
    at=typed(s,at,end)
    at=lit_close(s,at,end)
    return at==end

def bare_return(s:readbuf,at:u64,end:u64) -> bool:
    at=lit_bare_ret(s,at,end)
    return name(s,at,end)==end

def operation(s:readbuf,at:u64,end:u64) -> bool:
    at=typed(s,at,end)
    at=lit_equal(s,at,end)
    value=lit_const(s,at,end)
    if value<=end:
        value=literal(s,value,end)
        return lit_brace(s,value,end)==end
    at=lit_add(s,at,end)
    at=name(s,at,end)
    at=lit_comma(s,at,end)
    at=name(s,at,end)
    return lit_close(s,at,end)==end

def literal(s:readbuf,at:u64,end:u64) -> u64:
    x=lit_true(s,at,end)
    if x<=end:
        return x
    x=lit_false(s,at,end)
    if x<=end:
        return x
    x=lit_null(s,at,end)
    if x<=end:
        return x
    if at<end and byte(s,at)==45:
        at=at+1
    begin=at
    if at>=end:
        return 1048577
    ch=byte(s,at)
    if ch==48:
        return at+1
    if ch<49 or ch>57:
        return 1048577
    while at<end and byte(s,at)>=48 and byte(s,at)<=57:
        at=at+1
    if at-begin>9:
        return 1048577
    return at

def unknown(o:mutbuf) -> u32:
    return emit(o,0,0,0,0,0)

def emit(o:mutbuf,reason:u64,line:u64,start:u64,end:u64,column:u64) -> u32:
    store_word(o,0,reason)
    store_word(o,8,line)
    store_word(o,16,start)
    store_word(o,24,end)
    store_word(o,32,column)
    return 40
'''

# The same independently proven #2000 global UTF8/C0/BOM/line-count source
# functions are imported by exact source hash from the prior authoring file.
# No execution/admission dispatch or shared runtime dependency.
PRIOR_SOURCE_SHA256='74dbc48f65ade28f4293b37bd0c7cacbc50de2db8f4311eb2e4e0862497f6536'
PRIOR_AUTHOR=Path(__file__).with_name('generate_hia_display_preflight_reason.py')
LITERALS={
'header1':b'hia-asm.v1 hepta.hia.program.v9 ',
'header2':b'hia-asm.v2 hepta.hia.program.v9 ',
'fn':b'fn ','open':b'(','close':b')','arrow':b') -> (',
'effects_entry':b') effects() entry(','loan_null':b') return_loans([null])',
'block':b'block ','bare_ret':b'ret ','equal':b' = ',
'const':b'const() {"value":','brace':b'}','add':b'int.add.wrap(',
'comma':b',','true':b'true','false':b'false','null':b'null'}

def author_source(prior_path):
    from hashlib import sha256
    raw=Path(prior_path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SOURCE_SHA256:
        raise ValueError('exact prior preflight author source required')
    # Parse the author text, not execute its CLI or import side effects.
    tree=ast.parse(raw)
    assignments=[n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SOURCE' for t in n.targets)]
    if len(assignments)!=1:raise ValueError('exact prior source assignment')
    prior=ast.literal_eval(assignments[0].value)
    prior_nodes=ast.parse(prior).body
    wanted=('global_reason','cont','utf_step')
    source=SOURCE+'\n'
    for name in wanted:
        selected=[n for n in prior_nodes if isinstance(n,ast.FunctionDef) and n.name==name]
        if len(selected)!=1:raise ValueError('exact prior lexical function missing')
        source+=ast.get_source_segment(prior,selected[0])+'\n\n'
    for name,value in LITERALS.items():
        source+=f'\ndef lit_{name}(s:readbuf,at:u64,end:u64) -> u64:\n'
        source+=f'    if at>end or end-at<{len(value)}:\n        return 1048577\n'
        for i,ch in enumerate(value):source+=f'    if byte(s,at+{i})!={ch}:\n        return 1048577\n'
        source+=f'    return at+{len(value)}\n'
    return source

def document(prior_path=PRIOR_AUTHOR):
    nodes=ast.parse(author_source(prior_path)).body
    names={node.name:'f'+str(i) for i,node in enumerate(nodes)}
    signatures={node.name:([a.annotation.id for a in node.args.args],node.returns.id) for node in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v) for v in b.params],
          'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':'display_bare_return_reason','functions':functions})

def main():
    import argparse
    p=argparse.ArgumentParser()
    root=Path(__file__).resolve().parents[1]
    p.add_argument('--prior-author',type=Path,default=PRIOR_AUTHOR)
    p.add_argument('--output',type=Path,default=root/'hepta/_source_display_v1/display-bare-return-reason.hepta')
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    raw=render_assembly(document(a.prior_author)).encode()
    if a.check:
        if a.output.read_bytes()!=raw:raise ValueError("bare-return display source generation drift")
    else:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_bytes(raw)
    print(a.output,len(raw))
if __name__=='__main__':main()
