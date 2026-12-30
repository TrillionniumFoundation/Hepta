"""Read-only test harness for fixed three-buffer fixtures. Never dispatch a returned request."""
import os
from hashlib import sha256
from struct import pack,pack_into,unpack_from
import resource
import subprocess
import signal
import drive as d
from drive import need,digest,MIB

CANARY=bytes(range(1,65))
G=len(CANARY)
CHUNK=65536


def u32(x):
    return pack('<I',x)


def frame(o,w,packet,spans):
    # Return both buffers, their canaries, the status and an echo of every input byte.
    # Only offsets and lengths enter the observer code. Values remain data in the pipe.
    need(0<o<=96*MIB and 0<w<=224*MIB and o+w<=256*MIB and len(packet)<=192*MIB,'extent')
    a=G
    b=a+o+G
    tail=b+w
    init=[(0,CANARY),(a+o,CANARY),(tail,CANARY)]
    c=tail+G
    init.append((c+len(packet),CANARY))
    last=[0,0,0]
    for side,at,raw in spans:
        need(side in (0,1,2) and last[side]<=at<at+len(raw)<=(o,w,len(packet))[side],'ordered nonoverlapping seeds')
        init.append(((a,b,c)[side]+at,raw))
        last[side]=at+len(raw)
    need(sum(len(raw) for _,raw in init)<=8*MIB and len(init)<=8192,'sparse fixture limit')
    wire=b''.join(raw for _,raw in init)
    status=c+len(packet)+G
    total=status+4+len(wire)
    # The verified filter supplies (wire,n,mapped_output,cap,scratch,scratch_cap).
    # Preserve mapped_output,wire,n. Three pushes keep the SysV call aligned.
    hx=bytes.fromhex
    # Refuse a truncated or extended private seed frame before copying any spans.
    body=bytearray(hx('48 81 fe')+u32(len(wire))+hx('74 06 b8 fe ff ff ff c3'))
    body+=hx('52 57 56 48 89 fe')         # rsi = wire
    for at,raw in init:
        body+=hx('48 8d ba')+u32(at)+hx('b9')+u32(len(raw))+hx('f3 a4')  # scatter declared spans
    body+=hx('48 8d ba')+u32(c)+hx('be')+u32(len(packet)) # read view
    body+=hx('4c 8d 82')+u32(b)+hx('41 b9')+u32(w)  # work view
    body+=hx('48 81 c2')+u32(a)+hx('b9')+u32(o)     # output view
    end=hx('59 5e 5a 89 82')+u32(status)             # save entry EAX
    end+=hx('48 8d ba')+u32(status+4)+hx('f3 a4 b8')+u32(total)+hx('c3')
    body+=hx('e8')+u32(len(end))+end
    return bytes(body),wire,total


def image(driver,adapter,total):
    from tools.generate_hia_native_filter import template
    rs=d.rs
    if driver.elf is None:
        ordinary,driver.body=rs.e.package(driver.pair,d.source(driver.path),
                                          driver.pair['command']==['exec-wide'])
        need(digest(ordinary)==driver.original,'executable provenance')
        driver.elf=ordinary
    # Instantiate the checked template with one expanded region and no secondary scratch.
    legacy,location=template()
    start,hole=template(output_bytes=total,workspace_bytes=0)
    need(len(start)==len(legacy) and hole==location and 0<total<=457*MIB,'template')
    prefix=bytearray(start)
    size=len(prefix)+len(adapter)+len(driver.body)
    pack_into('<QQ',prefix,96,size,size)
    pack_into('<I',prefix,hole,len(prefix)-hole-4)
    expected=bytes(prefix)+adapter+driver.body
    need(expected[hole+4+unpack_from('<I',expected,hole)[0]:]==adapter+driver.body,'entry boundary')
    path=rs.e.SCRATCH/(driver.name+'-'+digest(expected))
    if not path.exists():
        rs.e.private(path,expected)
    rs.pin(path,digest(expected))
    return path,digest(expected)


def restricted(executable,data,expected,total):
    """Compare every output byte in bounded reads without another large allocation."""
    from limits import lib
    address=48*MIB+((total+4095)//4096)*4096
    need(address<=505*MIB and sum(map(len,expected))==total,'comparison shape')
    ctx=lib.seccomp_init(0x80000000)
    need(ctx,'seccomp')
    child=None
    def expired(*_):
        raise TimeoutError('4s native limit')
    previous=signal.signal(signal.SIGALRM,expired)
    try:
        for name in (b'execve',b'read',b'write',b'mmap',b'munmap',b'exit',b'exit_group'):
            num=lib.seccomp_syscall_resolve_name(name)
            need(num>=0 and lib.seccomp_rule_add(ctx,0x7fff0000,num,0)==0,'seccomp rule')

        def limit():
            for key,n in ((resource.RLIMIT_CORE,0),(resource.RLIMIT_CPU,2),(resource.RLIMIT_AS,address),
                          (resource.RLIMIT_STACK,8*MIB),(resource.RLIMIT_NOFILE,16),(resource.RLIMIT_FSIZE,0)):
                resource.setrlimit(key,(n,n))
            if lib.seccomp_load(ctx):
                os._exit(126)
        seen=0
        h=sha256()
        signal.setitimer(signal.ITIMER_REAL,4)
        child=subprocess.Popen([executable],cwd=executable.parent,env={'LC_ALL':'C','PATH':''},preexec_fn=limit,close_fds=False,
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        with child.stdin as stream:
            need(stream.write(data)==len(data),'short input')
        for part in expected:
            for at in range(0,len(part),CHUNK):
                want=bytes(part[at:at+CHUNK])
                got=child.stdout.read(len(want))
                need(want==got,('readback mismatch',seen,len(want),len(got)))
                h.update(got)
                seen+=len(got)
        need(not child.stdout.read(1) and not child.stderr.read(1) and child.wait()==0,'native terminal')
        need(seen==total,'readback length')
        return h.hexdigest(),address
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,previous)
        if child is not None:
            if child.poll() is None:
                child.kill()
                child.wait(timeout=1)
            for stream in (child.stdin,child.stdout,child.stderr):
                stream.close()
        lib.seccomp_release(ctx)


def compare(driver,packet,spans,result,out,work):
    adapter,wire,total=frame(len(out),len(work),packet,spans)
    exe,identity=image(driver,adapter,total)
    expected=(CANARY,out,CANARY,work,CANARY,packet,CANARY,u32(result),wire)
    check,address=restricted(exe,wire,expected,total)
    return dict(elf=identity,stub=digest(adapter),seed_wire=digest(wire),wire_bytes=len(wire),full=check,
                compared=total,rlimit_as=address)
