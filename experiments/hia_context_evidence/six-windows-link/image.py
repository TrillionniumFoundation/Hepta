"""Restricted static binding for the two fixed AMD64 PE32+ images."""
from hashlib import sha256
import struct

PROVIDER = "4e9acd8f0a51b4f004b4936263b953201d672d344f6cb1e07d55fc555b88dba0"
CONSUMER = "4e6cd3c835af3c56dafc92e30e37af95c9f660e2c8bb5cdde0a26738e837ba38"
CLIENT_OBJ = "6be98eac248db13ec5c6b9916d11345deb7fbdd2d7eaea2964614a92c824a7c9"
IMPLIB = "1ab90e175dbd2c3113ce8b14a0965548c6b2d003ceec41ce0f4da98c18566a2d"


def sha(data):
    return sha256(data).hexdigest()


def need(ok, name):
    if not ok:
        raise ValueError(name)


def client_object(raw):
    """Identify the only caller-side text relocation and its undefined symbol."""
    need((len(raw), sha(raw)) == (676, CLIENT_OBJ), "compiler output")
    need(struct.unpack_from("<HHIIIHH",raw) == (0x8664,6,0,351,17,0,0), "caller COFF")
    need(struct.unpack_from("<8sIIIIIIHHI", raw, 20) ==
         (b".text\0\0\0",0,0,16,260,276,0,1,0,0x60500020), "caller text")
    need(struct.unpack_from("<IIH", raw, 276) == (6,14,4), "REL32 call")
    need(struct.unpack_from("<IIIhHBB", raw, 351+14*18) == (0,4,0,0,0,2,0)
         and raw[351+17*18:] == b"\x13\0\0\0__imp_weighted\0", "import symbol")
    need(raw[264:270] == b"\xff\x15" + bytes(4), "import placeholder")
    return raw[260:276]


def inspect(raw, client):
    """Bind every section, directory and required export in this closed pair."""
    count = 3 if client else 2
    base = 0x190000000 if client else 0x180000000
    header = 1024 if client else 512
    extent = (count + 1) * 4096
    extsize = 70 if client else 72
    symbol = "invoke" if client else "weighted"
    dll = "consumer.dll" if client else "weighted.dll"
    need(len(raw) == header+count*512 and raw[:2] == b"MZ", "file extent")
    pe, = struct.unpack_from("<I", raw, 60)
    need(pe == 120 and struct.unpack_from("<4sHHIIIHH",raw,pe) ==
         (b"PE\0\0",0x8664,count,0,0,0,240,0x2022), "DLL machine")
    op = pe+24
    need(struct.unpack_from("<HBB5IQII", raw, op) ==
         (0x20b,14,0,512,512*(count-1),0,0,4096,base,4096,512), "entry or layout")
    need(struct.unpack_from("<IIIHH", raw, op+56) == (extent,header,0,2,0x160)
         and struct.unpack_from("<II", raw, op+104) == (0,16), "mapping contract")
    dirs = [(0,0)]*16
    dirs[0] = (8192, extsize)
    if client:
        dirs[1],dirs[3],dirs[12] = (0x2048,40),(0x3000,12),(0x2080,16)
    need(list(struct.iter_unpack("<II", raw[op+112:op+240])) == dirs, "unexpected directory")
    data = bytearray(extent)
    data[:header] = raw[:header]
    segments = [(".text",16 if client else 23,0x60000020),(".rdata",180 if client else 72,0x40000040)]
    if client:
        segments.append((".pdata",12,0x40000040))
    for i, (name, size, flags) in enumerate(segments):
        v, off = (i+1)*4096, header+i*512
        need(struct.unpack_from("<8sIIIIIIHHI",raw,op+240+40*i) ==
             (name.encode().ljust(8,b"\0"),size,v,512,off,0,0,0,0,flags), "section boundaries or permissions")
        data[v:v+size] = raw[off:off+size]
        need(raw[off+size:off+512] == bytes([0 if i else 0xcc])*(512-size), "padding")
    names = struct.unpack_from("<IIHH7I",data,dirs[0][0])
    need(names == (0,0,0,0,0x2028,1,1,1,0x2035,0x2039,0x203d), "export extent")
    name, first, _, _, eat, npt, ordinal_table = names[4:]
    index, = struct.unpack_from("<H",data,ordinal_table)
    ptr, = struct.unpack_from("<I",data,npt)
    need(data[name:eat] == dll.encode()+b"\0" and ptr == 0x203f
         and data[ptr:8192+extsize] == symbol.encode()+b"\0" and index == 0, "export name or ordinal")
    rva, = struct.unpack_from("<I",data,eat+4*index)
    need(rva == 4096 and not dirs[0][0] <= rva < sum(dirs[0]), "forwarded or wrong export")
    text = bytes(data[rva:rva+segments[0][1]])
    row = dict(file_sha256=sha(raw), file_bytes=len(raw), base=base, image_bytes=extent,
               dll=dll, entry_rva=0, export=symbol, export_ordinal=first+index, export_rva=rva,
               text_bytes=len(text), text_sha256=sha(text), imports=[],
               sections={n:("RX" if n == ".text" else "R") for n,_,_ in segments})
    if client:
        table = dirs[1][0]
        descriptor = struct.unpack_from("<5I",data,table)
        need(descriptor == (0x2070,0,0,0x209c,0x2080)
             and not any(data[table+20:table+40]), "import descriptor")
        ilt, _, _, library, iat = descriptor
        need(data[library:library+13] == b"weighted.dll\0" and dirs[12][0] == iat, "import DLL")
        thunk, end = struct.unpack_from("<QQ",data,ilt)
        need(struct.unpack_from("<QQ",data,iat) == (thunk,end) == (0x2090,0)
             and data[thunk:thunk+11] == b"\0\0weighted\0", "import name or IAT")
        begin, finish, info = struct.unpack_from("<III",data,dirs[3][0])
        need((begin,finish,info) == (rva,rva+len(text),0x20ac), "runtime function range")
        version, prologue, count_slots, frame, code_offset, action, pad = struct.unpack_from(
            "<6BH",data,info)
        need((version,prologue,count_slots,frame,code_offset,action & 15,pad) == (1,4,1,0,4,2,0),
             "unwind opcode")
        reserve = ((action >> 4)+1)*8  # UWOP_ALLOC_SMALL
        need(reserve == text[3] == text[14] == 40, "unwind allocation")
        need(text[4:6] == b"\xff\x15" and rva + 10 + struct.unpack_from("<i",text,6)[0] == iat,
             "IAT displacement")
        row.update(imports=["weighted.dll!weighted"], iat_rva=iat, stack_allocation=reserve,
                   unwind=dict(prologue=prologue, code="UWOP_ALLOC_SMALL", info_rva=info))
    need(sha(raw) == (CONSUMER if client else PROVIDER), "file digest")
    return row, text
