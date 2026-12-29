"""One script admits both Linux targets and compares native x86 with QEMU AArch64."""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
from pathlib import Path
import platform
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import dual_loop as dual
from dual_loop import armfile,arm,advisor,loop
from check_loop import need,pin,fixed,base
from typed_linux import QEMU,sealed
from trial_core_loop import business
from choose_loop import wire

EDGE="072f6aa4b084a3a87281724e5808f08a895c91be9d36cde824a22d4635ae8363"
EDGE_RESULTS="1f84f9f8db66499a569ab4378ade0ca6bf4fe17252a322bf417e4adc44bb7f9d"


def boundary_table():
    values=(0,1,0x7fffffff,0x80000000,0xffffffff,1<<32,
            0x7fffffffffffffff,1<<63,0xffffffffffffffff)
    cells=array("Q",(values[(i+2*j+i//17)%9] for i in range(base.N) for j in range(6)))
    need(pin(cells.tobytes())==EDGE,"boundary table")
    return cells


def exercise(qemu,pairs,table,edges,checks,work,full):
    # This gate is reached only after both complete source and output
    # inventories have passed. Byte identities are repeated here before
    # opening any execution path. No mutation or caller-supplied image runs.
    rows=dual.ledger()
    need(type(qemu) is bytes and pin(qemu)==QEMU and
         type(table) is bytes and pin(table)==armfile.TABLE and
         type(edges) is bytes and pin(edges)==EDGE and pin(wire(checks))==EDGE_RESULTS and
         len(pairs)==len(rows)==248,"validated inventories")
    for (x,a),(index,xsha,asha,_),(item,value) in zip(pairs,rows,checks,strict=True):
        need(type(x) is type(a) is bytes and pin(x)==xsha and pin(a)==asha and item==index,
             "only the complete reviewed image pair may run")
    sizes=Counter()
    matches=[]
    contexts=set()
    with sealed(qemu) as (qfd,emulator):
        for (x,a),(index,xsha,asha,ordinary),(_,special) in zip(pairs,rows,checks,strict=True):
            p,w,m,*_=arm.records()[index]
            key=w,m,(len(p)+1)//2
            with sealed(x) as (xfd,xpath), sealed(a) as (afd,apath):
                def same(raw,returncode,expected):
                    output=[]
                    for target,cmd,fds in (("x86",[xpath],(xfd,)),
                                           ("a64",[emulator,apath],(qfd,afd))):
                        proc=subprocess.run(cmd,cwd=work,input=raw,pass_fds=fds,capture_output=True,
                                            timeout=20,env={"PATH":"","LC_ALL":"C"})
                        need(proc.returncode==returncode and proc.stdout==expected and not proc.stderr,
                             f"index={index} {target} input={len(raw)} status={proc.returncode} "
                             f"output={proc.stdout[:16].hex()} stderr={proc.stderr[:120]!r}")
                        output.append(proc.stdout)
                    need(output[0]==output[1],"target disagreement")
                    sizes[len(raw)]+=1
                    return output[0]
                primary=same(table,0,pack("<Q",int(ordinary)))
                edge=same(edges,0,pack("<Q",int(special)))
                matches.append([index,primary.hex(),edge.hex()])
                same(b"",2,b"")
                if full or key not in contexts:
                    for invalid in (b"\0",table[:-8],table[:-1],table+b"\0",table+bytes(48)):
                        same(invalid,2,b"")
                contexts.add(key)
    total=sum(sizes.values())
    need(len(matches)==248 and len(contexts)==20 and total==(1984 if full else 844),
         "cross-architecture matrix")
    return dict(emulator=QEMU,targets=["native-linux-x86_64","qemu-linux-aarch64"],
                full_io=full,matching_valid_table_pairs=496,matching_invalid_length_pairs=total-496,
                per_target_rows=496*base.N,per_target_runs=total,total_runs=2*total,
                paired_runs_by_length={str(k):v for k,v in sizes.items()},
                ordered_output_pairs_sha256=pin(wire(matches)),physical_arm=False)


def run(compiler,work,qemu=None,full=False):
    # Discharge all shared bounds before interleaving the ISA-specific
    # arithmetic queries. Width and arity determine identical bounds for both
    # decoders. Neither may use an unknown or missing proof.
    for bits in (32,64):
        for arity in range(2,7):
            arm.bounds(bits,arity)
    need(arm.bounds is dual.fused.core_loop._check_reads and
         arm.bounds.cache_info().currsize==10,"shared bounds coverage")
    tools=dual.build_tools(compiler,work)
    table=base.data()
    edge=boundary_table()
    rows=[]
    checks=[]
    pairs=[]
    bindings=[]
    rejected=Counter()
    native=Counter()
    contexts=set()

    def refuse(name,reason,call,*args):
        try:
            call(*args)
        except ValueError as e:
            need(str(e)==reason,name+" refusal mismatch "+str(e))
            rejected[name]+=1
        else:
            raise ValueError("accepted "+name)

    def bad(raw,kind):
        loop.invoke(tools[0],raw,work,invalid=True)
        native[kind]+=1

    for _,width,plan in base.TRIPLES:
        _,core=business(plan,width)
        want=base.expected(plan,width,table)
        special=base.expected(plan,width,edge)
        for m,mode in enumerate(base.MODES):
            profile=core,width,plan,mode
            proof,x86,a64=dual.build(tools,*profile,work)
            index=proof["index"]
            tx=x86[512:512+proof["x86"]["object_binding"]["text_bytes"]]
            ta=a64[512:512+proof["a64"]["object_binding"]["text_bytes"]]
            pairs.append((x86,a64))
            bindings.append(pin(wire(proof)))
            rows.append([index,pin(x86),pin(a64),str(want[m])])
            checks.append([index,str(special[m])])
            refuse("swapped_x86","x86 ELF and entry",dual.check_x86,a64,tx,index)
            refuse("swapped_a64","standalone ELF, entry and payload",armfile.check_image,x86,ta,index)
            for label,offset in (("arch",18),("entry",24),("rx",68),("rw",124),("stack",180),
                                 ("syscall",256+22),("call",256+68),("leaf",512),("padding",4096),
                                 ("data",65536)):
                changed=x86[:offset]+bytes([x86[offset]^1])+x86[offset+1:]
                refuse(label,"x86 ELF and entry",dual.check_x86,changed,tx,index)
            for label,changed in (("mutable",bytearray(x86)),("truncated",x86[:-1]),("extra",x86+b"\0")):
                refuse(label,"immutable x86 extent",dual.check_x86,changed,tx,index)
            request=advisor.query(*profile)
            for bit in (0,1):
                bad(request[:2]+bytes([bit])+request[3:],"prefilled")
            key=width,m,request[3]
            if key not in contexts:
                contexts.add(key)
                for j in range(18):
                    bad(request[:j]+bytes([request[j]^128])+request[j+1:],"field")
                for raw in (b"",request[:-1],request+b"\0"):
                    bad(raw,"length")
    need(len(set(bindings))==len(pairs)==248 and len(contexts)==20 and
         sum(rejected.values())==3720 and sum(native.values())==916 and
         pin(table.tobytes())==armfile.TABLE and pin(wire(rows))==dual.PAIRS and
         pin(wire(checks))==EDGE_RESULTS,"full identities and refusal coverage")
    obs=None if qemu is None else exercise(qemu,pairs,table.tobytes(),edge.tobytes(),checks,work,full)
    return dict(schema="hepta.hia.linux-loop-pair-trial.v1",driver=pin(Path(__file__).read_bytes()),
                helper=pin((HERE/"dual_loop.py").read_bytes()),compiler=loop.COMPILER,
                x86_source=dual.SOURCE,x86_core=dual.CORE,x86_normalized=dual.NORMALIZED,
                x86_producer=pin(tools[0]),x86_producer_bytes=len(tools[0]),
                arm_producer=pin(tools[1]),x86_companion=pin(tools[2]),arm_companion=pin(tools[3]),
                policy=advisor.POLICY,x86_reference=dual.OBSERVATION,arm_reference=armfile.V8,
                pairs=len(pairs),programs=len(pairs)*2,ordered_pair_sha256=dual.PAIRS,
                input_tables=[armfile.TABLE,EDGE],edge_results_sha256=EDGE_RESULTS,
                ordered_bindings_sha256=pin(wire(bindings)),authority_refusals=rejected,
                native_refusals=native,execution=obs,measured_performance=False,host_linker_used=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("compiler",type=Path)
    parser.add_argument("--qemu",type=Path)
    parser.add_argument("--full-io",action="store_true")
    opts=parser.parse_args()
    need(platform.system()=="Linux" and platform.machine()=="x86_64","Linux x86-64")
    need(not opts.full_io or opts.qemu is not None,"--full-io requires --qemu")
    compiler=fixed(opts.compiler.resolve(strict=True),loop.COMPILER,2<<20)
    qemu=fixed(opts.qemu.resolve(strict=True),QEMU,128<<20) if opts.qemu else None
    with TemporaryDirectory(prefix="hia-loop-pair-") as root:
        report=run(compiler,Path(root),qemu,opts.full_io)
    sys.stdout.buffer.write(wire(report)+b"\n")
