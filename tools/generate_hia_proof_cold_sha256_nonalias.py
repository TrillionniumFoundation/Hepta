"""Author the ordinary B3 proof SHA leaf independently of cold seed tuning.

The source algorithm is the exact qualified fb135ab leaf.  Its generated HIA
bytes and native B3 output remain fixed.  The cold-endian-shift source has a
separate pathname and retains its current optimization profile.
"""
from pathlib import Path
from hashlib import sha256
import ast, copy, json
from tools.generate_hia_cold_sha256_stream import source_program as original_source, Builder as WordBuilder
from tools.generate_hia_selfhost import compact_authoring_cfg, total_scalar_functions
from hepta.hia_agent_assembly import render_assembly

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = "examples/hia_bootstrap/proof_cold_sha256_nonalias.hepta"
SOURCE_PIN = {"bytes": 54403, "sha256": "3c46f59b647de5998f71e995c0496b110bf9138a50f6ade926f445a1345d4ce0"}
ORIGIN_COMMIT = "fb135abdb511c454f8ce02bda80cf8544c5837b5"
ORIGIN_BLOB = "2e0e792ee91f6c54c8dcf92ae108eb98c176464f"
ORIGIN_PATH = "examples/hia_bootstrap/cold_sha256_nonalias.hepta"
NATIVE_FLAT_PIN = {"bytes": 49243, "sha256": "b3732376a4037a5a648fc8c1233dd84dce8d9c8c516dd96c29ce5f0d1279d4ce"}

class LowWordAlgebra(ast.NodeTransformer):
    """Drop masks only before final low-word consumers, never before a shift.

    Rotate left arms feed XOR/addition only; t1/t2 feed the final masked a/e
    assignments. All schedule/chaining stores and a/e masks remain unchanged.
    This preserves even arbitrary full-u64 state and round constants.
    """
    def __init__(self):
        self.removed=0
    def visit_BinOp(self,node):
        node=self.generic_visit(node)
        if (isinstance(node.op,ast.BitAnd) and isinstance(node.right,ast.Constant)
            and node.right.value==4294967295 and isinstance(node.left,ast.BinOp)
            and isinstance(node.left.op,ast.LShift)):
            self.removed+=1
            return node.left
        return node
    def visit_Assign(self,node):
        node=self.generic_visit(node)
        if (len(node.targets)==1 and isinstance(node.targets[0],ast.Name)
            and node.targets[0].id in ('t1','t2')):
            assert isinstance(node.value,ast.BinOp) and isinstance(node.value.op,ast.BitAnd)
            assert isinstance(node.value.right,ast.Constant) and node.value.right.value==4294967295
            node.value=node.value.left
            self.removed+=1
        return node

class Builder(WordBuilder):
    def expr(self,node):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='word_load_be':
            args=[self.expr(v) for v in node.args]
            return self.op('buffer.load.u64.be',[args[0],self.cast(args[1],'usize')],'u64')
        return super().expr(node)

class BooleanAlgebra(ast.NodeTransformer):
    def visit_Assign(self,node):
        node=self.generic_visit(node)
        if len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            name=node.targets[0].id
            if name=='choose_bits':node.value=ast.parse('g ^ (e & (f ^ g))',mode='eval').body
            elif name=='majority':node.value=ast.parse('(a & b) | (c & (a | b))',mode='eval').body
        return node

def offset(base,delta):
    return base if delta==0 else f'{base} + {delta}' if delta>0 else f'{base} - {-delta}'

def addbody(loop,source):loop.body=ast.parse(source).body

def replace_be(loop):
    source='source_at = 1112 + i * 4\nschedule_at = 512 + i * 8\n'
    for j in range(0,4,2):
        source+=f'cold_input_word = word_load_be(w, {offset("source_at",j*4)})\n'
        source+=f'word_store(w, {offset("schedule_at",j*8)}, cold_input_word >> 32)\n'
        source+=f'word_store(w, {offset("schedule_at",j*8+8)}, cold_input_word & 4294967295)\n'
    source+='i = i + 4\n';addbody(loop,source)

def hoist_schedule(loop,count):
    source='schedule_at = 512 + i * 8\n'
    for j in range(count):
        source+=f'''x = word_load(w, {offset('schedule_at',(j-15)*8)})
y = word_load(w, {offset('schedule_at',(j-2)*8)})
cold_x = x * 4294967297
cold_y = y * 4294967297
sx = (cold_x >> 7) ^ (cold_x >> 18) ^ (x >> 3)
sy = (cold_y >> 17) ^ (cold_y >> 19) ^ (y >> 10)
value = (word_load(w, {offset('schedule_at',(j-16)*8)}) + sx + word_load(w, {offset('schedule_at',(j-7)*8)}) + sy) & 4294967295
word_store(w, {offset('schedule_at',j*8)}, value)
'''
    source+=f'i = i + {count}\n';addbody(loop,source)

def hoist_round(loop,count,first=False):
    source='round_at = i * 8\n'
    for j in range(count):
        if first and j == 0:
            # Initial chaining words may contain arbitrary full-u64 state.
            upper='s1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7))\n'
            lower='s0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10))\n'
        else:
            # Every preceding round masks a/e before this read. For x < 2^32,
            # x * (2^32 + 1) repeats x twice without overflow; shifting this
            # word preserves the old entire-u64 rotate expression exactly.
            upper='cold_e = e * 4294967297\ns1 = (cold_e >> 6) ^ (cold_e >> 11) ^ (cold_e >> 25)\n'
            lower='cold_a = a * 4294967297\ns0 = (cold_a >> 2) ^ (cold_a >> 13) ^ (cold_a >> 22)\n'
        source+=upper+f'''choose_bits = g ^ (e & (f ^ g))
t1 = h + s1 + choose_bits + word_load(w, {offset('round_at',j*8)}) + word_load(w, {offset('round_at',512+j*8)})
'''+lower+'''majority = (a & b) | (c & (a | b))
t2 = s0 + majority
h = g
g = f
f = e
e = (d + t1) & 4294967295
d = c
c = b
b = a
a = (t1 + t2) & 4294967295
'''
    source+=f'i = i + {count}\n';addbody(loop,source)


def fuse_schedule_round(loop,count):
    source='schedule_at = 512 + i * 8\nround_at = i * 8\n'
    def word(index):
        return f'schedule_word_{index}' if index>=0 else f'word_load(w, {offset("schedule_at",index*8)})'
    for j in range(count):
        source+=f'''x = {word(j-15)}
y = {word(j-2)}
cold_x = x * 4294967297
cold_y = y * 4294967297
sx = (cold_x >> 7) ^ (cold_x >> 18) ^ (x >> 3)
sy = (cold_y >> 17) ^ (cold_y >> 19) ^ (y >> 10)
schedule_word_{j} = ({word(j-16)} + sx + {word(j-7)} + sy) & 4294967295
word_store(w, {offset('schedule_at',j*8)}, schedule_word_{j})
cold_e = e * 4294967297
s1 = (cold_e >> 6) ^ (cold_e >> 11) ^ (cold_e >> 25)
choose_bits = g ^ (e & (f ^ g))
t1 = h + s1 + choose_bits + word_load(w, {offset('round_at',j*8)}) + schedule_word_{j}
cold_a = a * 4294967297
s0 = (cold_a >> 2) ^ (cold_a >> 13) ^ (cold_a >> 22)
majority = (a & b) | (c & (a | b))
t2 = s0 + majority
h = g
g = f
f = e
e = (d + t1) & 4294967295
d = c
c = b
b = a
a = (t1 + t2) & 4294967295
'''
    source+=f'i = i + {count}\n'
    addbody(loop,source)

def nonalias_source():
    module=ast.parse(original_source())
    compression=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='compress')
    algebra=LowWordAlgebra();algebra.visit(compression)
    assert algebra.removed==48
    stream=next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name=='stream')
    update=next(n for n in stream.body if isinstance(n,ast.If) and ast.unparse(n.test)=='op == 1')
    loop=next(n for n in update.body if isinstance(n,ast.While));fast=loop.body[0]
    assert isinstance(fast,ast.If) and ast.unparse(fast.test)=='used == 0 and length(s) - i >= 64'
    body=''
    for index in range(8):
        body+=f'cold_transfer = word_load(s, i + {index*8})\nword_store(w, {1112+index*8}, cold_transfer)\n'
    fast.body=ast.parse(body+'compress(w)\ni = i + 64\n').body
    BooleanAlgebra().visit(compression)
    loops = [n for n in compression.body if isinstance(n, ast.While)]
    assert len(loops) == 3
    replace_be(loops[0])
    compression.body.remove(loops[1])
    first_rounds = copy.deepcopy(loops[2])
    hoist_round(first_rounds, 4, first=True)
    at = compression.body.index(loops[2])
    compression.body[at:at] = first_rounds.body
    hoist_round(loops[2], 4)
    fused = copy.deepcopy(loops[2])
    loops[2].test = ast.parse('i < 16',mode='eval').body
    fuse_schedule_round(fused,4)
    compression.body.insert(compression.body.index(loops[2])+1,fused)
    return ast.unparse(ast.fix_missing_locations(module))+'\n'


def document(source,module):
    nodes=ast.parse(source).body;names={n.name:'f'+str(i)for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id)for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=Builder(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v)for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':module,'functions':functions})


def source_bytes():
    raw = render_assembly(document(nonalias_source(), "cold_sha256_nonalias")).encode("utf-8")
    if {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} != SOURCE_PIN:
        raise ValueError("ordinary proof SHA author no longer reproduces its exact source domain")
    return raw


def main():
    raw = source_bytes()
    (ROOT / SOURCE_PATH).write_bytes(raw)
    print(json.dumps({"path": SOURCE_PATH, **SOURCE_PIN, "origin_commit": ORIGIN_COMMIT,
                      "origin_blob": ORIGIN_BLOB, "native_execution_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
