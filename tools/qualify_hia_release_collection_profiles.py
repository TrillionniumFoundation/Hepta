"""Observe HIASUB02 boundaries with actual B3 policies and bounded native I/O.

The maximum-I/O fixture is itself a small B3-compiled HIA state machine:
it checks getrlimit(RLIMIT_AS), then streams a sealed stdin FD to stdout.
Python authors fixtures and observes results; it never pumps product bytes.
"""
from __future__ import annotations
from pathlib import Path
from hashlib import sha256
import argparse
import ast
import ctypes as C
import fcntl
import json
import mmap
import os
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
SET_LIMIT=4*268435456+131072
INPUT_LIMIT=SET_LIMIT+65552
AS_LIMIT=2147483648
ENV={"PATH":"","LANG":"C","LC_ALL":"C","TZ":"UTC"}

PROBE=r'''
def advance(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(o) != 128 or length(w) != 131072:
        return 0
    phase = word_load(w,0)
    result = word_load(w,8)
    if phase == 0:
        word_store(w,0,1)
        return call(o,97,9,512,0,0,12)
    if phase == 1:
        if result != 0 or word_load(w,512) != 2147483648 or word_load(w,520) != 2147483648:
            return call(o,60,75,0,0,0,0)
        word_store(w,16,0)
        return send(o,w)
    if phase == 2:
        if result == 18446744073709551612:
            return send(o,w)
        if result == 18446744073709551605:
            word_store(w,0,3)
            word_store(w,600,17179869185)
            return call(o,7,600,1,18446744073709551615,0,3)
        if result == 0 or result > 65536:
            return call(o,60,76,0,0,0,0)
        total = word_load(w,16)+result
        if total > TARGET:
            return call(o,60,77,0,0,0,0)
        word_store(w,16,total)
        if total == TARGET:
            return call(o,60,0,0,0,0,0)
        return send(o,w)
    if phase == 3:
        if result != 18446744073709551612 and result > 6:
            return call(o,60,78,0,0,0,0)
        return send(o,w)
    return call(o,60,79,0,0,0,0)

def send(o:mutbuf,w:mutbuf) -> u32:
    remaining = TARGET-word_load(w,16)
    count = remaining
    if count > 65536:
        count = 65536
    word_store(w,0,2)
    return call(o,40,1,0,0,count,0)

def call(o:mutbuf,number:u64,a:u64,b:u64,c:u64,d:u64,selectors:u64) -> u32:
    word_store(o,0,number)
    word_store(o,8,a)
    word_store(o,16,b)
    word_store(o,24,c)
    word_store(o,32,d)
    word_store(o,40,0)
    word_store(o,48,0)
    word_store(o,56,selectors)
    return 1
'''

WITNESS=r'''
def witness(s:readbuf,o:mutbuf,w:mutbuf) -> u32:
    if length(w) != 131072 or length(o) != 128:
        return 0
    if word_load(w,0) == 0:
        return admit(s,w)
    return file_observation(s,o,w,word_load(w,8),0)
'''

class Native:
    def __init__(self,raw):
        self.memory=mmap.mmap(-1,len(raw),prot=7);self.memory.write(raw)
        self.call=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64)(C.addressof(C.c_char.from_buffer(self.memory)))
    def invoke(self,data,fields=None):
        source=C.create_string_buffer(data)
        output=C.create_string_buffer(128);work=C.create_string_buffer(131072)
        for at,value in (fields or {}).items():struct.pack_into("<Q",work,at,value)
        code=self.call(source,len(data),output,len(output),work,len(work))
        return code,output.raw,work.raw

def request(magic=b"HIASUB02",*,stdout=SET_LIMIT,memory=AS_LIMIT):
    argv=b"native-boundary";env=b"PATH="
    return struct.pack("<8s15Q",magic,2,1,3,4,5,6,7,8,1,1,stdout,16384,1000000000,memory,0)+struct.pack("<Q",len(argv))+argv+b"\0"+struct.pack("<Q",len(env))+env+b"\0"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler",type=Path,required=True)
    parser.add_argument("--artifacts",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--maximum-io",action="store_true")
    args=parser.parse_args();out=args.output;out.mkdir(mode=0o700,exist_ok=False)
    from tools.generate_hia_system_jobctl_request import document
    from hepta.hia_agent_assembly import render_assembly
    from tools import generate_hia_subprocess as legacy
    from tools import generate_hia_release_collection_subprocess as new
    from tools.generate_hia_subprocess import elf_header
    report={"schema":"hepta.hia.release-collection-subprocess-profile-qualification.v1",
            "passed":False,"whole_release_qualified":False,"controls":[],
            "compiler_sha256":sha256(args.compiler.read_bytes()).hexdigest()}
    def save():(out/"qualification.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    def compile_source(label,text):
        raw=render_assembly(document(text,label.replace("-","_"))).encode()
        (out/(label+".hepta")).write_bytes(raw)
        p=subprocess.run([str(args.compiler),"compile"],input=raw,capture_output=True,timeout=30,env=ENV)
        (out/(label+".stderr")).write_bytes(p.stderr)
        assert p.returncode==0,(label,p.returncode,p.stderr)
        (out/(label+".flat")).write_bytes(p.stdout)
        return p.stdout
    try:
        old=Native(compile_source("legacy-profile-witness",WITNESS+legacy.SOURCE))
        current_source,contract=new.source_program()
        current=Native(compile_source("collection-profile-witness",WITNESS+current_source))
        report["profile"]=contract
        def admission(owner,label,wire,accepted):
            code,_,_=owner.invoke(wire);assert bool(code)==accepted,(label,code)
            report["controls"].append({"case":label,"accepted":accepted,"code":code})
        admission(old,"legacy-512MiB-exact",request(b"HIASUB01",stdout=536870912),True)
        admission(old,"legacy-512MiB-plus-one",request(b"HIASUB01",stdout=536870913),False)
        admission(old,"legacy-rejects-new-magic",request(),False)
        admission(current,"new-rejects-old-magic",request(b"HIASUB01"),False)
        admission(current,"new-stdout-maximum",request(),True)
        admission(current,"new-stdout-maximum-plus-one",request(stdout=SET_LIMIT+1),False)
        for limit in (0,AS_LIMIT-1,AS_LIMIT+1,17179869184):
            admission(current,"new-rejects-memory-"+str(limit),request(memory=limit),False)
        admission(current,"new-exact-2GiB-memory",request(memory=AS_LIMIT),True)
        def stat_input(owner,label,wire,index,size,accepted):
            fields={0:1,8:3,400:index,536:0o100400,512:41,520:83,560:size}
            code,plan,_=owner.invoke(wire,fields)
            assert bool(code)==accepted,(label,code)
            if accepted:assert struct.unpack_from("<Q",plan)[0]==72
            report["controls"].append({"case":label,"accepted":accepted,"code":code})
        stat_input(old,"legacy-stdin-512MiB",request(b"HIASUB01"),1,536870912,True)
        stat_input(old,"legacy-stdin-512MiB-plus-one",request(b"HIASUB01"),1,536870913,False)
        for size in (SET_LIMIT,INPUT_LIMIT):
            stat_input(current,"new-stdin-"+str(size),request(),1,size,True)
        stat_input(current,"new-stdin-attest-tail-plus-one",request(),1,INPUT_LIMIT+1,False)
        for owner,label,wire in ((old,"old",request(b"HIASUB01")),(current,"new",request())):
            stat_input(owner,label+"-exec-64MiB",wire,0,67108864,True)
            stat_input(owner,label+"-exec-64MiB-plus-one",wire,0,67108865,False)
            stat_input(owner,label+"-empty-exec",wire,0,0,False)
        save()
        if args.maximum_io:
            adapter=(legacy.ROOT/"tools/hia_subprocess_syscalls.S").read_text()
            start=adapter.index("    mov eax,9\n    xor edi,edi\n    mov esi,STATE_BYTES+4096")
            head=""".intel_syntax noprefix
.text
.global _start, subprocess_policy_call_hole
.equ STATE_BYTES,131072
.equ PLAN_BYTES,128
_start:
    cmp QWORD PTR [rsp],1
    jne invalid
    sub rsp,160
    xor r12d,r12d
    xor r13d,r13d
"""
            probe_adapter=head+adapter[start:]
            asm=out/"stream-probe.S";asm.write_text(probe_adapter)
            obj=out/"stream-probe.o";blob=out/"stream-probe.bin"
            subprocess.run(["/usr/bin/as","--64",str(asm),"-o",str(obj)],check=True,capture_output=True)
            subprocess.run(["/usr/bin/objcopy","-O","binary","-j",".text",str(obj),str(blob)],check=True,capture_output=True)
            symbols={name:int(address,16) for address,_,name in (line.split() for line in subprocess.check_output(["/usr/bin/nm","-n",str(obj)],text=True).splitlines())}
            assert "R_X86_64" not in subprocess.check_output(["/usr/bin/objdump","-r",str(obj)],text=True)
            header=elf_header();prefix=bytearray(header+blob.read_bytes());hole=len(header)+symbols["subprocess_policy_call_hole"]
            code=compile_source("maximum-domain-native-stream-probe",PROBE.replace("TARGET",str(SET_LIMIT)))
            size=len(prefix)+len(code)
            struct.pack_into("<QQ",prefix,96,size,size);struct.pack_into("<I",prefix,hole,len(prefix)-hole-4)
            image=bytes(prefix)+code;(out/"stream-probe.elf").write_bytes(image)
            fds=[]
            def mem(data=b"",size=None,sealed=False,mode=0o600):
                fd=os.memfd_create("hia-collection-profile-gate",os.MFD_ALLOW_SEALING);fds.append(fd);os.fchmod(fd,mode)
                if data:os.write(fd,data)
                if size is not None:os.ftruncate(fd,size)
                if sealed:fcntl.fcntl(fd,fcntl.F_ADD_SEALS,15)
                return fd
            try:
                executable=mem(image,sealed=True,mode=0o500)
                stdin=mem(size=INPUT_LIMIT)
                os.pwrite(stdin,b"START-HIASET01\0",0)
                os.pwrite(stdin,b"END-HIASET01\0",SET_LIMIT-13)
                os.pwrite(stdin,b"ATTEST-TAIL\0",INPUT_LIMIT-12)
                fcntl.fcntl(stdin,fcntl.F_ADD_SEALS,15)
                stdout,stderr,receipt=(mem() for _ in range(3))
                cwd=os.open(out,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);fds.append(cwd)
                deadline=time.monotonic_ns()+180000000000
                packet=struct.pack("<8s15Q",b"HIASUB02",os.getpid(),deadline,executable,stdin,stdout,stderr,cwd,receipt,
                                   1,1,SET_LIMIT,16384,1000000000,AS_LIMIT,0)
                argv=b"hia-native-stream-probe";env=b"PATH="
                packet+=struct.pack("<Q",len(argv))+argv+b"\0"+struct.pack("<Q",len(env))+env+b"\0"
                request_fd=mem(packet,sealed=True)
                runner=args.artifacts/"hia-subprocess-set"
                observations=[];stop=threading.Event()
                child=subprocess.Popen([str(runner)],stdin=request_fd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=ENV,pass_fds=tuple(fds))
                def observe():
                    while not stop.is_set():
                        ids=[child.pid]
                        try:ids+=list(map(int,Path("/proc",str(child.pid),"task",str(child.pid),"children").read_text().split()))
                        except OSError:pass
                        for pid in ids:
                            try:
                                text=Path("/proc",str(pid),"status").read_text()
                                values={line.split(":",1)[0]:line.split(":",1)[1].strip()
                                        for line in text.splitlines() if line.split(":",1)[0] in ("VmPeak","VmSize","VmRSS","VmHWM")}
                                observations.append({"pid":pid,"values":values})
                            except OSError:pass
                        stop.wait(0.05)
                thread=threading.Thread(target=observe);thread.start();started=time.monotonic()
                try:outer_out,outer_err=child.communicate(timeout=190)
                finally:stop.set();thread.join()
                raw=os.pread(receipt,128,0)
                values=struct.unpack("<8sq14Q",raw)
                record={"runner_returncode":child.returncode,"elapsed_seconds":time.monotonic()-started,
                        "stdin_bytes":os.fstat(stdin).st_size,"stdout_bytes":os.fstat(stdout).st_size,
                        "stderr_bytes":os.fstat(stderr).st_size,"native_receipt_magic":values[0].decode(),
                        "native_receipt_fields":list(values[1:]),"outer_stdout":outer_out.hex(),"outer_stderr":outer_err.hex(),
                        "probe_sha256":sha256(image).hexdigest(),"requested_address_space_bytes":AS_LIMIT,
                        "getrlimit_checked_by_native_probe":True,"memory_observations":observations}
                report["maximum_io"]=record;save()
                assert child.returncode==0 and not outer_out and not outer_err,record
                assert values[0]==b"HIASBR02" and values[1]==values[2]==0 and values[12]==values[13]==values[15]==1,record
                assert os.fstat(stdout).st_size==SET_LIMIT and os.fstat(stderr).st_size==0,record
                assert os.pread(stdout,15,0)==b"START-HIASET01\0"
                assert os.pread(stdout,13,SET_LIMIT-13)==b"END-HIASET01\0"
                actual=sha256();expected=sha256();cursor=0
                while cursor<SET_LIMIT:
                    count=min(1048576,SET_LIMIT-cursor)
                    produced=os.pread(stdout,count,cursor);captured=os.pread(stdin,count,cursor)
                    assert produced==captured and len(produced)==count
                    actual.update(produced);expected.update(captured);cursor+=count
                record["output_sha256"]=actual.hexdigest()
                record["complete_stream_matches_sealed_stdin_prefix"]=True
                record["passed"]=True
                print("MAXIMUM_NATIVE_COLLECTION_IO_PASS",SET_LIMIT,INPUT_LIMIT,record["elapsed_seconds"],actual.hexdigest(),flush=True)
            finally:
                for fd in reversed(fds):os.close(fd)
        report["passed"]=True;save()
        print("NATIVE_COLLECTION_PROFILE_GATES_PASS",len(report["controls"]),sha256((out/"qualification.json").read_bytes()).hexdigest(),flush=True)
    except BaseException:
        report["error"]=traceback.format_exc();save();raise

if __name__=="__main__":main()
