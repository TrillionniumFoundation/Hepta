"""Full-word state-machine contract and inductive grant properties."""
from itertools import combinations
from collections import namedtuple

import z3 as z
from profile_v5 import require
from machines import abstract,full

ABI=0x4849414D47520116
SELECT="hia_memory_select_v2"
GRANT="hia_memory_grant_v1"
Args=namedtuple("Args","owner base capacity p0 n0 p1 n1 p2 n2 i2 p3 n3 occupied state ticket_owner "
                "ticket_base ticket_capacity ticket_state action payload authority abi")
MAX=2**32-1
Field=namedtuple("Field","epoch holders phase rights")
defer,reject,exhausted=[z.BitVecVal(v,32) for v in (1,0,2)]


def fields(word):
    return Field(z.Extract(31,10,word),z.Extract(9,6,word),z.Extract(5,4,word),z.Extract(3,0,word))


def subset(left,right):
    return left & ~right == 0


def canonical(s):
    return z.And(s.epoch!=0,z.Or(z.And(s.phase==0,s.holders==0,s.rights==0),
                 z.And(s.phase==1,s.holders==0),
                 z.And(z.UGE(s.phase,2),s.holders!=0,subset(s.holders,s.rights))))


def encode(epoch,phase,rights,held=0):
    return z.Concat(epoch,z.BitVecVal(held,4) if isinstance(held,int) else held,z.BitVecVal(phase,2),
                    z.BitVecVal(rights,4) if isinstance(rights,int) else rights)


def reference(x,plan):
    s=fields(x.state)
    t=fields(x.ticket_state)
    k=x.action
    arg=z.Extract(3,0,x.payload)
    picked=z.Extract(19,16,plan)
    any_job=z.Extract(27,24,plan)!=15
    new_epoch=s.epoch+1
    can_issue=s.epoch!=(1<<22)-1
    identity=z.And(x.owner!=0,z.ULE(x.owner,MAX),x.owner==x.ticket_owner,
                   x.base!=0,x.base==x.ticket_base,x.capacity==x.ticket_capacity,
                   z.ULT(z.ZeroExt(1,x.base)+z.ZeroExt(1,x.capacity),1<<64))
    shape=z.And(z.ULE(x.state,MAX),z.ULE(x.ticket_state,MAX),
                z.ULE(x.payload,15),z.ULE(x.occupied,15),x.abi==ABI)
    authority=z.Or(*[z.And(k==op,x.authority==0xff00|op) for op in range(1,8)])
    peer=z.And(k==4,t.phase==3,s.phase==3,t.epoch==s.epoch,t.rights==s.rights,
               subset(s.holders,t.holders),subset(t.holders,t.rights))
    # A delayed completion for a still-held slot may carry its original ticket.
    # Every other operation requires equality with the current snapshot.
    ticket=z.Or(x.state==x.ticket_state,peer)
    args=z.Or(arg==0,k==4,k==6,k==7)
    valid=z.And(identity,shape,authority,canonical(s),ticket,args,plan!=MAX)
    busy=z.If(z.UGE(s.phase,2),defer,reject)
    permit=z.And(picked!=0,subset(picked,s.rights))
    no_ready=z.If(z.And(picked==0,any_job),defer,reject)
    reserve=z.If(s.phase==1,z.If(permit,z.If(can_issue,encode(new_epoch,2,s.rights,picked),exhausted),no_ready),busy)
    begin=z.If(s.phase==2,z.If(picked==s.holders,encode(s.epoch,3,s.rights,s.holders),defer),reject)
    idle=encode(s.epoch,1,s.rights)
    cancel=z.If(s.phase==2,idle,reject)
    member=z.And(z.Or(*[arg==1<<i for i in range(4)]),subset(arg,s.holders))
    left=s.holders & ~arg
    finish=z.If(z.And(s.phase==3,member),z.If(left==0,idle,encode(s.epoch,3,s.rights,left)),reject)
    retire=z.If(s.phase==1,z.If(can_issue,encode(new_epoch,0,0),exhausted),busy)
    publish=z.If(can_issue,encode(new_epoch,1,arg),exhausted)
    provision=z.If(s.phase==0,publish,reject)
    replace=z.If(s.phase==1,publish,busy)
    answer=reject
    for op,value in enumerate((reserve,begin,cancel,finish,retire,provision,replace),1):
        answer=z.If(k==op,value,answer)
    return z.If(valid,answer,reject)


def rank(s):
    # For a fixed epoch, reserve precedes running. Each completion removes
    # exactly one bit. Cancellation and the end of the group go directly idle.
    count=sum(z.ZeroExt(2,z.Extract(i,i,s.holders)) for i in range(4))
    stage=z.If(s.phase==2,z.BitVecVal(0,3),z.If(s.phase==3,5-count,
               z.If(s.phase==1,z.BitVecVal(5,3),z.BitVecVal(6,3))))
    return z.Concat(s.epoch,stage)


def events_match(p0,p):
    former=p0.as_dict()["functions"]
    current=p.as_dict()["functions"]
    require(len(current)==len(former)==4 and former[:3]==current[:3],"same three internal Core functions")
    previous,root=former[3],current[3]
    require(previous["name"]==SELECT and root["name"]==GRANT and
            root["params"]==[dict(name=k,type="u64") for k in Args._fields] and
            p.as_dict()["exports"]==[GRANT] and p0.as_dict()["exports"]==[SELECT],"two distinct ABIs")
    x=Args(*(z.BitVec(k,64) for k in Args._fields))
    tokens=[z.BitVec("reply_"+str(i),32) for i in range(12)]
    # The same arguments as the established controller with the protected
    # low rights bits supplied directly from the allocation state.
    prev=[*x[:12],x.state&15,x.occupied]
    prior,old_calls=abstract(previous,prev,tokens)
    out,calls=abstract(root,x,tokens)
    require(z.eq(prior,tokens[-1]) and len(calls)==12,"selector plan")
    for (fn,a),(actual,b) in zip(old_calls,calls,strict=True):
        require(fn==actual and all(z.eq(u,v) for u,v in zip(a,b,strict=True)),"all internal call operands")
    require([n for n,_ in calls]==["borrow_pair"]*10+["waves","dispatch"],"controller layout")
    return x,tokens,out,calls


def prove(env,p0,p):
    x,tokens,y,calls=events_match(p0,p)
    plan=tokens[-1]
    ready=z.Extract(19,16,plan)
    arg=z.Extract(3,0,x.payload)
    k=x.action
    s,t=fields(x.state),fields(y)
    accepted=z.UGE(y,1024)
    env.ask("grant_matches_contract_for_any_internal_plan",y!=reference(x,plan))
    env.ask("closed_status_and_valid_states",z.Not(z.Or(y==0,y==1,y==2,z.And(accepted,canonical(t)))))
    env.prove("no_aba_on_success",accepted,z.And(canonical(s),z.UGT(rank(t),rank(s)),
              z.UGE(t.epoch,s.epoch),full(y)!=x.state))
    env.prove("every_authorized_transition_checks_token",accepted,z.And(x.abi==ABI,x.owner==x.ticket_owner,
              x.base==x.ticket_base,x.capacity==x.ticket_capacity,s.epoch==fields(x.ticket_state).epoch,
              x.authority==0xff00+k,z.ULE(x.occupied,15),plan!=MAX,z.Or(k==4,x.ticket_state==x.state)))
    env.prove("reserve_all_or_none",z.And(accepted,k==1),
              z.And(s.phase==1,t.phase==2,s.rights==t.rights,t.holders==ready,t.holders!=0,
                    z.UGT(t.epoch,s.epoch)))
    env.prove("start_requires_same_revalidated_group",z.And(accepted,k==2),z.And(s.phase==2,
              t.phase==3,t.holders==ready,t.holders==s.holders,t.epoch==s.epoch,t.rights==s.rights))
    env.prove("pending_accepts_start_or_withdraw_only",z.And(accepted,s.phase==2),
              z.And(z.Or(k==2,z.And(k==3,t.phase==1,t.holders==0)),t.epoch==s.epoch,t.rights==s.rights))
    env.prove("running_cannot_revoke_overwrite_or_cancel",z.And(accepted,s.phase==3),
              z.And(k==4,s.epoch==t.epoch,s.rights==t.rights,subset(t.holders,s.holders),
                    t.holders==s.holders & ~arg,subset(arg,s.holders),
                    z.Or(*[arg==1<<i for i in range(4)]),z.If(t.holders==0,t.phase==1,t.phase==3)))
    env.prove("retire_reissue_and_permission_change",z.And(accepted,z.UGE(k,5)),
              z.And(z.UGT(t.epoch,s.epoch),s.holders==0,t.holders==0,
                    z.Or(z.And(k==5,s.phase==1,t.phase==0),z.And(k==6,s.phase==0,t.phase==1),
                         z.And(k==7,s.phase==1,t.phase==1))))
    env.prove("no_epoch_wrap",z.And(s.epoch==(1<<22)-1,z.Or(k==1,z.UGE(k,5))),z.Not(accepted))
    env.prove("claims_from_another_epoch_never_succeed",fields(x.ticket_state).epoch!=s.epoch,y==0)
    env.prove("stale_release_cannot_clear_an_absent_slot",
              z.And(k==4,arg & s.holders==0),y==0)
    # Exactly the two HIA calls that turn the ten statuses into the plan.
    fns={fn["name"]:fn for fn in p.as_dict()["functions"]}
    wave,empty=abstract(fns["waves"],[z.Extract(31,0,v) for v in calls[10][1]],[])
    require(not empty and z.eq(calls[11][1][0],full(tokens[-2])),"group result")
    actual,empty=abstract(fns["dispatch"],[wave,calls[11][1][1]],[])
    require(not empty,"dispatch result")
    bad=[]
    pos=[(j,i) for i in range(4) for j in (i,*range(i))]
    def chosen(i):
        return z.Extract(16+i,16+i,actual)==1
    for n,(j,i) in enumerate(pos):
        if i==j:
            bad.append(z.And(chosen(i),z.Or(tokens[n]==0,z.Extract(i,i,x.occupied)==1)))
        else:
            bad.append(z.And(chosen(i),chosen(j),tokens[n]==2))
    env.ask("dispatcher_rejects_all_six_pair_conflicts_for_every_grant",
            z.And(z.ULE(x.occupied,15),z.Or(actual==MAX,*bad)))
    # Reuse the last theorem at the *actual* plan, and the equality checks
    # above, to identify the holder mask with the previous qualified batch.
    env.derive("grant_uses_actual_ready_set",z.And(accepted,z.Or(k==1,k==2),plan==actual),
               z.And(z.Not(z.Or(*bad)),t.holders==z.Extract(19,16,actual)),
               [env.facts["dispatcher_rejects_all_six_pair_conflicts_for_every_grant"],
                env.facts["reserve_all_or_none"],env.facts["start_requires_same_revalidated_group"],
                env.facts["every_authorized_transition_checks_token"]])
    for op in range(1,8):
        env.witness("action_"+str(op),accepted,k==op)
    env.witness("other_completed_since_ticket",accepted,k==4,x.state!=x.ticket_state)
    env.witness("blocked_live_group",k==1,s.phase==3,y==1)
    env.witness("last_epoch_exhausted",s.epoch==(1<<22)-1,y==2)
    publication(env,x,y,plan)


def publication(env,x,y,plan):
    """Trusted atomic host primitive. HIA only proposes a replacement word."""
    s,t=fields(x.state),fields(y)
    accepted=z.UGE(y,1024)
    old=z.Extract(31,0,x.state)
    resident=z.BitVec("actual_atomic_word",32)
    cas_wins=z.Bool("wins_linearization")
    publishes=z.And(accepted,old==resident,cas_wins)
    after=z.If(publishes,y,resident)
    env.prove("lost_or_refused_cas_does_not_publish",z.Not(publishes),after==resident)
    alternative=z.BitVec("competing_desired_word",32)
    second=z.If(z.And(z.UGE(alternative,1024),after==old),alternative,after)
    env.derive("two_proposals_from_one_snapshot_cannot_both_publish",publishes,second==y,
               [env.facts["no_aba_on_success"],env.facts["closed_status_and_valid_states"]])
    # A selected member cannot be displaced while its trusted completion is absent.
    which=z.BitVec("running_slot",4)
    slot=z.Or(*[which==1<<i for i in range(4)])
    arg=z.Extract(3,0,x.payload)
    no_exit=z.Or(x.action!=4,arg!=which)
    protected=z.And(slot,subset(which,s.holders),s.phase==3,no_exit)
    env.derive("running_member_retained_until_own_completion",z.And(protected,publishes),
               z.And(t.phase==3,subset(which,t.holders),t.epoch==s.epoch,t.rights==s.rights),
               [env.facts["running_cannot_revoke_overwrite_or_cancel"]])
    # For an arbitrary immutable conflict graph, the active set can only
    # shrink. A reservation or start gets its own proof from the selector.
    edges={(i,j):z.Bool(f"conflict_{i}_{j}") for i,j in combinations(range(4),2)}
    def compatible(mask):
        return z.And(*[z.Not(z.And(edge,z.Extract(i,i,mask)==1,z.Extract(j,j,mask)==1))
                       for (i,j),edge in edges.items()])
    env.derive("compatibility_preserved_through_partial_release",z.And(publishes,s.phase==3,compatible(s.holders)),
               compatible(t.holders),[env.facts["running_cannot_revoke_overwrite_or_cancel"]])
    # Two distinct members may submit their original running tickets in
    # either order. The CAS loser recalculates on the new current state.
    a,b=z.BitVecs("first_member second_member",4)
    valid_pair=z.And(canonical(s),z.ULE(x.state,MAX),s.phase==3,a!=b,subset(a|b,s.holders),
                     *[z.Or(*[v==1<<i for i in range(4)]) for v in (a,b)],plan!=MAX)
    def finish(current,bit):
        replacements={x.owner:1,x.ticket_owner:1,x.base:4096,x.capacity:32,x.ticket_base:4096,
                      x.ticket_capacity:32,x.ticket_state:x.state,x.action:4,x.authority:0xff04,x.abi:ABI,
                      x.occupied:0,x.payload:z.ZeroExt(60,bit),x.state:current}
        return z.substitute(y,*[(k,z.BitVecVal(v,64) if type(v) is int else v) for k,v in replacements.items()])
    first=finish(x.state,a)
    other=finish(x.state,b)
    ab=finish(full(first),b)
    ba=finish(full(other),a)
    both=s.holders & ~(a|b)
    env.prove("original_tickets_commute_after_cas_retry",valid_pair,z.And(
              z.UGE(first,1024),z.UGE(other,1024),ab==ba,ab==z.If(both==0,
              encode(s.epoch,1,s.rights),encode(s.epoch,3,s.rights,both))))
    env.witness("two_distinct_releases",valid_pair)
