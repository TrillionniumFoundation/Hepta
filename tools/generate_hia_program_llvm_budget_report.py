"""Canonical native resource reports over the actual graph and heap analysis."""
import ast,json
from tools import generate_hia_program_llvm_budget_common as common
SOURCE=r'''
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<64 or length(w)<WORK:
        return 4294967293
    if word(s,0)!=GRAPH_MAGIC or word(s,16)>length(s)-64 or word(s,32)!=length(s)-64-word(s,16):
        return 4294967293
    mode=get(w,R_MODE)
    if mode<1 or mode>5 or (mode!=5 and (get(w,DONE)!=GRAPH_DONE or get(w,ERROR)!=0)):
        return 4294967293
    if mode>=2 and mode<=4 and get(w,HDONE)!=HEAP_DONE:
        return 4294967293
    put(w,R_AT,0)
    put(w,R_ERROR,0)
    if mode==5:
        error_report(o,w)
    elif mode==1:
        static_report(s,o,w,0)
    elif mode==2:
        entry_report(s,o,w,get(w,R_INDEX),0)
    else:
        final_report(s,o,w,choose(mode==4,1,0))
    if get(w,R_ERROR)!=0:
        return 4294967295-get(w,R_ERROR)
    return get(w,R_AT)

def append(o:mutbuf,w:mutbuf,value:u64) -> u64:
    if get(w,R_ERROR)!=0:
        return 0
    at=get(w,R_AT)
    if at>=length(o):
        put(w,R_ERROR,1)
        return 0
    store(o,at,value)
    put(w,R_AT,at+1)
    return 0

def append_word(o:mutbuf,w:mutbuf,value:u64,n:u64) -> u64:
    if get(w,R_ERROR)!=0:
        return 0
    at=get(w,R_AT)
    if at>length(o) or n>length(o)-at:
        put(w,R_ERROR,1)
        return 0
    i=0
    while i<n:
        store(o,at+i,(value>>(8*i))&255)
        i=i+1
    put(w,R_AT,at+n)
    return 0

def text(o:mutbuf,w:mutbuf,node:u64) -> u64:
    if node==NONE or kind(w,node)!=4:
        put(w,R_ERROR,2)
        return 0
    append(o,w,34)
    p=get(w,64+node*56+24)
    n=count(w,node)
    i=0
    while i<n:
        value=byte(w,p+i)
        if value==34 or value==92:
            append(o,w,92)
            append(o,w,value)
        elif value<32:
            literal(o,w,'\\u00')
            append(o,w,hex_digit(value>>4))
            append(o,w,hex_digit(value&15))
        else:
            append(o,w,value)
        i=i+1
    append(o,w,34)
    return 0

def hex_digit(n:u64) -> u64:
    if n<10:
        return 48+n
    return 87+n

def digest(o:mutbuf,w:mutbuf,p:u64) -> u64:
    append(o,w,34)
    i=0
    while i<32:
        x=byte(w,p+i)
        append(o,w,hex_digit(x>>4))
        append(o,w,hex_digit(x&15))
        i=i+1
    append(o,w,34)
    return 0

def decimal_scratch(o:mutbuf,w:mutbuf,n:u64) -> u64:
    while n>0 and byte(w,R_NUMBER+n-1)==0:
        n=n-1
    if n==0:
        return append(o,w,48)
    digits=0
    while n>0:
        i=n
        remainder=0
        while i>0:
            i=i-1
            value=(remainder<<8)+byte(w,R_NUMBER+i)
            store(w,R_NUMBER+i,value//10)
            remainder=value%10
        store(w,R_DIGITS+digits,48+remainder)
        digits=digits+1
        while n>0 and byte(w,R_NUMBER+n-1)==0:
            n=n-1
        if digits==4300 and n!=0:
            put(w,R_ERROR,3)
            return 0
    while digits>0:
        digits=digits-1
        append(o,w,byte(w,R_DIGITS+digits))
    return 0

def number(o:mutbuf,w:mutbuf,value:u64) -> u64:
    put(w,R_NUMBER,value)
    return decimal_scratch(o,w,8)

def peak(o:mutbuf,w:mutbuf,index:u64) -> u64:
    put(w,R_NUMBER,get(w,FROWS+index*64+40))
    put(w,R_NUMBER+8,get(w,FROWS+index*64+48))
    return decimal_scratch(o,w,16)

def allocator_limit(s:readbuf,o:mutbuf,w:mutbuf) -> u64:
    p=64+word(s,16)
    n=word(s,32)
    while n>0 and byte(s,p+n-1)==0:
        n=n-1
    if n>1786:
        put(w,R_ERROR,3)
        return 0
    i=0
    while i<n:
        store(w,R_NUMBER+i,byte(s,p+i))
        i=i+1
    return decimal_scratch(o,w,n)

def limits(s:readbuf,o:mutbuf,w:mutbuf,heap:u64) -> u64:
    literal(o,w,'{"max_allocator_interactions":')
    allocator_limit(s,o,w)
    literal(o,w,',"max_call_depth":')
    number(o,w,word(s,48))
    if heap==1:
        literal(o,w,',"max_live_heap_bytes":')
        number(o,w,word(s,56))
    literal(o,w,',"max_vm_ticks":')
    number(o,w,word(s,40))
    append(o,w,125)
    return 0

def event_row(o:mutbuf,w:mutbuf,index:u64,heap:u64) -> u64:
    literal(o,w,'{"function":')
    text(o,w,get(w,FROWS+index*64+8))
    p=get(w,FM)+index*get(w,METRIC)
    literal(o,w,',"max_allocator_interactions":')
    number(o,w,get(w,p))
    literal(o,w,',"max_call_depth":')
    number(o,w,get(w,p+2*get(w,WIDTH)))
    if heap==1:
        literal(o,w,',"max_live_heap_bytes":')
        peak(o,w,index)
    literal(o,w,',"max_vm_ticks":')
    number(o,w,get(w,p+get(w,WIDTH)))
    append(o,w,125)
    return 0

def static_report(s:readbuf,o:mutbuf,w:mutbuf,signed:u64) -> u64:
    literal(o,w,'{"claims":')
    static_claims(o,w,get(w,VERSION))
    if get(w,VERSION)>=8:
        literal(o,w,',"core_schema":')
        text(o,w,field(w,0,K_schema))
    literal(o,w,',"core_sha256":')
    digest(o,w,R_CORE_SHA)
    literal(o,w,',"functions":[')
    i=0
    while i<get(w,FC):
        if i>0:
            append(o,w,44)
        event_row(o,w,i,0)
        i=i+1
    append(o,w,93)
    if get(w,VERSION)>=8:
        literal(o,w,',"input_sha256":')
        digest(o,w,R_CORE_SHA)
    literal(o,w,',"limits":')
    limits(s,o,w,0)
    if get(w,VERSION)==8:
        literal(o,w,',"profile":"acyclic-byte-owner-parameter-loans-v8"')
    elif get(w,VERSION)==9:
        literal(o,w,',"profile":"acyclic-byte-owner-fixed-width-memory-v9"')
    literal(o,w,',"schema":')
    if get(w,VERSION)==8:
        literal(o,w,'"hepta.hia.static-budget.v2"')
    elif get(w,VERSION)==9:
        literal(o,w,'"hepta.hia.static-budget.v4"')
    else:
        literal(o,w,'"hepta.hia.static-budget.v1"')
    if signed==1:
        literal(o,w,',"sha256":')
        digest(o,w,R_STATIC_SHA)
    literal(o,w,',"status":"finite_structural_upper_bound_not_native_time_proof"}')
    return 0

def entry_report(s:readbuf,o:mutbuf,w:mutbuf,ordinal:u64,signed:u64) -> u64:
    exports=field(w,0,K_exports)
    if get(w,VERSION)<8 or ordinal>=count(w,exports):
        put(w,R_ERROR,2)
        return 0
    name=nth(w,exports,ordinal)
    index=locate(w,FROWS,64,get(w,FC),F_SORT,name)
    if index==NONE:
        put(w,R_ERROR,2)
        return 0
    literal(o,w,'{"claims":')
    entry_claims(o,w,get(w,VERSION))
    literal(o,w,',"core_schema":')
    text(o,w,field(w,0,K_schema))
    literal(o,w,',"core_sha256":')
    digest(o,w,R_CORE_SHA)
    literal(o,w,',"function":')
    text(o,w,name)
    literal(o,w,',"input_sha256":')
    digest(o,w,R_CORE_SHA)
    literal(o,w,',"limit_bytes":')
    number(o,w,word(s,56))
    literal(o,w,',"local_peak_summaries":[')
    i=0
    while i<get(w,FC):
        if i>0:
            append(o,w,44)
        literal(o,w,'{"function":')
        text(o,w,get(w,FROWS+i*64+8))
        literal(o,w,',"max_additional_local_payload_bytes":')
        peak(o,w,i)
        append(o,w,125)
        i=i+1
    literal(o,w,'],"peak_bound_bytes":')
    peak(o,w,index)
    if get(w,VERSION)==9:
        literal(o,w,',"profile":"borrowed-call-local-peaks-word-memory-v9","schema":"hepta.hia.entry-live-heap-admission.v2"')
    else:
        literal(o,w,',"profile":"borrowed-call-local-peaks-v8","schema":"hepta.hia.entry-live-heap-admission.v1"')
    if signed==1:
        literal(o,w,',"sha256":')
        digest(o,w,R_ENTRY_SHA+ordinal*32)
    literal(o,w,',"status":"qualified_public_entry_requested_payload_only"}')
    return 0

def final_report(s:readbuf,o:mutbuf,w:mutbuf,signed:u64) -> u64:
    literal(o,w,'{"borrowed_entry_payload":[')
    exports=field(w,0,K_exports)
    n=count(w,exports)
    if get(w,VERSION)>=8:
        i=0
        while i<n:
            if i>0:
                append(o,w,44)
            entry_report(s,o,w,i,1)
            i=i+1
    literal(o,w,'],"claims":')
    final_claims(o,w)
    literal(o,w,',"core_schema":')
    text(o,w,field(w,0,K_schema))
    literal(o,w,',"core_sha256":')
    digest(o,w,R_CORE_SHA)
    literal(o,w,',"exports":[')
    i=0
    while i<n:
        if i>0:
            append(o,w,44)
        index=locate(w,FROWS,64,get(w,FC),F_SORT,nth(w,exports,i))
        if index==NONE:
            put(w,R_ERROR,2)
            return 0
        event_row(o,w,index,1)
        i=i+1
    literal(o,w,'],"input_sha256":')
    digest(o,w,R_CORE_SHA)
    literal(o,w,',"limits":')
    limits(s,o,w,1)
    literal(o,w,',"profile":"explicit-scalar-exports-acyclic-byte-resources-v1","schema":"hepta.hia.bounded-resources.v1"')
    if signed==1:
        literal(o,w,',"sha256":')
        digest(o,w,R_FINAL_SHA)
    literal(o,w,',"static_events":')
    static_report(s,o,w,1)
    literal(o,w,',"status":"qualified_structural_events_and_requested_payload_only"}')
    return 0
'''
ERROR_SOURCE=r'''

def raw_text(o:mutbuf,w:mutbuf,node:u64) -> u64:
    if node==NONE or kind(w,node)!=4:
        put(w,R_ERROR,2)
        return 0
    p=get(w,64+node*56+24)
    i=0
    while i<count(w,node):
        append(o,w,byte(w,p+i))
        i=i+1
    return 0

def error_report(o:mutbuf,w:mutbuf) -> u64:
    status=get(w,ERROR)
    put(w,R_CLASS,47)
    put(w,R_CODE_N,0)
    if status==206:
        put(w,R_CLASS,24)
        return literal(o,w,'Exceeds the limit (4300 digits) for integer string conversion; use sys.set_int_max_str_digits() to increase the limit')
    if status==0 or status==99:
        put(w,R_ERROR,2)
        return 0
    if status>=100 and status!=130:
        put(w,R_CLASS,75)
    if status>=1 and status<=5:
        literal(o,w,'E_HIA_BUDGET_PROFILE')
    elif status==6 or status==8:
        literal(o,w,'E_HIA_BUDGET_GRAPH')
    elif (status>=10 and status<=12) or status==130 or status==131:
        literal(o,w,'E_HIA_BUDGET_EXCEEDED')
    elif status==14:
        literal(o,w,'E_HIA_BUDGET_POLICY')
    else:
        literal(o,w,'E_HIA_BUDGET_UNBOUNDED')
    put(w,R_CODE_N,get(w,R_AT))
    literal(o,w,': ')
    return error_detail(o,w,status)

def error_location(o:mutbuf,w:mutbuf,block:u64) -> u64:
    raw_text(o,w,field(w,get(w,ERR_FN),K_name))
    if block==1:
        append(o,w,47)
        raw_text(o,w,field(w,get(w,ERR_BLOCK),K_id))
    return literal(o,w,': ')

def error_detail(o:mutbuf,w:mutbuf,status:u64) -> u64:
    if status==1:
        return literal(o,w,'bounded resources require explicit primitive v1..v6 or reviewed byte-only v8/v9 Core')
    if status==2:
        return literal(o,w,'bounded resources require 1..128 explicit scalar exports')
    if status==3:
        literal(o,w,'unreviewed ')
        raw_text(o,w,field(w,0,K_schema))
        return literal(o,w,' terminator')
    if status==4 or status==5:
        error_location(o,w,0)
        if status==4:
            literal(o,w,'opcode lacks this ')
        else:
            literal(o,w,'resource type lacks this ')
        raw_text(o,w,field(w,0,K_schema))
        return literal(o,w,' resource-event review')
    if status==6 or status==7:
        literal(o,w,'HIA call graph: ')
        if status==6:
            return literal(o,w,'unknown dependency')
        return literal(o,w,'recursion or CFG cycle requires a separate invariant')
    if status==8 or status==9:
        raw_text(o,w,field(w,get(w,ERR_FN),K_name))
        literal(o,w,' control flow: ')
        if status==8:
            return literal(o,w,'unknown dependency')
        return literal(o,w,'recursion or CFG cycle requires a separate invariant')
    if status>=10 and status<=12:
        error_location(o,w,0)
        if status==10:
            literal(o,w,'max_allocator_interactions')
        elif status==11:
            literal(o,w,'max_vm_ticks')
        else:
            literal(o,w,'max_call_depth')
        return literal(o,w,' exceeds explicit policy')
    if status==14:
        return literal(o,w,'complete exact integer limits required: allocator interactions >=0, VM ticks 1..10000000, call frames 1..256, payload bytes 0..1073741824')
    if status==130:
        return literal(o,w,'requested payload peak exceeds bounded resource policy')
    if status==131:
        error_location(o,w,0)
        return literal(o,w,'live payload entry bound exceeds policy')
    if status==201:
        return literal(o,w,'checked constant arithmetic may trap')
    if status==202:
        return literal(o,w,'unreviewed integer cast mode cannot qualify a heap budget')
    if status==203:
        return literal(o,w,'checked constant shift count traps')
    if status==204:
        return literal(o,w,'checked constant division or remainder traps')
    if status==205:
        error_location(o,w,1)
        return literal(o,w,'checked constant negation may trap')
    if status>=100 and status<=102:
        error_location(o,w,0)
    else:
        error_location(o,w,1)
    if status==100:
        return literal(o,w,'resource arguments have unbounded external extent')
    if status==101:
        return literal(o,w,'owned return needs a caller-size invariant')
    if status==102:
        return literal(o,w,'missing reachable CFG input')
    if status==103:
        return literal(o,w,'allocator extent lacks a finite verified bound')
    if status==104:
        return literal(o,w,'borrowed extent lacks a bounded owner root')
    if status==105:
        return literal(o,w,'ending a loan without a bounded root')
    if status==106:
        return literal(o,w,'owner move lacks a free bounded source')
    if status==107:
        return literal(o,w,'drop lacks a free bounded source')
    if status==108:
        return literal(o,w,'interprocedural resource transfer requires a separate proof')
    if status==109:
        return literal(o,w,'callee heap bound not available')
    if status==110:
        return literal(o,w,'returned loan lacks its caller root')
    if status==111:
        return literal(o,w,'buffer.len lacks a bounded root')
    if status==112:
        literal(o,w,'unreviewed opcode ')
        raw_text(o,w,field(w,get(w,ERR_ITEM),K_op))
        return literal(o,w,' has no heap accounting')
    if status==113:
        return literal(o,w,'missing bounded owner at edge')
    if status==114:
        return literal(o,w,'loan edge lacks its bounded owner')
    if status==115:
        return literal(o,w,'incompatible owner inventory at a CFG join')
    if status==116:
        return literal(o,w,'incompatible borrowed owner roots')
    if status==117:
        return literal(o,w,'local owner and external loan roots disagree')
    put(w,R_ERROR,2)
    return 0
'''
STATIC_CLAIMS=dict(finite_acyclic_cfg_and_call_graph_checked=True,
 allocator_interactions_upper_bounded=True,vm_tick_events_upper_bounded=True,
 native_cpu_time_or_rss_proved=False,full_source_to_core_refinement_proved=False,
 whole_language_soundness_proved=False)
ENTRY_CLAIMS=dict(canonical_core_and_return_origins_reverified=True,
 public_entry_total_requested_payload_bounded=True,
 callee_external_payload_excluded_from_local_summaries=True,
 all_private_entry_total_payload_bounded=False,caller_values_or_external_extent_promises_trusted=False,
 owned_call_transfer_or_chain_storage_bounded=False,allocator_interactions_or_vm_ticks_bounded=False,
 termination_or_unwinding_proved=False,process_rss_or_native_stack_bytes_bounded=False,
 source_or_native_backend_refinement_proved=False,whole_language_soundness_proved=False)
FINAL_CLAIMS=dict(canonical_core_reverified=True,every_explicit_public_export_covered=True,
 acyclic_control_and_call_graphs_checked=True,allocator_interactions_and_vm_ticks_bounded=True,
 root_inclusive_synchronous_vm_frames_bounded=True,requested_live_hia_byte_payload_bounded=True,
 normal_return_resource_obligations_checked=True,program_traps_excluded=False,
 allocator_success_guaranteed=False,checker_to_formal_model_refinement_proved=False,
 source_to_core_or_native_backend_refinement_proved=False,process_rss_or_native_stack_bytes_bounded=False,
 whole_language_soundness_proved=False,retained_receipt_grants_admission=False)
C=dict(R_MODE=common.C['CTRL']+200,R_INDEX=common.C['CTRL']+208,R_AT=common.C['CTRL']+216,
 R_ERROR=common.C['CTRL']+224,R_CLASS=common.C['CTRL']+232,R_CODE_N=common.C['CTRL']+240,R_CORE_SHA=common.C['CTRL']+2048,
 R_STATIC_SHA=common.C['CTRL']+2080,R_FINAL_SHA=common.C['CTRL']+2112,
 R_ENTRY_SHA=common.C['CTRL']+32768,R_NUMBER=common.C['TMP']+16384,
 R_DIGITS=common.C['TMP']+20480,HDONE=common.C['CTRL']+112,
 HEAP_DONE=int.from_bytes(b'HIABHD01','little'))
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def source():
    src=SOURCE+ERROR_SOURCE
    src+='\ndef static_claims(o:mutbuf,w:mutbuf,version:u64) -> u64:\n'
    for version in(9,8,1):
        claims=dict(STATIC_CLAIMS)
        if version>=8:
            claims.update(canonical_return_origins_reverified=True,recursive_chain_costs_bounded=False,runtime_view_storage_or_native_stack_bounded=False)
        if version==9:claims['fixed_width_memory_allocates_payload']=False
        src+=f'    if version=={version}'+(' or version<8'if version==1 else'')+':\n'
        src+='        return literal(o,w,'+repr(canonical(claims))+')\n'
    src+='    return 0\n\ndef entry_claims(o:mutbuf,w:mutbuf,version:u64) -> u64:\n'
    src+='    if version==9:\n        return literal(o,w,'+repr(canonical(dict(ENTRY_CLAIMS,fixed_width_memory_allocates_payload=False)))+')\n'
    src+='    return literal(o,w,'+repr(canonical(ENTRY_CLAIMS))+')\n'
    src+='\ndef final_claims(o:mutbuf,w:mutbuf) -> u64:\n    return literal(o,w,'+repr(canonical(FINAL_CLAIMS))+')\n'
    tree=ast.parse(src);literals=[]
    class L(ast.NodeTransformer):
        def visit_Call(self,n):
            n=self.generic_visit(n)
            if isinstance(n.func,ast.Name)and n.func.id=='literal':
                text=n.args[-1].value
                if text not in literals:literals.append(text)
                n.args[-1]=ast.Constant(literals.index(text))
            return n
        def visit_Name(self,n):
            return ast.copy_location(ast.Constant(C[n.id]),n)if n.id in C else n
    tree=ast.fix_missing_locations(L().visit(tree));src=ast.unparse(tree)
    src+='\n\ndef literal(o:mutbuf,w:mutbuf,index:u64) -> u64:\n'
    for group in range(0,len(literals),16):
        src+=f'    if index<{group+16}:\n        return literal_{group}(o,w,index)\n'
    src+='    return 0\n'
    for group in range(0,len(literals),16):
        src+=f'\ndef literal_{group}(o:mutbuf,w:mutbuf,index:u64) -> u64:\n'
        for i in range(group,min(group+16,len(literals))):
            src+=f'    if index=={i}:\n'
            raw=literals[i].encode()
            for at in range(0,len(raw),8):
                part=raw[at:at+8]
                src+=f'        append_word(o,w,{int.from_bytes(part,"little")},{len(part)})\n'
            src+='        return 0\n'
        src+='    return 0\n'
    return src
def main():return common.write_module('program_llvm_budget_report',source())
if __name__=='__main__':main()
