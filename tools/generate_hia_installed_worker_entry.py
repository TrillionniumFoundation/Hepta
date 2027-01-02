"""Author the installed MCP-compatible Worker argument admission and ELF packer.

This source component does not construct a complete Worker installation. Its
bound launcher, capsule and installation identities must be supplied by the
separate cold-qualified Worker producer.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import render_assembly
from tools.build_hia_agent_batch_commit import adapter_layout
from tools.generate_hia_artifact_publication import document
from tools.hia_native_adapter_binding import bind_adapter, elf_header
from tools.generate_hia_elf_linker import SOURCE as LINK_SOURCE

SOURCE = 'examples/hia_bootstrap/installed_worker_entry.hepta'
PACKER = 'examples/hia_bootstrap/installed_worker_entry_packer.hepta'
ADAPTER = 'tools/hia_installed_worker_entry.S'
MAGIC = int.from_bytes(b'HIAWEP01', 'little')
CONFIG_MAGIC = int.from_bytes(b'HIAWEC01', 'little')
# The six-argument entry takes argv and the bound configuration in separate
# borrowed buffers. Only the caller-selected state root passes to the Worker.
# Identity admission accepts the manifest flag before or after the same bound
# helper options. The latter is the hosted Worker's controller argv order.
# Request admission also accepts helpers, state, stdin, then the bound identity
# and artifact-root vector. Both orders compare the same immutable values.
POLICY = '''
def admit(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o) == 16:
        return anchor_selector(s,o)
    if length(o) == 24:
        return anchor_metadata(s)
    if length(w) < 104 or length(s) < 10 or length(o) != 8:
        return 0
    if get(w,0) != CONFIG_MAGIC or get(w,8) != length(w):
        return 0
    slot = 16
    stop = 104
    while slot < 104:
        p = get(w,slot)
        if p != stop or p > length(w) or length(w)-p < 8:
            return 0
        n = get(w,p)
        if n > length(w)-p-8:
            return 0
        stop = p+8+n
        slot = slot+8
    if stop != length(w):
        return 0
    end = read_word(s,length(s)-8)
    if end >= length(s)-8 or byte(s,length(s)-9) != 0:
        return 0
    p = 0
    if match(s,w,0,72):
        p = get(w,get(w,72))
    if suffix(s,w,p,96,end) or bound_suffix(s,w,p,88,end) or bound_suffix_last(s,w,p,88,end):
        return 2
    if controller_request(s,o,w,p,end):
        return 1
    if match(s,w,p,80) == False:
        return 0
    root = p+get(w,get(w,80))
    after = state_root_end(s,root,end)
    if after == 0 or bound_suffix(s,w,after,64,end) == False:
        return 0
    put(o,0,root)
    return 1

def state_root_end(s:readbuf,p:u64,end:u64) -> u64:
    if p+1 >= end or byte(s,p) != 47 or byte(s,p+1) == 0:
        return 0
    root = p
    part = p+1
    p = p+1
    while p < end and p-root < 4096:
        c = byte(s,p)
        if c == 0 or c == 47:
            n = p-part
            if n == 0 or (n == 1 and byte(s,part) == 46) or (n == 2 and byte(s,part) == 46 and byte(s,part+1) == 46):
                return 0
            if c == 0:
                return p+1
            part = p+1
        p = p+1
    return 0

def suffix(s:readbuf,w:mutbuf,p:u64,slot:u64,end:u64) -> bool:
    return p <= end and get(w,get(w,slot)) == end-p and match(s,w,p,slot)

def bound_suffix(s:readbuf,w:mutbuf,p:u64,slot:u64,end:u64) -> bool:
    q = get(w,slot)
    z = get(w,q)
    if z < 8 or p > end:
        return False
    before = get(w,q+8)
    profile = length(s)-8-end
    if before > z-8 or z-8+profile != end-p:
        return False
    q = q+16
    i = 0
    while i < before:
        if byte(s,p+i) != byte(w,q+i):
            return False
        i = i+1
    p = p+before
    q = q+before
    i = 0
    while i < profile:
        if byte(s,p+i) != byte(s,end+i):
            return False
        i = i+1
    p = p+profile
    i = 0
    while i < z-8-before:
        if byte(s,p+i) != byte(w,q+i):
            return False
        i = i+1
    return True


def bound_suffix_last(s:readbuf,w:mutbuf,p:u64,slot:u64,end:u64) -> bool:
    q = get(w,slot)
    z = get(w,q)
    if z < 8 or p > end:
        return False
    before = get(w,q+8)
    profile = length(s)-8-end
    if before > z-8 or z-8+profile != end-p:
        return False
    q = q+16
    first = 0
    while first < before and byte(w,q+first) != 0:
        first = first+1
    if first == before:
        return False
    first = first+1
    i = first
    while i < before:
        if byte(s,p+i-first) != byte(w,q+i):
            return False
        i = i+1
    p = p+before-first
    i = 0
    while i < profile:
        if byte(s,p+i) != byte(s,end+i):
            return False
        i = i+1
    p = p+profile
    i = 0
    while i < z-8-before:
        if byte(s,p+i) != byte(w,q+before+i):
            return False
        i = i+1
    p = p+z-8-before
    i = 0
    while i < first:
        if byte(s,p+i) != byte(w,q+i):
            return False
        i = i+1
    return True


def controller_request(s:readbuf,o:mutbuf,w:mutbuf,p:u64,end:u64) -> bool:
    q = get(w,88)
    z = get(w,q)
    if z < 8:
        return False
    before = get(w,q+8)
    if before > z-8:
        return False
    q = q+16
    first = 0
    while first < before and byte(w,q+first) != 0:
        first = first+1
    if first == before:
        return False
    first = first+1
    helpers = before-first
    after = z-8-before
    if helpers == 0 or match_span(s,w,p,q+first,helpers,end) == False:
        return False
    p = p+helpers
    profile = length(s)-8-end
    if p > end or profile > end-p:
        return False
    i = 0
    while i < profile:
        if byte(s,p+i) != byte(s,end+i):
            return False
        i = i+1
    p = p+profile
    if match_span(s,w,p,q+before,after,end) == False:
        return False
    p = p+after
    state = get(w,80)
    size = get(w,state)
    if match_span(s,w,p,state+8,size,end) == False:
        return False
    root = p+size
    p = state_root_end(s,root,end)
    if p == 0:
        return False
    q = get(w,64)
    z = get(w,q)
    if z < 8:
        return False
    before = get(w,q+8)
    if before > z-8 or before < helpers or z-8-before < after:
        return False
    q = q+16
    request = z-8-before-after
    if match_span(s,w,p,q+before+after,request,end) == False:
        return False
    p = p+request
    pins = before-helpers
    if pins != end-p or match_span(s,w,p,q,pins,end) == False:
        return False
    put(o,0,root)
    return True

def match_span(s:readbuf,w:mutbuf,p:u64,q:u64,size:u64,end:u64) -> bool:
    if p > end or size > end-p or q > length(w) or size > length(w)-q:
        return False
    i = 0
    while i < size:
        if byte(s,p+i) != byte(w,q+i):
            return False
        i = i+1
    return True

def match(s:readbuf,w:mutbuf,p:u64,slot:u64) -> bool:
    q = get(w,slot)
    n = get(w,q)
    if p > length(s) or n > length(s)-p:
        return False
    i = 0
    while i < n:
        if byte(s,p+i) != byte(w,q+8+i):
            return False
        i = i+1
    return True
'''

POLICY += '\ndef anchor_selector(s:readbuf,o:mutbuf) -> u32:\n    if length(s) > 65536:\n        return 0\n    at = 0\n    index = 0\n    selected = 0\n    descriptor = 0\n    while at < length(s):\n        first = at\n        while at < length(s) and byte(s,at) != 0:\n            at = at+1\n        if at == length(s):\n            return 0\n        if anchor_prefix(s,first,at-first):\n            if selected != 0:\n                return 0\n            number = first+30\n            if number == at or at-number > 10:\n                return 0\n            while number < at:\n                digit = byte(s,number)\n                if digit < 48 or digit > 57:\n                    return 0\n                descriptor = descriptor*10+digit-48\n                if descriptor > 2147483647:\n                    return 0\n                number = number+1\n            if descriptor < 3:\n                return 0\n            selected = index+1\n        at = at+1\n        index = index+1\n    put(o,0,descriptor)\n    put(o,8,selected)\n    return 1\n\ndef anchor_metadata(s:readbuf) -> u32:\n    if length(s) != 168:\n        return 0\n    mode = read_word(s,24) & 4294967295\n    owner = read_word(s,28) & 4294967295\n    if mode & 61440 != 32768 or mode & 18 != 0 or read_word(s,16) != 1:\n        return 0\n    if owner != 0 and owner != read_word(s,144):\n        return 0\n    size = read_word(s,48)\n    if size < 104 or size > 1048576 or size != read_word(s,152) or read_word(s,160) & 3 != 0:\n        return 0\n    return 1\n\ndef anchor_prefix(s:readbuf,at:u64,size:u64) -> bool:\n    if size < 30:\n        return False\n    if byte(s,at+0) != 72:\n        return False\n    if byte(s,at+1) != 69:\n        return False\n    if byte(s,at+2) != 80:\n        return False\n    if byte(s,at+3) != 84:\n        return False\n    if byte(s,at+4) != 65:\n        return False\n    if byte(s,at+5) != 95:\n        return False\n    if byte(s,at+6) != 82:\n        return False\n    if byte(s,at+7) != 85:\n        return False\n    if byte(s,at+8) != 78:\n        return False\n    if byte(s,at+9) != 84:\n        return False\n    if byte(s,at+10) != 73:\n        return False\n    if byte(s,at+11) != 77:\n        return False\n    if byte(s,at+12) != 69:\n        return False\n    if byte(s,at+13) != 95:\n        return False\n    if byte(s,at+14) != 87:\n        return False\n    if byte(s,at+15) != 79:\n        return False\n    if byte(s,at+16) != 82:\n        return False\n    if byte(s,at+17) != 75:\n        return False\n    if byte(s,at+18) != 69:\n        return False\n    if byte(s,at+19) != 82:\n        return False\n    if byte(s,at+20) != 95:\n        return False\n    if byte(s,at+21) != 69:\n        return False\n    if byte(s,at+22) != 78:\n        return False\n    if byte(s,at+23) != 84:\n        return False\n    if byte(s,at+24) != 82:\n        return False\n    if byte(s,at+25) != 89:\n        return False\n    if byte(s,at+26) != 95:\n        return False\n    if byte(s,at+27) != 70:\n        return False\n    if byte(s,at+28) != 68:\n        return False\n    if byte(s,at+29) != 61:\n        return False\n    return True\n'

# These three ordinary HIA helpers are the exact closed ce8 entry dependency.
# They preserve low-to-high reads/stores, including partial writes before traps.
ENTRY_HELPERS = "def get(w:mutbuf, index:u64) -> u64:\n    value = 0\n    count = 0\n    while count < 8:\n        value = value | (byte(w, index + count) << (count * 8))\n        count = count + 1\n    return value\n\ndef put(w:mutbuf, index:u64, value:u64) -> u64:\n    count = 0\n    while count < 8:\n        store(w, index + count, value >> (count * 8))\n        count = count + 1\n    return value\n\ndef read_word(s:readbuf, index:u64) -> u64:\n    value = 0\n    count = 0\n    while count < 8:\n        value = value | (byte(s, index + count) << (count * 8))\n        count = count + 1\n    return value\n"


def source_document():
    source = POLICY.replace('CONFIG_MAGIC', str(CONFIG_MAGIC))
    return document(source + '\n' + ENTRY_HELPERS, 'installed_worker_entry')


def packer_source(*, magic, image_template, pack_limit):
    """The original HIAWEP01 three-call specialization; no generic filter route."""
    prefix, calls = image_template
    if magic != MAGIC or pack_limit != 1 << 20 or len(calls) != 3:
        raise ValueError('installed Worker packer requires its closed three-call contract')
    text = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 19 or length(s) > {pack_limit}:
        return 4294967295
    if uint(s, 0, 8) != {magic}:
        return 4294967295
    image = uint(s, 8, 8)
    if image != length(s) - 16:
        return 4294967295
    size = {len(prefix)} + (image)
    if size > {pack_limit} or length(o) < size:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        chunk = prefix[at:at+8]
        text += f'    write(o, {at}, {int.from_bytes(chunk, "little")}, {len(chunk)})\n'
    text += f'''    write(o, 96, size, 8)
    write(o, 104, size, 8)
    write(o, {calls[0]}, {len(prefix)-calls[0]-4}, 4)
    copy_bytes(s, o, 16, {len(prefix)}, image)
    return size
'''
    return text + LINK_SOURCE[LINK_SOURCE.index('\ndef uint('):]

def packer_document():
    raw = Path(ADAPTER).read_bytes()
    with TemporaryDirectory(prefix='hia-worker-entry-') as directory:
        adapter, loc, _ = adapter_layout(Path(directory), ADAPTER, raw, {'entry':'worker_entry_call_hole','anchor':'worker_entry_anchor_hole','metadata':'worker_entry_anchor_metadata_hole'})
    prefix = elf_header()
    holes = tuple(loc[key] for key in ('entry','anchor','metadata'))
    policy = entry_packer_source(prefix + adapter, tuple(len(prefix) + hole for hole in holes))
    return bind_adapter(document(policy, 'installed_worker_entry_packer'), raw, adapter, holes)

def entry_packer_source(prefix, holes):
    """Author only this entry's three calls to one policy image.

    The native program writes the ELF envelope, all three relocations and the
    payload. The host author supplies the assembled, separately bound adapter;
    it never copies an application body into the produced executable.
    """
    if (type(prefix) is not bytes or not prefix.startswith(elf_header())
            or len(holes) != 3 or len(set(holes)) != 3
            or any(type(hole) is not int or not len(elf_header()) < hole <= len(prefix) - 4
                   or prefix[hole - 1:hole + 4] != b'\xe8\0\0\0\0' for hole in holes)):
        raise ValueError('installed Worker packer requires its three admitted policy calls')
    text = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 19 or length(s) > 1048576:
        return 4294967295
    if uint(s, 0, 8) != {MAGIC}:
        return 4294967295
    image = uint(s, 8, 8)
    if image != length(s) - 16:
        return 4294967295
    size = {len(prefix)} + image
    if size > 1048576 or length(o) < size:
        return 4294967294
'''
    for at in range(0, len(prefix), 8):
        chunk = prefix[at:at + 8]
        text += f'    write(o, {at}, {int.from_bytes(chunk, "little")}, {len(chunk)})\n'
    text += '    write(o, 96, size, 8)\n    write(o, 104, size, 8)\n'
    for hole in holes:
        text += f'    write(o, {hole}, {len(prefix) - hole - 4}, 4)\n'
    text += f'    copy_bytes(s, o, 16, {len(prefix)}, image)\n    return size\n'
    return text + LINK_SOURCE[LINK_SOURCE.index('\ndef uint('):]

if __name__ == '__main__':
    Path(SOURCE).write_text(render_assembly(source_document()))
    Path(PACKER).write_text(render_assembly(packer_document()))
