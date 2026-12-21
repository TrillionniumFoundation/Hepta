"""Compatibility limited to the recovered controller source authors.

Original packer arithmetic:
a0d6c384250da3d19dccc235c46e303cb98a553d.
The current Core author/verifier remains unchanged. Only the explicit one-call
receipt adapter template is admitted here, not unrelated historic profiles.
"""
from __future__ import annotations
import ast
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_elf_linker import SOURCE as LINK_SOURCE
from tools.generate_hia_sha256 import source_program as hash_source
MAGIC=int.from_bytes(b'HIAFLT01','little')
WIRE_BYTES=8<<20
OUTPUT_BYTES=8<<20
WORKSPACE_BYTES=16<<20

def source_program(*, wire_bytes=WIRE_BYTES, output_bytes=OUTPUT_BYTES, workspace_bytes=WORKSPACE_BYTES,
                   magic=MAGIC, formatter=False, object_files=False, worker_request=False,
                   image_template=None, private_entry=False, separate_sections=False, pack_limit=1 << 20):
    if image_template is None or formatter or object_files or worker_request or private_entry or separate_sections:
        raise ValueError('recovered controller packing requires one explicit adapter image')
    prefix, calls = image_template
    if len(calls) != 1:
        raise ValueError('the recovered receipt adapter requires exactly one HIA call')
    if private_entry and (formatter or len(calls) != 2):
        raise ValueError('private entry packing needs a single image with two calls')
    if separate_sections and (not image_template or len(calls) < 2 or formatter or private_entry):
        raise ValueError('section packing needs a separate image for each admitted call')
    header = 8 + 8 * len(calls) if separate_sections else 24 if formatter or private_entry else 16
    minimum = header + len(calls)
    text=f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < {minimum} or length(s) > {pack_limit}:
        return 4294967295
    if uint(s, 0, 8) != {magic}:
        return 4294967295
    image = uint(s, 8, 8)
'''
    section_starts = []
    if separate_sections:
        text += f'    payload = length(s) - {header}\n'
        text += '    if image == 0 or image >= payload:\n        return 4294967295\n'
        section_start = 'image'
        for index in range(1, len(calls)):
            section_starts.append(section_start)
            extent = f'section_{index}'
            text += f'    {extent} = uint(s, {8 + 8 * index}, 8)\n'
            if index == len(calls) - 1:
                text += f'    if {extent} != payload - ({section_start}):\n'
            else:
                text += f'    if {extent} == 0 or {extent} >= payload - ({section_start}):\n'
            text += '        return 4294967295\n'
            section_start += f' + {extent}'
    elif formatter:
        text += '''    format_image = uint(s, 16, 8)
    if image == 0 or image >= length(s) - 24 or format_image != length(s) - 24 - image:
        return 4294967295
'''
    elif private_entry:
        text += '''    entry = uint(s, 16, 8)
    if image != length(s) - 24 or entry == 0 or entry >= image:
        return 4294967295
'''
    else:
        text += '''    if image != length(s) - 16:
        return 4294967295
'''
    payload = 'payload' if separate_sections else 'length(s) - 24' if formatter else 'image'
    text += f'''    size = {len(prefix)} + ({payload})
    if size > {pack_limit} or length(o) < size:
        return 4294967294
'''
    for at in range(0,len(prefix),8):
        chunk=prefix[at:at+8];text+=f'    write(o, {at}, {int.from_bytes(chunk,"little")}, {len(chunk)})\n'
    text+=f'''    write(o, 96, size, 8)
    write(o, 104, size, 8)
    write(o, {calls[0]}, {len(prefix)-calls[0]-4}, 4)
'''
    if separate_sections:
        for at, section_start in zip(calls[1:], section_starts, strict=True):
            text += f'    write(o, {at}, {len(prefix)-at-4} + {section_start}, 4)\n'
    elif formatter:
        text+=f'    write(o, {calls[1]}, {len(prefix)-calls[1]-4} + image, 4)\n'
    elif private_entry:
        text+=f'    write(o, {calls[1]}, {len(prefix)-calls[1]-4} + entry, 4)\n'
    text+=f'''    copy_bytes(s, o, {header}, {len(prefix)}, {payload})
    return size
'''
    # Exact ordinary Core helper bodies, never a host-side payload copier.
    text+=LINK_SOURCE[LINK_SOURCE.index('\ndef uint('):]
    return text

def document(*, wire_bytes=WIRE_BYTES, output_bytes=OUTPUT_BYTES, workspace_bytes=WORKSPACE_BYTES, magic=MAGIC,
             module='native_filter_packer', formatter=False, object_files=False, worker_request=False,
             image_template=None, private_entry=False, separate_sections=False):
    nodes=ast.parse(source_program(wire_bytes=wire_bytes, output_bytes=output_bytes,
                                   workspace_bytes=workspace_bytes,
                                   magic=magic,formatter=formatter,object_files=object_files,
                                   worker_request=worker_request, image_template=image_template,
                                   private_entry=private_entry, separate_sections=separate_sections)).body
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    sigs={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    fns=[]
    for n in nodes:
        b=Builder(n,names,sigs,total_scalar_functions(nodes));b.statements(n.body)
        fns.append({'name':names[n.name],'params':[b.param(p) for p in b.params],'returns':[b.returns],
                    'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    return compact_authoring_cfg({'schema':'hepta.hia.program.v8','module':module,'functions':fns})

def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError('authoring dependency changed: ' + old[:100])
    return source.replace(old, new)

def renamed(source, prefix, *, scratch=0):
    """Prefix symbols and relocate private numeric scratch without aliasing."""
    tree = ast.parse(source)
    names = {node.name for node in tree.body}

    class Transform(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            self.generic_visit(node)
            node.name = prefix + node.name
            return node

        def visit_Call(self, node):
            self.generic_visit(node)
            if isinstance(node.func, ast.Name):
                if node.func.id in names:
                    node.func.id = prefix + node.func.id
                elif (scratch and node.func.id in ('byte', 'store', 'word_load', 'word_store')
                      and isinstance(node.args[0], ast.Name) and node.args[0].id == 'w'):
                    base = ast.parse(f'length(w) - {scratch}', mode='eval').body
                    node.args[1] = ast.BinOp(base, ast.Add(), node.args[1])
            return node

    return ast.unparse(ast.fix_missing_locations(Transform().visit(tree))) + '\n'

def _hash_source():
    source = hash_source()
    source = replace_once(source, 'def sha256(s:readbuf, o:mutbuf, w:mutbuf) -> u32:',
                          'def sha256(s:mutbuf, w:mutbuf, n:u64) -> u32:')
    source = replace_once(source, ' or length(o) < 32', '')
    source = source.replace('length(s)', 'n')
    source = replace_once(source, 'padded_byte(s, block + i * 4 + j, padded)', 'padded_byte(s, block + i * 4 + j, padded, n)')
    source = replace_once(source, 'def padded_byte(s:readbuf, index:u64, total:u64)', 'def padded_byte(s:mutbuf, index:u64, total:u64, n:u64)')
    return replace_once(source, 'store(o, i * 4 + j,', 'store(w, 1088 + i * 4 + j,')

def worker_hash_program():
    # SHA state and schedule occupy full little-endian cells within the final
    # 4096 bytes. The Worker admits that whole area before hashing; its v9
    # helpers are separate from the byte helpers reused by the pager and Journal.
    source = _hash_source()
    source = source[:source.index('\ndef get(w:mutbuf, index:u64)')]
    source += """
def get(w:mutbuf, index:u64) -> u64:
    return word_load(w, index)

def put(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value)
    return 0
"""
    return renamed(source, 'hash_', scratch=4096)

class WorkerRequestBuilder(Builder):
    def expr(self, node):
        # This exact optional v9 word-load operation was in the old parent Builder.
        if isinstance(node, ast.Call) and node.func.id == 'word_load':
            buffer, index = (self.expr(argument) for argument in node.args)
            return self.op('buffer.load.u64.le', [buffer, self.cast(index, 'usize')], 'u64')
        if isinstance(node, ast.Call) and node.func.id == 'word_store':
            buffer, index, value = (self.expr(argument) for argument in node.args)
            return self.op('buffer.store.u64.le', [buffer, self.cast(index, 'usize'), value])
        return super().expr(node)
