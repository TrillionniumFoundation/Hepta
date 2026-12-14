"""Author the bounded native HIASET01 directory collection packer.

The HIA policy sorts the complete admitted inventory, plans original-format
volumes, captures exact immutable files, hashes every member and volume, and
checks each file again before exposing any collection byte. Linux assembly
performs only the specified descriptor/stat/read/write operations.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_system_jobctl_request import document
from tools import generate_hia_release_collection as collection
from tools import generate_hia_release_install as legacy

ROOT = Path(__file__).resolve().parents[1]
POLICY = r'''
def policy(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) != 262144:
        return 16
    phase = word_load(w,0)
    if phase == 0:
        return arguments(s,o,w)
    if length(o) != SET_LIMIT:
        return 16
    if phase == 1:
        if directory(w) == 0:
            return 10
        i = 0
        while i < 144:
            word_store(w,256+i,word_load(w,416+i))
            i = i+8
        return 0
    if phase == 8:
        return entries(s,w,0)
    if phase == 9:
        count = word_load(w,24)
        if count == 0 or count > MEMBER_LIMIT:
            return 16
        i = 1
        while i < count:
            j = i
            moving = 1
            while j > 0 and moving == 1:
                a = 8192+(j-1)*256
                b = 8192+j*256
                if ordered(w,a,b) == 1:
                    moving = 0
                else:
                    k = 0
                    while k < 256:
                        av = word_load(w,a+k)
                        bv = word_load(w,b+k)
                        word_store(w,a+k,bv)
                        word_store(w,b+k,av)
                        k = k+8
                    j = j-1
            i = i+1
        word_store(w,32,0)
        word_store(w,136,0)
        return 0
    if phase == 2:
        index = word_load(w,32)
        if index >= word_load(w,24) or index >= MEMBER_LIMIT:
            return 16
        row = 8192+index*256
        n = word_load(w,row+128)
        i = 0
        while i < n:
            store(w,2048+i,byte(w,row+i))
            i = i+1
        store(w,2048+n,0)
        word_store(w,40,word_load(w,row+200))
        word_store(w,48,word_load(w,row+144))
        return 0
    if phase == 3 or phase == 4:
        return file_stat(w,phase)
    if phase == 5:
        index = word_load(w,32)
        if index >= word_load(w,24) or index >= MEMBER_LIMIT:
            return 16
        if word_load(w,136) == 1:
            row = 8192+index*256
            at = word_load(w,144)
            n = word_load(w,row+128)
            if at > word_load(w,120) or word_load(w,120)-at < 72+n:
                return 16
            sha_output(o,word_load(w,row+200),word_load(w,row+144),w)
            i = 0
            while i < 32:
                value = word_load(w,131072+1280+i)
                word_store(w,row+224+i,value)
                word_store(o,at+40+i,value)
                i = i+8
            word_store(w,144,at+72+n)
        word_store(w,32,index+1)
        return 0
    if phase == 10:
        return layout(o,w)
    if phase == 15:
        if word_load(w,144) != word_load(w,120):
            return 16
        word_store(w,32,0)
        word_store(w,136,2)
        return 0
    if phase == 16:
        return compare_bytes(s,o,w)
    if phase == 12:
        word_store(w,112,0)
        i = 0
        while i < word_load(w,24):
            word_store(w,110592+i*8,0)
            i = i+1
        return 0
    if phase == 13:
        return entries(s,w,1)
    if phase == 14:
        if word_load(w,112) != word_load(w,24):
            return 11
        return 0
    if phase == 6:
        if stable_directory(w) == 0:
            return 10
        index = 0
        while index < word_load(w,128):
            row = 4096+index*64
            sha_output(o,word_load(w,row),word_load(w,row+8),w)
            i = 0
            while i < 32:
                word_store(o,64+index*64+32+i,word_load(w,131072+1280+i))
                i = i+8
            index = index+1
        return 0
    if phase == 7:
        i = 0
        while i < 32:
            value = byte(w,768+i)
            store(w,1536+i*2,hex(value >> 4))
            store(w,1537+i*2,hex(value & 15))
            i = i+1
        store(w,1600,10)
        return 0
    return 16

def arguments(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    n = length(s)
    if n == 0 or n > 4095 or length(o) < 8192:
        return 16
    word_store(w,24,0)
    word_store(w,32,0)
    word_store(w,88,n)
    word_store(w,104,0)
    word_store(w,3104,0)
    if n >= 3 and word_load_prefix(s,0,3) == 3826790:
        if n < 4 or n > 13 or byte(s,3) == 48:
            return 16
        descriptor = 0
        i = 3
        while i < n:
            v = byte(s,i)
            if v < 48 or v > 57:
                return 16
            descriptor = descriptor*10+v-48
            if descriptor > 2147483647:
                return 16
            i = i+1
        if descriptor < 3:
            return 16
        word_store(w,3104,descriptor)
        store(o,0,0)
        return 0
    if byte(s,0) != 47:
        return 16
    store(o,0,0)
    i = 1
    begin = 1
    while i < n:
        v = byte(s,i)
        if v == 0:
            return 16
        if v == 47:
            if component(s,begin,i-begin) == 0:
                return 16
            store(o,i,0)
            begin = i+1
        else:
            store(o,i,v)
        i = i+1
    if n > 1 and component(s,begin,n-begin) == 0:
        return 16
    store(o,n,0)
    return 0

def component(s:readbuf,at:u64,n:u64) -> u64:
    if n == 0 or n > 255:
        return 0
    if n == 1 and byte(s,at) == 46:
        return 0
    if n == 2 and byte(s,at) == 46 and byte(s,at+1) == 46:
        return 0
    return 1

def word_load_prefix(s:readbuf,at:u64,n:u64) -> u64:
    value = 0
    i = 0
    while i < n:
        value = value | byte(s,at+i) << (i*8)
        i = i+1
    return value

def directory(w:mutbuf) -> u64:
    if word_load(w,440) & 61440 != 16384:
        return 0
    if word_load(w,444) & 4294967295 != word_load(w,64) or word_load(w,440) & 18 != 0:
        return 0
    return 1

def stable_directory(w:mutbuf) -> u64:
    if directory(w) == 0:
        return 0
    if word_load(w,416) != word_load(w,256) or word_load(w,424) != word_load(w,264):
        return 0
    if word_load(w,504) != word_load(w,344) or word_load(w,512) != word_load(w,352):
        return 0
    if word_load(w,520) != word_load(w,360) or word_load(w,528) != word_load(w,368):
        return 0
    return 1

def entries(s:readbuf,w:mutbuf,verify:u64) -> u32:
    if length(s) != word_load(w,96) or length(s) > 65536:
        return 16
    at = 0
    while at < length(s):
        if length(s)-at < 20:
            return 16
        extent = byte(s,at+16) | byte(s,at+17) << 8
        if extent < 20 or extent > length(s)-at:
            return 16
        n = 0
        while n < extent-19 and byte(s,at+19+n) != 0:
            n = n+1
        if n == 0 or n == extent-19:
            return 16
        special = 0
        if n == 1 and byte(s,at+19) == 46:
            special = 1
        if n == 2 and byte(s,at+19) == 46 and byte(s,at+20) == 46:
            special = 1
        if special == 0:
            if n > 127 or (byte(s,at+18) != 0 and byte(s,at+18) != 8):
                return 10
            i = 0
            while i < n:
                ch = byte(s,at+19+i)
                if alnum(ch) == 0:
                    if i == 0 or (ch != 46 and ch != 45 and ch != 95):
                        return 16
                i = i+1
            found = 0
            index = 0
            while index < word_load(w,24):
                row = 8192+index*256
                if word_load(w,row+128) == n:
                    same = 1
                    i = 0
                    while i < n:
                        if byte(w,row+i) != byte(s,at+19+i):
                            same = 0
                        i = i+1
                    if same == 1:
                        if verify == 0:
                            return 16
                        if word_load(w,110592+index*8) != 0 or word_load(s,at) != word_load(w,row+160):
                            return 12
                        word_store(w,110592+index*8,1)
                        word_store(w,112,word_load(w,112)+1)
                        found = 1
                index = index+1
            if verify == 1 and found == 0:
                return 11
            if verify == 0:
                count = word_load(w,24)
                if count >= MEMBER_LIMIT:
                    return 17
                row = 8192+count*256
                i = 0
                while i < n:
                    store(w,row+i,byte(s,at+19+i))
                    i = i+1
                store(w,row+n,0)
                word_store(w,row+128,n)
                word_store(w,24,count+1)
                word_store(w,104,word_load(w,104)+n)
        at = at+extent
    return 0

def ordered(w:mutbuf,a:u64,b:u64) -> u64:
    an = word_load(w,a+128)
    bn = word_load(w,b+128)
    i = 0
    while i < an and i < bn:
        av = byte(w,a+i)
        bv = byte(w,b+i)
        if av < bv:
            return 1
        if av > bv:
            return 0
        i = i+1
    if an < bn:
        return 1
    return 0

def alnum(ch:u64) -> u64:
    if ch >= 48 and ch <= 57 or ch >= 65 and ch <= 90 or ch >= 97 and ch <= 122:
        return 1
    return 0

def file_stat(w:mutbuf,phase:u64) -> u32:
    index = word_load(w,32)
    if index >= word_load(w,24) or index >= MEMBER_LIMIT:
        return 16
    row = 8192+index*256
    mode = word_load(w,440) & 4294967295
    if mode != 33024 and mode != 33088:
        return 10
    if word_load(w,444) & 4294967295 != word_load(w,64) or word_load(w,432) != 1:
        return 10
    size = word_load(w,464)
    n = word_load(w,row+128)
    if size > 268435456-48-n:
        return 17
    if word_load(w,136) == 0 and phase == 3:
        word_store(w,row+136,mode-32768)
        word_store(w,row+144,size)
        word_store(w,row+152,word_load(w,416))
        word_store(w,row+160,word_load(w,424))
        word_store(w,row+168,word_load(w,504))
        word_store(w,row+176,word_load(w,512))
        word_store(w,row+184,word_load(w,520))
        word_store(w,row+192,word_load(w,528))
        return 0
    if size != word_load(w,row+144) or mode != 32768+word_load(w,row+136):
        return 11
    if word_load(w,416) != word_load(w,row+152) or word_load(w,424) != word_load(w,row+160):
        return 12
    if word_load(w,504) != word_load(w,row+168) or word_load(w,512) != word_load(w,row+176):
        return 12
    if word_load(w,520) != word_load(w,row+184) or word_load(w,528) != word_load(w,row+192):
        return 12
    if phase == 4 and word_load(w,136) != 0 and word_load(w,72) != size:
        return 11
    return 0

def layout(o:mutbuf,w:mutbuf) -> u32:
    count = word_load(w,24)
    if count == 0 or count > MEMBER_LIMIT:
        return 16
    volume = 0
    first = 0
    size = 24
    payload = 0
    index = 0
    while index < count:
        row = 8192+index*256
        n = word_load(w,row+128)
        data = word_load(w,row+144)
        extent = 24+n+data
        if extent > 268435456-24:
            return 17
        if index-first >= VOLUME_MEMBERS or extent > 268435456-size:
            vrow = 4096+volume*64
            word_store(w,vrow+8,size)
            word_store(w,vrow+16,first)
            word_store(w,vrow+24,index-first)
            volume = volume+1
            if volume >= 4:
                return 17
            first = index
            size = 24
        word_store(w,row+208,volume)
        word_store(w,row+216,size+24+n)
        size = size+extent
        payload = payload+data
        index = index+1
    vrow = 4096+volume*64
    word_store(w,vrow+8,size)
    word_store(w,vrow+16,first)
    word_store(w,vrow+24,count-first)
    volumes = volume+1
    manifest = 64+volumes*64+count*72+word_load(w,104)
    if manifest > 131072:
        return 17
    at = manifest
    index = 0
    while index < volumes:
        vrow = 4096+index*64
        word_store(w,vrow,at)
        vsize = word_load(w,vrow+8)
        if at > SET_LIMIT or vsize > SET_LIMIT-at:
            return 17
        at = at+vsize
        index = index+1
    if length(o) < at:
        return 17
    word_store(w,56,at)
    word_store(w,120,manifest)
    word_store(w,128,volumes)
    word_store(w,144,64+volumes*64)
    word_store(o,0,SET_MAGIC)
    word_store(o,8,1)
    word_store(o,16,volumes)
    word_store(o,24,count)
    word_store(o,32,manifest)
    word_store(o,40,at)
    word_store(o,48,payload)
    word_store(o,56,0)
    index = 0
    while index < volumes:
        vrow = 4096+index*64
        start = word_load(w,vrow)
        size = word_load(w,vrow+8)
        members = word_load(w,vrow+24)
        word_store(o,64+index*64,start)
        word_store(o,72+index*64,size)
        word_store(o,80+index*64,word_load(w,vrow+16))
        word_store(o,88+index*64,members)
        magic = LEGACY_MAGIC
        if size > 134217728 or members > 256:
            magic = EXTENDED_MAGIC
        word_store(o,start,magic)
        word_store(o,start+8,members)
        word_store(o,start+16,0)
        index = index+1
    manifest_at = 64+volumes*64
    index = 0
    while index < count:
        row = 8192+index*256
        n = word_load(w,row+128)
        mode = word_load(w,row+136)
        size = word_load(w,row+144)
        volume = word_load(w,row+208)
        relative = word_load(w,row+216)
        absolute = word_load(w,4096+volume*64)+relative
        word_store(w,row+200,absolute)
        word_store(o,manifest_at,n)
        word_store(o,manifest_at+8,mode)
        word_store(o,manifest_at+16,size)
        word_store(o,manifest_at+24,volume)
        word_store(o,manifest_at+32,relative)
        header = absolute-n-24
        word_store(o,header,n)
        word_store(o,header+8,mode)
        word_store(o,header+16,size)
        i = 0
        while i < n:
            ch = byte(w,row+i)
            store(o,manifest_at+72+i,ch)
            store(o,header+24+i,ch)
            i = i+1
        manifest_at = manifest_at+72+n
        index = index+1
    if manifest_at != manifest:
        return 16
    word_store(w,32,0)
    word_store(w,136,1)
    return 0

def compare_bytes(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    offset = word_load(w,72)
    start = word_load(w,40)
    extent = word_load(w,48)
    size = length(s)
    if size != word_load(w,96) or offset > extent or size > extent-offset:
        return 11
    if start > length(o) or extent > length(o)-start:
        return 16
    i = 0
    while size-i >= 8:
        if word_load(s,i) != word_load(o,start+offset+i):
            return 11
        i = i+8
    while i < size:
        if byte(s,i) != byte(o,start+offset+i):
            return 11
        i = i+1
    return 0

def hex(v:u64) -> u64:
    if v < 10:
        return v+48
    return v+87
'''

def source_program():
    helpers = ast.parse(collection.SHA_HELPERS)
    class Helpers(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name == "sha_read":
                node.name = "sha_output"
                node.args.args[0].arg = "o"
                node.args.args[0].annotation.id = "mutbuf"
            return self.generic_visit(node)
        def visit_Name(self, node):
            if node.id == "s":
                node.id = "o"
            return node
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id in ("byte","store","word_load","word_store"):
                if isinstance(node.args[0], ast.Name) and node.args[0].id == "w":
                    node.args[1] = ast.BinOp(ast.Constant(131072), ast.Add(), node.args[1])
            return node
    helpers = ast.fix_missing_locations(Helpers().visit(helpers))
    values = {"SET_LIMIT":collection.CONSTANTS["SET_LIMIT"],
              "MEMBER_LIMIT":collection.CONSTANTS["MEMBER_LIMIT"],
              "VOLUME_MEMBERS":collection.CONSTANTS["VOLUME_MEMBERS"],
              "SET_MAGIC":int.from_bytes(b"HIASET01","little"),
              "LEGACY_MAGIC":int.from_bytes(b"HIAREL01","little"),
              "EXTENDED_MAGIC":int.from_bytes(b"HIAREL02","little")}
    class Values(ast.NodeTransformer):
        def visit_Name(self,node):
            if node.id in values:
                return ast.copy_location(ast.Constant(values[node.id]),node)
            return node
    tree = ast.parse(POLICY)
    tree = ast.fix_missing_locations(Values().visit(tree))
    tree.body += helpers.body
    return ast.unparse(tree)+"\n"

def adapter_source():
    raw = (legacy.ROOT/"tools/hia_release_directory_syscalls.S").read_text()
    substitutions = {
        ".equ WIRE,256<<20":f".equ WIRE,{collection.CONSTANTS['SET_LIMIT']}",
        ".equ PATHBUF,WIRE+69632":".equ PATHBUF,WIRE+266240",
        ".equ SHAIN,WIRE+77824":".equ SHAIN,WIRE+274432",
        ".equ SHAOUT,WIRE+143368":".equ SHAOUT,WIRE+339976",
        ".equ SHAWORK,WIRE+147456":".equ SHAWORK,WIRE+344064",
        ".equ MAPSIZE,WIRE+155648":".equ MAPSIZE,WIRE+352256",
        "mov r9d,65536":"mov r9d,262144",
        " gate 3\n xor r14d,r14d":" gate 3\n cmp QWORD PTR [rbp+WORK+136],0\n je stat_only\n xor r14d,r14d",
        " mov rdi,r13\n mov rsi,[rbp+WORK+40]\n add rsi,rbp\n add rsi,r14\n xor eax,eax":
        """ mov rdi,r13
 cmp QWORD PTR [rbp+WORK+136],2
 je verify_read_buffer
 mov rsi,[rbp+WORK+40]
 add rsi,rbp
 add rsi,r14
 jmp read_buffer_ready
verify_read_buffer:
 lea rsi,[rbp+SHAIN]
read_buffer_ready:
 xor eax,eax""",
        " jz readdone\n add r14,rax":
        """ jz readdone
 mov [rbp+WORK+96],rax
 cmp QWORD PTR [rbp+WORK+136],2
 jne captured_chunk
 mov [rbp+WORK+72],r14
 gate 16
captured_chunk:
 mov rax,[rbp+WORK+96]
 add r14,rax""",
        " mov [rbp+WORK+72],r14\n statfd r13":" mov [rbp+WORK+72],r14\nstat_only:\n statfd r13",
        " jb nextfile\n statfd r12\n gate 6":
        """ jb nextfile
 cmp QWORD PTR [rbp+WORK+136],0
 je plan_capture
 cmp QWORD PTR [rbp+WORK+136],1
 je start_verify
 jmp final_inventory
plan_capture:
 gate 10
 jmp nextfile
start_verify:
 gate 15
 jmp nextfile
final_inventory:
 gate 12
 mov rdi,r12
 xor esi,esi
 xor edx,edx
 mov eax,8
 retry final_directory_seek
 test rax,rax
 js io_exit
final_entries_next:
 mov rdi,r12
 lea rsi,[rbp+SHAIN]
 mov edx,65536
 mov eax,217
 retry final_directory_read
 test rax,rax
 js io_exit
 jz final_entries_done
 cmp rax,65536
 ja io_exit
 mov [rbp+WORK+96],rax
 gate 13
 jmp final_entries_next
final_entries_done:
 gate 14
 statfd r12
 gate 6""",
        " cmp QWORD PTR [rbp+WORK],8\n jne policy_source_done":
        """ cmp QWORD PTR [rbp+WORK],8
 je policy_source_buffer
 cmp QWORD PTR [rbp+WORK],13
 je policy_source_buffer
 cmp QWORD PTR [rbp+WORK],16
 jne policy_source_done
policy_source_buffer:""",
    }
    for old,new in substitutions.items():
        if old not in raw:
            raise ValueError("legacy directory syscall contract changed: "+old)
        raw = raw.replace(old,new)
    raw = raw.replace("No per-file expected digest in this general format. Whole admitted wire\n  * is still hashed once below; phase5 only advances captured extent.",
                      "HIA phase5 binds each captured member digest; its third pass also\n  * re-reads all bytes and stable file identities before final publication.")
    return raw

def outputs():
    adapter_path = ROOT/"tools/hia_release_collection_directory_syscalls.S"
    if adapter_path.read_text() != adapter_source():
        raise ValueError("collection directory adapter differs before source generation")
    return {
      "examples/hia_bootstrap/release_collection_directory_policy.hepta":
        render_assembly(document(source_program(),"release_collection_directory_policy")),
      "examples/hia_bootstrap/release_collection_directory_packer.hepta":
        render_assembly(document(legacy.packer_source(str(adapter_path)),"release_collection_directory_packer")),
    }

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--check",action="store_true");args=parser.parse_args()
    adapter=adapter_source();path=ROOT/"tools/hia_release_collection_directory_syscalls.S"
    if args.check:
        if path.read_text()!=adapter:raise SystemExit("collection directory adapter differs")
    else:path.write_text(adapter)
    for relative,raw in outputs().items():
        path=ROOT/relative
        if args.check:
            if path.read_text()!=raw:raise SystemExit("collection directory HIA source differs: "+relative)
        else:path.write_text(raw)
        print(relative,len(raw.encode()),sha256(raw.encode()).hexdigest(),flush=True)

if __name__=="__main__":main()
