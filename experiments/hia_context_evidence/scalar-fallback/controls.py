"""Additional static checks. No image or byte string is executed."""
from copy import deepcopy
import operator
import arithmetic
import audit
import bv
import crosscheck
import machine
import simplify
from audit import check,digest

MOD = 1<<64
VALUES = [0,1,127,128,129,255,(1<<31)-1,1<<31,(1<<32)-1,1<<32,
          (1<<63)-1,1<<63,MOD-129,MOD-128,MOD-127,MOD-1]
OPS = {"add":operator.add,"sub":operator.sub,"mul":operator.mul,"imul":operator.mul}


def source(doc,args):
    fn, = doc["functions"]
    block, = fn["blocks"]
    env = {p["name"]:x for p,x in zip(fn["params"],args,strict=True)}
    for op in block["ops"]:
        if op["op"]=="const":
            n = op["attrs"]["value"]
        else:
            a,b = op["args"]
            n = OPS[op["op"].split(".")[1]](env[a],env[b])
        env[op["out"][0]["name"]] = n%MOD
    return env[block["term"]["values"][0]]


def result(instructions,args):
    regs = dict(zip(machine.ABI[:len(args)],args,strict=True))
    for op,bits,dst,src,imm,_ in instructions:
        rhs = imm if imm is not None else regs[src[0]]
        value = rhs if op.startswith("mov") else OPS[op](regs[dst],rhs)
        regs[dst] = value%(1<<bits)
    return regs[0]


def boundaries(initial,rows):
    samples = []
    for row in rows:
        name = row["name"]
        old = crosscheck.read_source(initial[name]["source"])
        new = crosscheck.read_source(row["source"])
        decoded = machine.decode(bytes.fromhex(row["candidate_assessment"]["text_hex"]))
        n,poly = arithmetic.source(initial[name])
        for i in range(len(VALUES)):
            args = [VALUES[(i+j)%len(VALUES)] for j in range(n)]
            expected = source(old,args)
            check(expected==source(new,args)==result(decoded,args)==poly.evaluate(args),"boundary disagreement")
            samples.append([name,args,expected])
    return {"seeds":VALUES,"vectors":len(samples),"results_sha256":digest(audit.wire(samples))}


def shifted(raw):
    _,doc = simplify.read_program(raw)
    ret = doc["functions"][0]["blocks"][0]["term"]["values"][0]
    changed = raw.decode().replace(f"  ret({ret})",f"  one:u64 = const 1\n"
        f"  wrong:u64 = int.add.wrap({ret},one)\n  ret(wrong)")
    return changed,simplify.read_program(changed.encode())[1]


def review(initial,held):
    """Separately replay the deliberately false dag00 query. Never count unknown as SAT."""
    first = initial["dag00"]
    raw = first["source"].encode()
    proposal = simplify.draft(raw)
    check(simplify.held_case(raw,proposal)==held["dag00"],"different draft")
    from allocate import emit
    body,_ = emit(simplify.read_program(proposal["candidate"].encode())[0],proposal["plan"])
    changed,doc = shifted(raw)
    engine = bv.Alternative()
    try:
        status = crosscheck.compare(engine,doc,crosscheck.disassemble(body))
    except ValueError as error:
        if str(error)!="inconclusive cvc5 result":
            raise
        status = "inconclusive"
    check(status in ("sat","inconclusive"),"accepted known wrong return")
    bv.options(engine.instance)
    query = bv.verify_term(engine.instance,doc,body)
    args = [0]
    ref,wrong,machine_value = source(crosscheck.read_source(raw.decode()),args),source(doc,args),result(machine.decode(body),args)
    check(ref==machine_value!=wrong,"missing counterexample")
    fixed = query.replace("(assert ","(assert (and (= a0 #x0000000000000000) ",1).replace(
            ")\n(check-sat)", "))\n(check-sat)")
    check(fixed!=query,"missing fixed witness")
    bv.run_text(fixed,1,"sat")
    return {"schema":audit.SCHEMA+".diagnostic","name":"dag00","body_sha256":digest(body),
            "changed_source":changed,"smt2":query,"query_sha256":digest(query.encode()),
            "restricted_witness_smt2":fixed,"restricted_cvc5":"sat","restricted_z3":"sat",
            "options":bv.OPTIONS,"observed_cvc5":status,"accepted":False,"executed":False,
            "counterexample":{"args":args,"source":ref,"machine":machine_value,"wrong_source":wrong}}


def run(inputs,rows):
    initial,previous,reference,held,_ = inputs
    held_rows = {r["name"]:r for r in rows if r["original_held_record"]}
    check(list(held_rows)==list(held),"different held examples")
    witnesses = []
    for name,row in held_rows.items():
        changed,doc = shifted(initial[name]["source"].encode())
        n,wrong_poly = arithmetic.source({"case":name,"source":changed})
        body = bytes.fromhex(row["candidate_assessment"]["text_hex"])
        actual = arithmetic.model(body,n)[0]
        args = [0]*n
        wrong = source(doc,args)
        value = result(machine.decode(body),args)
        check(wrong_poly.terms!=actual.terms and actual.evaluate(args)==value and wrong_poly.evaluate(args)==wrong
              and wrong==(value+1)%MOD,"wrong return not detected")
        witnesses.append({"name":name,"changed_source_sha256":digest(changed.encode()),"args":args,
                          "machine":value,"wrong_source":wrong})
    name = "dag34"
    row = held_rows[name]
    def verify(test,record):
        return audit.verify_pair(initial[name],previous[name],reference[name],record,test)
    rejected = []
    def reject(label,fn,expected):
        try:
            fn()
        except ValueError as exc:
            check(str(exc)==expected,"unexpected rejection")
            rejected.append({"case":label,"reason":expected})
        else:
            raise ValueError("control accepted: "+label)
    bad = dict(held[name],draft_text_sha256="0"*64)
    reject("different_held_text",lambda:verify(row,bad),"held draft binding")
    bad = dict(row,source=row["source"].replace(",x4:u64",""))
    reject("lost_argument",lambda:verify(bad,held[name]),"function signature changed")
    bad = deepcopy(row)
    bad["candidate_assessment"]["proof"]["image_binding"]["linked_text_sha256"] = "0"*64
    reject("wrong_linked_text_binding",lambda:verify(bad,held[name]),"image binding")
    reject("unknown_is_not_success",lambda:bv.require_decided("unknown","unsat"),"incomplete solver response")
    reject("sat_is_not_success",lambda:bv.require_decided("sat","unsat"),"different solver response")
    body = bytes.fromhex(row["candidate_assessment"]["text_hex"])
    check(body.hex()=="4889d04883c080c3","wrong dag34 code")
    other = bytes.fromhex("4889d04883c07fc3")
    raw = initial[name]["source"]
    original = crosscheck.read_source(raw)
    args = [0]*5
    correct = source(original,args)
    check(correct==result(machine.decode(body),args)==MOD-128 and result(machine.decode(other),args)==127,
          "negative signed immediate not distinguished")
    lines = crosscheck.disassemble(other)
    sat = bv.audit(original,other,lines,negative=True)
    engine = bv.Alternative()
    check(crosscheck.compare(engine,original,crosscheck.disassemble(body))=="unsat","original does not verify")
    reject("different_decoded_immediate",lambda:bv.verify_term(engine.instance,original,other),"QF_BV AST differs")
    n,expected = arithmetic.source(initial[name])
    reject("wrong_result_polynomial",lambda:arithmetic.prove(other,n,expected),"polynomial identity not established")
    return {"boundaries":boundaries(initial,rows),"wrong_return_witnesses":witnesses,"rejected":rejected,
            "different_signed_immediate":{"name":name,"static_body_hex":other.hex(),"inputs":args,
               "correct":correct,"wrong":127,"query":sat,"executed":False}}
