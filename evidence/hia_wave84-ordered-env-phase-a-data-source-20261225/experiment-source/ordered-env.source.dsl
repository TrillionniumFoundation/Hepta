def project(s:readbuf,o:mutbuf,w:mutbuf)->u32:
    if length(s)<BASE or length(s)>MAXIN:
        return INVALID
    if length(o)>CAP or length(w)<16 or length(w)>64:
        return LIMIT
    if valid_header(s)==0:
        return INVALID
    n=load_word(s,56)
    if length(s)!=BASE+96*n:
        return INVALID
    if valid_name(s,128,load_word(s,64))==0:
        return INVALID
    if valid_rows(s,n,load_word(s,48))==0:
        return INVALID
    which=find_key(s,n)
    op=load_word(s,16)
    out_n=n
    action=1
    old_ssa=0
    old_typ=0
    if op==1:
        if which==0:
            if n==64:
                return LIMIT
            out_n=n+1
            action=2
            which=out_n
        else:
            if load_word(s,BASE+96*(which-1)+24)!=load_word(s,80):
                return INVALID
    else:
        if which==0:
            return INVALID
        out_n=n-1
        action=3
        old_ssa=load_word(s,BASE+96*(which-1)+16)
        old_typ=load_word(s,BASE+96*(which-1)+24)
    extent=OUTBASE+96*out_n
    if length(o)<extent:
        return LIMIT
    # Fully validated input and result geometry; no output/workspace write above.
    write_header(s,o,out_n,action,which,old_ssa,old_typ)
    i=0
    while i<out_n:
        write_result_row(s,o,i,which,op)
        i=i+1
    return extent

def valid_header(s:readbuf)->u64:
    if load_word(s,0)!=MAGIC or load_word(s,8)!=1 or load_word(s,120)!=0:
        return 0
    if load_word(s,32)<1 or load_word(s,32)>126 or load_word(s,40)<1 or load_word(s,40)>17970 or load_word(s,48)>2048:
        return 0
    if load_word(s,56)>64 or load_word(s,64)<1 or load_word(s,64)>64 or load_word(s,88)<1 or load_word(s,88)>2768:
        return 0
    op=load_word(s,16)
    site=load_word(s,24)
    if op==1:
        if site!=1 and site!=2 and site!=8 and site!=10:
            return 0
        if load_word(s,72)<1 or load_word(s,72)>load_word(s,48) or valid_type(load_word(s,80))==0:
            return 0
    else:
        if op!=2 or site!=12 or load_word(s,72)!=0 or load_word(s,80)!=0:
            return 0
    return valid_context(s,site)

def valid_context(s:readbuf,site:u64)->u64:
    visit=load_word(s,96)
    tail=load_word(s,104)
    token=load_word(s,112)
    if site==1 or site==2:
        if visit!=0 or tail!=0 or token<1 or token>=32495:
            return 0
    else:
        if visit<1 or visit>13410 or tail<1 or tail>127 or token!=0:
            return 0
    return 1

def valid_type(t:u64)->u64:
    # Current fixed observed type domain only (u64, bool, readbuf, mutbuf).
    if t==1 or t==5 or t==6 or t==7:
        return 1
    return 0

def alpha(c:u64)->u64:
    if c>=65 and c<=90 or c>=97 and c<=122 or c==95:
        return 1
    return 0

def valid_name(s:readbuf,at:u64,n:u64)->u64:
    if n<1 or n>64:
        return 0
    if alpha(byte(s,at))==0:
        return 0
    i=1
    while i<n:
        c=byte(s,at+i)
        if alpha(c)==0 and (c<48 or c>57):
            return 0
        i=i+1
    while i<64:
        if byte(s,at+i)!=0:
            return 0
        i=i+1
    return 1

def same_bytes(s:readbuf,a:u64,b:u64,n:u64)->u64:
    i=0
    while i<n:
        if byte(s,a+i)!=byte(s,b+i):
            return 0
        i=i+1
    return 1

def valid_rows(s:readbuf,n:u64,serial:u64)->u64:
    i=0
    while i<n:
        at=BASE+96*i
        if load_word(s,at)!=i+1:
            return 0
        k=load_word(s,at+8)
        v=load_word(s,at+16)
        t=load_word(s,at+24)
        if k<1 or k>64 or v<1 or v>serial or valid_type(t)==0:
            return 0
        if valid_name(s,at+32,k)==0:
            return 0
        j=0
        while j<i:
            other=BASE+96*j
            if load_word(s,other+8)==k:
                if same_bytes(s,other+32,at+32,k)!=0:
                    return 0
            j=j+1
        i=i+1
    return 1

def find_key(s:readbuf,n:u64)->u64:
    k=load_word(s,64)
    i=0
    while i<n:
        at=BASE+96*i
        if load_word(s,at+8)==k:
            if same_bytes(s,at+32,128,k)!=0:
                return i+1
        i=i+1
    return 0

def write_header(s:readbuf,o:mutbuf,n:u64,action:u64,which:u64,ssa:u64,typ:u64)->u64:
    store_word(o,0,OUTMAG)
    store_word(o,8,1)
    store_word(o,16,load_word(s,16))
    store_word(o,24,load_word(s,24))
    store_word(o,32,load_word(s,32))
    store_word(o,40,load_word(s,40))
    store_word(o,48,load_word(s,48))
    store_word(o,56,n)
    store_word(o,64,action)
    store_word(o,72,which)
    store_word(o,80,ssa)
    store_word(o,88,typ)
    return 0

def write_result_row(s:readbuf,o:mutbuf,i:u64,which:u64,op:u64)->u64:
    p=OUTBASE+96*i
    store_word(o,p,i+1)
    if op==1 and i+1==which:
        store_word(o,p+8,load_word(s,64))
        store_word(o,p+16,load_word(s,72))
        store_word(o,p+24,load_word(s,80))
        copy_name(s,o,128,p+32)
    else:
        old=i
        if op==2 and i+1>=which:
            old=i+1
        a=BASE+96*old
        store_word(o,p+8,load_word(s,a+8))
        store_word(o,p+16,load_word(s,a+16))
        store_word(o,p+24,load_word(s,a+24))
        copy_name(s,o,a+32,p+32)
    return 0

def copy_name(s:readbuf,o:mutbuf,a:u64,p:u64)->u64:
    i=0
    while i<64:
        store(o,p+i,byte(s,a+i))
        i=i+1
    return 0
