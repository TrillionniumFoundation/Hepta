"""Optional link-only check using an operator-specified LLD. No PE loading or execution."""
from hashlib import sha256
from pathlib import Path
import struct
import re
import subprocess
from tempfile import TemporaryDirectory


def inspect(raw, machine, text, symbol):
    def get(fmt, offset):
        return struct.unpack_from("<"+fmt, raw, offset)
    pe, = get("I",60)
    assert raw[:2] == b"MZ"
    magic,cpu,count,stamp,symbols,n,optional,attrs = get("4sHHIIIHH",pe)
    assert (magic,cpu,count,stamp,symbols,n,optional) == (b"PE\0\0",machine,2,0,0,0,240)
    assert attrs & 0x2022 == 0x2022
    off = pe+24
    assert get("H",off)==(0x20b,) and get("I",off+16)==(0,)
    assert get("II",off+32)==(4096,512) and get("I",off+108)==(16,)
    assert not any(raw[off+120:off+240])  # no imports, TLS, unwind table or relocation directory
    export,extent = get("II",off+112)
    size,headers = get("II",off+56)
    assert size==12288 and headers==512 and len(raw)==1536
    image = bytearray(size)
    for i,(name,flags) in enumerate(((b".text",0x60000020),(b".rdata",0x40000040))):
        label,k,va,length,start,rel,lines,nrel,nlines,mask = get("8sIIIIIIHHI",off+240+40*i)
        assert label.rstrip(b"\0")==name and (rel,lines,nrel,nlines,mask)==(0,0,0,0,flags)
        assert (va,length,start)==((i+1)*4096,512,headers+i*512) and 0<k<=length
        image[va:va+k] = raw[start:start+k]
        if i==0:
            assert image[va:va+k]==text
        else:
            assert (va,k)==(export,extent)
    header = struct.unpack_from("<IIHH7I",image,export)
    assert header[:4]==(0,0,0,0) and header[5:8]==(1,1,1)
    dll = header[4]
    eat,names,ords = header[8:]
    def field(addr,fmt):
        assert export+40<=addr<=export+extent-struct.calcsize("<"+fmt)
        return struct.unpack_from("<"+fmt,image,addr)[0]
    def name_at(addr):
        assert export+40<=addr<export+extent
        return image[addr:image.index(0,addr,export+extent)]
    assert field(eat,"I")==4096 and field(ords,"H")==0
    assert name_at(dll)==b"terminal.dll" and name_at(field(names,"I"))==symbol.encode()
    return 4096


def linked(linker, machine, obj, symbol, body):
    path = linker.absolute()
    command = [str(path)] if path.name.startswith("lld-link") else [str(path),"-flavor","link"]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        (work/"terminal.obj").write_bytes(obj)
        def call(*args):
            return subprocess.run(command+list(args),cwd=work,timeout=30,capture_output=True,
                                  env=dict(PATH="/usr/bin:/bin",LC_ALL="C",TMPDIR=temp))
        ver = call("--version")
        assert ver.returncode == 0 and not ver.stderr
        assert re.fullmatch(rb"(?:(?:Ubuntu|Debian) )?LLD [0-9]+(?:\.[0-9]+){1,3}(?: [^\r\n]+)?", ver.stdout.strip())
        def link(target):
            return call("/dll","/noentry","/nodefaultlib","/machine:"+target,"/timestamp:0",
                        "/subsystem:windows","/dynamicbase","/nxcompat","/manifest:no","/threads:1",
                        "/noimplib","/incremental:no","/WX","/export:"+symbol,"/out:terminal.dll","terminal.obj")
        dll = work/"terminal.dll"
        target,other = ("x64","arm64") if machine==0x8664 else ("arm64","x64")
        assert link(other).returncode!=0 and not dll.exists()
        ok = link(target)
        assert ok.returncode==0 and not ok.stderr, ok.stderr
        raw = dll.read_bytes()
        entry = inspect(raw,machine,body,symbol)
        dll.unlink()
        assert link(target).returncode==0 and dll.read_bytes()==raw
        return dict(version=ver.stdout.decode().strip(), sha256=sha256(raw).hexdigest(),
                    dll_bytes=len(raw), no_entry=True, export_rva=entry,
                    opposite_target_rejected=True, linked_twice=True), raw
