"""Author isolated checked emitters for the Core assembly reader."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import sys


STOCK = "645052056e0678a871a88e35fe2423c7ab06530bb4a30e95668e7445fd08fc2e"
GENERATOR = "33065c5545227bd1639f0909607595d4f79cdd813f25da32db1f2edc4ea32bb5"


class Fold(ast.NodeTransformer):
    def __init__(self):
        self.emitters = {}

    def visit_Call(self,node):
        node=self.generic_visit(node)
        if not isinstance(node.func,ast.Name) or node.func.id != "emit":
            return node
        if len(node.args)!=9 or not all(isinstance(x,ast.Constant) for x in node.args[2:]):
            raise ValueError("nonliteral emission")
        n,*words = [x.value for x in node.args[2:]]
        data = b"".join(x.to_bytes(8,"little") for x in words)[:n]
        if not 1<=len(data)==n<=48 or any(v<32 or v>=127 for v in data):
            raise ValueError("bad literal")
        tag=self.emitters.setdefault(data,"literal_"+str(len(self.emitters)))
        return ast.Call(func=ast.Name(id=tag),args=node.args[:2],keywords=[])

    def helpers(self):
        code=[]
        for data,name in self.emitters.items():
            n=len(data)
            words=[int.from_bytes(data[i:i+8],"little") for i in range(0,48,8)]
            code += [f"def {name}(o:mutbuf,w:mutbuf) -> u64:", "    at = load_word(w,0)",
                     f"    if at > {8388608-n} or at+{n} > length(o):",
                     f"        return emit(o,w,{n},"+",".join(map(str,words))+")"]
            if n<8:
                for i,v in enumerate(data):
                    code.append(f"    store(o,at+{i},{v})")
            else:
                offsets=list(range(0,n-7,8))
                if offsets[-1]!=n-8:
                    offsets.append(n-8)
                for i in offsets:
                    v=int.from_bytes(data[i:i+8],"little")
                    code.append(f"    store_word(o,at+{i},{v})")
            code.extend([f"    store_word(w,0,at+{n})","    return 0",""])
        return ast.parse("\n".join(code)).body


COPY = """
if start < end and end <= length(s):
    at = load_word(w,0)
    n = end-start
    if at <= 8388608 and n <= 8388608-at and at+n <= length(o):
        transfer(o,s,at,start,n)
        store_word(w,0,at+n)
        return 0
"""


def generate(root, mode):
    if sha256((root/"tools/generate_hia_assembly_core_frontend.py").read_bytes()).hexdigest()!=GENERATOR:
        raise ValueError("authoring source")
    sys.path.insert(0,str(root))
    from tools import generate_hia_assembly_core_frontend as author

    class Bulk(author.Builder):
        def expr(self,e):
            if isinstance(e,ast.Call) and e.func.id=="transfer":
                out,src,*parts=[self.expr(x) for x in e.args]
                return self.op("buffer.copy_range",[out,src,*[self.cast(v,"usize") for v in parts]])
            return super().expr(e)

    raw=author.render_assembly(author.document()).encode()
    if sha256(raw).hexdigest()!=STOCK or raw!=(root/"examples/hia_bootstrap/assembly_core_frontend.hepta").read_bytes():
        raise ValueError("stock identity")
    program=ast.parse(author.source_program())
    if mode in ("words","both"):
        fold=Fold()
        program=fold.visit(program)
        program.body.extend(fold.helpers())
    if mode in ("ranges","both"):
        copy,=[node for node in program.body if node.name=="copy"]
        copy.body[:0]=ast.parse(COPY).body
    source=ast.unparse(ast.fix_missing_locations(program))
    author.source_program=lambda:source
    author.Builder=Bulk
    doc=author.document()
    doc["module"]="selfhost_exec"
    return author.render_assembly(doc).encode()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("mode",choices=("stock","ranges","words","both"))
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
