# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Local stack/status/copy lemmas plus negative controls. Not a general decoder."""
import z3 as z
from objects import inspect_pe,need


def check(tx):
    findings={}
    def test(name,domain,formula,control=False):
        s=z.Solver()
        s.set(timeout=5000)
        s.add(domain)
        need(s.check()==z.sat,"empty domain")
        s.add(z.Not(formula))
        outcome=s.check()
        need(outcome==(z.sat if control else z.unsat),name)
        findings[name]=str(outcome)
    frame=66696 if tx else 1160
    delta=frame+16
    rsp,idx,n=z.BitVecs("rsp idx n",64)
    base=rsp-delta
    valid=z.And((rsp&15)==8,z.UGE(rsp,delta),z.ULE(rsp,2**64-56))
    test("prologue",valid,z.And((base&15)==0,z.ULT(base+1151,rsp-16),
                                 base+frame+56==rsp+40,base+frame+64==rsp+48,
                                 base+frame+16==rsp))
    test("control_skips_pushes",valid,base+frame+40==rsp+40,True)
    lengths=z.ULE(n,65535)
    test("control_truncated_length",True,lengths==z.ULE(z.Extract(31,0,n),65535),True)
    x,y=z.BitVecs("low high",32)
    ret=z.Concat(y,x)
    test("eax_zero_extends",True,z.ZeroExt(32,z.Extract(31,0,ret))==z.ZeroExt(32,x))
    test("control_reads_qword",True,ret==z.ZeroExt(32,x),True)
    status=z.BitVec("status",32)
    test("abi_status",z.And(z.UGE(status,1),z.ULE(status,4)),
         (z.ZeroExt(32,status)<<32)==z.Concat(status,z.BitVecVal(0,32)))
    if tx:
        pos=base+1160+idx
        test("scratch_disjoint",z.And(valid,lengths,z.ULT(idx,n)),
             z.And(z.UGT(pos,base+1159),z.ULT(pos,rsp-16)))
        test("flag_at_bit32",True,(z.LShR(ret,32)==0)==(y==0))
        test("control_low_as_flag",True,(ret==0)==(y==0),True)
        # Pointwise invariant for the two byte-copy loops. Arrays are disjoint
        # logical roots, stable until explicitly modified. i is the next byte.
        i,j,m=z.Ints("i j m")
        source=z.Array("source",z.IntSort(),z.BitVecSort(8))
        before=z.Array("before",z.IntSort(),z.BitVecSort(8))
        cur=z.Array("cur",z.IntSort(),z.BitVecSort(8))
        def copied(a,k):
            return a[j]==z.If(z.And(j>=0,j<k),source[j],before[j])
        domain=z.And(m>=0,m<=65535)
        test("copy_base",domain,copied(before,0))
        test("copy_step",z.And(domain,i>=0,i<m,copied(cur,i)),
             copied(z.Store(cur,i,source[i]),i+1))
        test("copy_post",z.And(domain,copied(cur,m)),
             cur[j]==z.If(z.And(0<=j,j<m),source[j],before[j]))
        test("control_short_copy",z.And(domain,m>0,copied(cur,m-1)),copied(cur,m),True)
        test("loop_no_wrap",z.And(lengths,z.ULT(idx,n)),
             z.And(z.UGT(idx+1,idx),z.ULE(idx+1,n)))
    return findings


def controls(functions,image,tx):
    # Faults are only applied to in-memory copies passed to the readback
    # routine. None of the changed images are written or executed.
    from author import unwind
    code=functions["commit_word"]
    at=image.index(code)
    wrong=[]
    def check(label,index):
        try:
            inspect_pe(image[:index]+bytes([image[index]^1])+image[index+1:],functions,tx)
        except ValueError:
            wrong.append(label)
        else:
            raise ValueError("accepted "+label)
    check("status",at+code.index(bytes.fromhex("b8 01 00 00 00 48 c1 e0 20"))+1)
    check("stack_slot",at+code.index(bytes.fromhex("8b 84 24"))+3)
    check("byte_store",at+code.index(bytes.fromhex("41 88 14 02"))+3)
    check("word_store",at+code.index(bytes.fromhex("49 89 14 02"))+3)
    check("saved_register",at+1)
    check("unwind",image.index(unwind(tx))+6)
    if tx:
        check("shadow",at+code.index(bytes.fromhex("4c 8d 94 24"))+4)
        check("commit",at+code.index(bytes.fromhex("44 88 04 0a"))+3)
    return wrong
