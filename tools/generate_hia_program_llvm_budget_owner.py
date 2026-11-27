"""Fixed native decoding, budget analysis, report emission and hashing order."""
from tools import generate_hia_program_llvm_budget_common as common
C=dict(PHASE=256,FEEDBACK=264,HASH_KIND=272,HASH_N=280,HASH_DEST=288,FAIL_STAGE=296,
 ANALYSIS_OUT=4096,REPORT_OUT=65536,R_MODE=common.C['CTRL']+200,
 R_INDEX=common.C['CTRL']+208,R_CLASS=common.C['CTRL']+232,R_CODE_N=common.C['CTRL']+240,
 R_CORE_SHA=common.C['CTRL']+2048,R_STATIC_SHA=common.C['CTRL']+2080,
 R_FINAL_SHA=common.C['CTRL']+2112,R_ENTRY_SHA=common.C['CTRL']+32768,
 PIPELINE_REPLY=int.from_bytes(b'HIABPR01','little'),HEAP_REPLY=int.from_bytes(b'HIABHR01','little'))
SOURCE=r'''
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)<64 or length(o)<65536 or length(w)!=WORK:
        return 4294967293
    if word(s,0)==3549761501701163336:
        return decimal_accumulate(s,o,w)
    phase=get(o,PHASE)
    if phase==0:
        if word(s,0)!=GRAPH_MAGIC or word(s,8)!=0 or word(s,16)>8388608 or word(s,16)>length(s)-64 or word(s,32)==0 or word(s,32)!=length(s)-64-word(s,16):
            return 4294967293
        zero(o,0,512)
        zero(w,CTRL,256)
        put(o,0,PIPELINE_REPLY)
        zero(w,109051904,128)
        put(w,109051904+48,MAX_NODES)
        put(w,109051904+56,64)
        put(o,PHASE,1)
        return 1
    if phase==1:
        if get(o,FEEDBACK)>=4294967292:
            return internal(o,w,1)
        put(o,PHASE,2)
        return 2
    if phase==2:
        if get(o,FEEDBACK)!=0 or get(o,ANALYSIS_OUT)!=GRAPH_REPLY:
            return internal(o,w,2)
        if get(o,ANALYSIS_OUT+8)!=0:
            return error(o,w,2)
        return hash(o,3,0,word(s,16),R_CORE_SHA)
    if phase==3:
        if get(o,FEEDBACK)!=32:
            return internal(o,w,3)
        return report(o,w,4,1,0)
    if phase==4:
        if get(o,FEEDBACK)==4294967292:
            put(w,ERROR,206)
            return error(o,w,4)
        if get(o,FEEDBACK)>=4294967292 or get(o,FEEDBACK)>length(o)-REPORT_OUT:
            return internal(o,w,4)
        return hash(o,5,1,get(o,FEEDBACK),R_STATIC_SHA)
    if phase==5:
        if get(o,FEEDBACK)!=32:
            return internal(o,w,5)
        put(o,PHASE,6)
        return 3
    if phase==6:
        if get(o,FEEDBACK)!=0 or get(o,ANALYSIS_OUT)!=HEAP_REPLY:
            return internal(o,w,6)
        if get(o,ANALYSIS_OUT+8)!=0:
            return error(o,w,6)
        if get(w,VERSION)>=8:
            return report(o,w,7,2,0)
        return report(o,w,9,3,0)
    if phase==7:
        if get(o,FEEDBACK)>=4294967292 or get(o,FEEDBACK)>length(o)-REPORT_OUT:
            return internal(o,w,7)
        return hash(o,8,1,get(o,FEEDBACK),R_ENTRY_SHA+get(w,R_INDEX)*32)
    if phase==8:
        if get(o,FEEDBACK)!=32:
            return internal(o,w,8)
        index=get(w,R_INDEX)+1
        if index<count(w,field(w,0,K_exports)):
            return report(o,w,7,2,index)
        return report(o,w,9,3,0)
    if phase==9:
        if get(o,FEEDBACK)>=4294967292 or get(o,FEEDBACK)>length(o)-REPORT_OUT:
            return internal(o,w,9)
        return hash(o,10,1,get(o,FEEDBACK),R_FINAL_SHA)
    if phase==10:
        if get(o,FEEDBACK)!=32:
            return internal(o,w,10)
        return report(o,w,11,4,0)
    if phase==11:
        if get(o,FEEDBACK)>=4294967292 or get(o,FEEDBACK)>length(o)-REPORT_OUT:
            return internal(o,w,11)
        put(o,8,0)
        return finish(o,w)
    if phase==90:
        if get(o,FEEDBACK)>=4294967292 or get(o,FEEDBACK)>length(o)-REPORT_OUT:
            return internal(o,w,90)
        put(o,8,1)
        put(o,24,get(w,R_CLASS))
        put(o,32,get(w,R_CODE_N))
        put(o,40,get(w,ERROR))
        put(o,48,get(o,FAIL_STAGE))
        return finish(o,w)
    return 4294967293

def hash(o:mutbuf,next:u64,kind:u64,n:u64,dest:u64) -> u32:
    put(o,PHASE,next)
    put(o,HASH_KIND,kind)
    put(o,HASH_N,n)
    put(o,HASH_DEST,dest)
    return 5

def report(o:mutbuf,w:mutbuf,next:u64,mode:u64,index:u64) -> u32:
    put(w,R_MODE,mode)
    put(w,R_INDEX,index)
    put(o,PHASE,next)
    return 4

def error(o:mutbuf,w:mutbuf,stage:u64) -> u32:
    put(o,FAIL_STAGE,stage)
    return report(o,w,90,5,0)

def internal(o:mutbuf,w:mutbuf,stage:u64) -> u32:
    put(o,8,2)
    put(o,40,get(o,FEEDBACK))
    put(o,48,stage)
    put(o,64,0)
    put(o,72,get(w,VERSION))
    return 0

def finish(o:mutbuf,w:mutbuf) -> u32:
    put(o,56,get(w,FC))
    put(o,64,get(o,FEEDBACK))
    put(o,72,get(w,VERSION))
    i=0
    while i<32:
        store(o,96+i,byte(w,R_CORE_SHA+i))
        i=i+1
    return 0

def decimal_accumulate(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    base=word(s,8)
    capacity=word(s,16)
    n=word(s,24)
    amount=word(s,32)
    if amount!=length(s)-64 or base>length(o) or capacity>length(o)-base or n>capacity or word(s,40)!=0 or word(s,48)!=0 or word(s,56)!=0:
        return 4294967293
    i=0
    while i<amount:
        digit=byte(s,64+i)
        if digit<48 or digit>57:
            return 4294967293
        carry=digit-48
        j=0
        while j<n:
            value=byte(o,base+j)*10+carry
            store(o,base+j,value&255)
            carry=value>>8
            j=j+1
        while carry!=0:
            if n==capacity:
                return 4294967294
            store(o,base+n,carry&255)
            carry=carry>>8
            n=n+1
        i=i+1
    if n==0:
        if capacity==0:
            return 4294967294
        store(o,base,0)
        n=1
    put(w,CTRL+248,n)
    if n>=4294967292:
        return 4294967292
    return n
'''
def main():
 import ast
 tree=ast.parse(SOURCE)
 class E(ast.NodeTransformer):
  def visit_Name(self,n):return ast.copy_location(ast.Constant(C[n.id]),n)if n.id in C else n
 source=ast.unparse(ast.fix_missing_locations(E().visit(tree)))
 return common.write_module('program_llvm_budget_owner',source)
if __name__=='__main__':main()
