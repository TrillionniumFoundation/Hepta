"""Test-only foreign-buffer verifier observations in a fresh owned process."""
from __future__ import annotations
import ctypes,hashlib,json,os,resource,sys,stat
from pathlib import Path

def digest(raw):return hashlib.sha256(raw).hexdigest()
def require(x,m):
    if not x:raise ValueError(m)
def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    # Same original private crash boundary: Linux piped crash collectors must
    # not receive this private fixture even if a malformed-wire bug traps.
    process_libc=ctypes.CDLL(None,use_errno=True)
    process_libc.prctl.argtypes=[ctypes.c_int,*([ctypes.c_ulong]*4)];process_libc.prctl.restype=ctypes.c_int
    require(process_libc.prctl(4,0,0,0,0)==0 and process_libc.prctl(3,0,0,0,0)==0,"disable private process dumps")
    resource.setrlimit(resource.RLIMIT_CPU,(10,10))
    resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_STACK,(8<<20,8<<20))
    resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
    request=Path(sys.argv[1]);require(request.resolve(strict=True)==request,"explicit private request path")
    def identity(path):
        require(path.parent==request.parent and path.resolve(strict=True)==path,"private ordinary fixture path required")
        st=path.lstat();require(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"ordinary single-link fixture file")
        return st.st_dev,st.st_ino,st.st_size,st.st_mode,st.st_mtime_ns,st.st_ctime_ns
    request_identity=identity(request);request_raw=request.read_bytes();v=json.loads(request_raw)
    require(set(v)=={"schema","artifact","sha256","backend","cases"} and v["schema"]=="hepta.audit.private-owned-checker-native-request.v1","closed private request")
    artifact=Path(v["artifact"]);artifact_identity=identity(artifact);raw=artifact.read_bytes()
    require(digest(raw)==v["sha256"] and 0<len(raw)<1<<20,"exact private artifact pin")
    require(v["backend"]=="Direct","only actual private Direct checker fixture is currently qualified")
    lib=ctypes.CDLL(str(artifact),mode=os.RTLD_LOCAL|os.RTLD_NOW);entry=lib.f0
    entry.argtypes=[ctypes.c_void_p,ctypes.c_uint64]*3;entry.restype=ctypes.c_uint64
    forbidden=[n for n in sys.modules if n=="hepta" or n.startswith("hepta.")]
    require(not forbidden,"native child imports no compiler modules")
    rows=[]
    for case in v["cases"]:
        require(set(case)=={"id","packet_file","packet_sha256","expected_status","workspace_bytes","initial_fill"},"closed case")
        packet_file=Path(case["packet_file"]);packet_identity=identity(packet_file);sraw=packet_file.read_bytes();require(digest(sraw)==case["packet_sha256"],"exact packet bytes")
        size=case["workspace_bytes"];fill=case["initial_fill"]
        require(0<=len(sraw)<=1<<20 and 0<=size<=1<<20 and 0<=fill<=255,"original borrowed extents")
        s=ctypes.create_string_buffer(b"\xa7"*16+sraw+b"\x7a"*16);o=ctypes.create_string_buffer(b"\xa7"*16+b"\xa5"*8+b"\x7a"*16)
        w=ctypes.create_string_buffer(b"\xa7"*16+bytes([fill])*size+b"\x7a"*16)
        before_s=s.raw;before_o=o.raw;before_w=w.raw
        result=entry(ctypes.addressof(s)+16,len(sraw),ctypes.addressof(o)+16,8,ctypes.addressof(w)+16,size)
        require(s.raw==before_s and o.raw==before_o and w.raw[:16]==before_w[:16] and w.raw[-17:]==before_w[-17:],"private source/output/guard preservation")
        require(result>>32==0 and result==case["expected_status"],"native checker full return differs: "+case["id"]+" actual "+str(result))
        require(identity(packet_file)==packet_identity and packet_file.read_bytes()==sraw,"original private packet changed")
        rows.append({"id":case["id"],"native_full_rax":result,"packet_sha256":case["packet_sha256"],"source_output_guards_unchanged":True,
            "scratch_sha256":digest(w.raw[16:16+size])})
    require(identity(artifact)==artifact_identity and artifact.read_bytes()==raw and identity(request)==request_identity and request.read_bytes()==request_raw,"native object or request changed during observation")
    print(json.dumps({"status":"ALL_NATIVE_CHECKER_CASES_OBSERVED","backend":v["backend"],"artifact_sha256":v["sha256"],"rows":rows,"compiler_modules_loaded":forbidden},sort_keys=True))
if __name__=="__main__":main()
