"""Read-only validation of one supplied x86-64 batch artifact for a verified combine.

This is an opt-in transformation with an explicit outer reduction. It cannot
replace the scalar ABI or infer the caller's reduction from the scalar function.
"""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import check_loop as loop
from check_loop import need,pin


def request(core,width,plan,mode,strategy):
    loop.proof.profile(core,width,plan)
    need(type(mode) is str and type(strategy) is str,"explicit reduction and strategy")
    return loop.packet(plan,width,mode,strategy)


@lru_cache(maxsize=10)
def _check_reads(width,n):
    # Cache only the immutable successful digest of the shared read proof.
    return loop.bounds(width,n)["smt2_sha256"]


def bind(core,width,plan,mode,strategy,records,obj,lib):
    """Bind exact ET_REL + ET_DYN to the business Core and explicit batch contract.

    records is the unmodified compact JSON byte array of check_loop's records.
    Inputs are supplied bytes. This function builds no program and maps no image.
    """
    packet=request(core,width,plan,mode,strategy)
    need(type(records) is bytes and len(records)<1<<20 and pin(records)==loop.CORPUS,
         "unrecognized loop product index")
    need(type(obj) is bytes and type(lib) is bytes and 0<len(obj)<65536 and 0<len(lib)<65536,
         "immutable bounded object and shared image required")
    i=loop.proof.PLANS.index(plan)
    m=loop.base.MODES.index(mode)
    s=loop.STRATEGIES.index(strategy)
    index=8*i+4*int(width==64)+2*m+s
    p,w,mm,ss,oh,lh,th,size=json.loads(records)[index]
    need((p,w,mm,ss)==(plan,width,m,s),"product record")
    need(pin(obj)==oh and pin(lib)==lh,"whole-file identity")
    loaded=loop.bind_scalar_leaf_artifact(obj,lib,"fold_loop")
    code=loaded["text"]
    need(pin(code)==th and len(code)==size and loaded["entry"]==0
         and loaded["text_vaddr"]==4096 and lib[4096:4096+size]==code,"linked body")
    symbol={"name":"fold_loop","offset":0,"size":size,"global":True}
    need(loop._reference_write_elf_object(code,[symbol],[])==obj,"independent object layout")
    step,_=loop.transition(plan,width,mode,strategy,code)
    reads=_check_reads(width,(len(plan)+1)//2)
    return dict(schema="hepta.hia.x86-loop-core-bind.v1",
                core_sha256=core.sha256,plan=plan,width=width,mode=mode,strategy=strategy,
                target="x86_64-linux-gnu",calling_convention="System V AMD64",
                export="fold_loop",packet=packet.hex(),record_index=index,records_sha256=loop.CORPUS,
                object_sha256=oh,image_sha256=lh,text_sha256=th,text_bytes=size,
                step_unsat=step["smt2_sha256"],reads_unsat=reads,
                contract=dict(rows=loop.N,row_bytes=48,table_bytes=loop.SPAN,
                              word_order="six little-endian u64 words per row",
                              used_words=(len(plan)+1)//2,input_bits=width,
                              initial=0 if mode=="stream" else 0x12345678,
                              recurrence=("v = v + combine(row)" if mode=="stream" else
                                          "v = combine(v XOR row[0], row[1], ...)"),
                              arithmetic=f"modulo 2^{width}",
                              abi="uint64_t fold_loop(const void *unused, const uint64_t *table, uint64_t count)",
                              other_count="return 0 before the first table read",
                              preconditions=["ordinary valid call and return stack",
                                             "valid count requires a readable 8-byte-aligned immutable table",
                                             "table and one-past address represented without wrapping"]),
                mapped=False,executed=False)
