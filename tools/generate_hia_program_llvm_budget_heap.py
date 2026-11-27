"""Native DAG ownership/loan/interval analysis for the exact bounded profile."""
import ast
from tools import generate_hia_program_llvm_budget_common as common
from tools import generate_hia_program_llvm_budget_graph as graph
from tools import generate_hia_program_llvm_budget_scalar as scalar
from tools import generate_hia_program_llvm_budget_scalar_common as arithmetic
SCALAR_BASE=(116<<20)+4096
EXTRA=dict(A=SCALAR_BASE,B=SCALAR_BASE+96,D=SCALAR_BASE+192,RANGE=SCALAR_BASE+288,RES=SCALAR_BASE+384,
 SCR0=SCALAR_BASE+512,SCR1=SCALAR_BASE+544,
 HFN=(24<<20)+128,HBLOCK=(24<<20)+136,HCOUNT=(24<<20)+144,HLIVE=(24<<20)+152,
 HPEAK=(24<<20)+168,HSCOPE=(24<<20)+184,HEPOCH=(24<<20)+192,HDONE=(24<<20)+112,
 HVALUES=(116<<20)+65536,PROPOSED=119<<20,EMPTY_STATE=(116<<20)+8192,
 HEAP_REPLY=int.from_bytes(b'HIABHR01','little'),HEAP_DONE=int.from_bytes(b'HIABHD01','little'))
SOURCE=r'''
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)<WORK or length(o)<32896 or length(s)<64:
        return 4294967293
    zero(o,0,128)
    put(o,0,HEAP_REPLY)
    if word(s,0)!=GRAPH_MAGIC or get(w,DONE)!=GRAPH_DONE or get(w,ERROR)!=0:
        put(o,8,99)
        return 0
    zero(w,STATES,get(w,8)*128)
    zero(w,HASH,6291456)
    zero(w,EMPTY_STATE,128)
    ordinal=get(w,FC)
    while ordinal>0 and get(w,ERROR)==0:
        ordinal=ordinal-1
        index=get(w,F_ORDER+ordinal*8)
        fn=get(w,FROWS+index*64)
        put(w,HFN,fn)
        put(w,HBLOCK,0)
        put(w,FI,index)
        zero(w,HPEAK,16)
        heap_function(s,w,fn)
        if get(w,ERROR)==0:
            copy(w,FROWS+index*64+40,HPEAK,16)
            put(w,FROWS+index*64+56,1)
    if get(w,ERROR)==0:
        heap_policy(s,w)
    status=get(w,ERROR)
    put(o,8,status)
    put(o,16,get(w,ERR_FN))
    put(o,24,get(w,ERR_BLOCK))
    put(o,32,get(w,ERR_ITEM))
    put(o,40,get(w,FC))
    put(o,48,get(w,VERSION))
    if status==0:
        put(w,HDONE,HEAP_DONE)
        i=0
        while i<get(w,FC):
            put(o,128+i*24,get(w,FROWS+i*64))
            put(o,136+i*24,get(w,FROWS+i*64+40))
            put(o,144+i*24,get(w,FROWS+i*64+48))
            i=i+1
    return 0

def heap_fail(w:mutbuf,code:u64) -> u64:
    if get(w,ERROR)==0:
        put(w,ERR_FN,get(w,HFN))
        put(w,ERR_BLOCK,get(w,HBLOCK))
        put(w,ERROR,code)
    return 0

def state(node:u64) -> u64:
    if node==NONE:
        return EMPTY_STATE
    return STATES+node*128

def active(w:mutbuf,node:u64) -> u64:
    n=get(w,HCOUNT)
    if n>=MAX_NODES:
        return heap_fail(w,99)
    put(w,HVALUES+n*8,node)
    put(w,HCOUNT,n+1)
    return 0

def symbol(w:mutbuf,name:u64,node:u64,insert:u64) -> u64:
    p=hash_text(w,name)&262143
    scope=get(w,HSCOPE)
    i=0
    while i<262144:
        at=HASH+p*24
        if get(w,at)!=scope:
            if insert==0:
                return NONE
            put(w,at,scope)
            put(w,at+8,name)
            put(w,at+16,node)
            active(w,node)
            return node
        if text_equal(w,name,get(w,at+8))==1:
            return get(w,at+16)
        p=(p+1)&262143
        i=i+1
    heap_fail(w,99)
    return NONE

def argument(w:mutbuf,ins:u64,index:u64) -> u64:
    name=nth(w,field(w,ins,K_args),index)
    if name==NONE:
        return NONE
    return symbol(w,name,0,0)

def definition(w:mutbuf,node:u64) -> u64:
    put(w,state(node)+64,typecode(w,field(w,node,K_type)))
    return symbol(w,field(w,node,K_name),node,1)

def boundary(w:mutbuf,fn:u64,code:u64) -> u64:
    borrowed=get(w,VERSION)>=8
    node=first(w,field(w,fn,K_params))
    while node!=NONE:
        t=typecode(w,field(w,node,K_type))
        if t==13 or (borrowed==False and (t==14 or t==15)):
            return heap_fail(w,code)
        node=next(w,node)
    node=first(w,field(w,fn,K_returns))
    while node!=NONE:
        t=typecode(w,node)
        if t==13 or (borrowed==False and (t==14 or t==15)):
            return heap_fail(w,choose(code==100,101,code))
        node=next(w,node)
    return 0

def local_add(w:mutbuf,n:u64) -> u64:
    before=get(w,HLIVE)
    low=before+n
    put(w,HLIVE,low)
    put(w,HLIVE+8,get(w,HLIVE+8)+choose(low<before,1,0))
    return 0

def local_remove(w:mutbuf,n:u64) -> u64:
    before=get(w,HLIVE)
    high=get(w,HLIVE+8)
    if high==0 and before<n:
        return heap_fail(w,99)
    put(w,HLIVE,before-n)
    put(w,HLIVE+8,high-choose(before<n,1,0))
    return 0

def maximum_peak(w:mutbuf,low:u64,high:u64) -> u64:
    if high>get(w,HPEAK+8) or (high==get(w,HPEAK+8) and low>get(w,HPEAK)):
        put(w,HPEAK,low)
        put(w,HPEAK+8,high)
    return 0

def observe_live(w:mutbuf) -> u64:
    return maximum_peak(w,get(w,HLIVE),get(w,HLIVE+8))

def referenced(w:mutbuf,node:u64) -> u64:
    i=0
    while i<get(w,HCOUNT):
        candidate=get(w,HVALUES+i*8)
        if get(w,state(candidate)+88)==node+1:
            return 1
        i=i+1
    return 0

def resource_root(w:mutbuf,node:u64) -> u64:
    if node==NONE:
        return NONE
    p=state(node)
    if get(w,p+72)!=0:
        return node
    root=get(w,p+88)
    if root==0:
        return NONE
    return root-1

def function_scalar_only(w:mutbuf,fn:u64) -> u64:
    block=first(w,field(w,fn,K_blocks))
    while block!=NONE:
        ins=first(w,field(w,block,K_ops))
        while ins!=NONE:
            op=get(w,META+ins*64+8)
            if op==0 or op>=OP_call:
                return 0
            ins=next(w,ins)
        block=next(w,block)
    return 1

def heap_function(s:readbuf,w:mutbuf,fn:u64) -> u64:
    boundary(w,fn,100)
    if get(w,ERROR)!=0:
        return 0
    if function_scalar_only(w,fn)==1:
        return 0
    blocks(w,fn)
    if get(w,ERROR)!=0:
        return 0
    entry=locate(w,BROWS,32,get(w,BC),B_SORT,field(w,fn,K_entry))
    if entry==NONE:
        return heap_fail(w,99)
    entrynode=get(w,BROWS+entry*32)
    put(w,META+entrynode*64+24,1)
    j=0
    while j<get(w,BC):
        block=get(w,BROWS+get(w,B_ORDER+j*8)*32)
        put(w,HBLOCK,block)
        if get(w,META+block*64+24)==0:
            return heap_fail(w,102)
        block_start(w,fn,block,choose(block==entrynode,1,0))
        ins=first(w,field(w,block,K_ops))
        while ins!=NONE and get(w,ERROR)==0:
            heap_instruction(s,w,ins)
            ins=next(w,ins)
        if get(w,ERROR)!=0:
            return 0
        term=field(w,block,K_term)
        op=field(w,term,K_op)
        if is_text(w,op,'jump')==1:
            flow_edge(w,term)
        elif is_text(w,op,'branch')==1:
            flow_edge(w,field(w,term,K_then))
            if get(w,ERROR)==0:
                flow_edge(w,field(w,term,K_else))
        if get(w,ERROR)!=0:
            return 0
        j=j+1
    return 0

def block_start(w:mutbuf,fn:u64,block:u64,entry:u64) -> u64:
    put(w,HSCOPE,block+1)
    put(w,HCOUNT,0)
    zero(w,HLIVE,16)
    if entry==1:
        p=first(w,field(w,fn,K_params))
        while p!=NONE:
            t=typecode(w,field(w,p,K_type))
            st=state(p)
            if t>=1 and t<=6:
                type_range(w,t)
                copy(w,st,RANGE,64)
            if get(w,VERSION)>=8 and (t==14 or t==15):
                put(w,st+72,2)
                put(w,st+88,p+1)
            definition(w,p)
            p=next(w,p)
    p=first(w,field(w,block,K_params))
    while p!=NONE:
        name=field(w,p,K_name)
        if symbol(w,name,0,0)==NONE:
            definition(w,p)
        p=next(w,p)
    j=0
    while j<get(w,HCOUNT):
        st=state(get(w,HVALUES+j*8))
        if get(w,st+72)==1:
            local_add(w,get(w,st+80))
        j=j+1
    observe_live(w)
    return 0

def constant(s:readbuf,w:mutbuf,ins:u64,out:u64) -> u64:
    value=field(w,field(w,ins,K_attrs),K_value)
    k=kind(w,value)
    dest=state(out)
    if k==1 or k==2:
        return set_boolean(w,dest,choose(k==2,1,0))
    if k!=3:
        return 0
    start=get(w,64+value*56+24)
    n=count(w,value)
    i=0
    sign=0
    if n>0 and byte(s,64+start)==45:
        sign=1
        i=1
    mag=0
    while i<n:
        b=byte(s,64+start+i)
        if b<48 or b>57 or mag>1844674407370955161 or (mag==1844674407370955161 and b>53):
            return heap_fail(w,99)
        mag=mag*10+b-48
        i=i+1
    wide(w,dest+8,sign,mag,0)
    copy(w,dest+32,dest+8,24)
    put(w,dest,1)
    return 0

def scalar_instruction(w:mutbuf,ins:u64,op:u64,out:u64) -> u64:
    copy(w,A,state(argument(w,ins,0)),64)
    copy(w,B,state(argument(w,ins,1)),64)
    copy(w,D,state(argument(w,ins,2)),64)
    zero(w,RES,64)
    t=typecode(w,field(w,out,K_type))
    detail=0
    if op==OP_select:
        if get(w,A)==2:
            copy(w,RES,choose(get(w,A+56)==1,B,D),64)
        else:
            join(w,RES,B,D)
    elif op==OP_bool_not:
        if get(w,A)==2:
            set_boolean(w,RES,1-get(w,A+56))
    elif op==OP_bool_and or op==OP_bool_or:
        if get(w,A)==2 and get(w,B)==2:
            result=get(w,A+56)&get(w,B+56)
            if op==OP_bool_or:
                result=get(w,A+56)|get(w,B+56)
            set_boolean(w,RES,result)
    elif op>=OP_compare_eq and op<=OP_compare_ge:
        comparison(w,op)
    else:
        if type_range(w,t)==0:
            return heap_fail(w,99)
        if op>=OP_int_add_checked and op<=OP_int_mul_wrap:
            detail=binary(w,op,t)
        elif op==OP_int_cast:
            mode=field(w,field(w,ins,K_attrs),K_mode)
            m=2
            if is_text(w,mode,'checked')==1:
                m=0
            elif is_text(w,mode,'wrap')==1:
                m=1
            detail=cast(w,t,m)
        elif op==OP_int_shl_checked or op==OP_int_shr_checked:
            detail=shift(w,op,t)
        elif op==OP_int_div_checked or op==OP_int_rem_checked:
            detail=divide(w,op,t)
        elif op>=OP_bit_and and op<=OP_bit_not:
            logical(w,op,t)
        elif op==OP_int_neg_checked:
            if get(w,A)==1:
                negative(w,SCR0,A+32)
                negative(w,SCR1,A+8)
                span(w,RES,SCR0,SCR1)
                if fits(w,RES)==0:
                    zero(w,RES,64)
                    if exact(w,A)==1:
                        detail=5
        else:
            return heap_fail(w,99)
    if detail!=0:
        return heap_fail(w,200+detail)
    return copy(w,state(out),RES,64)

def heap_instruction(s:readbuf,w:mutbuf,ins:u64) -> u64:
    op=get(w,META+ins*64+8)
    put(w,ERR_ITEM,ins)
    output=first(w,field(w,ins,K_out))
    p=output
    while p!=NONE:
        definition(w,p)
        p=next(w,p)
    if op==OP_const:
        return constant(s,w,ins,output)
    if op>OP_const and op<OP_call:
        return scalar_instruction(w,ins,op,output)
    if op==OP_call:
        return call_heap(w,ins)
    source=argument(w,ins,0)
    src=state(source)
    dest=state(output)
    if op==OP_buffer_new or op==OP_buffer_try_new:
        if get(w,src)!=1 or get(w,src+8)==1 or get(w,src+40)>9223372036854775807:
            return heap_fail(w,103)
        put(w,dest+72,1)
        put(w,dest+80,get(w,src+40))
        local_add(w,get(w,src+40))
        return observe_live(w)
    if op==OP_borrow_read or op==OP_borrow_mut:
        root=resource_root(w,source)
        if root==NONE or get(w,state(root)+72)==0:
            return heap_fail(w,104)
        put(w,dest+88,root+1)
        return 0
    if op==OP_loan_end:
        if get(w,src+88)==0:
            return heap_fail(w,105)
        put(w,src+88,0)
        return 0
    if op==OP_owner_move or op==OP_owner_drop:
        if get(w,src+72)!=1 or referenced(w,source)!=0:
            return heap_fail(w,choose(op==OP_owner_move,106,107))
        size=get(w,src+80)
        put(w,src+72,0)
        if op==OP_owner_move:
            put(w,dest+72,1)
            put(w,dest+80,size)
        else:
            local_remove(w,size)
        return 0
    if op==OP_buffer_len:
        root=resource_root(w,source)
        if root==NONE or get(w,state(root)+72)==0:
            return heap_fail(w,111)
        if get(w,state(root)+72)==1:
            put(w,dest,1)
            wide(w,dest+8,0,0,0)
            wide(w,dest+32,0,get(w,state(root)+80),0)
        return 0
    if op>=OP_buffer_load_u64_le and op<=OP_buffer_swap:
        return 0
    return heap_fail(w,112)

def call_heap(w:mutbuf,ins:u64) -> u64:
    index=get(w,META+ins*64)
    child=get(w,FROWS+index*64)
    boundary(w,child,108)
    if get(w,ERROR)!=0:
        return 0
    if get(w,FROWS+index*64+56)==0:
        return heap_fail(w,109)
    before=get(w,HLIVE)
    low=before+get(w,FROWS+index*64+40)
    high=get(w,HLIVE+8)+get(w,FROWS+index*64+48)+choose(low<before,1,0)
    maximum_peak(w,low,high)
    if get(w,VERSION)<8:
        return 0
    outputs=first(w,field(w,ins,K_out))
    origins=field(w,child,K_return_loans)
    ordinal=0
    while outputs!=NONE:
        t=typecode(w,field(w,outputs,K_type))
        if t==14 or t==15:
            origin=nth(w,origins,ordinal)
            param=first(w,field(w,child,K_params))
            pos=0
            found=NONE
            while param!=NONE:
                if text_equal(w,field(w,param,K_name),origin)==1:
                    found=argument(w,ins,pos)
                pos=pos+1
                param=next(w,param)
            root=get(w,state(found)+88)
            if root==0 or get(w,state(root-1)+72)==0:
                return heap_fail(w,110)
            put(w,state(outputs)+88,root)
        ordinal=ordinal+1
        outputs=next(w,outputs)
    return 0

def flow_edge(w:mutbuf,edge_node:u64) -> u64:
    dest_index=locate(w,BROWS,32,get(w,BC),B_SORT,field(w,edge_node,K_target))
    if dest_index==NONE:
        return heap_fail(w,99)
    dest=get(w,BROWS+dest_index*32)
    params=field(w,dest,K_params)
    n=count(w,params)
    if n*96>9437184:
        return heap_fail(w,99)
    zero(w,PROPOSED,n*96)
    epoch=get(w,HEPOCH)+1
    put(w,HEPOCH,epoch)
    args=field(w,edge_node,K_args)
    param=first(w,params)
    argument_node=first(w,args)
    i=0
    while param!=NONE:
        t=typecode(w,field(w,param,K_type))
        put(w,PROPOSED+i*96+64,t)
        put(w,META+param*64+48,i)
        if t>=13 and t<=15:
            source=symbol(w,argument_node,0,0)
            if source!=NONE:
                put(w,META+source*64+32,param+1)
                put(w,META+source*64+40,epoch)
        param=next(w,param)
        argument_node=next(w,argument_node)
        i=i+1
    param=first(w,params)
    argument_node=first(w,args)
    i=0
    while param!=NONE:
        source=symbol(w,argument_node,0,0)
        src=state(source)
        target=PROPOSED+i*96
        t=get(w,target+64)
        if t==13:
            if get(w,src+72)!=1:
                return heap_fail(w,113)
            put(w,target+72,1)
            put(w,target+80,get(w,src+80))
        elif t==14 or t==15:
            root=get(w,src+88)
            if root==0 or get(w,META+(root-1)*64+40)!=epoch:
                return heap_fail(w,114)
            mapped=get(w,META+(root-1)*64+32)
            if mapped==0:
                return heap_fail(w,114)
            put(w,target+88,mapped)
            if get(w,state(root-1)+72)==2:
                at=PROPOSED+get(w,META+(mapped-1)*64+48)*96
                put(w,at+72,2)
        else:
            if get(w,src)!=0:
                copy(w,target,src,64)
        param=next(w,param)
        argument_node=next(w,argument_node)
        i=i+1
    merge_edge(w,dest,params,n)
    return 0

def merge_edge(w:mutbuf,dest:u64,params:u64,n:u64) -> u64:
    seen=get(w,META+dest*64+24)
    if seen==0:
        i=0
        param=first(w,params)
        while param!=NONE:
            copy(w,state(param),PROPOSED+i*96,96)
            param=next(w,param)
            i=i+1
        put(w,META+dest*64+24,1)
        return 0
    merge_stage=0
    while merge_stage<3:
        i=0
        param=first(w,params)
        while param!=NONE:
            old=state(param)
            new=PROPOSED+i*96
            bad=False
            if merge_stage==0:
                bad=(get(w,old+72)==0)!=(get(w,new+72)==0)
            elif merge_stage==1:
                bad=get(w,old+88)!=get(w,new+88)
            else:
                bad=get(w,old+72)!=get(w,new+72)
            if bad:
                put(w,HBLOCK,dest)
                return heap_fail(w,115+merge_stage)
            param=next(w,param)
            i=i+1
        merge_stage=merge_stage+1
    i=0
    param=first(w,params)
    while param!=NONE:
        old=state(param)
        new=PROPOSED+i*96
        if get(w,old+72)==1 and get(w,new+80)>get(w,old+80):
            put(w,old+80,get(w,new+80))
        copy(w,A,old,64)
        copy(w,B,new,64)
        zero(w,RES,64)
        join(w,RES,A,B)
        copy(w,old,RES,64)
        param=next(w,param)
        i=i+1
    return 0

def heap_policy(s:readbuf,w:mutbuf) -> u64:
    if get(w,VERSION)<8:
        i=0
        while i<get(w,FC):
            if get(w,FROWS+i*64+48)!=0 or get(w,FROWS+i*64+40)>word(s,56):
                return fail(w,130)
            i=i+1
        return 0
    name=first(w,field(w,0,K_exports))
    while name!=NONE:
        index=locate(w,FROWS,64,get(w,FC),F_SORT,name)
        if index==NONE:
            return fail(w,99)
        if get(w,FROWS+index*64+48)!=0 or get(w,FROWS+index*64+40)>word(s,56):
            return fail_function(w,131,get(w,FROWS+index*64))
        name=next(w,name)
    return 0
'''
def source():
    own=ast.parse(SOURCE).body
    names={n.name for n in own}|{n.name for n in ast.parse(common.source_helpers()).body}
    extra=[]
    for text in (graph.source(),scalar.SOURCE,arithmetic.COMMON):
        for node in ast.parse(text).body:
            if node.name=='main'or node.name in names:continue
            if text in(scalar.SOURCE,arithmetic.COMMON):
                class Shift(ast.NodeTransformer):
                    def visit_Constant(self,n):
                        if type(n.value)is int and n.value in(512,544,576,608,800):
                            return ast.copy_location(ast.Constant(SCALAR_BASE+n.value),n)
                        return n
                node=ast.fix_missing_locations(Shift().visit(node))
            extra.append(node);names.add(node.name)
    return ast.unparse(ast.Module(body=own+extra,type_ignores=[]))
def main():
    previous=dict(common.C)
    try:
        common.C.update(EXTRA)
        return common.write_module('program_llvm_budget_heap',source())
    finally:
        common.C.clear();common.C.update(previous)
if __name__=='__main__':main()
