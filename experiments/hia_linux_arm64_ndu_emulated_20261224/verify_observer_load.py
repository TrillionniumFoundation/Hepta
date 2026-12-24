"""Independent recompiled observer loadable file identity, not full-file equality."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from pathlib import Path
import struct,hashlib,json,sys
sha=lambda b:hashlib.sha256(b).hexdigest()
def elf(raw):
    h=struct.unpack_from("<16sHHIQQQIHHHHHH",raw);_,_,_,_,_,po,so,_,_,pes,pn,ses,sn,ni=h
    ph=[struct.unpack_from("<IIQQQQQQ",raw,po+i*pes) for i in range(pn)]
    sh=[struct.unpack_from("<IIQQQQIIQQ",raw,so+i*ses) for i in range(sn)]
    strings=raw[sh[ni][4]:sh[ni][4]+sh[ni][5]]
    return ph,{strings[s[0]:strings.index(0,s[0])].decode():s for s in sh}
def compare(a,b):
    pa,sa=elf(a);pb,sb=elf(b);assert pa==pb and sa==sb and len(a)==len(b)
    loaded=[]
    for typ,flags,off,va,paddr,fs,ms,align in pa:
        if typ==1:
            assert a[off:off+fs]==b[off:off+fs]
            loaded.append({"offset":off,"bytes":fs,"flags":flags,"sha256":sha(a[off:off+fs])})
    diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y];st=sa[".strtab"]
    assert diff and all(st[4]<=i<st[4]+st[5] for i in diff)
    return {"actual_observer_sha256":sha(a),"reproduced_observer_sha256":sha(b),"differences_bytes":len(diff),
            "differences_only_nonloaded_strtab":True,"all_pt_load_segments_exact":loaded}
if __name__=="__main__":print(json.dumps(compare(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2]).read_bytes()),sort_keys=True))
