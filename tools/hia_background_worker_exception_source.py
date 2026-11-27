"""Actual BaseException metadata for the native BackgroundOptimizer worker.

This continuation runs only after the queue lock is released.  Every temporary
Value is held in the existing business custody slots and is released with the
same explicit consumed/pending protocol as the rest of the worker.
"""
C=dict(E_INDEX=5000,E_NEXT=5008,E_MODE=5016,E_KIND=5024,E_LENGTH=5032,
       E_TYPED=int.from_bytes(b'HIABVQ11','little'))
SOURCE=r'''
def error_native_fields(o:mutbuf,w:mutbuf,next:u64) -> u32:
    put(o,FALLBACK_NEXT,next)
    return again(o,5100)
def error_native(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase>=5450:
        return error_native_cleanup(o,w,phase)
    if phase>=5180:
        return error_native_default(o,w,phase)
    if phase==5100:
        if get(o,LOCK)!=0 or get(o,ERROR_VALUE)==0:
            return quarantine(o,w,5100)
        request(o,VALUE_INPUT,7)
        within(o,RQ+24,ERROR_VALUE,24)
        return values(o,w,5101,128)
    if phase==5101:
        if error_native_ok(o)==0:
            return quarantine(o,w,5101)
        kind=get(o,RP+16)
        if kind==6:
            return lookup(o,3000,ERROR_VALUE,106,CLASS_VALUE,1)
        if kind!=8:
            return quarantine(o,w,5101)
        return error_native_release(o,5102)
    if phase==5102:
        return discard(o,w,5103,CLASS_VALUE)
    if phase==5103:
        return discard(o,w,5110,MESSAGE_VALUE)
    if phase==5110:
        request(o,D_QUERY,32)
        put(o,RQ+104,21)
        return values(o,w,5111,128)
    if phase==5111:
        if error_native_take(o,TEMP)==0:
            return quarantine(o,w,5111)
        request(o,D_QUERY,37)
        within(o,RQ+24,ERROR_VALUE,24)
        within(o,RQ+48,TEMP,24)
        return values(o,w,5112,128)
    if phase==5112:
        if error_native_ok(o)==0 or get(o,RP+48)!=1:
            return quarantine(o,w,5112)
        return discard(o,w,5113,TEMP)
    if phase==5113:
        request(o,D_QUERY,36)
        within(o,RQ+24,ERROR_VALUE,24)
        return values(o,w,5114,128)
    if phase==5114:
        if error_native_take(o,TEMP)==0:
            return quarantine(o,w,5114)
        request(o,D_QUERY,38)
        within(o,RQ+24,TEMP,24)
        return values(o,w,5115,128)
    if phase==5115:
        if error_native_take(o,CLASS_VALUE)==0:
            return quarantine(o,w,5115)
        request(o,VALUE_INPUT,2)
        put(o,RQ+104,4)
        put(o,RQ+96,7)
        put(o,RQ+128,26845067972140895)
        return values(o,w,5116,135)
    if phase==5116:
        if error_native_take(o,KEY)==0:
            return quarantine(o,w,5116)
        request(o,D_QUERY,39)
        within(o,RQ+24,TEMP,24)
        within(o,RQ+48,KEY,24)
        return values(o,w,5117,128)
    if phase==5117:
        if valid(o,RP,VALUE_REPLY)==0:
            return quarantine(o,w,5117)
        put(o,E_MODE,0)
        if get(o,RP+8)!=3:
            if error_native_take(o,TEMP2)==0:
                return quarantine(o,w,5117)
            put(o,E_MODE,1)
        elif get(o,RP+24)!=0:
            return quarantine(o,w,5117)
        return discard(o,w,5118,KEY)
    if phase==5118:
        return discard(o,w,5119,TEMP)
    if phase==5119:
        if get(o,E_MODE)==0:
            return again(o,5180)
        request(o,D_QUERY,49)
        within(o,RQ+24,TEMP2,24)
        return values(o,w,5120,128)
    if phase==5120:
        if valid(o,RP,VALUE_REPLY)==0:
            return quarantine(o,w,5120)
        if get(o,RP+8)!=0:
            return error_native_unavailable(o,w)
        kind=get(o,RP+16)
        if kind!=3 and kind!=4 and kind!=5:
            return error_native_unavailable(o,w)
        put(o,E_KIND,kind)
        request(o,D_FIXED,3)
        return values(o,w,5121,128)
    if phase==5121:
        if error_native_take(o,CMP_VALUE)==0:
            return quarantine(o,w,5121)
        if get(o,E_KIND)!=3:
            return again(o,5123)
        request(o,D_FIXED,16)
        within(o,RQ+24,CMP_VALUE,24)
        within(o,RQ+48,ERROR_VALUE,24)
        return values(o,w,5122,128)
    if phase==5122:
        if error_native_ok(o)==0:
            return quarantine(o,w,5122)
        return again(o,5123)
    if phase==5123:
        request(o,E_TYPED,40)
        within(o,RQ+24,CMP_VALUE,24)
        return values(o,w,5124,128)
    if phase==5124:
        if error_native_take(o,TIME_VALUE)==0:
            return quarantine(o,w,5124)
        return discard(o,w,5125,CMP_VALUE)
    if phase==5125:
        if get(o,LOCK)!=0:
            return quarantine(o,w,5125)
        request(o,D_PRIVATE,70)
        within(o,RQ+24,TEMP2,24)
        within(o,RQ+48,TIME_VALUE,24)
        return values(o,w,5126,128)
    if phase==5126:
        if valid(o,RP,VALUE_REPLY)==0 or get(o,RP+88)!=1 or get(o,RP+96)!=1 or get(o,RP+24)==0 or get(o,NATIVE_ERROR)!=0:
            return quarantine(o,w,5126)
        within(o,NATIVE_ERROR,RP+24,24)
        kind=get(o,RP+64)
        put(o,E_MODE,kind)
        if (kind!=1 and kind!=2) or get(o,RP+104)!=0 or get(o,RP+80)>1:
            return quarantine(o,w,5126)
        if get(o,RP+80)!=0:
            put(o,D_QUEUE,1)
        return discard(o,w,5127,TEMP2)
    if phase==5127:
        return discard(o,w,5128,TIME_VALUE)
    if phase==5128:
        if get(o,E_MODE)==2:
            if get(o,FAILURE_MODE)==0:
                put(o,ERROR_ROUTE,300)
                return again(o,3500)
            return error_native_unavailable(o,w)
        request(o,VALUE_INPUT,7)
        within(o,RQ+24,NATIVE_ERROR,24)
        return values(o,w,5230,128)
    return quarantine(o,w,phase)

def error_native_default(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5180:
        request(o,D_QUERY,26)
        within(o,RQ+24,ERROR_VALUE,24)
        return values(o,w,5181,128)
    if phase==5181:
        if error_native_descriptor(o)==0:
            return quarantine(o,w,5181)
        if get(o,RP+8200)!=0:
            return quarantine(o,w,5181)
        return discard(o,w,5182,TEMP)
    if phase==5182:
        return discard(o,w,5183,TEMP3)
    if phase==5183:
        request(o,VALUE_INPUT,7)
        within(o,RQ+24,TEMP2,24)
        return values(o,w,5184,128)
    if phase==5184:
        if error_native_ok(o)==0 or get(o,RP+16)!=11:
            return quarantine(o,w,5184)
        count=get(o,RP+48)
        put(o,E_MODE,0)
        if count==0:
            return literal_value(o,w,5440,MESSAGE_VALUE,124)
        if count!=1:
            return quarantine(o,w,5184)
        return word_value(o,w,5185,KEY,0)
    if phase==5185:
        request(o,D_FIXED,12)
        within(o,RQ+24,TEMP2,24)
        within(o,RQ+48,KEY,24)
        return values(o,w,5186,128)
    if phase==5186:
        if error_native_take(o,NATIVE_ERROR)==0:
            return quarantine(o,w,5186)
        return discard(o,w,5187,KEY)
    if phase==5187:
        return discard(o,w,5188,TEMP2)
    if phase==5188:
        request(o,VALUE_INPUT,7)
        within(o,RQ+24,NATIVE_ERROR,24)
        return values(o,w,5230,128)
    if phase==5230:
        if error_native_ok(o)==0:
            return quarantine(o,w,5230)
        kind=get(o,RP+16)
        put(o,E_KIND,kind)
        if kind==4:
            if get(o,MESSAGE_VALUE)!=0:
                return quarantine(o,w,5230)
            within(o,MESSAGE_VALUE,NATIVE_ERROR,24)
            zero(o,NATIVE_ERROR,24)
            return again(o,5440)
        if kind==8:
            request(o,D_QUERY,26)
            within(o,RQ+24,NATIVE_ERROR,24)
            return values(o,w,5231,128)
        if get(o,E_MODE)==1:
            return error_native_unavailable(o,w)
        if kind==0:
            return error_native_text(o,w,1)
        if kind==1:
            request(o,VALUE_INPUT,19)
            within(o,RQ+24,NATIVE_ERROR,24)
            put(o,RQ+112,1)
            return values(o,w,5240,128)
        if kind==2:
            count=get(o,RP+72)
            if count>4300:
                return quarantine(o,w,5230)
            put(o,E_LENGTH,count)
            request(o,VALUE_INPUT,19)
            within(o,RQ+24,NATIVE_ERROR,24)
            put(o,RQ+112,count)
            return values(o,w,5241,128)
        return quarantine(o,w,5230)
    if phase==5231:
        if error_native_descriptor(o)==0:
            return quarantine(o,w,5231)
        if get(o,RP+8200)!=4:
            if get(o,E_MODE)==1:
                return error_native_unavailable(o,w)
            return quarantine(o,w,5231)
        if get(o,MESSAGE_VALUE)!=0:
            return quarantine(o,w,5231)
        within(o,MESSAGE_VALUE,TEMP2,24)
        zero(o,TEMP2,24)
        return again(o,5440)
    if phase==5240:
        if error_native_ok(o)==0 or get(o,RP+64)!=1 or byte(o,RP+8192)>1:
            return quarantine(o,w,5240)
        return error_native_text(o,w,choose(byte(o,RP+8192)==0,3,2))
    if phase==5241:
        if error_native_ok(o)==0 or get(o,RP+64)!=get(o,E_LENGTH):
            return quarantine(o,w,5241)
        count=get(o,E_LENGTH)
        request(o,VALUE_INPUT,2)
        put(o,RQ+104,4)
        put(o,RQ+96,count)
        within(o,RQ+128,RP+8192,count)
        return values(o,w,5242,128+count)
    if phase==5242:
        if error_native_take(o,MESSAGE_VALUE)==0:
            return quarantine(o,w,5242)
        return again(o,5440)
    if phase==5440:
        return error_native_release(o,5441)
    if phase==5441:
        return again(o,3003)
    return quarantine(o,w,phase)

def error_native_ok(o:mutbuf) -> u64:
    return choose(valid(o,RP,VALUE_REPLY)!=0 and get(o,RP+8)==0,1,0)
def error_native_take(o:mutbuf,at:u64) -> u64:
    if valid(o,RP,VALUE_REPLY)==0 or get(o,at)!=0:
        return 0
    if get(o,RP+24)!=0:
        within(o,at,RP+24,24)
    return choose(get(o,RP+8)==0 and get(o,at)!=0,1,0)
def error_native_descriptor(o:mutbuf) -> u64:
    if valid(o,RP,VALUE_REPLY)==0 or get(o,TEMP)!=0 or get(o,TEMP2)!=0 or get(o,TEMP3)!=0:
        return 0
    if get(o,RP+8)!=0:
        return 0
    within(o,TEMP,RP+8224,24)
    within(o,TEMP2,RP+8248,24)
    within(o,TEMP3,RP+8272,24)
    return choose(get(o,TEMP)!=0 and get(o,TEMP2)!=0 and get(o,TEMP3)!=0,1,0)
def error_native_unavailable(o:mutbuf,w:mutbuf) -> u32:
    if get(o,FAILURE_MODE)==0:
        return quarantine(o,w,5430)
    return literal_value(o,w,5440,MESSAGE_VALUE,122)
def error_native_text(o:mutbuf,w:mutbuf,id:u64) -> u32:
    request(o,VALUE_INPUT,2)
    put(o,RQ+104,4)
    n=4
    word=1701736270
    if id==2:
        word=1702195796
    elif id==3:
        word=435728179526
        n=5
    put(o,RQ+96,n)
    put(o,RQ+128,word)
    return values(o,w,5242,128+n)
def error_native_release(o:mutbuf,next:u64) -> u32:
    put(o,E_NEXT,next)
    put(o,E_INDEX,0)
    return again(o,5450)
def error_native_cleanup(o:mutbuf,w:mutbuf,phase:u64) -> u32:
    if phase==5450:
        index=get(o,E_INDEX)
        if index>=8:
            return again(o,get(o,E_NEXT))
        at=TEMP+index*24
        if index==6:
            at=NATIVE_ERROR
        elif index==7:
            at=FIELD_VALUE
        if get(o,at)==0:
            put(o,E_INDEX,index+1)
            return again(o,5450)
        put(o,SAVED,at)
        return drop_value(o,w,5451,at)
    if phase==5451:
        if cleared(o,get(o,SAVED))==0:
            return quarantine(o,w,5451)
        put(o,E_INDEX,get(o,E_INDEX)+1)
        return again(o,5450)
    return quarantine(o,w,phase)
'''
