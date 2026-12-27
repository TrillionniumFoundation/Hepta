"""Opt-in source rewrites over Z/(2^64), independent of the proof and x86 models."""

MOD = 1<<64
MASK = MOD-1
CONST = -1


def signed(n):
    return n if n<MOD//2 else n-MOD


class Builder:
    """Hash-cons integer IDs, never expand a shared expression as a tree."""
    def __init__(self, args, literal_first):
        self.literal_first = literal_first
        self.args = args
        self.nodes = [("param",arg) for arg in args]
        self.lookup = {}

    def intern(self, key):
        if key not in self.lookup:
            if len(self.nodes)>=4096:
                raise ValueError("internal expression budget")
            self.lookup[key] = len(self.nodes)
            self.nodes.append(key)
        return self.lookup[key]

    def lit(self, n):
        return self.intern(("const",n&MASK))

    def value(self, node):
        item = self.nodes[node]
        return item[1] if item[0]=="const" else None

    def pair(self, op, left, right):
        x,y = self.value(left),self.value(right)
        if x is not None and y is not None:
            return self.lit({"add":x+y,"sub":x-y,"mul":x*y}[op])
        if op=="sub" and left==right:
            return self.lit(0)
        if op in ("add","sub") and y==0:
            return left
        if op=="add" and x==0:
            return right
        if op=="mul":
            if x==0 or y==0:
                return self.lit(0)
            if x==1:
                return right
            if y==1:
                return left
        if op=="mul" and self.literal_first and y is not None:
            left,right = right,left
        if op in ("add","mul") and (op,right,left) in self.lookup:
            return self.lookup[op,right,left]
        return self.intern((op,left,right))

    def render(self, doc, result):
        fn, = doc["functions"]
        args = ",".join(a+":u64" for a in self.args)
        entry = fn["entry"]
        name = fn["name"]
        lines = [f'hia-asm.v2 {doc["schema"]} {doc["module"]}',
                 f'fn {name}({args}) -> (u64) effects() entry({entry})',f'block {entry}(*)']
        labels = dict(enumerate(self.args))
        reserved = set(self.args)|{name,entry,doc["module"]}
        seq = 0
        def visit(i):
            nonlocal seq
            if i in labels:
                return labels[i]
            op,*args = self.nodes[i]
            if op=="const":
                expr = f"const {args[0]}"
            else:
                a,b = map(visit,args)
                expr = f"int.{op}.wrap({a},{b})"
            while f"v{seq}" in reserved:
                seq += 1
            dest = f"v{seq}"
            seq += 1
            lines.append(f"  {dest}:u64 = {expr}")
            labels[i] = dest
            return dest
        value = visit(result)
        if len(lines)>67:
            raise ValueError("candidate exceeds 64 operations")
        lines.extend([f"  ret({value})","end",""])
        return "\n".join(lines).encode("ascii")


def combine(x,y,scale):
    out = dict(x)
    for k,v in y.items():
        new = (out.get(k,0)+scale*v)&MASK
        if new:
            out[k] = new
        else:
            out.pop(k,None)
    return out


def emit_linear(pool, form, *, reverse, double):
    """Sum arbitrary already represented subexpressions with modular literal coefficients."""
    terms = [(node,signed(c)) for node,c in form.items() if node!=CONST]
    if reverse:
        terms.reverse()
    terms.sort(key=lambda t:t[1]<0)
    bias = form.get(CONST,0)
    result = None
    for node,k in terms:
        if k<0 and result is None:
            result = pool.lit(bias)
            bias = 0
        if abs(k)==2 and double:
            part = pool.pair("add",node,node)
        elif abs(k)==1:
            part = node
        else:
            part = pool.pair("mul",node,pool.lit(abs(k)))
        result = part if result is None else pool.pair("add" if k>0 else "sub",result,part)
    if result is None:
        return pool.lit(bias)
    if bias:
        x = signed(bias)
        # +128 and +2^31 need one fewer immediate width in the subtraction form.
        if x in (128,1<<31) or -(1<<63)<x<-(1<<31):
            return pool.pair("sub",result,pool.lit(-x))
        return pool.pair("add",result,pool.lit(x))
    return result


def rewrite(program, *, literal_first=False, local=False, distribute=False, double=False, reverse=False):
    """Fold and share, optionally collect linear terms around nonlinear products."""
    from allocate import graph
    _,nodes,ret,_,_ = graph(program)
    doc = program.as_dict()
    fn, = doc["functions"]
    if "exports" in doc:
        raise ValueError("source simplifier requires implicit export")
    args = [p["name"] for p in fn["params"]]
    pool = Builder(args,literal_first)
    env = {arg:i for i,arg in enumerate(args)}
    forms = {arg:{i:1} for i,arg in enumerate(args)}
    for name,row in nodes.items():
        if row["op"]=="const":
            x = row["attrs"]["value"]
            env[name] = pool.lit(x)
            forms[name] = {CONST:x} if x else {}
            continue
        op = row["op"].split(".")[1]
        a,b = row["args"]
        x,y = env[a],env[b]
        if not local and op in ("add","sub"):
            form = combine(forms[a],forms[b],1 if op=="add" else -1)
        elif not local and distribute and op=="mul" and pool.value(y) is not None:
            form = combine({},forms[a],pool.value(y))
        elif not local and distribute and op=="mul" and pool.value(x) is not None:
            form = combine({},forms[b],pool.value(x))
        else:
            node = pool.pair(op,x,y)
            env[name] = node
            val = pool.value(node)
            forms[name] = {node:1} if val is None else {CONST:val} if val else {}
            continue
        forms[name] = form
        env[name] = emit_linear(pool,form,reverse=reverse,double=double)
    return pool.render(doc,env[ret])


MODES = [("local",dict(local=True))]
for distribute in (False,True):
    for double in (False,True):
        for reverse in (False,True):
            label = "linear"+("-scale" if distribute else "")+("-double" if double else "")+("-reverse" if reverse else "")
            MODES.append((label,dict(distribute=distribute,double=double,reverse=reverse)))


MODES += [(name+"-literal-first",dict(flags,literal_first=True)) for name,flags in MODES]

def low_cost_screen(original, candidate, text):
    """Conservative scheduling heuristic, not verification: avoid hard nonlinear goals.

    Try a simple syntactic reduction with both Core models before investing in ELF
    construction. Passing final validation always requires all external checks.
    """
    import z3 as z
    from hepta.hia_safe_core import _Theory
    from hepta.hia_safe_core_x64 import Executor
    from prove import source
    t = _Theory(z,15000)
    fn,blocks = source(original)
    t.arguments(fn)
    a = t.merge(t.reference(fn,blocks,None))[2]
    fn,blocks = source(candidate)
    b = t.merge(t.reference(fn,blocks,None))[2]
    executor = Executor(t,{"text":text,"entry":0,"calls":{}},t.words,None)
    c = t.merge(executor.run())[2]
    return all(z.is_true(z.simplify(u==c)) for u in (a,b))


def propose(raw):
    """Return an explicit, separate source. Do not call the resulting code."""
    from hepta.hia_agent_assembly import assemble_program
    from allocate import propose as schedule, emit, PlanError
    original = assemble_program(raw)
    initial = schedule(original)
    text,_ = emit(original,initial)
    seen,alternatives,declined = set(),{},[]
    for label,options in MODES:
        try:
            candidate = rewrite(original,**options)
        except ValueError as error:
            if str(error) not in ("candidate exceeds 64 operations","internal expression budget"):
                raise
            declined.append(dict(mode=label,reason=str(error)))
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        program = assemble_program(candidate)
        for authored in (False,True):
            try:
                plan = schedule(program,source_order=authored)
                new,_ = emit(program,plan)
            except PlanError as error:
                if str(error)!="register pressure: no legal ready operation without a spill":
                    raise
                declined.append(dict(mode=label,authored=authored,reason=str(error)))
                continue
            if len(new)<len(text) and (candidate,new) not in alternatives:
                alternatives[candidate,new] = (label,authored,program,plan)
    search = dict(distinct_sources=len(seen),distinct_smaller_pairs=len(alternatives),
                  refused_plans=declined,screened_out=[])
    for (candidate,new),choice in sorted(alternatives.items(),key=lambda x:len(x[0][1])):
        label,authored,program,plan = choice
        if low_cost_screen(original,program,new):
            search.update(mode=label,source_order=authored)
            return candidate,plan,search
        search["screened_out"].append(dict(mode=label,source_order=authored,bytes=len(new)))
    search.update(mode="unchanged",source_order=False)
    return raw,initial,search
