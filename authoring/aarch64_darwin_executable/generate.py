"""Author bounded Darwin executable linking and page signatures in HIA."""
from __future__ import annotations
import argparse,ast,copy,hashlib,importlib.util,json,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as retained
from tools.generate_hia_worker_config_json import ConfigBuilder
from tools import generate_hia_sha256 as sha_author
PAGE=16384
CAP=1048576
WIRE_LIMIT=CAP+32
OUTPUT_OFFSET=WIRE_LIMIT+4096
ARENA_OFFSET=OUTPUT_OFFSET+CAP
MAPPING_BYTES=ARENA_OFFSET+CAP
MAGIC=int.from_bytes(b"HMACH1M1","little")
IDENT=b"hia.native.darwin.compact\0"
HASH_OFFSET=(88+len(IDENT)+7)&-8
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def cli_template():
 path=ROOT/"tools/generate_hia_flat_cli_aarch64_compact.py"
 raw=path.read_bytes();tree=ast.parse(raw)
 fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="template")
 original=ast.get_source_segment(raw.decode(),fn);source=original;changes=[]
 def change(before,after):
  nonlocal source
  assert source.count(before)==1,(before[:80],source.count(before))
  source=source.replace(before,after,1);changes.append({"before":before,"after":after,"count":1})
 change("def template():","def darwin_template():")
 doc=ast.get_source_segment(raw.decode(),fn.body[0])
 change(doc,'"""Darwin LC_MAIN byte adapter with original one-MiB buffer bounds."""')
 change('conditions = {"eq": 0, "ne": 1, "hs": 2, "hi": 8, "lt": 11, "le": 13}',
        'conditions = {"eq": 0, "ne": 1, "hs": 2, "lo": 3, "hi": 8, "lt": 11, "le": 13}')
 change('        constant(8, number)\n        word(0xd4000001, "svc #0")',
        '        constant(16, number)\n        word(0xd4001001, "svc #0x80")')
 change('    load(6, 31)\n    compare_constant(6, 1)','    move(6, 0)\n    compare_constant(6, 1)')
 start=source.index("    # The Android dynamic timeout")
 end=source.index("    constant(0, 0)\n    constant(1, MAPPING_BYTES)",start)
 resource_block='''    # Darwin setrlimit/getrlimit: exact limits from the retained Mac observer.
    for resource, value in ((0, 10), (1, 16777216), (8, 32), (4, 0)):
        word(0xd10043ff, "sub sp, sp, #16")
        constant(6, value)
        word(0xf90003e6, "str x6, [sp]")
        word(0xf90007e6, "str x6, [sp, #8]")
        constant(0, resource)
        word(0x910003e1, "mov x1, sp")
        syscall(195)
        branch("io", "hs")
        compare_constant(0, 0)
        branch("io", "ne")
        constant(0, resource)
        word(0x910003e1, "mov x1, sp")
        syscall(194)
        branch("io", "hs")
        compare_constant(0, 0)
        branch("io", "ne")
        load(6, 31)
        compare_constant(6, value)
        branch("io", "ne")
        load(6, 31, 8)
        compare_constant(6, value)
        branch("io", "ne")
        word(0x910043ff, "add sp, sp, #16")
'''
 change(source[start:end],resource_block)
 change('    constant(3, 0x22)','    constant(3, 0x1002)')
 change('    syscall(222)\n    compare_constant(0, (1 << 64) - 4095)\n    branch("io", "hs")',
        '    syscall(197)\n    branch("io", "hs")')
 change('    syscall(63)\n    compare_constant(0, (1 << 64) - 4)\n    branch("read", "eq")',
        '    syscall(3)\n    branch("read_ok", "lo")\n    compare_constant(0, 4)\n    branch("read", "eq")\n    branch("io")\n    label("read_ok")')
 change('    syscall(64)\n    compare_constant(0, (1 << 64) - 4)\n    branch("write", "eq")',
        '    syscall(4)\n    branch("write_ok", "lo")\n    compare_constant(0, 4)\n    branch("write", "eq")\n    branch("io")\n    label("write_ok")')
 change('    syscall(93)','    syscall(1)')
 end=source.index("    header = (")
 change(source[end:],'    assert len(code) % 4 == 0\n    return bytes(code), holes, "\\n".join(assembly) + "\\n"')
 back=source
 for item in reversed(changes):
  assert back.count(item["after"])==1
  back=back.replace(item["after"],item["before"],1)
 assert back==original
 ns={"struct":struct,"WIRE_LIMIT":WIRE_LIMIT,"OUTPUT_OFFSET":OUTPUT_OFFSET,"IMAGE_BYTES":CAP,"ARENA_OFFSET":ARENA_OFFSET,"WORKSPACE_BYTES":CAP,"MAPPING_BYTES":MAPPING_BYTES}
 exec(compile(source,"<complete-inverse-Darwin-CLI-author>","exec"),ns)
 code,holes,assembly=ns["darwin_template"]()
 assert set(holes)=={"image"} and len(code)%4==0
 delta=len(code)-holes["image"];assert delta%4==0 and 0<delta<1<<27
 patched=bytearray(code);struct.pack_into("<I",patched,holes["image"],0x94000000|(delta//4))
 return bytes(patched),assembly,{"retained_source":pin(raw),"original_function":original,"derived_function":source,"changes":changes,"whole_original_function_inverse_exact":True,"holes":holes,"patched_code":pin(patched),"resource_limits":{"cpu_seconds":10,"file_bytes":16777216,"descriptors":32,"core_bytes":0},"darwin_address_limit_claimed":False}

def sha_page_source():
 original_source=sha_author.source_program(word_memory=True,inline_helpers=True)
 original=ast.parse(original_source);transformed=copy.deepcopy(original)
 sha=transformed.body[0];assert sha.name=="sha256"
 old_sha_args=copy.deepcopy(sha.args);old_sha_guard=copy.deepcopy(sha.body[0]);old_sha_return=copy.deepcopy(sha.returns)
 sha.name="hash_page";sha.returns=ast.Name(id="u64",ctx=ast.Load())
 sha.args=ast.parse("def hash_page(o:mutbuf,w:mutbuf,base:u64,count:u64,digest:u64) -> u32:\n    pass\n").body[0].args
 sha.body[0]=ast.parse("if count > 4096 or base > length(o) or count > length(o) - base or digest > length(o) or 32 > length(o) - digest or length(w) < 1088:\n    return 4294967293\n").body[0]
 class Forward(ast.NodeTransformer):
  def visit_Call(self,node):
   node=self.generic_visit(node)
   if isinstance(node.func,ast.Name) and node.func.id=="length" and len(node.args)==1 and isinstance(node.args[0],ast.Name) and node.args[0].id=="s":
    return ast.Name(id="count",ctx=ast.Load())
   if isinstance(node.func,ast.Name) and node.func.id=="padded_byte":
    assert len(node.args)==3 and isinstance(node.args[0],ast.Name) and node.args[0].id=="s"
    node.args=[ast.Name(id=x,ctx=ast.Load()) for x in ("o","base","count")]+node.args[1:]
   if isinstance(node.func,ast.Name) and node.func.id=="store" and isinstance(node.args[0],ast.Name) and node.args[0].id=="o":
    node.args[1]=ast.BinOp(left=ast.Name(id="digest",ctx=ast.Load()),op=ast.Add(),right=node.args[1])
   return node
 sha=Forward().visit(sha);transformed.body[0]=sha
 padded=next(n for n in transformed.body if isinstance(n,ast.FunctionDef) and n.name=="padded_byte")
 old_pad_args=copy.deepcopy(padded.args)
 padded.args=ast.parse("def padded_byte(s:mutbuf,base:u64,count:u64,index:u64,total:u64) -> u64:\n    pass\n").body[0].args
 class PadForward(ast.NodeTransformer):
  def visit_Call(self,node):
   node=self.generic_visit(node)
   if isinstance(node.func,ast.Name) and node.func.id=="length" and len(node.args)==1 and isinstance(node.args[0],ast.Name) and node.args[0].id=="s":
    return ast.Name(id="count",ctx=ast.Load())
   if isinstance(node.func,ast.Name) and node.func.id=="byte" and isinstance(node.args[0],ast.Name) and node.args[0].id=="s":
    node.args[1]=ast.BinOp(left=ast.Name(id="base",ctx=ast.Load()),op=ast.Add(),right=node.args[1])
   return node
 PadForward().visit(padded)
 ast.fix_missing_locations(transformed)
 restored=copy.deepcopy(transformed)
 reverse_sha=restored.body[0];reverse_sha.name="sha256";reverse_sha.args=old_sha_args;reverse_sha.body[0]=old_sha_guard;reverse_sha.returns=old_sha_return
 class Reverse(ast.NodeTransformer):
  def visit_Call(self,node):
   if isinstance(node.func,ast.Name) and node.func.id=="padded_byte":
    assert len(node.args)==5 and [a.id for a in node.args[:3]]==["o","base","count"]
    node.args=[ast.Name(id="s",ctx=ast.Load())]+node.args[3:]
   if isinstance(node.func,ast.Name) and node.func.id=="store" and isinstance(node.args[0],ast.Name) and node.args[0].id=="o":
    index=node.args[1];assert isinstance(index,ast.BinOp) and isinstance(index.left,ast.Name) and index.left.id=="digest" and isinstance(index.op,ast.Add)
    node.args[1]=index.right
   return self.generic_visit(node)
  def visit_Name(self,node):
   if node.id=="count":return ast.Call(func=ast.Name(id="length",ctx=ast.Load()),args=[ast.Name(id="s",ctx=ast.Load())],keywords=[])
   return node
 Reverse().visit(reverse_sha)
 reverse_padded=next(n for n in restored.body if isinstance(n,ast.FunctionDef) and n.name=="padded_byte")
 reverse_padded.args=old_pad_args
 class PadReverse(ast.NodeTransformer):
  def visit_Call(self,node):
   if isinstance(node.func,ast.Name) and node.func.id=="byte" and isinstance(node.args[0],ast.Name) and node.args[0].id=="s":
    index=node.args[1];assert isinstance(index,ast.BinOp) and isinstance(index.left,ast.Name) and index.left.id=="base"
    node.args[1]=index.right
   return self.generic_visit(node)
  def visit_Name(self,node):
   if node.id=="count":return ast.Call(func=ast.Name(id="length",ctx=ast.Load()),args=[ast.Name(id="s",ctx=ast.Load())],keywords=[])
   return node
 PadReverse().visit(reverse_padded)
 ast.fix_missing_locations(restored)
 assert ast.dump(restored,include_attributes=False)==ast.dump(original,include_attributes=False),"complete retained SHA AST inverse"
 source=ast.unparse(transformed)+"\n"
 relation={"retained_author":pin((ROOT/"tools/generate_hia_sha256.py").read_bytes()),"original_complete_source":original_source,"composed_complete_source":source,"complete_original_ast_inverse_exact":True,"rounds_and_schedule_unchanged":True,"private_u32_result_zero_extended_to_u64":True,"scope":"SHA-256 of a checked image page, digest written outside the covered image"}
 return source,relation

def source_program():
 template,assembly,cli_relation=cli_template()
 spec=importlib.util.spec_from_file_location("darwin_reference",Path(__file__).with_name("reference.py"))
 reference=importlib.util.module_from_spec(spec);spec.loader.exec_module(reference)
 oracle,layout=reference.envelope(template+b"\0"*4)
 assert layout["load_commands"]==8 and layout["load_command_bytes"]==448 and HASH_OFFSET==120
 static=bytearray(oracle[:480])
 dynamic=((136,8),(152,8),(216,8),(280,8),(288,8),(296,8),(304,8),(472,4),(476,4))
 for at,size in dynamic:static[at:at+size]=bytes(size)
 source=f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32 or length(s) > {WIRE_LIMIT}:
        return 4294967295
    if read_word(s, 0) != {MAGIC}:
        return 4294967295
    image = read_word(s, 8)
    if image == 0 or image > {CAP} or (image & 3) != 0:
        return 4294967295
    if read_word(s, 16) != 0 or read_word(s, 24) != 3 or length(s) != image + 32:
        return 4294967295
    code_size = image + {len(template)}
    text_size = ({PAGE} + code_size + {PAGE-1}) & {((1<<64)-PAGE)}
    slots = text_size >> 12
    cd_size = {HASH_OFFSET} + slots * 32
    signature_size = 20 + cd_size
    total = text_size + signature_size
    if total > {CAP} or length(o) < total or length(o) > {CAP}:
        return 4294967294
    if length(w) < 1088 or length(w) > {CAP}:
        return 4294967293
    i = 0
    while i < total:
        store(o, i, 0)
        i = i + 1
'''
 for at in range(0,len(static),8):
  value=int.from_bytes(static[at:at+8],"little")
  if value:source+=f"    put_word(o, {at}, {value})\n"
 for at in range(0,len(template),8):
  chunk=template[at:at+8]
  if len(chunk)==8:
   source+=f"    put_word(o, {PAGE+at}, {int.from_bytes(chunk,'little')})\n"
  else:
   for j,value in enumerate(chunk):source+=f"    store(o, {PAGE+at+j}, {value})\n"
 source+=f'''    put_word(o, 136, text_size)
    put_word(o, 152, text_size)
    put_word(o, 216, code_size)
    put_word(o, 280, 4294967296 + text_size)
    put_word(o, 288, (signature_size + {PAGE-1}) & {((1<<64)-PAGE)})
    put_word(o, 296, text_size)
    put_word(o, 304, signature_size)
    put_four(o, 472, text_size)
    put_four(o, 476, signature_size)
    i = 0
    while i < image:
        store(o, {PAGE+len(template)} + i, byte(s, 32 + i))
        i = i + 1
    put_be(o, text_size, 4208856256, 4)
    put_be(o, text_size + 4, signature_size, 4)
    put_be(o, text_size + 8, 1, 4)
    put_be(o, text_size + 16, 20, 4)
    cd = text_size + 20
    put_be(o, cd, 4208856066, 4)
    put_be(o, cd + 4, cd_size, 4)
    put_be(o, cd + 8, 132096, 4)
    put_be(o, cd + 12, 131074, 4)
    put_be(o, cd + 16, {HASH_OFFSET}, 4)
    put_be(o, cd + 20, 88, 4)
    put_be(o, cd + 28, slots, 4)
    put_be(o, cd + 32, text_size, 4)
    put_be(o, cd + 36, {int.from_bytes(bytes((32, 2, 0, 12)), "big")}, 4)
    put_be(o, cd + 72, text_size, 8)
    put_be(o, cd + 80, 1, 8)
'''
 for at in range(0,len(IDENT),8):
  chunk=IDENT[at:at+8]
  if len(chunk)==8:source+=f"    put_word(o, cd + {88+at}, {int.from_bytes(chunk,'little')})\n"
  else:
   for j,value in enumerate(chunk):source+=f"    store(o, cd + {88+at+j}, {value})\n"
 source+=f'''    page = 0
    while page < slots:
        result = hash_page(o, w, page * 4096, 4096, cd + {HASH_OFFSET} + page * 32)
        if result != 32:
            return 4294967293
        page = page + 1
    return total

def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (8 * i))
        i = i + 1
    return value

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0

def put_be(o:mutbuf, at:u64, value:u64, width:u64) -> u64:
    i = 0
    while i < width:
        store(o, at + i, (value >> ((width - 1 - i) * 8)) & 255)
        i = i + 1
    return 0

'''
 sha_source,sha_relation=sha_page_source()
 source+=sha_source
 return source,{"cli":cli_relation,"sha":sha_relation,"header_static":pin(static),"template":pin(template),"assembly":assembly,"reference":pin(Path(__file__).with_name("reference.py").read_bytes()),"word_builder_source":pin((ROOT/"tools/generate_hia_worker_config_json.py").read_bytes()),"dynamic_header_fields":[{"offset":a,"bytes":n} for a,n in dynamic]}
def document(source):
 nodes=ast.parse(source).body
 retained.strip_redundant_store_masks(nodes);retained.fold_authoring_literals(nodes)
 names={n.name:"f"+str(i) for i,n in enumerate(nodes)}
 signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
 total=retained.total_scalar_functions(nodes);functions=[]
 for node in nodes:
  builder=ConfigBuilder(node,names,signatures,total);builder.statements(node.body)
  functions.append({"name":names[node.name],"params":[builder.param(v) for v in builder.params],"returns":[builder.returns],"effects":["read","write","trap"],"entry":"b0","blocks":builder.blocks})
 result={"schema":"hepta.hia.program.v9","module":"darwin_compact_executable","functions":functions}
 return retained.compact_authoring_cfg(retained.fold_single_use_authoring_casts(result))
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--output",type=Path,required=True);parser.add_argument("--report",type=Path,required=True);args=parser.parse_args()
 source,relation=source_program();value=document(source);raw=render_assembly(value).encode()
 counts={"functions":len(value["functions"]),"blocks":sum(len(f["blocks"]) for f in value["functions"]),"operations":sum(len(b["ops"]) for f in value["functions"] for b in f["blocks"])}
 assert counts["functions"]<=128 and counts["blocks"]<=1536 and counts["operations"]<=8192 and len(raw)<=CAP,counts
 report={"schema":"hepta.hia.darwin-native-executable-author.v1","source":pin(raw),"authored_source":source,"counts":counts,"original_profile_limits":{"functions":128,"blocks":1536,"operations":8192,"source_bytes":CAP,"image_bytes":CAP,"workspace_bytes":CAP},"relation":relation,"native_linker_qualified":False,"whole_delivery_qualified":False}
 with args.output.open("xb") as f:f.write(raw)
 with args.report.open("x") as f:f.write(json.dumps(report,indent=2,sort_keys=True)+"\n")
 print(json.dumps({"source":pin(raw),"counts":counts,"report":str(args.report)}),flush=True)
if __name__=="__main__":main()
