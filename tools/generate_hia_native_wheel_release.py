"""Author a HIA-only wheel-profile release transition.

The owner authenticates the original complete release, its original `hia`
member and the independently source-qualified wheel dispatcher. It preserves
every other member byte and emits the complete new HIAREL envelope. The old
sealed release is not modified. Source, output and work views must not overlap.
ELF signature checks are transport checks, not compiler/source qualification.
"""
from pathlib import Path
import argparse, ast
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document
from tools.generate_hia_native_wheel_archive import source_program as archive_source

ROOT = Path(__file__).resolve().parents[1]
WORK_BYTES = 256 << 10
RELEASE_LIMIT = 256 << 20
DISPATCH_LIMIT = 4 << 20

POLICY = '''
def release(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) < 262144:
        return 4294967294
    if length(s) < 328 or length(s) > 272629888:
        return 4294967295
    if word_load(s,0) != REQUEST_MAGIC or word_load(s,8) > 1:
        return 4294967295
    plen = word_load(s,16)
    newsize = word_load(s,24)
    if plen < 24 or plen > 268435456 or newsize < 176 or newsize > 4194304:
        return 4294967295
    if plen + newsize != length(s) - 128:
        return 4294967295
    magic = word_load(s,128)
    count = word_load(s,136)
    if (magic != PACKAGE_MAGIC and magic != EXTENDED_MAGIC) or word_load(s,144) != 0:
        return 4294967295
    if count == 0 or count > 384:
        return 4294967295
    if (magic == EXTENDED_MAGIC) != (count > 256 or plen > 134217728):
        return 4294967295
    if elf_signature(s,128+plen,newsize) == 0:
        return 4294967295
    at = 152
    end = 128 + plen
    index = 0
    word_store(w,4096,0)
    word_store(w,4104,0)
    word_store(w,4112,0)
    while index < count:
        if at > end or end - at < 24:
            return 4294967295
        head = at
        n = word_load(s,at)
        mode = word_load(s,at+8)
        size = word_load(s,at+16)
        at = at + 24
        if n == 0 or n > 127 or n > end - at:
            return 4294967295
        if mode != 256 and mode != 320:
            return 4294967295
        if name_ok(s,at,n) == 0:
            return 4294967295
        data = at + n
        if size > end - data:
            return 4294967295
        if mode == 320 and elf_signature(s,data,size) == 0:
            return 4294967295
        if n == 3 and byte(s,at) == 104 and byte(s,at+1) == 105 and byte(s,at+2) == 97:
            if word_load(w,4096) != 0 or mode != 320 or size < 176:
                return 4294967295
            word_store(w,4096,head)
            word_store(w,4104,data)
            word_store(w,4112,size)
        row = 8192 + index * 96
        word_store(w,row,at)
        word_store(w,row+8,n)
        word_store(w,row+16,data)
        word_store(w,row+24,size)
        word_store(w,row+32,mode)
        at = data + size
        index = index + 1
    if at != end or word_load(w,4096) == 0:
        return 4294967295
    sort(s,w,count)
    index = 1
    while index < count:
        if compare_names(s,w,index-1,index) == 0:
            return 4294967295
        index = index + 1
    hia_head = word_load(w,4096)
    hia_data = word_load(w,4104)
    hia_size = word_load(w,4112)
    total = plen - hia_size + newsize
    if total > 268435456:
        return 4294967295
    sha_read(s,128,plen,w)
    if digest_equal(s,32,w) == 0:
        return 4294967293
    sha_read(s,hia_data,hia_size,w)
    if digest_equal(s,64,w) == 0:
        return 4294967293
    sha_read(s,end,newsize,w)
    if digest_equal(s,96,w) == 0:
        return 4294967293
    if word_load(s,8) == 0:
        if length(o) < 32:
            return 4294967294
        word_store(o,0,REPLY_MAGIC)
        word_store(o,8,total)
        word_store(o,16,count)
        word_store(o,24,hia_size)
        return 32
    if length(o) < total:
        return 4294967294
    copy_read(s,128,o,0,hia_data-128)
    word_store(o,hia_head-128+16,newsize)
    copy_read(s,end,o,hia_data-128,newsize)
    copy_read(s,hia_data+hia_size,o,hia_data-128+newsize,end-hia_data-hia_size)
    if count > 256 or total > 134217728:
        word_store(o,0,EXTENDED_MAGIC)
    else:
        word_store(o,0,PACKAGE_MAGIC)
    return total

def elf_signature(s:readbuf,at:u64,size:u64) -> u64:
    if size < 7:
        return 0
    if byte(s,at) != 127 or byte(s,at+1) != 69 or byte(s,at+2) != 76 or byte(s,at+3) != 70:
        return 0
    if byte(s,at+4) != 2 or byte(s,at+5) != 1 or byte(s,at+6) != 1:
        return 0
    return 1

def digest_equal(s:readbuf,at:u64,w:mutbuf) -> u64:
    i = 0
    while i < 32:
        if byte(s,at+i) != byte(w,1280+i):
            return 0
        i = i + 1
    return 1
'''


def source_program():
    wanted = {'name_ok', 'compare_names', 'swap', 'sift', 'sort', 'sha_read',
              'sha_init', 'sha_compress', 'copy_read'}
    helpers = [node for node in ast.parse(archive_source()).body
               if isinstance(node, ast.FunctionDef) and node.name in wanted]
    assert {node.name for node in helpers} == wanted
    source = POLICY + '\n' + '\n\n'.join(ast.unparse(node) for node in helpers) + '\n'
    constants = {name: int.from_bytes(value, 'little') for name, value in {
        'REQUEST_MAGIC': b'HIANDP01', 'REPLY_MAGIC': b'HIANDR01',
        'PACKAGE_MAGIC': b'HIAREL01', 'EXTENDED_MAGIC': b'HIAREL02'}.items()}
    class Constants(ast.NodeTransformer):
        def visit_Name(self, node):
            if node.id in constants:
                return ast.copy_location(ast.Constant(constants[node.id]), node)
            return node
    return ast.unparse(ast.fix_missing_locations(Constants().visit(ast.parse(source)))) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'examples/hia_bootstrap/native_wheel_release.hepta')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    doc = document(source_program(), 'native_wheel_release')
    assert max(len(block['params']) for function in doc['functions'] for block in function['blocks']) <= 16
    raw = render_assembly(doc).encode()
    if args.check:
        assert args.output.read_bytes() == raw
    else:
        args.output.write_bytes(raw)
    print(args.output, len(raw), len(doc['functions']), flush=True)
