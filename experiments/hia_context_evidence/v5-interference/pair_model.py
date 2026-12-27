"""Two concurrent calls to fixed linked HIA functions, no target execution.

Project addresses and caller-memory transitions from the prior exact x86 trace.
A trace may observe one read and at most one later write. Interleavings contain
only the shared data actions. The checked private stacks never overlap.
"""
from itertools import combinations
from math import comb
import z3 as z
from model import REGS,equations,paths
from profile_v5 import CASES,digest,require


def wide(v):
    return z.ZeroExt(1,v)


def intersects(x,y):
    # Unsigned half-open ranges, computed with one extra bit and empty-aware.
    a,b = x
    c,d = y
    return z.And(z.ULT(a,b),z.ULT(c,d),z.ULT(a,d),z.ULT(c,b))


class Scope:
    def __init__(self):
        self.ctx = z.Context()
        self.M = self.array("initial_bytes")
        self.report = []
        self.no = z.BoolVal(False,self.ctx)
        self.yes = z.BoolVal(True,self.ctx)

    def array(self,name):
        return z.Array(name,z.BitVecSort(64,self.ctx),z.BitVecSort(8,self.ctx))

    def ask(self,label,term,want="unsat"):
        s = z.Solver(ctx=self.ctx)
        s.set(timeout=10000)
        s.add(term)
        query = (s.sexpr()+"\n(check-sat)\n").encode()
        answer = str(s.check())
        require(answer==want,label+" "+answer+" instead of "+want)
        self.report.append(dict(name=label,result=answer,query_sha256=digest(query)))

    def prove(self,label,domain,conclusion):
        self.ask(label,z.And(domain,z.Not(conclusion)))

    def witness(self,label,*facts):
        self.ask(label,z.And(*facts),"sat")


class Actor:
    def __init__(self,env,label,name,meta,ops):
        self.z,self.ctx,self.initial,self.tag = z,env.ctx,env.M,label
        self.regs = {k:self.word(k) for k in REGS}
        self.codebase = self.word("loaded_text")
        self.continuation = self.word("continuation")
        self.ptr,self.n,self.i,self.delta,self.active,sp = (
            self.regs[k] for k in ("rdi","rsi","rdx","rcx","r8","rsp"))
        self.name,self.extent = name,CASES[name][0]
        self.mutable = name=="update_byte"
        self.width = {"length":0,"read_byte":1,"lookup":1,"word_access":8,"update_byte":1}[name]
        self.held = wide(self.ptr),wide(self.ptr)+wide(self.n)
        self.stack = wide(sp)-16384,wide(sp)+8
        self.stack_ok = z.And(z.UGE(sp,16384),z.ULE(sp,self.u(-16)),sp & 15==8)
        self.admitted = z.And(z.ULE(self.n,self.extent),z.Or(self.n==0,self.ptr!=0),
                              z.ULT(self.held[1],1<<64))
        self.fits = z.ULE(wide(self.i)+self.width,wide(self.n))
        self.normal = z.And(self.admitted,self.fits if name in ("read_byte","word_access") else env.yes)
        self.read = (z.And(self.admitted,self.fits,(self.active & 1)==1 if self.mutable else env.yes)
                     if self.width else env.no)
        self.write = self.read if self.mutable else env.no
        routes,_ = paths(ops,meta["entry"])
        self.rows = [equations(self,ops,r) for r in routes]
        def when(predicate):
            return z.simplify(z.Or(*[r["path"] for r in self.rows if predicate(r)],env.no))
        self.entered = when(lambda r:r["entered"])
        self.trap = when(lambda r:r["abort"])
        self.did_read = when(lambda r:r["access"])
        self.did_write = when(lambda r:len(r["access"])==2)
        seen,expressions = set(),[]
        for index,r in enumerate(self.rows):
            events = r["access"]
            sequence = [(kind,size) for _,kind,size,_ in events]
            expected = [("read",self.width)] + ([("write",1)] if self.mutable else [])
            if sequence and (not self.width or sequence!=expected or r["abort"]):
                # The emitter still checks the post-read store. Some structural
                # paths would abort before writing, so prove them infeasible.
                env.ask(f"{label}_infeasible_partial_trace_{index}",r["path"])
            for pc,kind,size,addr in events:
                seen.add((pc,kind,size))
                expressions.append(z.simplify(addr))
        self.events = sorted(seen)
        require(len(seen)==int(self.width>0)+int(self.mutable),"fixed event sites")
        self.address = expressions[0] if expressions else self.u(0)
        require(all(z.eq(e,self.address) for e in expressions),"one actual address per call")
        self.touch = wide(self.address),wide(self.address)+self.width
        # Use the trace's actual read expression and write value, never a guessed
        # source-level update in the schedule interpreter.
        ans,byte = self.u(0),z.BitVecVal(0,8,self.ctx)
        for row in self.rows:
            if not row["abort"]:
                ans = z.If(row["path"],row["rax"],ans)
            if len(row["access"])==2:
                byte = z.If(row["path"],z.Select(row["memory"],self.address),byte)
        self.result = z.simplify(ans)
        self.value = z.simplify(byte)
        # Reuse this projection at the read event. For every pair explicitly
        # bind the address expression to RDI + RDX independently of all memory.
        if self.width:
            env.prove(label+"_register_address",env.yes,self.address==self.ptr+self.i)
        self.arm = ("R","W") if self.mutable else ("R",) if self.width else ()

    def word(self,name):
        return z.BitVec(self.tag+"_"+name,64,self.ctx)

    def u(self,v):
        return z.BitVecVal(v,64,self.ctx)

    def at(self,term,M):
        return z.simplify(z.substitute(term,(self.initial,M)))

    def observe(self,M):
        return [z.Select(M,self.address+i) for i in range(self.width)]

    def same_view(self,M,N):
        if not self.width:
            return z.BoolVal(True,self.ctx)
        return z.Implies(self.read,z.And(*[a==b for a,b in zip(self.observe(M),self.observe(N),strict=True)]))

    def commit(self,M,snapshot):
        if not self.mutable:
            return M
        return z.If(self.write,z.Store(M,self.address,self.at(self.value,snapshot)),M)


def summarize(env,a):
    # Address, return, exact transition and control events are extracted from
    # every structural path through the public ABI and the private function.
    M,T = env.M,env.array("other_bytes")
    env.prove("machine_events",env.yes,z.And(a.entered==a.admitted,
              z.And(a.entered,z.Not(a.trap))==a.normal,a.did_read==a.read,a.did_write==a.write,
              z.PbEq([(r["path"],1) for r in a.rows],1)))
    if a.width:
        env.prove("address_and_range",a.read,z.And(wide(a.address)==wide(a.ptr)+wide(a.i),
                  z.ULE(a.held[0],a.touch[0]),z.ULE(a.touch[1],a.held[1]),z.ULT(a.touch[1],1<<64)))
    else:
        env.prove("no_data_action",env.yes,z.And(z.Not(a.did_read),z.Not(a.did_write)))
    env.prove("actual_commit",a.normal,z.And(*[z.Implies(r["path"],z.And(z.Not(z.BoolVal(r["abort"],a.ctx)),
              r["rax"]==a.result,r["memory"]==a.commit(M,M))) for r in a.rows]))
    env.prove("read_view_suffices",z.And(a.normal,a.same_view(M,T)),
              z.And(a.at(a.result,T)==a.result,a.at(a.value,T)==a.value))
    env.witness("normal_call",a.normal,a.read if a.width else env.yes)
    if a.width:
        env.witness("odd_read",a.normal,a.read,a.address & 7==1)
    if a.name in ("word_access","read_byte"):
        env.witness("trap_excluded",a.admitted,a.trap,z.Not(a.normal),a.n==0)


class Lease:
    """Caller-supplied lifetime/order facts, not derived from the machine guard."""
    def __init__(self,env,a):
        def instant(v):
            return z.Int(a.tag+"_"+v,env.ctx)
        self.born,self.publish,self.grant,self.begin,self.end,self.release,self.retire = [
            instant(k) for k in ("born","publish","grant","begin","end","release","retire")]
        self.timing = z.And(self.born<=self.publish,self.publish<=self.grant,self.grant<=self.begin,
                            self.begin<self.end,self.end<=self.release,self.release<=self.retire)
        self.base,self.capacity = a.word("allocation_base"),a.word("allocation_capacity")
        self.span = wide(self.base),wide(self.base)+wide(self.capacity)
        self.covers = z.Or(a.n==0,z.And(self.base!=0,z.ULT(self.span[1],1<<64),
                           z.ULE(self.span[0],a.held[0]),z.ULE(a.held[1],self.span[1])))
        self.initialized = z.Bool(a.tag+"_initialized",env.ctx)
        self.can_read = z.Bool(a.tag+"_read_authorized",env.ctx)
        self.can_write = z.Bool(a.tag+"_write_authorized",env.ctx)
        self.valid = z.And(self.timing,self.covers,self.can_read,self.initialized,
                           self.can_write if a.mutable else env.yes)


class Pair:
    def __init__(self,env,a,b):
        self.env,self.a,self.b = env,a,b
        p,q = self.p,self.q = Lease(env,a),Lease(env,b)
        # Logical events for both leases have an overlapping call interval.
        # Either both slices share one live allocation, or independently covered
        # live allocation spans are disjoint. Equal numeric addresses never refer
        # to two different bytes. No hidden mappings are admitted.
        simultaneous = z.And(p.begin<q.end,q.begin<p.end)
        one_allocation = z.And(p.base==q.base,p.capacity==q.capacity,p.born==q.born,p.retire==q.retire)
        self.storage = z.Or(one_allocation,z.Not(intersects(p.span,q.span)))
        self.exclusive = z.Not(intersects(a.held,b.held)) if a.mutable or b.mutable else env.yes
        self.stack_sep = z.And(z.Not(intersects(a.stack,b.stack)),
            *[z.Not(intersects(stack,span)) for stack in (a.stack,b.stack) for span in (a.held,b.held)])
        self.valid = z.And(a.normal,b.normal,p.valid,q.valid,simultaneous,a.stack_ok,b.stack_ok,
                           self.storage,self.stack_sep)
        self.policy = z.And(self.valid,self.exclusive)
        touch = intersects(a.touch,b.touch)
        # Write/read and read/write use the exact activation and width of each
        # machine action. For a read-modify-write, WW also implies both RW edges.
        self.wr = z.And(a.write,b.read,touch)
        self.rw = z.And(a.read,b.write,touch)
        self.ww = z.And(a.write,b.write,touch)
        self.quiet = z.Not(z.Or(self.wr,self.rw,self.ww))

    def schedules(self):
        left,right = self.a.arm,self.b.arm
        n = len(left)+len(right)
        for chosen in combinations(range(n),len(left)):
            ls,rs = iter(left),iter(right)
            yield tuple(("A"+next(ls)) if i in chosen else ("B"+next(rs)) for i in range(n))

    def observe(self,order):
        actors = {"A":self.a,"B":self.b}
        M = self.env.M
        snapshots = {"A":M,"B":M}
        stable = []
        for label,op in order:
            actor = actors[label]
            if op=="R":
                snapshots[label] = M
                stable.append(actor.same_view(self.env.M,M))
            else:
                require(op=="W" and actor.mutable,"write event")
                M = actor.commit(M,snapshots[label])
        return (M, self.a.at(self.a.result,snapshots["A"]),self.b.at(self.b.result,snapshots["B"]),
                z.And(*stable))


def local_settings(a,ptr,n,index=0,delta=1,active=1):
    return z.And(a.ptr==ptr,a.n==n,a.i==index,a.delta==delta,a.active==active)


def positive(env,p):
    a,b = p.a,p.b
    # Concrete adjacent slices from one allocation, or a shared read-only view.
    base = 0x4001
    ptr = base+8 if a.mutable else base
    p_ok = z.And(p.policy,p.p.base==base,p.q.base==base,p.p.capacity==16,p.q.capacity==16,
                 local_settings(a,base,8,7),local_settings(b,ptr,8,0))
    env.witness("adjacent_slices" if a.mutable else "shared_readonly_alias",p_ok,
                a.read,b.read if b.width else env.yes)
    env.witness("last_owned_byte",p.policy,a.n==a.extent,a.i==a.n-1,a.read,
                b.n==b.extent,b.i==b.n-b.width,b.read if b.width else env.yes)
    if a.mutable:
        env.witness("null_empty_mutable_range",p.policy,a.ptr==0,a.n==0,z.Not(a.read))


def countermodels(env,p):
    a,b = p.a,p.b
    # Rejected settings are *counterfactual symbolic traces*, not an authority to
    # run overlapping turns. In particular these equations assign no language
    # semantics to racy calls.
    base = 0x4001
    env.prove("reject_early_retirement",p.p.retire<p.p.end,z.Not(p.policy))
    env.prove("reject_after_release",p.q.release<p.q.end,z.Not(p.policy))
    env.prove("reject_unpublished_data",p.p.publish>p.p.begin,z.Not(p.policy))
    env.prove("reject_cross_stack",intersects(a.stack,b.held),z.Not(p.policy))
    env.prove("reject_truncated_storage",z.And(a.n!=0,z.UGT(a.held[1],p.p.span[1])),z.Not(p.policy))
    env.prove("reject_missing_read_permission",z.Not(p.p.can_read),z.Not(p.policy))
    env.prove("reject_uninitialized_range",z.Not(p.p.initialized),z.Not(p.policy))
    env.prove("reject_numeric_or_abort",z.Or(z.Not(a.admitted),z.Not(b.admitted),a.trap,b.trap),z.Not(p.policy))
    if not a.mutable:
        return
    env.prove("reject_missing_write_permission",z.Not(p.p.can_write),z.Not(p.policy))
    # A live pair of otherwise well-formed calls. Equal leases conflict even
    # with an inactive store or nonoverlapping indices.
    both = z.And(p.valid,z.Not(p.policy),a.ptr==base,b.ptr==base,a.n==16,b.n==16)
    env.witness("inactive_loan_still_exclusive",both,a.active==0,b.i==0,p.quiet)
    env.witness("disjoint_events_same_mutable_loan_rejected",both,a.active==1,a.i==15,
                b.i==0,b.active==1,p.quiet)
    if not b.width:
        return
    # With a fixed initial value, strict machine equations distinguish both a
    # partial word overlap and an ordinary one-byte conflict.
    offset = 7 if b.width==8 else 0
    collision = z.And(both,a.active==1,a.i==offset,b.i==0,b.active==1,a.delta==1,
                  b.delta==(2 if b.mutable else 0),*[z.Select(env.M,b.address+i)==0 for i in range(b.width)])
    # Different ABI pointers can still alias the exact same byte.
    env.witness("rejected_distinct_pointer_overlap",p.valid,z.Not(p.policy),a.active==1,b.active==1,
                a.ptr==base+7,a.n==1,a.i==0,b.ptr==base,b.n==8,b.i==8-b.width,p.wr)
    if b.mutable:
        env.prove("ww_implies_both_cross_reads",p.ww,z.And(p.wr,p.rw))
        serial = p.observe(("AR","AW","BR","BW"))
        interleaved = p.observe(("AR","BR","AW","BW"))
        env.witness("rejected_ww_lost_update",collision,p.ww,p.rw,p.wr,
                    z.Select(serial[0],a.address)==3,z.Select(interleaved[0],a.address)==2,
                    serial[1]==1,serial[2]==3,interleaved[1]==1,interleaved[2]==2)
    else:
        env.prove("reader_never_writes",env.yes,z.And(z.Not(p.rw),z.Not(p.ww)))
        before = p.observe(("BR","AR","AW"))
        after = p.observe(("AR","AW","BR"))
        env.witness("rejected_write_read_changes_return",collision,p.wr,z.Not(p.ww),
                    before[2]==(1 if b.width==8 else 0),after[2]==(0 if b.width==8 else 1),
                    before[0]==after[0])


def prove_interval_lemma(env):
    # Prove the interval implication for arbitrary 65-bit endpoints first.
    # Each later use substitutes the exact machine expressions in these slots.
    v = [z.BitVec("endpoint_"+str(k),65,env.ctx) for k in range(8)]
    t,h,allocation,stack = (v[i:i+2] for i in range(0,8,2))
    def inside(s,r):
        return z.And(z.ULE(r[0],s[0]),z.ULE(s[1],r[1]))
    claim = z.Implies(z.And(inside(t,h),inside(h,allocation),z.Not(intersects(h,stack))),
                      z.And(inside(t,allocation),z.Not(intersects(t,stack))))
    env.ask("universal_interval_inclusion",z.Not(claim))
    def instance(t,h,allocation,stack):
        return z.substitute(claim,*zip(v,(*t,*h,*allocation,*stack),strict=True))
    return instance


def footprint(env,p,a,lease,lemma):
    if not a.width:
        return
    # The offending instant is arbitrary within the call, not an observed timestamp.
    tick = z.Int(a.tag+"_access_time",env.ctx)
    event = z.And(lease.valid,lease.begin<=tick,tick<lease.end)
    # Factor the geometry away from the lifetime and other actor's arithmetic.
    subspan = z.And(z.ULT(a.touch[0],a.touch[1]),z.ULE(a.held[0],a.touch[0]),
                    z.ULE(a.touch[1],a.held[1]),z.ULT(a.held[1],1<<64),a.n!=0)
    env.prove(a.tag+"_active_access_inside_range",a.read,subspan)
    bounds = z.And(z.ULE(lease.span[0],a.touch[0]),z.ULE(a.touch[1],lease.span[1]),
                   z.ULT(a.touch[1],1<<64),z.Not(intersects(p.a.stack,a.touch)),
                   z.Not(intersects(p.b.stack,a.touch)))
    alive = z.And(lease.publish<=tick,lease.grant<=tick,tick<lease.release,tick<lease.retire,
                  lease.initialized,lease.can_read,z.Implies(a.write,lease.can_write))
    env.prove(a.tag+"_authorized_at_every_access_time",event,alive)
    env.prove(a.tag+"_actual_address_covered_and_separate",
              z.And(lease.covers,subspan,z.Not(intersects(p.a.stack,a.held)),
                    z.Not(intersects(p.b.stack,a.held)),
                    lemma(a.touch,a.held,lease.span,p.a.stack),
                    lemma(a.touch,a.held,lease.span,p.b.stack)),bounds)


def pair(left,right,terms):
    env = Scope()
    a,b = Actor(env,"A",*terms[left]),Actor(env,"B",*terms[right])
    p = Pair(env,a,b)
    env.prove("no_read_write_or_write_write_conflict",p.policy,p.quiet)
    env.prove("leases_hold_through_both_calls",p.policy,z.And(
        p.p.born<=p.p.begin,p.p.end<=p.p.retire,p.q.born<=p.q.begin,p.q.end<=p.q.retire))
    lemma = prove_interval_lemma(env)
    footprint(env,p,a,p.p,lemma)
    footprint(env,p,b,p.q,lemma)
    orders = list(p.schedules())
    require(len(orders)==len(set(orders))==comb(len(a.arm)+len(b.arm),len(a.arm)),"complete schedules")
    initial = env.M
    # The reference computes both local values on the original snapshot and
    # includes only each thread's own write. A complete-array equality compares
    # every caller byte, including bytes initially equal to the stored value.
    final = b.commit(a.commit(initial,initial),initial)
    for order in orders:
        memory,x,y,stable = p.observe(order)
        env.prove("schedule_"+"_".join(order),z.And(a.normal,b.normal,p.quiet),
                  z.And(stable,memory==final,x==a.result,y==b.result))
    positive(env,p)
    countermodels(env,p)
    return dict(left=left,right=right,events=[list(a.arm),list(b.arm)],
                schedules=[list(order) for order in orders],queries=env.report)
