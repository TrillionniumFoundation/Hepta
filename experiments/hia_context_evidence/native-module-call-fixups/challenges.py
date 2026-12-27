"""Synthetic data-only negative controls. Every comparison is on five independent roots."""
from struct import unpack_from,pack_into
from material import need,sha
import invoke


def u(raw,at):
    return unpack_from("<Q",raw,at)[0]


def replaced(raw,at,new):
    b=bytearray(raw)
    pack_into("<Q",b,at,new)
    return bytes(b)


def synthetic(buffers):
    h,a,b,o,t=buffers
    base=128
    sh=u(a,40)
    ra=u(a,sh+152)
    sym=u(a,sh+216)
    phys=base+4096
    first=u(h,phys)
    addr=u(a,ra)
    direct=u(h,base+24)
    defs=u(h,base)
    target=u(h,base+64+8*first)
    w1=u(h,phys+24*direct)
    w2=u(h,phys+24*(direct+1))
    need(u(h,phys+16)>1 and direct+1<defs and u(h,phys+24*direct+8)==1,"control fixture")
    yield "oversize_output",3,bytes(4194305),1
    yield "truncated_manifest",0,h[:-1],2
    yield "oversize_inventory",0,replaced(h,8,193),3
    yield "truncated_object",2,b[:511],4
    yield "wrong_section_table",1,replaced(a,40,sh+1),5
    yield "missing_rela",1,replaced(a,sh+160,u(a,sh+160)-24),6
    yield "skipped_symbol_index",0,replaced(h,phys,0),7
    yield "missing_calls",0,replaced(h,phys+16,0),7
    yield "duplicate_symbol",0,replaced(h,phys+24,first),8
    yield "overlapping_owner",1,replaced(a,sym+24*first+16,u(a,sym+24*first+16)+1),9
    yield "gap_in_text",1,replaced(a,sym+24*first+16,u(a,sym+24*first+16)-1),9
    yield "reordered_owner",0,replaced(h,base+64+8*first,target+1),10
    yield "duplicate_wrapper",0,replaced(h,base+64+8*w2,u(h,base+64+8*w1)),11
    yield "false_external",0,replaced(h,base+64+8*(defs+3),0),13
    yield "missing_wrapper",0,replaced(h,phys+24*direct+8,3),14
    yield "short_link_result",4,t[:-1],15
    yield "short_rel_result",3,o[:-1],16
    yield "empty_symbol",0,replaced(h,32768+8,0),17
    yield "duplicate_order_id",0,replaced(h,32768+80,u(h,32768)),18
    plt=next(p for p in range(32768,32768+80*384,80) if u(h,p+16))
    yield "misaligned_plt",0,replaced(h,plt+16,u(h,plt+16)+1),19
    yield "overlapping_calls",1,replaced(a,ra+24,addr+4),21
    yield "slot_wraparound",1,replaced(a,ra,(1<<64)-1),21
    yield "wrong_rela_kind",1,replaced(a,ra+8,u(a,ra+8)-1),22
    yield "stale_addend",1,replaced(a,ra+16,0),22
    yield "nonempty_slot",1,replaced(a,64+addr,u(a,64+addr)|1),23
    yield "wrong_call_target",0,replaced(h,65536+8,u(h,65536+8)+1),24
    skip=sum(u(h,phys+24*i+16) for i in range(u(h,8)))
    yield "bad_discarded_witness",0,replaced(h,65536+16*skip,0),28
    # Last kept wrapper occurs after all private bodies have been copied.
    table=16384+4096
    last=max(i for i in range(u(h,16384)) if u(h,table+24*i+8)==1)
    rel=sum(u(h,table+24*i+16) for i in range(last))
    loc=u(b,u(b,40)+152)+24*rel+16
    yield "last_wrapper_relocation",2,replaced(b,loc,0),22


def run(program,buffers,verbose=False):
    import sys
    rows=[]
    def collect(label,inputs,status,fail=None):
        code,out,observed=invoke.run(program,inputs,fail)
        if verbose:
            print(label,code,observed["steps"],file=sys.stderr,flush=True)
        need(code==status and out==inputs[-2:],"transaction "+label)
        r=observed["resources"]
        need(not any(v for k,v in r.items() if k.startswith("live_")) and
             r["owners_created"]==r["owners_dropped"] and r["allocations"]==r["frees"] and
             r["loans_started"]==r["loans_ended"],"balanced error return")
        rows.append(dict(name=label,status=code,steps=observed["steps"],inputs=list(map(sha,inputs)),
                       outputs=list(map(sha,out)),allocation_fail_at=fail,returned_balanced=True))
    for position in (1,2,3):
        collect("allocation_"+str(position),buffers,27,position)
    for label,i,new,status in synthetic(buffers):
        changed=list(buffers)
        need(changed[i]!=new,"inactive control")
        changed[i]=new
        collect(label,changed,status)
    return rows
