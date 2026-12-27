"""VM examples. The caller's compare-and-swap is modeled, not performed on hardware."""
from contract import Words,ABI,MAX,require,decision,cas,split,encode,exhaustive
from state import SELECT,GRANT


def run(selector,grant):
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_program import HIAProgramRejected
    examples=[]
    races=[]
    negatives=[]
    for p,name,arity in ((selector,SELECT,14),(grant,GRANT,22)):
        for alias,n in ((name,11),(name,22 if arity==14 else 14),("borrow_batch",arity)):
            try:
                execute_program(p,alias,[0]*n,max_steps=1200,max_heap_bytes=0)
            except HIAProgramRejected as ex:
                require(ex.code=="E_HIA_INPUT","expected wrong entry or arity")
                negatives.append([name,alias,n,ex.code])
            else:
                raise ValueError("accepted incompatible ABI")

    def invoke(program,name,words,steps):
        result=execute_program(program,name,list(words),max_steps=steps,max_heap_bytes=0)
        require(result["status"]=="returned" and result["steps"]==steps and
                result["program_sha256"]==program.sha256 and not any(result["resources"].values()),"bounded VM")
        return result["result"]

    def call(label,current,op,want,payload=0,**changes):
        w=Words(1,4096,32,4096,4,4100,4,4104,12,1,4106,5,0,current,
                1,4096,32,current,op,payload,0xff00+op,ABI)._replace(**changes)
        plan=invoke(selector,SELECT,(*w[:12],w.state%16,w.occupied),848)
        got=invoke(grant,GRANT,w,1022)
        require(got==decision(w,plan)==want,"VM decision "+label+" "+str((got,plan,want)))
        examples.append(dict(name=label,words=list(w),plan=plan,proposal=got))
        return got

    def publish(label,resident,expected,proposal,wins):
        after,won=cas(resident,expected,proposal)
        require(wins==won,label)
        races.append(dict(name=label,resident=resident,expected=expected,proposal=proposal,after=after,won=won))
        return after

    initial=encode(1,1,15)
    first=call("reserve_all",initial,1,encode(2,2,15,15))
    competing=call("competing_overlap",initial,1,encode(2,2,15,1),p1=4099)
    selected=publish("first_wins",initial,initial,first,True)
    publish("second_cannot_commit",selected,initial,competing,False)
    call("old_proposal_on_retry",selected,1,0,ticket_state=initial)
    call("fresh_busy",selected,1,1)
    call("early_finish",selected,4,0,1)
    call("withdraw_stale_token",selected,3,0,ticket_state=initial)
    call("busy_before_start",selected,2,1,occupied=1)
    call("group_changed_before_start",selected,2,1,p1=4099)
    cancelled=call("cancel_before_start",selected,3,encode(2,1,15))
    run_proposal=call("begin",selected,2,encode(2,3,15,15))
    # A changed snapshot can preserve the selected mask. The host must
    # withhold the snapshot assertion rather than treating a mask as identity.
    call("changed_snapshot_binding_withheld",selected,2,0,p0=4097,n0=3,authority=0xef02)
    call("assumption_limit_changed_snapshot_falsely_attested",selected,2,run_proposal,p0=4097,n0=3)
    active=publish("start_wins",selected,selected,run_proposal,True)
    publish("withdraw_lost",active,selected,cancelled,False)
    withdrawn=publish("withdraw_wins",selected,selected,cancelled,True)
    publish("start_lost",withdrawn,selected,run_proposal,False)
    call("reserve_after_withdrawal",withdrawn,1,encode(3,2,15,15))
    call("cancel_started",active,3,0)
    call("retire_while_running",active,5,1)
    call("replace_while_running",active,7,1,0)
    call("overlapping_new_writer_waits",active,1,1,p1=4099)
    call("new_disjoint_group_also_waits",active,1,1)
    call("finish_many",active,4,0,3)
    call("finish_without_confirmation",active,4,0,1,authority=0x7f04)
    a=call("finish_a",active,4,encode(2,3,15,14),1)
    b=call("finish_b_from_same_snapshot",active,4,encode(2,3,15,13),2)
    after_a=publish("a_first",active,active,a,True)
    publish("b_original_cas_lost",after_a,active,b,False)
    call("duplicate_a",after_a,4,0,1,ticket_state=active)
    ab=call("b_recomputed_with_original_ticket",after_a,4,encode(2,3,15,12),2,ticket_state=active)
    ba=call("a_recomputed_with_original_ticket",b,4,ab,1,ticket_state=active)
    require(ab==ba,"completion diamonds")
    c=call("finish_c",ab,4,encode(2,3,15,8),4,ticket_state=active)
    call("last_holder_blocks_retirement",c,5,1)
    idle=call("finish_last",c,4,encode(2,1,15),8,ticket_state=active)
    masked=call("rotate_rights",idle,7,encode(3,1,12),12)
    call("old_permission_snapshot",masked,1,0,ticket_state=idle)
    call("only_readers",masked,1,encode(4,2,12,12))
    dead=call("retire",masked,5,encode(4,0,0))
    call("use_retired_mapping",dead,1,0)
    next_state=call("provision_same_address",dead,6,encode(5,1,15),15)
    fresh=call("reserve_reused_address",next_state,1,encode(6,2,15,15))
    next_live=call("activate_reused_address",fresh,2,encode(6,3,15,15))
    call("old_release_same_address_mask_and_owner",next_live,4,0,1,ticket_state=active)
    call("all_rights_denied",encode(7,1,0),1,0)
    call("oldest_busy",initial,1,1,occupied=1)
    call("word_hits_last_lane",initial,1,encode(2,2,15,3),p0=4109)
    call("word_outside",initial,1,encode(2,2,15,11),i2=5)
    call("no_epoch_wrap",encode(MAX,1,15),1,2)
    call("last_epoch_can_drain",encode(MAX,3,1,1),4,encode(MAX,1,1),1)
    for name,changes in (("owner",dict(ticket_owner=2)),("base",dict(ticket_base=4100)),
                         ("capacity",dict(ticket_capacity=33)),("abi",dict(abi=14)),
                         ("occupied",dict(occupied=16)),("permission",dict(authority=0xff02)),
                         ("invalid_upper_state",dict(state=initial+(1<<32))),
                         ("invalid_upper_ticket",dict(ticket_state=initial+(1<<32))),
                         ("end_overflow",dict(capacity=(1<<64)-4096,ticket_capacity=(1<<64)-4096))):
        call("reject_"+name,initial,1,0,**changes)
    for bit in range(8):
        call("missing_attestation_"+str(bit),initial,1,0,authority=0xff01^(1<<(8+bit)))
    for mask in range(16):
        call("rights_"+str(mask),encode(11,1,mask),1,encode(12,2,mask,mask) if mask else 0)
    return dict(examples=examples,cas=races,input_refusals=negatives,
                paired_calls=len(examples),model_sweep=exhaustive())
