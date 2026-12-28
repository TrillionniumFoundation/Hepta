"""Lower the same validated scalar parser to ordinary Rust and C++ for matched work."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import runpy
import sys


HERE=Path(__file__).resolve().parent
BASE="cc4449ff8449bc9a46699e5b2caf7e5b1a863f483d3a57205473a071d847e404"
SCAN="61720da48627fcde807d0ec4e281f35d0e9b8e44dba8875f7165d7876e297185"
SOURCE="cbeaa61a62079662384a6a30d9ba62abc09546b435b6b00d4c384886521c163d"
FULL="3ad78cb817bcdc3acf7cafc18ac8db5bb44ac7d7ebebfc6c59e179a9c84dcf3f"


def pin(p,h):
    if sha256(p.read_bytes()).hexdigest()!=h:
        raise ValueError(p.name)


def parser(root,previous,scan):
    pin(previous/"reader.py",BASE)
    pin(scan/"reader.py",SCAN)
    pin(scan/"full.hepta",FULL)
    old=runpy.run_path(str(previous/"reader.py"))
    transforms=runpy.run_path(str(scan/"reader.py"))
    sys.path.insert(0,str(root))
    from tools import generate_hia_assembly_core_frontend as author
    builder,source=author.Builder,author.source_program
    try:
        old["generate"](root,"both")
        program=ast.parse(author.source_program())
        nodes={n.name:n for n in program.body}
        transforms["scans"](nodes)
        transforms["tokens"](nodes)
        code=ast.unparse(ast.fix_missing_locations(program))
        if sha256(code.encode()).hexdigest()!=SOURCE:
            raise ValueError("different parser")
        author.source_program=lambda:code
        doc=author.document()
        doc["module"]="selfhost_exec"
        if author.render_assembly(doc).encode()!=(scan/"full.hepta").read_bytes():
            raise ValueError("different HIA")
        return program.body
    finally:
        author.Builder,author.source_program=builder,source


TYPES={"s":"readbuf","o":"mutbuf","w":"mutbuf"}
BINARY={ast.Add:"+",ast.Sub:"-",ast.Mult:"*",ast.BitAnd:"&",ast.BitOr:"|",ast.BitXor:"^"}
WRAP={ast.Add:"wrapping_add",ast.Sub:"wrapping_sub",ast.Mult:"wrapping_mul"}
COMPARE={ast.Eq:"==",ast.NotEq:"!=",ast.Lt:"<",ast.LtE:"<=",ast.Gt:">",ast.GtE:">="}
BUILTINS={"byte":1,"store":1,"load_word":1,"store_word":1,"transfer":2,"fill_range":1,"choose":0,"length":1}


class Renderer:
    def __init__(self,nodes,rust):
        self.nodes=nodes
        self.rust=rust
        self.order={}
        for f in nodes:
            self.order[f.name]=sorted(range(len(f.args.args)),key=lambda i:f.args.args[i].annotation.id!="u64")

    def expr(self,e):
        if isinstance(e,ast.Name):
            return "v_"+e.id
        if isinstance(e,ast.Constant):
            return str(int(e.value))+("u64" if self.rust else "ULL")
        if isinstance(e,ast.Call):
            name=e.func.id
            args=[self.expr(x) for x in e.args]
            if name in BUILTINS:
                n=BUILTINS[name]
                frame=args[n:]+args[:n]
            else:
                frame=[args[i] for i in self.order[name]]
            return "p_"+name+"("+", ".join(frame)+")"
        if isinstance(e,ast.BinOp):
            x,y=self.expr(e.left),self.expr(e.right)
            op=type(e.op)
            if op in (ast.LShift,ast.RShift):
                return ("shl" if op==ast.LShift else "shr")+"("+x+", "+y+")"
            if self.rust and op in WRAP:
                return f"{x}.{WRAP[op]}({y})"
            return "("+x+" "+BINARY[op]+" "+y+")"
        if isinstance(e,ast.Compare):
            if len(e.ops)!=1:
                raise ValueError("comparison")
            cond=" "+COMPARE[type(e.ops[0])]+" "
            check=self.expr(e.left)+cond+self.expr(e.comparators[0])
        elif isinstance(e,ast.BoolOp):
            sep=" && " if isinstance(e.op,ast.And) else " || "
            check=sep.join("truth("+self.expr(x)+")" for x in e.values)
        else:
            raise ValueError(ast.dump(e))
        return ("u64::from" if self.rust else "U")+"("+check+")"

    def statement(self,s,depth=1):
        prefix="    "*depth
        if isinstance(s,ast.Return):
            return [prefix+"return "+self.expr(s.value)+";"]
        if isinstance(s,ast.Assign):
            return [prefix+self.expr(s.targets[0])+" = "+self.expr(s.value)+";"]
        if isinstance(s,ast.Expr):
            return [prefix+self.expr(s.value)+";"]
        if not isinstance(s,(ast.If,ast.While)):
            raise ValueError(ast.dump(s))
        test="truth("+self.expr(s.test)+")"
        code=[prefix+("if " if isinstance(s,ast.If) else "while ")+(test if self.rust else "("+test+")")+" {"]
        for x in s.body:
            code.extend(self.statement(x,depth+1))
        if s.orelse:
            code.append(prefix+"} else {")
            for x in s.orelse:
                code.extend(self.statement(x,depth+1))
        code.append(prefix+"}")
        return code

    def render(self):
        lines=[]
        proto=[]
        for f in self.nodes:
            params=[]
            assigned={x.id for x in ast.walk(f) if isinstance(x,ast.Name) and isinstance(x.ctx,ast.Store)}
            for index in self.order[f.name]:
                arg=f.args.args[index]
                key="v_"+arg.arg
                if self.rust:
                    ty={"mutbuf":"&mut [u8]","readbuf":"&[u8]","u64":"u64"}[arg.annotation.id]
                    params.append(("mut " if arg.arg in assigned else "")+key+": "+ty)
                else:
                    ty={"mutbuf":"Mut","readbuf":"Read","u64":"U"}[arg.annotation.id]
                    params.append(ty+" "+key)
                assigned.discard(arg.arg)
            fn=("fn " if self.rust else "U ")+"p_"+f.name+"("+", ".join(params)+")"+(" -> u64" if self.rust else "")
            proto.append(fn+";")
            lines.append(fn+" {")
            for name in sorted(assigned):
                lines.append("    "+("let mut v_"+name+": u64;" if self.rust else "U v_"+name+";"))
            for item in f.body:
                lines.extend(self.statement(item))
            lines.append("}\n")
        if not self.rust:
            lines=proto+[""]+lines
        return "\n".join(lines)


def build(root,previous,scan,output):
    funcs=parser(root,previous,scan)
    for language in ("rs","cpp"):
        text=(HERE/("support."+language)).read_text()
        if text.count("// PARSER")!=1:
            raise ValueError("insert point")
        path=output/("reader."+language)
        code=Renderer(funcs,language=="rs").render()
        path.write_text(text.replace("// PARSER",code))
        print(path.name,sha256(path.read_bytes()).hexdigest())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","previous","scan","output"):
        p.add_argument("--"+key,type=Path,required=True)
    build(**vars(p.parse_args()))
