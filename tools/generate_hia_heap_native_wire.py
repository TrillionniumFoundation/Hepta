"""Exact old typed-wire representation for the native heap adapters.

These helpers encode already obtained facts.  They do not inspect a Value,
decide a resource policy, coerce a foreign object, or truncate an integer.
The complete arbitrary-width conversion remains the fixed integer leaf.
"""

SOURCE = r'''
def hw_u64(o:mutbuf,at:u64,value:u64,profile:u64) -> u64:
    if hspan(o,at,36)==False:
        return 0
    if profile==HMC_STATIC:
        n=1
        v=value
        while v>=10:
            v=v//10
            n=n+1
        hput(o,at,2)
        hput(o,at+8,n)
        i=n
        while i!=0:
            i=i-1
            store(o,at+16+i,48+value%10)
            value=value//10
        return at+16+n
    n=0
    v=value
    while v!=0:
        n=n+1
        v=v>>8
    hput(o,at,12)
    hput(o,at+8,n+1)
    store(o,at+16,0)
    i=0
    while i<n:
        store(o,at+17+i,(value>>(i*8))&255)
        i=i+1
    return at+17+n

def hw_bool(o:mutbuf,at:u64,value:u64) -> u64:
    if value>1 or hspan(o,at,17)==False:
        return 0
    hput(o,at,1)
    hput(o,at+8,1)
    store(o,at+16,value)
    return at+17

def hw_none(o:mutbuf,at:u64) -> u64:
    if hspan(o,at,16)==False:
        return 0
    hzero(o,at,16)
    return at+16

def hw_list(o:mutbuf,at:u64,end:u64,count:u64) -> bool:
    if end<at or end-at<24 or hspan(o,at,end-at)==False:
        return False
    hput(o,at,5)
    hput(o,at+8,end-at-16)
    hput(o,at+16,count)
    return True

def hw_metadata(o:mutbuf,at:u64,kind:u64,negative:u64,bits:u64,low:u64,profile:u64) -> u64:
    if hspan(o,at,168)==False or negative>1:
        return 0
    end=hw_u64(o,at+24,kind,profile)
    end=hw_u64(o,end,negative,profile)
    end=hw_u64(o,end,bits,profile)
    end=hw_u64(o,end,low,profile)
    if end==0 or hw_list(o,at,end,4)==False:
        return 0
    return end

def hw_next(o:mutbuf,at:u64,exhausted:u64,identifier:u64,profile:u64) -> u64:
    if hspan(o,at,80)==False or exhausted>1 or (exhausted==1 and identifier!=0):
        return 0
    end=hw_bool(o,at+24,exhausted)
    end=hw_u64(o,end,identifier,profile)
    if end==0 or hw_list(o,at,end,2)==False:
        return 0
    return end
'''
