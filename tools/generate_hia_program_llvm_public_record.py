"""Build canonical HIAProgramLLVM from real completed native IR and metadata."""
from tools.generate_hia_program_llvm_public_record_common import write_module

SOURCE=r'''
def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    phase=get(w,PHASE)
    r=get(w,RESULT)
    if phase==0:
        return begin(s,o,w)
    if phase==10:
        if r_valid(w,R_V1)==False:
            return r_unknown(w)
        if get(w,R_VR+24)!=0:
            if get(w,R_VR+32)==0 or get(w,R_VR+40)==0:
                return r_unknown(w)
            copy_within(w,R_VR+24,R_TOKEN,24)
            put(w,R_TOKEN_HELD,1)
        if get(w,R_VR+8)!=0 or get(w,R_TOKEN_HELD)!=1:
            return r_fail(w,11,get(w,R_VR+8))
        r_request(w,R_Q5,91)
        i=0
        while i<24:
            store(w,R_RQ+24+i,byte(s,64+i))
            i=i+1
        return r_value(w,11,get(w,R_BASE)+R_RQ,128)
    if phase==11:
        if r_hold(w,0)==False:
            return r_failure(w)
        r_request(w,R_Q5,91)
        i=0
        while i<24:
            store(w,R_RQ+24+i,byte(s,88+i))
            i=i+1
        return r_value(w,12,get(w,R_BASE)+R_RQ,128)
    if phase==12:
        if r_hold(w,1)==False:
            return r_failure(w)
        put(w,R_STATE,1)
        return r_reply(o,w)
    if phase==5:
        if r_hold(w,25)==False:
            return r_failure(w)
        put(w,R_INDEX,0)
        return next_field(s,w)
    if phase==17:
        if get(w,R_MAP)==0:
            return call(o,w,18,9,0,get(w,R_MAP_NEED),3,34,NONE,0,0)
        if get(w,R_MAP_CAP)<get(w,R_MAP_NEED):
            return call(o,w,19,25,get(w,R_MAP),get(w,R_MAP_CAP),get(w,R_MAP_NEED),1,0,0,0)
        return jump(w,20)
    if phase==18 or phase==19:
        if failed(r):
            return r_fail(w,5,errno(r))
        if r==0:
            return r_unknown(w)
        put(w,R_MAP,r)
        put(w,R_MAP_CAP,get(w,R_MAP_NEED))
        return jump(w,20)
    if phase==20:
        return r_copy(w,21,get(w,R_BASE)+R_RQ,get(w,R_MAP),128)
    if phase==21:
        if r!=0:
            return r_unknown(w)
        if get(w,R_SCALAR_N)==0:
            return jump(w,22)
        return r_copy(w,22,get(w,R_SCALAR_SOURCE),get(w,R_MAP)+128,get(w,R_SCALAR_N))
    if phase==22:
        if r!=0:
            return r_unknown(w)
        return r_value(w,23,get(w,R_MAP),128+get(w,R_SCALAR_N))
    if phase==23:
        if r_hold(w,get(w,R_HOLD))==False:
            return r_failure(w)
        return jump(w,get(w,R_AFTER))
    if phase==30:
        if r_hold(w,26)==False:
            return r_failure(w)
        put(w,R_EXPORT_INDEX,0)
        put(w,R_EXPORT_AT,P_META+64)
        return next_export(s,w)
    if phase==32:
        r_request(w,R_Q7,16)
        r_argument(w,24,26)
        r_argument(w,48,27)
        return r_value(w,33,get(w,R_BASE)+R_RQ,128)
    if phase==33:
        if r_success(w)==False:
            return r_failure(w)
        return r_drop(w,34,27)
    if phase==34:
        if r_released(w,27)==False:
            return r_pending(w)
        put(w,R_EXPORT_INDEX,get(w,R_EXPORT_INDEX)+1)
        return next_export(s,w)
    if phase==35:
        if r_hold(w,20)==False:
            return r_failure(w)
        return jump(w,41)
    if phase==41:
        r_request(w,R_Q7,16)
        r_argument(w,24,25)
        r_argument(w,48,16+get(w,R_INDEX))
        return r_value(w,42,get(w,R_BASE)+R_RQ,128)
    if phase==42:
        if r_success(w)==False:
            return r_failure(w)
        put(w,R_INDEX,get(w,R_INDEX)+1)
        return next_field(s,w)
    if phase==60:
        held=r_hold(w,29)
        if get(w,R_REFS+29*32+24)==1:
            put(w,R_PRIMARY,1)
        if held==False:
            return r_failure(w)
        put(w,R_STATE,1)
        return r_clean(w)
    if phase==600:
        i=get(w,R_CLEAN_INDEX)
        while i>0:
            i=i-1
            put(w,R_CLEAN_INDEX,i)
            keep=(i==29 and get(w,R_PRIMARY)!=0) or (i<2 and get(w,R_RETIRING)==0)
            if keep==False and get(w,R_REFS+i*32+24)!=0:
                return r_drop(w,601,i)
        return jump(w,602)
    if phase==601:
        if r_released(w,get(w,R_CLEAN_INDEX))==False:
            return r_pending(w)
        return jump(w,600)
    if phase==602:
        if get(w,R_MAP)!=0:
            return call(o,w,603,11,get(w,R_MAP),get(w,R_MAP_CAP),0,0,0,0,0)
        return jump(w,604)
    if phase==603:
        if failed(r):
            put(w,R_CLEAN_ERROR,11)
            put(w,ERROR_NO,errno(r))
            put(w,R_STATE,5)
            return r_reply(o,w)
        put(w,R_MAP,0)
        put(w,R_MAP_CAP,0)
        return jump(w,604)
    if phase==604:
        if get(w,R_RETIRING)!=0 and get(w,R_TOKEN_HELD)!=0:
            r_request(w,R_Q5,92)
            copy_within(w,R_TOKEN,R_RQ+24,24)
            return r_value(w,605,get(w,R_BASE)+R_RQ,128)
        return r_retry(w)
    if phase==605:
        if r_valid(w,R_V2)==False or get(w,R_VR+88)!=1 or get(w,R_VR+96)>1 or get(w,R_VR+120)!=1:
            return r_unknown(w)
        put(w,R_MAP_PENDING,get(w,R_VR+104))
        put(w,R_QUEUE_PENDING,get(w,R_VR+112))
        if get(w,R_VR+96)!=1:
            return r_pending(w)
        clear(w,R_TOKEN,24)
        put(w,R_TOKEN_HELD,0)
        return r_retry(w)
    if phase==606:
        if r_valid(w,R_V2)==False or get(w,R_VR+88)!=1 or get(w,R_VR+120)!=1:
            return r_unknown(w)
        put(w,R_MAP_PENDING,get(w,R_VR+104))
        put(w,R_QUEUE_PENDING,get(w,R_VR+112))
        if get(w,R_MAP_PENDING)!=0:
            return r_pending(w)
        status=get(w,R_VR+8)
        if status!=0 and status!=6 and (status!=11 or get(w,R_QUEUE_PENDING)==0):
            return r_pending(w)
        if get(w,R_RETIRING)!=0:
            put(w,R_STATE,6)
        return r_reply(o,w)
    if phase==699:
        return r_reply(o,w)
    return 4294967293

def begin(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if get(w,R_MODE)==0:
        r_request(w,R_Q6,21)
        return r_value(w,10,get(w,R_BASE)+R_RQ,128)
    if length(s)==128 and word(s,0)==R_REQUEST:
        if word(s,8)!=1:
            return 4294967293
        i=16
        while i<128:
            if word(s,i)!=0:
                return 4294967293
            i=i+8
        if get(w,R_STATE)==6:
            return r_reply(o,w)
        put(w,R_RETIRING,1)
        put(w,R_CLEAN_ERROR,0)
        if get(w,R_UNKNOWN)!=0:
            return r_unknown(w)
        return r_clean(w)
    if length(s)!=R_INNER or get(w,R_SOURCE)!=get(w,R_PARENT) or get(w,R_PARENT_N)!=R_INNER:
        return 4294967293
    if word(s,0)!=4000 or word(s,64)!=get(w,R_PARENT) or get(w,R_BASE)!=get(w,R_PARENT)+(292<<20):
        return 4294967293
    if get(w,R_STATE)!=1 or get(w,R_TOKEN_HELD)!=1 or get(w,R_MAP)!=0 or get(w,R_UNKNOWN)!=0:
        return 4294967293
    i=0
    while i<32:
        if get(w,R_REFS+i*32+24)!=choose(i<2,1,0):
            return 4294967293
        i=i+1
    if word(s,P_META)!=R_META or word(s,P_META+56)!=0:
        return 4294967293
    schema=word(s,P_META+8)
    target=word(s,P_META+16)
    layout=word(s,P_META+24)
    count=word(s,P_META+32)
    n=word(s,P_IR_N)
    mn=word(s,P_META_N)
    if schema<1 or schema>9 or target>2 or layout>1 or (layout!=0 and target!=0):
        return 4294967293
    if count<1 or count>128 or n==0 or n>16777216 or word(s,P_META+40)!=n:
        return 4294967293
    if mn<64 or mn>65536 or word(s,P_META+48)!=mn-64:
        return 4294967293
    if target!=word(s,288) or layout!=word(s,304) or word(s,P_INPUT_HASH)>1:
        return 4294967293
    put(w,R_SCHEMA,schema)
    put(w,R_TARGET,target)
    put(w,R_LAYOUT,layout)
    put(w,R_COUNT,count)
    put(w,R_IR_N,n)
    put(w,R_PRIMARY,0)
    put(w,R_RETIRING,0)
    put(w,R_CLEAN_ERROR,0)
    put(w,ERROR,0)
    put(w,ERROR_NO,0)
    r_request(w,R_Q7,3)
    return r_value(w,5,get(w,R_BASE)+R_RQ,128)

def next_field(s:readbuf,w:mutbuf) -> u32:
    i=get(w,R_INDEX)
    if i==9:
        r_request(w,R_Q11,100)
        r_argument(w,24,25)
        return r_value(w,60,get(w,R_BASE)+R_RQ,128)
    if i==0:
        return r_scalar(w,41,get(w,R_PARENT)+P_IR,get(w,R_IR_N),4,16)
    if i==6 or i==8:
        r_request(w,R_Q5,91)
        r_argument(w,24,choose(i==6,0,1))
        put(w,R_HOLD,16+i)
        put(w,R_AFTER,41)
        return r_value(w,23,get(w,R_BASE)+R_RQ,128)
    if i==4:
        r_request(w,R_Q7,3)
        return r_value(w,30,get(w,R_BASE)+R_RQ,128)
    if i==7 and word(s,P_INPUT_HASH)==0:
        return r_scalar(w,41,0,0,0,23)
    if i==1 or i==2 or i==3 or i==7:
        at=choose(i==1,P_IR_SHA,choose(i==2,P_CORE_SHA,choose(i==3,P_IMPL_SHA,P_INPUT_SHA)))
        n=r_hex(s,w,at)
        return r_scalar(w,41,get(w,R_BASE)+R_TEXT,n,4,16+i)
    if i==5:
        n=profile(w,get(w,R_TARGET),get(w,R_SCHEMA))
    else:
        return r_fail(w,2,902)
    if n==0:
        return r_fail(w,2,903)
    return r_scalar(w,41,get(w,R_BASE)+R_TEXT,n,4,16+i)

def next_export(s:readbuf,w:mutbuf) -> u32:
    at=get(w,R_EXPORT_AT)
    end=P_META+word(s,P_META_N)
    if get(w,R_EXPORT_INDEX)==get(w,R_COUNT):
        if at!=end:
            return r_fail(w,2,904)
        r_request(w,R_Q11,40)
        r_argument(w,24,26)
        return r_value(w,35,get(w,R_BASE)+R_RQ,128)
    if at>end or end-at<8:
        return r_fail(w,2,905)
    n=word(s,at)
    if n==0 or n>end-at-8:
        return r_fail(w,2,906)
    put(w,R_EXPORT_AT,at+8+n)
    return r_scalar(w,32,get(w,R_PARENT)+at+8,n,4,27)
'''

TARGETS=('x86_64-unknown-linux-gnu','aarch64-unknown-linux-gnu','riscv64-unknown-linux-gnu')
PROFILES=(
 ('hepta.hia.program.llvm-linux-x86_64.v1','hepta.hia.program.llvm-linux-x86_64-bulk.v2','hepta.hia.program.llvm-linux-x86_64-overlap.v3','hepta.hia.program.llvm-linux-x86_64-byte-swap.v4','hepta.hia.program.llvm-linux-x86_64-offset-copy.v5','hepta.hia.program.llvm-linux-x86_64-range-fill.v6','hepta.hia.program.llvm-linux-x86_64-recursive-chain.v7','hepta.hia.program.llvm-linux-x86_64-parameter-loan-returns.v8','hepta.hia.program.llvm-linux-x86_64-word-memory.v9'),
 ('hepta.hia.program.llvm-linux-aarch64-object.v1','hepta.hia.program.llvm-linux-aarch64-bulk-object.v2','hepta.hia.program.llvm-linux-aarch64-overlap-object.v3','hepta.hia.program.llvm-linux-aarch64-byte-swap-object.v4','hepta.hia.program.llvm-linux-aarch64-offset-copy-object.v5','hepta.hia.program.llvm-linux-aarch64-range-fill-object.v6','hepta.hia.program.llvm-linux-aarch64-recursive-chain-object.v7','hepta.hia.program.llvm-linux-aarch64-parameter-loan-returns-object.v8','hepta.hia.program.llvm-linux-aarch64-word-memory-object.v9'),
 tuple('hepta.hia.program.llvm-linux-riscv64-lp64d-object.v'+str(i)for i in range(1,10)))
def literal(text):
    raw=text.encode('ascii');lines=[]
    for at in range(0,len(raw)//8*8,8):lines.append('        put(w,R_TEXT+'+str(at)+','+str(int.from_bytes(raw[at:at+8],'little'))+')')
    for at in range(len(raw)//8*8,len(raw)):lines.append('        store(w,R_TEXT+'+str(at)+','+str(raw[at])+')')
    return '\n'.join(lines)+'\n        return '+str(len(raw))
def strings():
    parts=['def profile(w:mutbuf,target:u64,schema:u64) -> u64:']
    for target,rows in enumerate(PROFILES):
        for version,text in enumerate(rows,1):parts+=['    if target=='+str(target)+' and schema=='+str(version)+':',literal(text)]
    parts+=['    return 0','\ndef target_name(w:mutbuf,value:u64) -> u64:']
    for index,text in enumerate(TARGETS):parts+=['    if value=='+str(index)+':',literal(text)]
    parts+=['    return 0','\ndef layout_name(w:mutbuf,value:u64) -> u64:']
    for index,text in enumerate(('canonical','guarded-outline-v1')):parts+=['    if value=='+str(index)+':',literal(text)]
    parts+=['    return 0']
    return '\n'.join(parts)+'\n'
def main():return write_module('program_llvm_public_record',SOURCE+'\n'+strings())
if __name__=='__main__':main()
