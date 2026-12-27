"""Induction obligations for the common Core and final-.text transition relation.

Free j, w and q represent arbitrary byte indices, word indices and addresses.
No frame property or invariant is derived from tests of concrete data.
"""
import z3 as z
from logic import N,HEADER,LENGTHS,u,wide,word,finite,require,expected,abi_reason

TOTAL=LENGTHS[0]
WORDS=N//8


def passes(M,A,E,R,i):
    return z.And(z.Select(M,A+HEADER+i)==z.Select(M,E+i),
                 z.Or((i&7)!=0,z.And(finite(word(M,E+i)),finite(word(M,R+i)))))


def prefix(M,A,E,R,k,j):
    return z.Implies(z.ULT(j,k),passes(M,A,E,R,j))


def wanted(M,H,R,k,q):
    delta=q-H
    return z.If(z.ULT(delta,k),z.Select(M,R+delta),z.Select(M,q))


def ranges(A,E,R):
    def valid(p,n):
        return z.And(p!=0,z.ULT(wide(p)+n,1<<64))
    def distinct(p):
        return z.Or(z.ULE(A+TOTAL,p),z.ULE(p+N,A))
    return z.And(valid(A,TOTAL),valid(E,N),valid(R,N),distinct(E),distinct(R))


def prove(env,x):
    A,E,R=x.ptrs
    k,M=x.k,x.M
    j,w,q,h=z.BitVecs("byte_index word_index address header_index",64)
    H=A+HEADER
    word_start=8*w
    active=z.ULT(k,N)
    bounded=z.ULE(k,N)
    aligned=(k&7)==0
    valid=ranges(A,E,R)
    entry=expected(x,"entry")
    v=expected(x,"validate")
    write=expected(x,"write_loop")
    require([(d,r.as_long()) for c,d,r,m,a in entry]==[("validate",0),("return",1)]
            and [(i,r.as_long()) for i,(c,d,r,m,a) in enumerate(v) if d=="return"]==[(1,3),(3,2),(5,2)]
            and [i for i,(c,d,r,m,a) in enumerate(v) if d=="write_loop"]==[0] and v[0][2].as_long()==0
            and all(z.eq(v[i][2],k+1) and v[i][1]=="validate" for i in (2,4))
            and len(write)==2 and write[0][1]=="return" and write[0][2].as_long()==0
            and z.eq(write[0][3],M) and not write[0][4] and write[1][1]=="write_loop"
            and z.eq(write[1][2],k+1) and len(write[1][4])==2,"entry, status and loop wiring")
    require(all(z.eq(m,M) and all(kind=="R" for kind,_,_ in events) for _,_,_,m,events in entry+v),
            "no caller writes in either entry or validation")
    more=z.Or(v[2][0],v[4][0])
    failed=z.Or(v[1][0],v[3][0],v[5][0])
    same=z.Select(M,H+k)==z.Select(M,E+k)
    ok_word=z.And(finite(word(M,E+k)),finite(word(M,R+k)))
    finished=v[0][0]
    env.prove("validation_cases",bounded,z.And(
        more==z.And(active,passes(M,A,E,R,k)),finished==(k==N),
        v[1][0]==z.And(active,aligned,z.Not(ok_word)),
        z.Or(v[3][0],v[5][0])==z.And(active,z.Or(z.Not(aligned),ok_word),z.Not(same)),
        failed==z.And(active,z.Not(passes(M,A,E,R,k)))))
    env.prove("validation_base",env.yes,prefix(M,A,E,R,u(0),j))
    env.prove("validation_step",z.And(more,prefix(M,A,E,R,k,j)),prefix(M,A,E,R,k+1,j))
    earlier=z.BitVec("first_bad_offset",64)
    # If the first rejecting index is f (N for complete success), a step
    # before f must advance, the step at f must stop or hand off the writer.
    env.prove("first_rejection_step",z.And(
        z.ULE(k,earlier),z.ULE(earlier,N),prefix(M,A,E,R,earlier,k),
        z.Implies(z.ULT(earlier,N),z.Not(passes(M,A,E,R,earlier)))),
        z.And(more==z.ULT(k,earlier),failed==z.And(k==earlier,z.ULT(earlier,N)),
              finished==z.And(k==earlier,earlier==N)))
    # A witness against the prefix at any offset rules out entry into the write loop.
    env.prove("bad_byte_cannot_finish",z.And(bounded,finished,prefix(M,A,E,R,k,j),z.ULT(j,N)),
              z.Select(M,H+j)==z.Select(M,E+j))
    checked=[prefix(M,A,E,R,u(N),word_start+t) for t in range(8)]
    env.prove("all_old_words_match_and_both_finite",z.And(z.ULT(w,WORDS),*checked),z.And(
        word(M,H+word_start)==word(M,E+word_start),finite(word(M,E+word_start)),
        finite(word(M,R+word_start))))
    env.prove("exhaustive_word_partition",active,z.And(
        k==z.LShR(k,3)*8+(k&7),z.ULT(z.LShR(k,3),WORDS),
        z.Implies(aligned,z.And(z.ULT(k+7,N),z.UGT(k+6,k),z.UGT(k+7,k)))))
    env.prove("each_word_is_checked",z.ULT(w,WORDS),z.And(
        (word_start&7)==0,z.ULT(word_start+7,N),z.LShR(word_start,3)==w))
    # Strict lexicographic rank encoded in one u64: first phase 2353..1177,
    # second phase 1176..0. The validation-to-write edge resets k to 0.
    valrank=2*N+1-k
    env.prove("finite_two_phase_rank",bounded,z.And(
        z.Implies(more,z.And(z.UGT(k+1,k),z.ULE(k+1,N),z.ULT(valrank-1,valrank))),
        z.Implies(finished,z.ULT(u(N),valrank)),
        write[1][0]==active,write[0][0]==(k==N),
        z.Implies(write[1][0],z.And(z.UGT(k+1,k),z.ULE(k+1,N),z.ULT(N-(k+1),N-k)))))
    # Descriptor checks from machine.wrapper specialized to Core's accepted lengths.
    accepted=z.And(*[abi_reason(x.abi("entry"),stage)==0 for stage in range(6)])
    env.prove("wrapper_implies_precise_ranges",entry[0][0],accepted==valid)
    env.prove("reverse_call_same_range_guards",valid,ranges(A,R,E))
    env.prove("data_offsets_no_wrap",z.And(valid,active),z.And(
        z.ULT(H+k,A+TOTAL),z.UGT(H+k,A),
        *[z.And(z.ULE(p,p+k),z.ULT(p+k,p+N)) for p in (E,R)]))
    env.prove("outside_payload_iff",valid,
              z.ULT(q-H,N)==z.And(z.ULE(H,q),z.ULT(q,A+TOTAL)))
    for label,p in (("expected",E),("replacement",R)):
        env.prove(label+"_outside_payload",z.And(valid,z.ULT(j,N)),z.UGE((p+j)-H,N))
    env.prove("header_outside_payload",z.ULT(h,HEADER),z.UGE((A+h)-H,N))
    # Current memory M, ghost snapshot M0 at successful validation.
    M0=env.array("before_writes")
    def inv(i,a,now=M):
        return z.Select(now,a)==wanted(M0,H,R,i,a)
    env.prove("write_base",env.yes,inv(u(0),q,M0))
    source=z.Select(M,R+k)==z.Select(M0,R+k)
    env.prove("write_source_stable",z.And(active,z.UGE((R+k)-H,N),inv(k,R+k)),source)
    env.prove("write_step_one_exact_store",z.And(write[1][0],inv(k,q),source),
              inv(k+1,q,write[1][3]))
    env.prove("write_preserves_every_other_address",z.And(inv(u(N),q),z.UGE(q-H,N)),
              z.Select(M,q)==z.Select(M0,q))
    env.prove("write_preserves_header",z.And(z.ULT(h,HEADER),inv(u(N),A+h)),
              z.Select(M,A+h)==z.Select(M0,A+h))
    env.prove("write_payload_matches_reference",z.And(z.ULT(j,N),inv(u(N),H+j)),
              z.Select(M,H+j)==z.Select(M0,R+j))
    env.prove("write_every_binary64_bit",z.And(z.ULT(w,WORDS),
              *[inv(u(N),H+word_start+t) for t in range(8)]),
              word(M,H+word_start)==word(M0,R+word_start))
    # The postcondition at an arbitrary address implies unchanged readonly inputs.
    # For j not aligned, no assumption about the following seven bytes is needed.
    for label,p in (("expected",E),("replacement",R)):
        env.prove(label+"_word_unchanged",z.And(
            *[z.UGE(p+j+t-H,N) for t in range(8)],*[inv(u(N),p+j+t) for t in range(8)]),
            word(M,p+j)==word(M0,p+j))
    env.prove("inverse_validation_accepts_each_byte",z.And(
        z.ULT(j,N),passes(M0,A,E,R,j),z.Select(M,H+j)==z.Select(M0,R+j),
        z.Select(M,R+j)==z.Select(M0,R+j),
        z.Implies((j&7)==0,z.And(word(M,E+j)==word(M0,E+j),word(M,R+j)==word(M0,R+j)))),
        passes(M,A,R,E,j))
    delta=q-H
    env.prove("inverse_restores_every_caller_byte",z.And(
        inv(u(N),q),prefix(M0,A,E,R,u(N),delta),
        z.Implies(z.ULT(delta,N),z.Select(M,E+delta)==z.Select(M0,E+delta))),
        wanted(M,H,E,u(N),q)==z.Select(M0,q))
    # Satisfiability controls. These are individual transitions, not traces.
    env.witness("distinct_successful_store",valid,active,inv(k,R+k),
                z.Select(write[1][3],H+k)!=z.Select(M,H+k))
    env.witness("readonly_alias_allowed",valid,E==R,k==0,more)
    env.witness("last_mismatching_byte",valid,k==N-1,v[5][0])
    env.witness("nonfinite_before_same_index_mismatch",valid,k==N-8,z.Not(same),
                word(M,E+k)==0x7ff0000000000000,v[1][0])
    env.witness("replacement_nan",valid,k==0,
                word(M,E)==0,word(M,R)==0x7ff8000000000001,v[1][0])
    env.witness("signed_zero_accepted",valid,k==0,
                word(M,E)==0,word(M,R)==0x8000000000000000,more)
    return dict(payload_bytes=N,header_bytes=HEADER,binary64_words=WORDS,success_validation_advances=N,
                success_committed_stores=N,success_read_events=4*WORDS+3*N,
                successful_loop_head_visits=2*(N+1),max_rank=2*N+1,
                statuses={"0":"success","1":"length","2":"mismatch","3":"nonfinite"})
