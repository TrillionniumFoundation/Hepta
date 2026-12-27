"""Audit exact original QF_BV queries with a different internal cvc5 strategy."""
from hashlib import sha256
import crosscheck
import machine
import cvc5
import z3

OPTIONS = {"ext-rew-prep":"use","tlimit-per":"15000","solve-bv-as-int":"iand"}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(raw):
    return sha256(raw).hexdigest()


class Alternative:
    """Supply a real solver to the frozen compare function. No term or result hooks."""
    Kind = cvc5.Kind
    instance = None

    def Solver(self):
        check(self.instance is None, "one solver per obligation")
        self.instance = cvc5.Solver()
        self.instance.setOption("solve-bv-as-int","iand")
        return self.instance


def options(s):
    check(s.getLogic()=="QF_BV" and all(s.getOption(k)==v for k,v in OPTIONS.items()),
          "unexpected solver configuration")


def require_decided(answer, target):
    check(answer in ("unsat","sat"),"incomplete solver response")
    check(answer==target,"different solver response")


def verify_term(s,core,body):
    """Match the assertion tree against Core and numeric x86 decoding, before simplification."""
    violation, = s.getAssertions()
    fn, = core["functions"]
    arity = len(fn["params"])
    sort = s.mkBitVectorSort(64)
    symbols = [f"a{i}" for i in range(arity)]
    seen,leaves,stack = set(),{},[violation]
    while stack:
        v = stack.pop()
        if v in seen:
            continue
        seen.add(v)
        stack.extend(v)
        if v.getKind()==cvc5.Kind.CONSTANT:
            key = v.getSymbol()
            check(key in symbols and v.getSort()==sort and key not in leaves,"unexpected free variable")
            leaves[key] = v
    # Some argument positions may be dead on both sides.
    inputs = [leaves[k] if k in leaves else s.mkConst(sort,k) for k in symbols]
    ops = {"add":cvc5.Kind.BITVECTOR_ADD, "sub":cvc5.Kind.BITVECTOR_SUB,
           "mul":cvc5.Kind.BITVECTOR_MULT}
    def lit(value):
        return s.mkBitVector(64,value%(1<<64))
    block, = fn["blocks"]
    env = {p["name"]:a for p,a in zip(fn["params"],inputs,strict=True)}
    for op in block["ops"]:
        name = op["out"][0]["name"]
        if op["op"]=="const":
            env[name] = lit(op["attrs"]["value"])
        else:
            family,kind,mode = op["op"].split(".")
            check(family=="int" and mode=="wrap" and kind in ops,"unreviewed Core operation")
            left,right = op["args"]
            env[name] = s.mkTerm(ops[kind],env[left],env[right])
    expected = env[block["term"]["values"][0]]
    regs = dict(zip(machine.ABI[:arity],inputs,strict=True))
    for op,bits,dst,src,imm,_ in machine.decode(body):
        if imm is None:
            check(bits==64 and len(src)==1,"invalid register operation")
            operand = regs[src[0]]
        else:
            check(not src and type(imm) is int and (bits==64 or
                  (op=="mov" and bits==32 and 0<=imm<1<<32)),"invalid immediate")
            operand = lit(imm)
        if op in ("mov","movabs"):
            regs[dst] = operand
        else:
            check(op in ("add","sub","imul") and bits==64,"unreviewed x86 operation")
            regs[dst] = s.mkTerm(ops["mul" if op=="imul" else op],regs[dst],operand)
    check(violation==s.mkTerm(cvc5.Kind.DISTINCT,expected,regs[0]),"QF_BV AST differs")
    start = "(set-logic QF_BV)\n"
    decl = "".join(f"(declare-const {name} (_ BitVec 64))\n" for name in symbols)
    return start+decl+f"(assert {violation})\n(check-sat)\n"


def run_text(text,arity,target):
    """Only called on an internally constructed single-assertion query."""
    s = cvc5.Solver()
    for k,v in OPTIONS.items():
        s.setOption(k,v)
    parser = cvc5.InputParser(s)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,text,"direct.smt2")
    for expected in ["set-logic",*(["declare-fun"]*arity),"assert","check-sat"]:
        cmd = parser.nextCommand()
        check(not cmd.isNull() and cmd.getCommandName()==expected,"unexpected SMT-LIB command")
        response = cmd.invoke(s,parser.getSymbolManager()).strip()
        if expected=="check-sat":
            require_decided(response,target)
        else:
            check(not response,"SMT-LIB parse error")
    check(parser.nextCommand().isNull() and len(s.getAssertions())==1,"unexpected assertion count")
    options(s)
    z = z3.Solver(ctx=z3.Context())
    z.set(timeout=15000)
    z.from_string(text)
    check(len(z.assertions())==1,"Z3 assertion count")
    require_decided(str(z.check()),target)


def audit(core,body,lines, *, negative=False):
    check(lines==crosscheck.disassemble(body),"different machine bytes")
    target = "sat" if negative else "unsat"
    alternative = Alternative()
    answer = crosscheck.compare(alternative,core,lines)
    require_decided(answer,target)
    options(alternative.instance)
    text = verify_term(alternative.instance,core,body)
    run_text(text,len(core["functions"][0]["params"]),target)
    return {"smt2":text,"smt2_sha256":digest(text.encode()),"source_and_machine_ast_equal_to_query":True,
            "cvc5_direct":answer,"cvc5_text":target,"z3_text":target}
