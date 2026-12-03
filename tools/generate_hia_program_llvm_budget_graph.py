"""Fresh native graph/profile inventory and exact structural resource events."""
from tools.generate_hia_program_llvm_budget_common import write_module
from tools.generate_hia_program_llvm_common import OP_NAMES
from hepta.hia_static_budget import _V8_BYTE_OPS,_V9_WORD_OPS
SOURCE=r'''
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w)<WORK or length(o)<32896 or length(s)<64:
        return 4294967293
    zero(o,0,128)
    put(o,0,GRAPH_REPLY)
    if word(s,0)!=GRAPH_MAGIC or word(s,8)!=0 or word(s,16)>8388608 or word(s,32)==0:
        put(o,8,99)
        return 0
    if word(s,16)>length(s)-64 or word(s,32)!=length(s)-64-word(s,16):
        put(o,8,99)
        return 0
    if get(w,0)!=5208772604367785521 or get(w,8)==0 or get(w,8)>MAX_NODES or get(w,24)>CTRL or get(w,40)!=word(s,16):
        put(o,8,99)
        return 0
    zero(w,CTRL,1048576)
    zero(w,FROWS,65536)
    zero(w,META,get(w,8)*64)
    if word(s,40)==0 or word(s,40)>10000000 or word(s,48)==0 or word(s,48)>256 or word(s,56)>1073741824:
        fail(w,14)
    if get(w,ERROR)==0:
        inventory(s,w)
    if get(w,ERROR)==0:
        event_functions(s,w)
    if get(w,ERROR)==0:
        check_limits(s,w)
    status=get(w,ERROR)
    put(o,8,status)
    put(o,16,get(w,ERR_FN))
    put(o,24,get(w,ERR_BLOCK))
    put(o,32,get(w,ERR_ITEM))
    put(o,40,get(w,FC))
    put(o,48,get(w,VERSION))
    put(o,56,get(w,WIDTH))
    if status==0:
        put(w,DONE,GRAPH_DONE)
        i=0
        while i<get(w,FC):
            p=get(w,FM)+i*get(w,METRIC)
            dest=128+i*32
            put(o,dest,get(w,FROWS+i*64))
            put(o,dest+8,get(w,p))
            put(o,dest+16,get(w,p+get(w,WIDTH)))
            put(o,dest+24,get(w,p+get(w,WIDTH)*2))
            i=i+1
    return 0

def version(w:mutbuf,node:u64) -> u64:
    if is_text(w,node,'hepta.hia.program.v1')==1:
        return 1
    if is_text(w,node,'hepta.hia.program.v2')==1:
        return 2
    if is_text(w,node,'hepta.hia.program.v3')==1:
        return 3
    if is_text(w,node,'hepta.hia.program.v4')==1:
        return 4
    if is_text(w,node,'hepta.hia.program.v5')==1:
        return 5
    if is_text(w,node,'hepta.hia.program.v6')==1:
        return 6
    if is_text(w,node,'hepta.hia.program.v8')==1:
        return 8
    if is_text(w,node,'hepta.hia.program.v9')==1:
        return 9
    return 0

def type_inventory(w:mutbuf,array:u64,definitions:u64) -> u64:
    node=first(w,array)
    while node!=NONE:
        t=node
        if definitions==1:
            t=field(w,node,K_type)
        value=typecode(w,t)
        if value==0 or value>15:
            return 1
        node=next(w,node)
    return 0

def profile_function(w:mutbuf,fn:u64) -> u64:
    bad=type_inventory(w,field(w,fn,K_params),1)|type_inventory(w,field(w,fn,K_returns),0)
    block=first(w,field(w,fn,K_blocks))
    while block!=NONE:
        bad=bad|type_inventory(w,field(w,block,K_params),1)
        term=field(w,block,K_term)
        op=field(w,term,K_op)
        if is_text(w,op,'ret')==0 and is_text(w,op,'trap')==0 and is_text(w,op,'jump')==0 and is_text(w,op,'branch')==0:
            return fail_function(w,3,fn)
        ins=first(w,field(w,block,K_ops))
        while ins!=NONE:
            code=opcode(w,field(w,ins,K_op))
            if allowed(code,get(w,VERSION))==0:
                return fail_function(w,4,fn)
            bad=bad|type_inventory(w,field(w,ins,K_out),1)
            ins=next(w,ins)
        block=next(w,block)
    if bad!=0:
        return fail_function(w,5,fn)
    return 0

def inventory(s:readbuf,w:mutbuf) -> u64:
    v=version(w,field(w,0,K_schema))
    if v==0 or word(s,24)!=0:
        return fail(w,1)
    put(w,VERSION,v)
    exports=field(w,0,K_exports)
    if kind(w,exports)!=5 or count(w,exports)==0 or count(w,exports)>128:
        return fail(w,2)
    functions=field(w,0,K_functions)
    n=count(w,functions)
    if kind(w,functions)!=5 or n==0 or n>1024:
        return fail(w,99)
    put(w,FC,n)
    node=first(w,functions)
    i=0
    while i<n:
        row=FROWS+i*64
        put(w,row,node)
        put(w,row+8,field(w,node,K_name))
        put(w,row+16,field(w,node,K_entry))
        put(w,row+24,field(w,node,K_blocks))
        put(w,row+32,count(w,field(w,node,K_blocks)))
        if get(w,row+32)==0 or get(w,row+32)>4096:
            return fail(w,99)
        if v>=8:
            profile_function(w,node)
            if get(w,ERROR)!=0:
                return 0
        node=next(w,node)
        i=i+1
    rows_sorted(w,FROWS,64,n,F_SORT)
    zero(w,F_ADJ,(n*n+7)//8)
    i=0
    while i<n:
        fn=get(w,FROWS+i*64)
        block=first(w,field(w,fn,K_blocks))
        while block!=NONE:
            ins=first(w,field(w,block,K_ops))
            while ins!=NONE:
                op=opcode(w,field(w,ins,K_op))
                put(w,META+ins*64+8,op)
                if op==OP_call:
                    child=field(w,field(w,ins,K_attrs),K_function)
                    index=locate(w,FROWS,64,n,F_SORT,child)
                    if index==NONE:
                        return fail_function(w,6,fn)
                    put(w,META+ins*64,index)
                    add_edge(w,F_ADJ,n,i,index)
                ins=next(w,ins)
            block=next(w,block)
        i=i+1
    if topological(w,n,F_SORT,F_ADJ,F_DEG,F_QUEUE,F_ORDER)!=0:
        return fail(w,7)
    bits=0
    remaining=get(w,8)
    while remaining>0:
        bits=bits+1
        remaining=remaining>>1
    width=(((n+1)*(bits+1)+64+63)//64)*8
    stride=width*2+8
    if stride*(n+4096)>33554432:
        return fail(w,99)
    put(w,WIDTH,width)
    put(w,METRIC,stride)
    put(w,FM,FMETRICS)
    put(w,BM,FMETRICS+n*stride)
    zero(w,FMETRICS,n*stride)
    return 0

def edge_target(w:mutbuf,fn:u64,source_index:u64,edge_node:u64,n:u64) -> u64:
    target=field(w,edge_node,K_target)
    to=locate(w,BROWS,32,n,B_SORT,target)
    if to==NONE:
        return fail_function(w,8,fn)
    add_edge(w,B_ADJ,n,source_index,to)
    return 0

def blocks(w:mutbuf,fn:u64) -> u64:
    array=field(w,fn,K_blocks)
    n=count(w,array)
    put(w,BC,n)
    zero(w,B_ADJ,(n*n+7)//8)
    node=first(w,array)
    i=0
    while i<n:
        put(w,BROWS+i*32,node)
        put(w,BROWS+i*32+8,field(w,node,K_id))
        put(w,META+node*64+16,i)
        node=next(w,node)
        i=i+1
    rows_sorted(w,BROWS,32,n,B_SORT)
    i=0
    while i<n:
        block=get(w,BROWS+i*32)
        term=field(w,block,K_term)
        name=field(w,term,K_op)
        if is_text(w,name,'jump')==1:
            edge_target(w,fn,i,term,n)
        elif is_text(w,name,'branch')==1:
            edge_target(w,fn,i,field(w,term,K_then),n)
            edge_target(w,fn,i,field(w,term,K_else),n)
        if get(w,ERROR)!=0:
            return 0
        i=i+1
    if topological(w,n,B_SORT,B_ADJ,B_DEG,B_QUEUE,B_ORDER)!=0:
        return fail_function(w,9,fn)
    return 0

def event_functions(s:readbuf,w:mutbuf) -> u64:
    ordinal=get(w,FC)
    while ordinal>0:
        ordinal=ordinal-1
        index=get(w,F_ORDER+ordinal*8)
        fn=get(w,FROWS+index*64)
        put(w,FI,index)
        blocks(w,fn)
        if get(w,ERROR)!=0:
            return 0
        zero(w,get(w,BM),get(w,BC)*get(w,METRIC))
        j=get(w,BC)
        while j>0:
            j=j-1
            block=get(w,B_ORDER+j*8)
            event_block(w,block)
            if get(w,ERROR)!=0:
                return 0
        entry=locate(w,BROWS,32,get(w,BC),B_SORT,field(w,fn,K_entry))
        if entry==NONE:
            return fail_function(w,8,fn)
        result=get(w,FM)+index*get(w,METRIC)
        copy(w,result,get(w,BM)+entry*get(w,METRIC),get(w,METRIC))
        if big_add_small(w,result+get(w,WIDTH),1,get(w,WIDTH))!=0:
            return fail(w,99)
    return 0

def event_block(w:mutbuf,index:u64) -> u64:
    block=get(w,BROWS+index*32)
    width=get(w,WIDTH)
    p=get(w,BM)+index*get(w,METRIC)
    ops=field(w,block,K_ops)
    if big_add_small(w,p+width,count(w,ops)+1,width)!=0:
        return fail(w,99)
    depth=1
    ins=first(w,ops)
    while ins!=NONE:
        op=get(w,META+ins*64+8)
        if op==OP_buffer_new or op==OP_buffer_try_new or op==OP_owner_drop:
            if big_add_small(w,p,1,width)!=0:
                return fail(w,99)
        if op==OP_call:
            child=get(w,FM)+get(w,META+ins*64)*get(w,METRIC)
            if big_add(w,p,child,width)!=0 or big_add(w,p+width,child+width,width)!=0:
                return fail(w,99)
            d=get(w,child+width*2)+1
            if d>depth:
                depth=d
        ins=next(w,ins)
    bestalloc=NONE
    bestticks=NONE
    j=0
    while j<get(w,BC):
        if edge(w,B_ADJ,get(w,BC),index,j)!=0:
            other=get(w,BM)+j*get(w,METRIC)
            if bestalloc==NONE or big_compare(w,other,bestalloc,width)==2:
                bestalloc=other
            if bestticks==NONE or big_compare(w,other+width,bestticks,width)==2:
                bestticks=other+width
            d=get(w,other+width*2)
            if d>depth:
                depth=d
        j=j+1
    if bestalloc!=NONE:
        if big_add(w,p,bestalloc,width)!=0 or big_add(w,p+width,bestticks,width)!=0:
            return fail(w,99)
    put(w,p+width*2,depth)
    return 0

def check_limits(s:readbuf,w:mutbuf) -> u64:
    i=0
    while i<get(w,FC):
        p=get(w,FM)+i*get(w,METRIC)
        fn=get(w,FROWS+i*64)
        if big_larger_input(s,w,p,64+word(s,16),word(s,32),get(w,WIDTH))!=0:
            return fail_function(w,10,fn)
        if big_larger_small(w,p+get(w,WIDTH),word(s,40),get(w,WIDTH))!=0:
            return fail_function(w,11,fn)
        if get(w,p+get(w,WIDTH)*2)>word(s,48):
            return fail_function(w,12,fn)
        i=i+1
    return 0
'''
def source():
    text=SOURCE+'\ndef allowed(op:u64,version:u64) -> u64:\n'
    bytecodes=[OP_NAMES.index(x)+1 for x in sorted(_V8_BYTE_OPS)]
    wordcodes=[OP_NAMES.index(x)+1 for x in sorted(_V9_WORD_OPS)]
    text+='    if '+' or '.join('op=='+str(n)for n in bytecodes)+':\n        return 1\n'
    text+='    if version==9 and ('+' or '.join('op=='+str(n)for n in wordcodes)+'):\n        return 1\n'
    return text+'    return 0\n'
def main():return write_module('program_llvm_budget_graph',source())
if __name__=='__main__':main()
