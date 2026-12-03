"""Author nonalias HIA SHA and a mechanical view-dispatch flat packer.

The original HIA entry is preserved byte-for-byte inside the resulting flat.
Only checked, pairwise disjoint six-word foreign ABI views enter the HIA word
copy variant.  The assembly prefix observes pointers and lengths only; it does
not read input bytes, compute SHA, copy payloads, or alter any argument/stack.
The checked-in HIA packer contains the fixed mechanical template and produces
both relative jumps from actual supplied flat extents without a host linker.
"""
from pathlib import Path
from hashlib import sha256
import ast,copy,struct,subprocess,tempfile
from tools.generate_hia_cold_sha256_stream import source_program as original_source,Builder as WordBuilder
from tools.generate_hia_selfhost import compact_authoring_cfg,total_scalar_functions
from hepta.hia_agent_assembly import render_assembly

ROOT=Path(__file__).resolve().parents[1]
MAGIC=int.from_bytes(b'HIASHA01','little')
MAX_FLAT=1<<20

def template():
    with tempfile.TemporaryDirectory(prefix='hia-sha-alias-') as tmp:
        p=Path(tmp);obj=p/'prefix.o';raw=p/'prefix.bin'
        subprocess.run(['as','--64','-o',str(obj),str(ROOT/'examples/hia_bootstrap/hia_cold_sha_alias.S')],check=True,capture_output=True)
        subprocess.run(['objcopy','-O','binary','--only-section=.text',str(obj),str(raw)],check=True,capture_output=True)
        symbols={parts[-1]:int(parts[0],16) for line in subprocess.check_output(['nm','-n',str(obj)],text=True).splitlines() if len(parts:=line.split())==3}
        code=raw.read_bytes();old=symbols['hia_cold_sha_alias_old_hole'];fast=symbols['hia_cold_sha_alias_fast_hole'];assert code[old:old+4]==code[fast:fast+4]==bytes(4)
        return code,old,fast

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

class ColdShaLiteralBuilder(Builder):
    """Expose the existing seed's adjacent literal shift/index patterns.

    General authoring shares immutable constants within a block. The native
    cold-endian-shift seed recognizes an immediate shift only when its equal
    constant is adjacent, and a fixed access only after constant/usize cast.
    Repeat those pure bindings here without changing any scalar expression,
    effect, checked operation or control edge. Other users retain Builder.
    """
    def expr(self,node):
        if (isinstance(node,ast.BinOp)
                and isinstance(node.op,(ast.LShift,ast.RShift))
                and isinstance(node.right,ast.Constant)
                and type(node.right.value) is int and 0 <= node.right.value < 64):
            left=self.expr(node.left)
            assert left[1]=='u64'
            right=self.op('const',[],'u64',value=node.right.value)
            operation='int.shl.checked' if isinstance(node.op,ast.LShift) else 'int.shr.checked'
            return self.op(operation,[left,right],left[1])
        if (isinstance(node,ast.Call) and isinstance(node.func,ast.Name)
                and node.func.id in ('word_load','word_load_be','word_store')
                and len(node.args) >= 2 and isinstance(node.args[1],ast.Constant)
                and type(node.args[1].value) is int and 0 <= node.args[1].value <= 2147483639):
            view=self.expr(node.args[0])
            value=self.expr(node.args[2]) if node.func.id=='word_store' else None
            index=self.op('const',[],'u64',value=node.args[1].value)
            index=self.cast(index,'usize')
            if value is not None:
                return self.op('buffer.store.u64.le',[view,index,self.cast(value,'u64')])
            return self.op('buffer.load.u64.be' if node.func.id=='word_load_be' else 'buffer.load.u64.le',
                           [view,index],'u64')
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

def static_schedule_blocks(module):
    """Keep the final 48 rounds in three bounded scalar schedule functions.

    Each block keeps its preceding schedule words in local scalars and still
    writes every original schedule word. The eight chaining slots carry the
    intermediate round state between calls; the original chaining words stay
    in compress locals for the final addition. The complete 1184-byte state,
    all 64 rounds and the separate foreign-alias fallback remain unchanged.
    Separate functions respect the original seed's 2048-register admission.
    """
    original = copy.deepcopy(module)
    module = copy.deepcopy(module)
    compression = next(node for node in module.body
                       if isinstance(node, ast.FunctionDef) and node.name == 'compress')
    loops = [node for node in compression.body if isinstance(node, ast.While)]
    assert len(loops) == 3 and ast.unparse(loops[-1].test) == 'i < 64'
    assert ast.unparse(loops[-2].test) == 'i < 16'
    assert ast.unparse(loops[-2].body[-1]) == 'i = i + 4'
    loop = loops[-1]
    position = compression.body.index(loop)
    chain_names = 'abcdefgh'

    class OriginalChain(ast.NodeTransformer):
        count = 0

        def visit_Call(self, node):
            node = self.generic_visit(node)
            if (isinstance(node.func, ast.Name) and node.func.id == 'word_load'
                    and ast.unparse(node.args[0]) == 'w'
                    and isinstance(node.args[1], ast.Constant)
                    and node.args[1].value in range(1024, 1088, 8)):
                self.count += 1
                name = 'cold_chain_' + chain_names[(node.args[1].value - 1024) // 8]
                return ast.copy_location(ast.Name(id=name, ctx=ast.Load()), node)
            return node

    original_chain = OriginalChain()
    tail = [original_chain.visit(copy.deepcopy(node))
            for node in compression.body[position + 1:]]
    assert original_chain.count == 8
    calls = []
    helpers = []
    for begin in (16, 32, 48):
        body_loop = copy.deepcopy(loop)
        fuse_schedule_round(body_loop, 16)
        assert ast.unparse(body_loop.body[0]) == 'schedule_at = 512 + i * 8'
        assert ast.unparse(body_loop.body[1]) == 'round_at = i * 8'
        assert ast.unparse(body_loop.body[-1]) == 'i = i + 16'

        class StaticSchedule(ast.NodeTransformer):
            replaced = 0

            def visit_Name(self, node):
                if (isinstance(node.ctx, ast.Load)
                        and node.id in ('schedule_at', 'round_at')):
                    value = {'schedule_at': 512 + begin * 8, 'round_at': begin * 8}[node.id]
                    return ast.copy_location(ast.Constant(value=value), node)
                return node

            def visit_BinOp(self, node):
                node = self.generic_visit(node)
                if (isinstance(node.left, ast.Constant)
                        and isinstance(node.right, ast.Constant)
                        and type(node.left.value) is int and type(node.right.value) is int
                        and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult))):
                    left, right = node.left.value, node.right.value
                    value = (left + right if isinstance(node.op, ast.Add)
                             else left - right if isinstance(node.op, ast.Sub)
                             else left * right)
                    assert 0 <= value < (1 << 64)
                    return ast.copy_location(ast.Constant(value=value), node)
                return node

            def visit_Call(self, node):
                node = self.generic_visit(node)
                if (isinstance(node.func, ast.Name) and node.func.id == 'word_load'
                        and ast.unparse(node.args[0]) == 'w'
                        and isinstance(node.args[1], ast.Constant)):
                    offset = node.args[1].value
                    if 512 + (begin - 16) * 8 <= offset < 512 + begin * 8:
                        assert offset % 8 == 0
                        self.replaced += 1
                        name = 'cold_prior_' + str((offset - 512) // 8)
                        return ast.copy_location(ast.Name(id=name, ctx=ast.Load()), node)
                return node

        transform = StaticSchedule()
        body = [transform.visit(copy.deepcopy(node)) for node in body_loop.body[2:-1]]
        stores = [node for statement in body for node in ast.walk(statement)
                  if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                  and node.func.id == 'word_store']
        assert [node.args[1].value for node in stores] == list(
            range(512 + begin * 8, 512 + (begin + 16) * 8, 8))
        assert transform.replaced == 40
        preload = ast.parse('\n'.join(
            f'cold_prior_{index} = word_load(w, {512 + index * 8})'
            for index in range(begin - 16, begin))).body
        end = ast.parse('\n'.join(
            f'word_store(w, {1024 + index * 8}, {name})'
            for index, name in enumerate(chain_names)) + '\nreturn 0').body
        helper = ast.parse(
            f'def cold_rounds_{begin}(w:mutbuf, '
            + ', '.join(name + ':u64' for name in chain_names)
            + ') -> u64:\n    return 0').body[0]
        helper.body = preload + body + end
        helpers.append(helper)
        calls += ast.parse(
            f'cold_rounds_{begin}(w, ' + ', '.join(chain_names) + ')\n'
            + '\n'.join(f'{name} = word_load(w, {1024 + index * 8})'
                        for index, name in enumerate(chain_names))).body
    saved_chain = ast.parse('\n'.join(
        f'cold_chain_{name} = word_load(w, {1024 + index * 8})'
        for index, name in enumerate(chain_names))).body
    compression.body = saved_chain + compression.body[:position] + calls + tail
    module.body += helpers
    inverse = copy.deepcopy(module)
    inverse.body = inverse.body[:-len(helpers)]
    for index, node in enumerate(inverse.body):
        if node.name == 'compress':
            inverse.body[index] = copy.deepcopy(next(
                item for item in original.body if item.name == 'compress'))
    assert ast.dump(inverse) == ast.dump(original)
    return module


def proof_nonalias_source():
    """Retained proof profile from 22b2bcd5, independent of the cold companion."""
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
    source=ast.unparse(ast.fix_missing_locations(module))+'\n'
    if sha256(source.encode()).hexdigest() != '1d681d9790960ed11820af77fde9a1ddb945db74bab249a751eed9a442b41131':
        raise ValueError('retained proof SHA source profile differs')
    return source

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
    # Retain the original fused body as the checked input to the bounded
    # static schedule transform below. Every schedule word is still written.
    fuse_schedule_round(fused,3)
    compression.body.insert(compression.body.index(loops[2])+1,fused)
    module = static_schedule_blocks(module)
    return ast.unparse(ast.fix_missing_locations(module))+'\n'

def scheduled_nonalias_source():
    """Keep the original ordered reads and group each round's total additions.

    The t1 expression reads one or two words among otherwise total u64 sums.
    Move those reads ahead of the sums in their existing order. No read crosses
    another memory effect, checked operation or control edge. This avoids
    discarding the seed's cached accumulator between successive additions.
    The shared nonalias_source and Builder remain unchanged for CNF consumers.
    """
    module=ast.parse(nonalias_source())
    assert not any(isinstance(n,ast.Name) and n.id.startswith('cold_t1_load_') for n in ast.walk(module))

    class Schedule(ast.NodeTransformer):
        loads=0
        rounds=0
        def visit_Assign(self,node):
            if not (len(node.targets)==1 and isinstance(node.targets[0],ast.Name)
                    and node.targets[0].id=='t1'):
                return self.generic_visit(node)
            assert all(isinstance(n.op,ast.Add) for n in ast.walk(node.value) if isinstance(n,ast.BinOp))
            prelude=[]
            class Reads(ast.NodeTransformer):
                def visit_Call(self,call):
                    assert isinstance(call.func,ast.Name) and call.func.id=='word_load'
                    assert len(call.args)==2 and ast.unparse(call.args[0])=='w'
                    name='cold_t1_load_'+str(len(prelude))
                    prelude.append(ast.Assign(targets=[ast.Name(id=name,ctx=ast.Store())],value=copy.deepcopy(call)))
                    return ast.copy_location(ast.Name(id=name,ctx=ast.Load()),call)
            node.value=Reads().visit(node.value)
            assert len(prelude) in (1,2)
            self.loads+=len(prelude)
            self.rounds+=1
            return prelude+[node]
    schedule=Schedule()
    schedule.visit(module)
    assert (schedule.loads,schedule.rounds)==(64,56)
    return ast.unparse(ast.fix_missing_locations(module))+'\n'

def rolling_nonalias_source():
    from tools.hia_cold_sha_rolling_schedule import source_program
    return source_program(scheduled_nonalias_source())


def packer_source():
    prefix,old_hole,fast_hole=template()
    s=f'''def pack(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(s) < 24:
        return 4294967295
    if word_load(s, 0) != {MAGIC}:
        return 4294967295
    old_bytes = word_load(s, 8)
    fast_bytes = word_load(s, 16)
    if old_bytes == 0 or fast_bytes == 0 or old_bytes > {MAX_FLAT} or fast_bytes > {MAX_FLAT}:
        return 4294967295
    if length(s) != 24 + old_bytes + fast_bytes:
        return 4294967295
    total = {len(prefix)} + old_bytes + fast_bytes
    if length(o) < total:
        return 4294967294
'''
    at=0
    while at+8<=len(prefix):
        s+=f'    put(o, {at}, {int.from_bytes(prefix[at:at+8],"little")})\n';at+=8
    while at<len(prefix):
        s+=f'    store(o, {at}, {prefix[at]})\n';at+=1
    s+=f'''    put32(o, {old_hole}, {len(prefix)-old_hole-4})
    put32(o, {fast_hole}, {len(prefix)-fast_hole-4} + old_bytes)
    i = 0
    while i < old_bytes + fast_bytes:
        store(o, {len(prefix)} + i, byte(s, 24 + i))
        i = i + 1
    return total

def put(o:mutbuf,at:u64,value:u64) -> u64:
'''
    s+=''.join(f'    store(o, at + {i}, (value >> {8*i}) & 255)\n' for i in range(8))+'    return 0\n\ndef put32(o:mutbuf,at:u64,value:u64) -> u64:\n'
    s+=''.join(f'    store(o, at + {i}, (value >> {8*i}) & 255)\n' for i in range(4))+'    return 0\n'
    return s

def document(source,module,*,literal_operands=False):
    assert not literal_operands or module in ('cold_sha256_nonalias', 'cold_sha256_nonalias_rolling')
    builder_class=ColdShaLiteralBuilder if literal_operands else Builder
    nodes=ast.parse(source).body;names={n.name:'f'+str(i)for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id)for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    for node in nodes:
        b=builder_class(node,names,signatures,total);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(v)for v in b.params],'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v9','module':module,'functions':functions})

def main():
    profiles = [('cold_sha256_nonalias',proof_nonalias_source(),False),
                ('cold_sha256_nonalias_rolling',rolling_nonalias_source(),True),
                ('cold_sha256_alias_packer',packer_source(),False)]
    for name,source,literal_operands in profiles:
        doc=document(source,name,literal_operands=literal_operands)
        raw=render_assembly(doc).encode()
        if name=='cold_sha256_nonalias' and sha256(raw).hexdigest()!='3c46f59b647de5998f71e995c0496b110bf9138a50f6ade926f445a1345d4ce0':
            raise ValueError('retained proof SHA assembly differs')
        (ROOT/'examples/hia_bootstrap'/(name+'.hepta')).write_bytes(raw)
        print(name,len(raw),len(doc['functions']),sum(len(f['blocks'])for f in doc['functions']),sum(len(b['ops'])for f in doc['functions']for b in f['blocks']))
if __name__=='__main__':main()
