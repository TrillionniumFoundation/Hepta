"""Shared append-only native Value custody for heap and static profiles.

Every adoption consumes an independently owned capability from a validated
native Value receipt.  A pool index is a private offset selector, never an
ownership fact.  Slots never recycle.  A release consumes only its one token,
and a lost or unknown native acknowledgement quarantines the original slot.
"""

SOURCE = r'''
def hp_slot(o:mutbuf,identifier:u64) -> u64:
    if hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1:
        return 0
    count=hget(o,HMC_POOL_N)
    cap=hget(o,HMC_POOL_CAP)
    base=hget(o,HMC_POOL)
    if identifier>=count or count>cap or cap>576460752303423487:
        return 0
    if base<HMC_DATA or hspan(o,base,cap*32)==False:
        return 0
    at=base+identifier*32
    if hget(o,at+24)!=1 or hget(o,at)==0:
        return 0
    return at

def hp_reserve(o:mutbuf) -> bool:
    if hget(o,HMC_UNKNOWN)!=0 or hget(o,HMC_CLEANUP_KNOWN)!=1 or hget(o,HMC_POOL_PENDING_ACTIVE)!=0:
        return False
    count=hget(o,HMC_POOL_N)
    cap=hget(o,HMC_POOL_CAP)
    base=hget(o,HMC_POOL)
    if count>cap or cap>288230376151711743:
        return False
    if cap==0 and base!=0:
        return False
    if cap!=0 and (base<HMC_DATA or hspan(o,base,cap*32)==False):
        return False
    if count<cap:
        return True
    more=16
    if cap!=0:
        more=cap*2
    fresh=halloc(o,more*32)
    if fresh==0:
        return False
    hzero(o,fresh,more*32)
    if count!=0:
        hwithin(o,fresh,base,count*32)
        hzero(o,base,count*32)
    hput(o,HMC_POOL,fresh)
    hput(o,HMC_POOL_CAP,more)
    return True

def hp_adopt(o:mutbuf,owned:u64) -> u64:
    if owned<HMC_TEMP or owned>=HMC_TEMP_END or owned%32!=0:
        return HMC_MAX
    if hspan(o,owned,32)==False or hget(o,owned+24)!=1:
        return HMC_MAX
    if hget(o,owned)==0:
        return HMC_MAX
    if hp_reserve(o)==False:
        return HMC_MAX
    identifier=hget(o,HMC_POOL_N)
    at=hget(o,HMC_POOL)+identifier*32
    hwithin(o,at,owned,32)
    hzero(o,owned,32)
    hput(o,HMC_POOL_N,identifier+1)
    return identifier

def hp_borrow(o:mutbuf,identifier:u64,destination:u64) -> bool:
    if destination<HMC_TEMP or destination>=HMC_TEMP_END or destination%32!=0:
        return False
    at=hp_slot(o,identifier)
    if at==0 or hspan(o,destination,32)==False:
        return False
    if hget(o,destination)!=0 or hget(o,destination+8)!=0 or hget(o,destination+16)!=0 or hget(o,destination+24)!=0:
        return False
    hwithin(o,destination,at,24)
    hput(o,destination+24,2)
    return True

def hp_release_begin(o:mutbuf,identifier:u64) -> u64:
    if hget(o,HMC_POOL_PENDING_ACTIVE)!=0:
        return 0
    at=hp_slot(o,identifier)
    if at==0:
        return 0
    hput(o,at+24,3)
    hwithin(o,HMC_POOL_PENDING,at,32)
    hput(o,HMC_POOL_PENDING_ID,identifier)
    hput(o,HMC_POOL_PENDING_SLOT,at)
    hput(o,HMC_POOL_PENDING_ACTIVE,1)
    return at

def hp_release_finish(o:mutbuf,identifier:u64,known:u64,consumed:u64,local_pending:u64,queue_pending:u64) -> bool:
    if identifier>=hget(o,HMC_POOL_N) or hget(o,HMC_POOL_PENDING_ACTIVE)!=1 or hget(o,HMC_POOL_PENDING_ID)!=identifier:
        return False
    at=hget(o,HMC_POOL)+identifier*32
    if hspan(o,at,32)==False or hget(o,at+24)!=3 or at!=hget(o,HMC_POOL_PENDING_SLOT):
        return False
    i=0
    while i<32:
        if byte(o,at+i)!=byte(o,HMC_POOL_PENDING+i):
            return False
        i=i+1
    if known!=1 or consumed>1 or local_pending>1 or queue_pending>1:
        hput(o,HMC_UNKNOWN,1)
        hput(o,HMC_CLEANUP_KNOWN,0)
        hput(o,HMC_STATE,2)
        return False
    if local_pending!=0 or queue_pending!=0:
        hput(o,HMC_NEEDS_CLEANUP,1)
    if consumed==0:
        hput(o,at+24,1)
        hzero(o,HMC_POOL_PENDING,56)
        return False
    hzero(o,at,32)
    hzero(o,HMC_POOL_PENDING,56)
    return True

def hp_held_count(o:mutbuf) -> u64:
    cap=hget(o,HMC_POOL_CAP)
    n=hget(o,HMC_POOL_N)
    base=hget(o,HMC_POOL)
    if n>cap or cap>576460752303423487:
        return HMC_MAX
    if cap==0:
        if base!=0:
            return HMC_MAX
        return 0
    if base<HMC_DATA or hspan(o,base,cap*32)==False:
        return HMC_MAX
    count=0
    i=0
    while i<n:
        at=base+i*32
        state=hget(o,at+24)
        if state==1 or state==3:
            if hget(o,at)==0:
                return HMC_MAX
            count=count+1
        elif state!=0 or hget(o,at)!=0 or hget(o,at+8)!=0 or hget(o,at+16)!=0:
            return HMC_MAX
        i=i+1
    return count
'''
