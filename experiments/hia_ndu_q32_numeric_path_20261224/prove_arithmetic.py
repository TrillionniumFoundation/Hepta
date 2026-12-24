"""Independent Q32 bounded arithmetic lemmas and original HIA source CFG custody.

The SMT integer model is not an x86 decoder or full compiled-code theorem.
The typed Core verifier is separately executed on exact source bytes.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
import z3
from hepta.hia_agent_assembly import assemble_program

Q=1<<32;L=1_000_000*Q
REVIEWED_STEP_SHA="097b41cba0b42cbdf1f83042469fc725a3e718c589c603d24db401a2700cc7dd"
def require(ok,why):
    if not ok:raise ValueError("Q32 lemma: "+why)

def lemmas():
    require(z3.get_version_string()=="4.15.4","exact Z3 version")
    hi,lo,discount=z3.Ints("hi lo discount")
    mag=hi*Q+lo
    domain=[hi>=0,hi<=1_000_000,lo>=0,lo<Q,mag<=L,discount>=0,discount<=Q]
    p0,p1=lo*discount,hi*discount
    q0=p0/Q; rem=p0%Q;q=p1+q0
    inc=z3.If(z3.Or(rem>Q//2,z3.And(rem==Q//2,q%2==1)),1,0)
    rounded=q+inc
    reference_mag=mag*discount
    reference_q=reference_mag/Q
    reference_rem=reference_mag%Q
    reference_round=reference_q+z3.If(z3.Or(reference_rem>Q//2,z3.And(reference_rem==Q//2,reference_q%2==1)),1,0)
    neg=z3.Bool("negative");instant=z3.Int("instant")
    signed=z3.If(neg,-rounded,rounded)
    signed_product=z3.If(neg,-reference_mag,reference_mag)
    signed_abs=z3.If(signed_product<0,-signed_product,signed_product)
    signed_q=signed_abs/Q;signed_rem=signed_abs%Q
    signed_round=signed_q+z3.If(z3.Or(signed_rem>Q//2,z3.And(signed_rem==Q//2,signed_q%2==1)),1,0)
    signed_reference=z3.If(signed_product<0,-signed_round,signed_round)
    raw=instant+signed
    clamp=z3.If(raw<-L,-L,z3.If(raw>L,L,raw))
    projected=z3.Or(raw<-L,raw>L)
    n,i=z3.Ints("n i")
    jobs=[
      ("low_32x33_product_fits_u64",domain,z3.Or(p0<0,p0>=1<<64)),
      ("high_limb_product_fits_u64",domain,z3.Or(p1<0,p1>=1<<64)),
      ("exact_product_decomposition",domain,reference_mag!=p1*Q+p0),
      ("exact_quotient_remainder",domain,z3.Or(reference_mag!=q*Q+rem,rem<0,rem>=Q)),
      ("full_q32_quotient_matches_i128",domain,z3.Or(q!=reference_q,rem!=reference_rem)),
      ("rounded_magnitude_fits",domain,z3.Or(rounded<0,rounded>mag)),
      ("ties_even_exact_whole_product",domain,rounded!=reference_round),
      ("signed_reference_ties_even_exact",domain,signed!=signed_reference),
      ("signed_continuation_within_i64_and_utility_bound",domain,z3.Or(signed<-L,signed>L,signed<-(1<<63),signed>=(1<<63))),
      ("addition_no_signed_i64_wrap",domain+[instant>=-L,instant<=L],z3.Or(raw<-(1<<63),raw>=(1<<63))),
      ("clamp_exact_projection_flag",domain+[instant>=-L,instant<=L],z3.Or(clamp<-L,clamp>L,projected!=(clamp!=raw))),
      ("input_event_words_in_exact_extent",[n>=1,n<=512,i>=0,i<n],z3.Or(16+16*i<16,16+16*i+16>16+16*n)),
      ("output_value_word_in_exact_extent",[n>=1,n<=512,i>=0,i<=n],z3.Or(8*i<0,8*i+8>8*(n+1))),
      ("maximum_extent_within_abi",[n>=1,n<=512],z3.Or(16+16*n>16384,8*(n+1)>16384)),
    ]
    results=[]
    for name,assumptions,violation in jobs:
        s=z3.SolverFor("QF_NIA");s.set(timeout=5000)
        s.add(*assumptions,violation)
        raw=s.to_smt2();start=time.monotonic_ns();status=s.check()
        require(status==z3.unsat,name+" refused "+str(status))
        results.append({"name":name,"solver":str(status),"wall_ns":time.monotonic_ns()-start,
                        "query_sha256":hashlib.sha256(raw.encode()).hexdigest(),"smt2":raw})
    return results

def block_targets(term):
    if term["op"]=="ret":return []
    if term["op"]=="jump":return [term["target"]]
    if term["op"]=="branch":return [term["then"]["target"],term["else"]["target"]]
    raise ValueError("unrecognized control flow")

def source_contract(raw):
    checked=assemble_program(raw)
    d=checked.as_dict();f=next(x for x in d["functions"] if x["name"]=="q32_numeric_path")
    step=next(x for x in d["functions"] if x["name"]=="q32_step")
    step_sha=hashlib.sha256(json.dumps(step,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    require(step_sha==REVIEWED_STEP_SHA,"arithmetic lemma reviewed Core step identity differs")
    b={row["id"]:row for row in f["blocks"]}
    stores={row["id"] for row in b.values() if any(op["op"].startswith("buffer.store") for op in row["ops"])}
    require(stores=={"begin_write","write_step"},"unexpected public path write site")
    for fn in d["functions"]:
        if fn["name"]!="q32_numeric_path":
            require("write" not in fn["effects"] and all(not op["op"].startswith("buffer.store") for block in fn["blocks"] for op in block["ops"]),
                    "unexpected hidden helper store")
    graph={name:block_targets(row["term"]) for name,row in b.items()}
    def reachable(start,excluded=()):
        seen=set();todo=[start]
        while todo:
            v=todo.pop()
            if v in seen or v in excluded:continue
            seen.add(v);todo.extend(graph[v])
        return seen
    bad={k for k in b if k.startswith("bad_")}
    require(all(not (reachable(k)&stores) for k in bad),"refusal leads to store")
    for store in stores:
        require(not (reachable(store)&bad),"write reaches refusal")
    require(not (reachable(f["entry"],("begin_write",))&stores),"first write bypasses preflight")
    require([p for p,t in graph.items() if "begin_write" in t]==["preflight_loop"],"write owner not unique")
    require(b["preflight_loop"]["term"]["then"]=={"target":"begin_write","args":["p_src","p_dst","p_n","p_term"]},
            "preflight completion handoff differs")
    require(b["preflight_loop"]["ops"][-1]["op"]=="compare.eq" and
            b["preflight_loop"]["ops"][-1]["args"]==["p_idx","p_zero"],"preflight completion not zero index")
    require(b["validate_loop"]["term"]["else"]["args"]==["v_src","v_dst","v_n","v_term","v_n","v_term"],
            "preflight initial terminal/index differs")
    require(b["begin_write"]["term"]["args"]==["w_src","w_dst","w_n","w_term"],"write recurrence seed differs")
    require(b["preflight_step"]["term"]["cond"]=="ps_projection" and
            b["preflight_step"]["term"]["then"]["target"]=="bad_projection","projection refusal bypass")
    def prefix(block,base):
        names={base+"_src":"src",base+"_idx":"index",base+"_val":"continuation"}
        rows=[]
        for op in block["ops"][:5]:
            arguments=[names[x] for x in op["args"]]
            outputs=[]
            for v in op["out"]:
                names[v["name"]]="v"+str(len(names)); outputs.append([names[v["name"]],v["type"]])
            rows.append([op["op"],arguments,outputs,op["attrs"]])
        return rows
    require(prefix(b["preflight_step"],"ps")==prefix(b["write_step"],"ws"),"preflight/write recurrence differs")
    require(b["preflight_step"]["term"]["else"]["args"][-2:]==["ps_prev","ps_new"] and
            b["write_step"]["term"]["args"][-2:]==["ws_prev","ws_new"],"recurrence continuation differs")
    require(b["preflight_step"]["ops"][1]["op"]=="int.sub.wrap" and b["preflight_step"]["ops"][0]["attrs"]=={"value":1},
            "reverse loop decrement differs")
    return {"core_sha256":checked.sha256,"reviewed_q32_step_sha256":step_sha,"store_blocks":sorted(stores),"refusal_blocks":sorted(bad),
            "refusals_cannot_follow_write_block":True,"all_store_paths_require_completed_preflight":True,
            "identical_reverse_recurrence_prefix_and_seeds":True,
            "conditional_assumption":"readbuf immutable and disjoint valid caller storage throughout synchronous invocation; type/effect verifier and declared Core semantics trusted",
            "full_emitted_code_proof":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);a=p.parse_args()
    a.output.mkdir(exist_ok=False,parents=True)
    rows=lemmas()
    raw=Path(__file__).with_name("q32_path.hepta").read_bytes()
    source=source_contract(raw)
    negative={}
    for name,old,new in (("wrong_tie_parity",b"s_odd:bool = compare.eq(s_parity,s_one)",b"s_odd:bool = compare.ne(s_parity,s_one)"),
                         ("wrong_preflight_recurrence",b"call(ps_i,ps_du,ps_val)",b"call(ps_i,ps_du,ps_i)"),
                         ("reversed_projection_refusal",b"branch ps_projection bad_projection(ps_src,ps_dst) preflight_loop(ps_src,ps_dst,ps_n,ps_term,ps_prev,ps_new)",b"branch ps_projection preflight_loop(ps_src,ps_dst,ps_n,ps_term,ps_prev,ps_new) bad_projection(ps_src,ps_dst)")):
        require(raw.count(old)==1,"ambiguous source mutation")
        mutant=raw.replace(old,new)
        assemble_program(mutant)  # these remain ordinary typed source, not syntax failures
        try:source_contract(mutant)
        except ValueError as error:negative[name]=str(error)
        else:raise RuntimeError("changed arithmetic/CFG admitted: "+name)
    mag,discount=z3.Ints("wrong_round_mag wrong_round_discount")
    whole=mag*discount;q=whole/Q;r=whole%Q
    correct=q+z3.If(z3.Or(r>Q//2,z3.And(r==Q//2,q%2==1)),1,0)
    wrong=q+z3.If(r>=Q//2,1,0)
    solver=z3.SolverFor("QF_NIA");solver.set(timeout=5000)
    solver.add(mag>=0,mag<=L,discount>=0,discount<=Q,correct!=wrong)
    bad_query=solver.to_smt2(); verdict=solver.check()
    require(verdict==z3.sat,"wrong half-up rounding counterexample not found")
    model=solver.model()
    negative["half_up_rounding_smt"]={"solver":str(verdict),"query_sha256":hashlib.sha256(bad_query.encode()).hexdigest(),
        "magnitude":str(model.eval(mag)),"discount":str(model.eval(discount)),"correct":str(model.eval(correct)),"incorrect":str(model.eval(wrong))}
    (a.output/"negative-rounding-query.smt2").write_text(bad_query)
    (a.output/"arithmetic-queries.json").write_text(json.dumps(rows,indent=2,sort_keys=True)+"\n")
    receipt={"schema":"hepta.hia.experimental.ndu-q32-arithmetic-lemmas.v1","solver_version":z3.get_version_string(),
             "queries":[{k:v for k,v in row.items() if k!="smt2"} for row in rows],
             "source_contract":source,"negative_controls":negative,"authority":"DENY_ALL","proof_scope":"integer lemmas and exact Core source control contract; does not prove emitted machine ISA or unbounded application"}
    (a.output/"report.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(json.dumps(receipt,indent=2,sort_keys=True))
if __name__=="__main__":main()
