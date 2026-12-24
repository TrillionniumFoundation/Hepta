"""Independent actual Mach-O object/dylib structure and branch26 rows."""
import struct

def need(value,msg):
    if not value:raise ValueError(msg)

class MachO:
    """Independent direct object/dylib structural Mach-O decoder."""
    def __init__(self,raw,kind):
        self.raw=raw
        magic,cpu,subtype,filetype,ncmd,cmdbytes,flags,res=struct.unpack_from("<8I",raw)
        need((magic,cpu,subtype,filetype)==(0xfeedfacf,0x0100000c,0,kind),"exact ARM64_ALL Mach-O kind")
        need(32+cmdbytes<=len(raw),"load command extent")
        self.commands={};self.sections={};self.ordinal=[]
        pos=32;self.segments=[]
        for _ in range(ncmd):
            cmd,size=struct.unpack_from("<II",raw,pos)
            need(size>=8 and pos+size<=32+cmdbytes,"bounded command")
            body=raw[pos:pos+size];self.commands.setdefault(cmd,[]).append(body)
            if cmd==0x19:
                v=struct.unpack_from("<II16sQQQQiiII",body)
                name=v[2].rstrip(b"\0").decode();vm,vm_len,off,file_len,maxprot,prot,nsects=v[3:10]
                need(size==72+80*nsects and off+file_len<=len(raw),"bounded segment")
                self.segments.append((name,vm,vm_len,off,file_len,maxprot,prot))
                for j in range(nsects):
                    r=struct.unpack_from("<16s16sQQIIIIIIII",body,72+80*j)
                    sect,seg=(x.rstrip(b"\0").decode() for x in r[:2]);key=(seg,sect)
                    need(key not in self.sections,"unique section")
                    self.sections[key]=r;self.ordinal.append(key)
            pos+=size
        need(pos==32+cmdbytes,"complete load commands")
        build=self.single(0x32);platform,minimum=struct.unpack_from("<II",build,8)
        need((platform,minimum)==(1,13<<16),"actual macOS minimum target")
        sym=self.single(2);symoff,num,stroff,strsize=struct.unpack_from("<4I",sym,8)
        need(symoff+16*num<=len(raw) and stroff+strsize<=len(raw),"bounded symbol table")
        strings=raw[stroff:stroff+strsize]
        self.symbols=[]
        for off,n_type,sect,desc,value in struct.iter_unpack("<IBBHQ",raw[symoff:symoff+16*num]):
            need(off<len(strings),"symbol string index")
            name=strings[off:strings.index(0,off)].decode("ascii")
            self.symbols.append((name,n_type,sect,desc,value))
        self.defs={n:(value,bool(t&1)) for n,t,sect,desc,value in self.symbols if
                   (t&0x0e)==0x0e and sect and self.ordinal[sect-1]==("__TEXT","__text")}
    def single(self,cmd):
        need(cmd in self.commands and len(self.commands[cmd])==1,"one exact load command")
        return self.commands[cmd][0]
    def data(self,key):
        s=self.sections[key];size,offset=s[3:5]
        need(offset+size<=len(self.raw),"bounded section bytes")
        return self.raw[offset:offset+size]
    def virtual(self,addr,n):
        found=[s for s in self.sections.values() if s[2]<=addr and addr+n<=s[2]+s[3]
               and s[4] and s[4]+s[3]<=len(self.raw)]
        need(len(found)==1,"unique file-backed virtual range")
        s=found[0];start=s[4]+addr-s[2]
        return self.raw[start:start+n]


def object_rows(raw):
    m=MachO(raw,1);sect=m.sections[("__TEXT","__text")]
    text=m.data(("__TEXT","__text"));need(sect[2]==0 and len(text)%4==0,"actual text section")
    defs=sorted((v,n,global_) for n,(v,global_) in m.defs.items())
    need(len(defs)==203 and defs[0][0]==0,"all exact contiguous object definitions")
    functions={}
    for i,(value,name,global_) in enumerate(defs):
        stop=defs[i+1][0] if i+1<len(defs) else len(text)
        need(name.startswith("_") and value%4==stop%4==0 and value<stop,"whole object function span")
        functions[name[1:]]=(value,stop-value,int(global_))
    rel_at,nrel=sect[6:8];need(rel_at+8*nrel<=len(raw),"bounded branch relocation area")
    calls={}
    for offset,info in struct.iter_unpack("<II",raw[rel_at:rel_at+8*nrel]):
        index=info&0xffffff
        need(info>>24==0x2d and index<len(m.symbols),"external PC-relative branch26 relocation")
        name=m.symbols[index][0]
        need(name.startswith("_") and offset%4==0 and offset+4<=len(text) and offset not in calls
             and text[offset:offset+4]==b"\0\0\0\x94","actual branch26 placeholder")
        calls[offset]=name[1:]
    return text,functions,calls
