"""Pure integer reference. Only complete VMs or previously pinned records supply a plan."""
from collections import Counter,namedtuple

Words=namedtuple("Words","owner base capacity p0 n0 p1 n1 p2 n2 i2 p3 n3 occupied state ticket_owner "
                 "ticket_base ticket_capacity ticket_state action payload authority abi")
ABI=0x4849414d47520116
MAX=(1<<22)-1
REJECT,WAIT,EXHAUSTED=0,1,2


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def encode(epoch,phase,rights,held=0):
    return epoch*1024+held*64+phase*16+rights


def split(word):
    return word//1024,(word//16)%4,word%16,(word//64)%16


def valid(word):
    epoch,phase,rights,held=split(word)
    if not 1<=epoch<=MAX:
        return False
    if phase==0:
        return rights==held==0
    if phase==1:
        return not held
    return held!=0 and (rights & held)==held


def rank(word):
    epoch,phase,_,held=split(word)
    return epoch*8+(6,5,0,5-held.bit_count())[phase]


def decision(w,plan):
    require(all(type(n) is int and 0<=n<1<<64 for n in w) and 0<=plan<1<<32,"ABI domain")
    k,m=w.action,w.payload
    if not (w.abi==ABI and plan!=0xffffffff and 1<=k<=7 and w.authority==0xff00+k and
            0<w.owner==w.ticket_owner<1<<32 and w.ticket_base==w.base>0 and
            w.capacity==w.ticket_capacity and w.base+w.capacity<1<<64 and
            w.occupied<16 and m<16 and (m==0 or k in (4,6,7)) and valid(w.state)):
        return REJECT
    epoch,phase,rights,held=split(w.state)
    stamp,old_phase,old_rights,old_held=split(w.ticket_state)
    if w.state!=w.ticket_state:
        if not (k==4 and valid(w.ticket_state) and phase==old_phase==3 and
                stamp==epoch and old_rights==rights and held & ~old_held==0):
            return REJECT
    ready=plan>>16&15
    if k==1:
        if phase!=1:
            return WAIT if held else REJECT
        if not ready:
            return REJECT if plan>>24&15==15 else WAIT
        if ready & ~rights:
            return REJECT
        return encode(epoch+1,2,rights,ready) if epoch<MAX else EXHAUSTED
    if k==2:
        if phase!=2:
            return REJECT
        return encode(epoch,3,rights,held) if ready==held else WAIT
    if k==3:
        return encode(epoch,1,rights) if phase==2 else REJECT
    if k==4:
        if phase!=3 or m not in (1,2,4,8) or not m&held:
            return REJECT
        return encode(epoch,3 if m!=held else 1,rights,held-m)
    if k==6:
        if phase!=0:
            return REJECT
    elif phase!=1:
        return WAIT if held else REJECT
    if epoch==MAX:
        return EXHAUSTED
    return encode(epoch+1,0,0) if k==5 else encode(epoch+1,1,m)


def exhaustive():
    # Canonical phase/right/holder shapes at both epoch endpoints.
    # This is an abstract plan sweep, independent of ELF and VM execution.
    counts=Counter()
    for epoch in (1,MAX):
        shapes=[epoch*1024+low for low in range(1024) if valid(epoch*1024+low)]
        require(len(shapes)==147,"canonical shapes")
        for before in shapes:
            _,phase,rights,held=split(before)
            for op in range(1,8):
                payloads=range(16) if op in (4,6,7) else [0]
                plans=[*(j<<16 for j in range(16)),0x0f000000,0xffffffff] if op<=2 else [0]
                for payload in payloads:
                    x=Words(1,4096,32,4096,4,4100,4,4104,12,1,4106,5,0,before,
                            1,4096,32,before,op,payload,0xff00+op,ABI)
                    for plan in plans:
                        out=decision(x,plan)
                        counts[str(out) if out<1024 else "proposal"]+=1
                        if out<1024:
                            continue
                        require(valid(out) and rank(before)<rank(out),"monotone update")
                        if phase==3:
                            require(op==4 and split(out)[2:]==(rights,held-payload),"running exclusion")
                        if phase==2:
                            require(op in (2,3),"reservation")
    return dict(canonical_shapes_per_epoch=147,epochs=[1,MAX],cases=sum(counts.values()),counts=dict(counts))


def cas(resident,expected,proposal):
    if resident!=expected or proposal<1024:
        return resident,False
    require(valid(resident) and valid(proposal) and rank(proposal)>rank(resident),"proposal shape")
    return proposal,True


def races():
    """Two contenders observe and try CAS; four completion packets may retry."""
    from itertools import permutations
    trace={}
    idle=encode(1,1,15)
    pending=encode(2,2,15,15)
    running=encode(2,3,15,15)
    shape=Words(1,4096,32,4096,4,4100,4,4104,12,1,4106,5,0,idle,1,4096,32,idle,1,0,0xff01,ABI)
    for name,initial,requests,finals in (
        ("reserve_or_conflicting_reserve",idle,((1,0,0x0f1111),(1,0,0x011111)),{pending,encode(2,2,15,1)}),
        ("begin_or_cancel",pending,((2,0,0x0f1111),(3,0,0)),{running,encode(2,1,15)}),
        ("release_a_and_b",running,((4,1,0),(4,2,0)),{encode(2,3,15,12)})):
        results=[]
        for order in permutations("abAB"):
            if order.index("a")>order.index("A") or order.index("b")>order.index("B"):
                continue
            observed={}
            resident=initial
            successes=retries=0
            for code in order:
                who=code.lower()
                op,mask,plan=requests["ab".index(who)]
                def proposal(word):
                    w=shape._replace(state=word,ticket_state=initial,action=op,payload=mask,authority=0xff00+op)
                    return decision(w,plan)
                if code==who:
                    observed[who]=resident,proposal(resident)
                else:
                    origin,candidate=observed[who]
                    resident,won=cas(resident,origin,candidate)
                    if op==4 and not won:
                        retries+=1
                        resident,won=cas(resident,resident,proposal(resident))
                    successes+=int(won)
            require(resident in finals and successes==(2 if initial==running else 1),"linearization branch")
            results.append(dict(order="".join(order),final=resident,retries=retries))
        require(len(results)==6 and {r["final"] for r in results}==finals,"complete two-thread outcomes")
        trace[name]=results
    for order in permutations((1,2,4,8)):
        state=running
        for bit in order:
            w=shape._replace(state=state,ticket_state=running,action=4,payload=bit,authority=0xff04)
            state,won=cas(state,state,decision(w,0))
            require(won,"each original ticket valid until completion")
        require(state==encode(2,1,15),"fully drained")
    return dict(schedules=trace,two_actor_cases=18,completion_orders=24)
