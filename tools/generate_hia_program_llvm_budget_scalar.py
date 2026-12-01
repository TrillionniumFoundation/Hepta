"""Native signed interval transfer, used only after real Core verification."""
from tools.generate_hia_program_llvm_budget_scalar_common import write_module
SOURCE=r'''
def main(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s)!=256 or length(o)<128 or length(w)<4096:
        return 4294967293
    zero(o,0,128)
    zero(w,0,4096)
    put(o,0,REPLY)
    if word(s,0)!=MAGIC:
        put(o,8,2)
        return 0
    i=32
    while i<64:
        if byte(s,i)!=0:
            put(o,8,2)
            return 0
        i=i+1
    if load_record(s,w,A,64)!=0 or load_record(s,w,B,128)!=0 or load_record(s,w,D,192)!=0:
        put(o,8,2)
        return 0
    op=word(s,8)
    t=word(s,16)
    detail=0
    if op==100:
        join(w,RES,A,B)
    elif op==OP_select:
        if get(w,A)==2:
            copy(w,RES,choose(get(w,A+56)==1,B,D),64)
        else:
            join(w,RES,B,D)
    elif op==OP_bool_not:
        if get(w,A)==2:
            set_boolean(w,RES,1-get(w,A+56))
    elif op==OP_bool_and or op==OP_bool_or:
        if get(w,A)==2 and get(w,B)==2:
            value=get(w,A+56)&get(w,B+56)
            if op==OP_bool_or:
                value=get(w,A+56)|get(w,B+56)
            set_boolean(w,RES,value)
    elif op>=OP_compare_eq and op<=OP_compare_ge:
        comparison(w,op)
    elif bits(t)==0:
        put(o,8,2)
        return 0
    else:
        type_range(w,t)
        if op>=OP_int_add_checked and op<=OP_int_mul_wrap:
            detail=binary(w,op,t)
        elif op==OP_int_cast:
            detail=cast(w,t,word(s,24))
        elif op==OP_int_shl_checked or op==OP_int_shr_checked:
            detail=shift(w,op,t)
        elif op==OP_int_div_checked or op==OP_int_rem_checked:
            detail=divide(w,op,t)
        elif op>=OP_bit_and and op<=OP_bit_not:
            logical(w,op,t)
        elif op==OP_int_neg_checked:
            if get(w,A)==1:
                negative(w,512,A+32)
                negative(w,544,A+8)
                span(w,RES,512,544)
                if fits(w,RES)==0:
                    zero(w,RES,64)
                    if exact(w,A)==1:
                        detail=5
        else:
            put(o,8,2)
            return 0
    if detail!=0:
        put(o,8,1)
        put(o,16,detail)
        zero(w,RES,64)
    i=0
    while i<64:
        store(o,32+i,byte(w,RES+i))
        i=i+1
    return 0

def binary(w:mutbuf,op:u64,t:u64) -> u64:
    if get(w,A)!=1 or get(w,B)!=1:
        return 0
    if op==OP_int_add_checked or op==OP_int_add_wrap:
        plus(w,512,A+8,B+8)
        plus(w,544,A+32,B+32)
        span(w,RES,512,544)
    elif op==OP_int_sub_checked or op==OP_int_sub_wrap:
        minus(w,512,A+8,B+32)
        minus(w,544,A+32,B+8)
        span(w,RES,512,544)
    else:
        multiply(w,512,A+8,B+8)
        multiply(w,544,A+8,B+32)
        multiply(w,576,A+32,B+8)
        multiply(w,608,A+32,B+32)
        endpoints(w)
    if fits(w,RES)==1:
        return 0
    if exact(w,A)==1 and exact(w,B)==1:
        if op>=OP_int_add_wrap:
            wrap(w,512,RES+8,t)
            exact_span(w,RES,512)
            return 0
        zero(w,RES,64)
        return 1
    zero(w,RES,64)
    return 0

def cast(w:mutbuf,t:u64,mode:u64) -> u64:
    if mode>1:
        return 2
    if get(w,A)!=1:
        if t<=6:
            copy(w,RES,RANGE,64)
        return 0
    if mode==0:
        low=A+8
        high=A+32
        if compare(w,low,RANGE+8)==0:
            low=RANGE+8
        if compare(w,high,RANGE+32)==2:
            high=RANGE+32
        if compare(w,low,high)!=2:
            span(w,RES,low,high)
        return 0
    if fits(w,A)==1:
        copy(w,RES,A,64)
    elif exact(w,A)==1:
        wrap(w,512,A+8,t)
        exact_span(w,RES,512)
    elif t<=6:
        copy(w,RES,RANGE,64)
    return 0

def shift_one(w:mutbuf,d:u64,a:u64,n:u64,left:u64) -> u64:
    value=get(w,a+8)
    sign=get(w,a)
    if n==0:
        return copy(w,d,a,24)
    if left==1:
        return wide(w,d,sign,value<<n,value>>(64-n))
    lo=value>>n
    if sign==1 and (value&((1<<n)-1))!=0:
        lo=lo+1
    return wide(w,d,sign,lo,0)

def shift(w:mutbuf,op:u64,t:u64) -> u64:
    if get(w,A)!=1 or get(w,B)!=1:
        return 0
    if get(w,B+8)==1 or get(w,B+40)>=bits(t):
        if exact(w,A)==1 and exact(w,B)==1:
            return 3
        return 0
    left=choose(op==OP_int_shl_checked,1,0)
    shift_one(w,512,A+8,get(w,B+16),left)
    shift_one(w,544,A+8,get(w,B+40),left)
    shift_one(w,576,A+32,get(w,B+16),left)
    shift_one(w,608,A+32,get(w,B+40),left)
    endpoints(w)
    if left==1 and fits(w,RES)==0:
        if exact(w,A)==1 and exact(w,B)==1:
            wrap(w,512,RES+8,t)
            exact_span(w,RES,512)
        else:
            zero(w,RES,64)
    return 0

def comparison(w:mutbuf,op:u64) -> u64:
    if get(w,A)==2 or get(w,B)==2:
        if get(w,A)==2 and get(w,B)==2 and (op==OP_compare_eq or op==OP_compare_ne):
            same=get(w,A+56)==get(w,B+56)
            set_boolean(w,RES,choose(same,1,0)^choose(op==OP_compare_ne,1,0))
        return 0
    if exact(w,A)!=1 or exact(w,B)!=1:
        return 0
    c=compare(w,A+8,B+8)
    value=False
    if op==OP_compare_eq:
        value=c==1
    elif op==OP_compare_ne:
        value=c!=1
    elif op==OP_compare_lt:
        value=c==0
    elif op==OP_compare_le:
        value=c!=2
    elif op==OP_compare_gt:
        value=c==2
    else:
        value=c!=0
    return set_boolean(w,RES,choose(value,1,0))

def machine(w:mutbuf,p:u64) -> u64:
    value=get(w,p+8)
    if get(w,p)==1:
        value=0-value
    return value

def logical(w:mutbuf,op:u64,t:u64) -> u64:
    if exact(w,A)==1 and (op==OP_bit_not or exact(w,B)==1):
        a=machine(w,A+8)
        b=machine(w,B+8)
        value=~a
        if op==OP_bit_and:
            value=a&b
        elif op==OP_bit_or:
            value=a|b
        elif op==OP_bit_xor:
            value=a^b
        wide(w,512,0,value,0)
        wrap(w,544,512,t)
        return exact_span(w,RES,544)
    if op==OP_bit_and:
        found=0
        high=0
        i=0
        while i<2:
            p=choose(i==0,A,B)
            if get(w,p)==1 and get(w,p+8)==0 and compare(w,p+32,RANGE+32)!=2:
                if found==0 or get(w,p+40)<high:
                    high=get(w,p+40)
                found=1
            i=i+1
        if found==1:
            wide(w,512,0,0,0)
            wide(w,544,0,high,0)
            span(w,RES,512,544)
        return 0
    if op==OP_bit_not:
        if fits(w,A)!=1:
            return 0
        if signed(t)==1:
            negative(w,512,A+32)
            negative(w,544,A+8)
            wide(w,576,1,1,0)
            plus(w,512,512,576)
            plus(w,544,544,576)
        else:
            minus(w,512,RANGE+32,A+32)
            minus(w,544,RANGE+32,A+8)
        return span(w,RES,512,544)
    if get(w,A)!=1 or get(w,B)!=1 or get(w,A+8)==1 or get(w,B+8)==1:
        return 0
    if fits(w,A)!=1 or fits(w,B)!=1:
        return 0
    top=get(w,A+40)
    if get(w,B+40)>top:
        top=get(w,B+40)
    ceiling=0
    while top!=0:
        ceiling=(ceiling<<1)|1
        top=top>>1
    if ceiling<=get(w,RANGE+40):
        wide(w,512,0,0,0)
        wide(w,544,0,ceiling,0)
        span(w,RES,512,544)
    return 0

def divide(w:mutbuf,op:u64,t:u64) -> u64:
    if get(w,B)!=1:
        return 0
    if exact(w,B)==1 and get(w,B+16)==0:
        return 4
    positive=get(w,B+8)==0 and get(w,B+16)>0
    exactpair=exact(w,A)==1 and exact(w,B)==1
    if signed(t)==0 and positive and op==OP_int_rem_checked and exactpair==False:
        wide(w,512,0,0,0)
        wide(w,544,0,get(w,B+40)-1,0)
        span(w,RES,512,544)
        return 0
    if positive:
        p=A
        if get(w,A)!=1:
            p=RANGE
        valid=fits(w,p)==1 and fits(w,B)==1
        if valid==False:
            return 0
        if exactpair==False:
            if signed(t)==0:
                wide(w,512,0,get(w,p+16)//get(w,B+40),0)
                wide(w,544,0,get(w,p+40)//get(w,B+16),0)
            elif op==OP_int_div_checked:
                low=0
                high=0
                if get(w,p+8)==1:
                    low=get(w,p+16)//get(w,B+16)
                if get(w,p+32)==0:
                    high=get(w,p+40)//get(w,B+16)
                wide(w,512,1,low,0)
                wide(w,544,0,high,0)
            else:
                magnitude=get(w,B+40)-1
                low=choose(get(w,p+8)==1,magnitude,0)
                high=choose(get(w,p+32)==0 and get(w,p+40)>0,magnitude,0)
                wide(w,512,1,low,0)
                wide(w,544,0,high,0)
            span(w,RES,512,544)
            return 0
    if exactpair==False:
        return 0
    if signed(t)==1 and compare(w,A+8,RANGE+8)==1 and get(w,B+8)==1 and get(w,B+16)==1:
        return 4
    magnitude=get(w,A+16)//get(w,B+16)
    sign=get(w,A+8)^get(w,B+8)
    if op==OP_int_rem_checked:
        magnitude=get(w,A+16)%get(w,B+16)
        sign=get(w,A+8)
    wide(w,512,sign,magnitude,0)
    exact_span(w,RES,512)
    return 0
'''
def main():return write_module('program_llvm_budget_scalar',SOURCE)
if __name__=='__main__':main()
