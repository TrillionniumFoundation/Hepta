"""Author the private scalar backend used to construct the cold SHA fast image.

The original endian-shift backend remains unchanged. This source preserves its
complete admission and scalar/constant semantics, removes only stack stores
whose later reads are proven absent, and reuses R8/R9/R10 inside scalar runs.
All calls, resource effects and incoming code edges reset the register cache.

The 1 MiB workspace is unchanged. Existing instruction marks end before 831072;
the private cache occupies 834000..834119 and CFG visit marks 900000..1031071.
A depth limit conservatively retains stores. This profile is used by the
independent native construction boundary with separate input/output/workspace;
it makes no new public foreign-pointer alias claim.
"""
import argparse
import ast
import copy
import textwrap
from hashlib import sha256
from pathlib import Path

from tools.generate_hia_seed_cold_endian_shift_backend import program as parent_program
from tools.generate_hia_worker_config_json import document
from hepta.hia_agent_assembly import render_assembly

PARENT_SHA256 = "9cd29f5de84a62ff4abbabccf667487251645cb9ced0c244bbf53702f5753c02"
SOURCE = "examples/hia_bootstrap/seed_cold_sha_backend.hepta"


def specialize(parent):
    if sha256(parent.encode()).hexdigest() != PARENT_SHA256:
     raise ValueError('fixed cold endian-shift parent differs')
    original=ast.parse(parent);module=copy.deepcopy(original)
    func={n.name:n for n in module.body}
    assert ast.unparse(func["seed_cold_endian_shift_backend"].body[0]).startswith("if length(s) < 80")
    assert "length(w) < 1048576" in ast.unparse(func["seed_cold_endian_shift_backend"].body[0])
    generate=func["generate"]
    at=next(i for i,n in enumerate(generate.body)if ast.unparse(n)=="mark_shift_entries(s, w)")
    generate.body[at+1:at+1]=ast.parse("dead_store_clear(s,w)").body
    class Save(ast.NodeTransformer):
     count=0
     def visit_Expr(self,node):
      if ast.unparse(node)=="value_save(o, w, 0, word(s, at + 8))":
       self.count+=1
       return ast.If(test=ast.parse("dead_store_required(s,w,at)==1",mode="eval").body,body=[node],orelse=[])
      return self.generic_visit(node)
    rewrite=Save();rewrite.visit(func["scalar"]);assert rewrite.count==2
    class ConstantSave(ast.NodeTransformer):
     count=0
     def visit_Expr(self,node):
      if ast.unparse(node)=="value_save(o, w, 1, word(s, at + 8))":
       self.count+=1
       return ast.If(test=ast.parse("constant_store_required(s,w,at)==1",mode="eval").body,body=[node],orelse=[])
      return self.generic_visit(node)
    constant_rewrite=ConstantSave();constant_rewrite.visit(func["instruction"]);assert constant_rewrite.count==1

    # Three caller-clobbered registers are unused by every original scalar path.
    func["scalar"].body[0:0]=ast.parse("put(w,834112,at)").body
    for node in ast.walk(func["scalar"]):
     if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="scalar_cached_load":
      node.args.insert(0,ast.Name(id="s",ctx=ast.Load()))
    func["scalar_cached_load"].args.args.insert(0,ast.arg(arg="s",annotation=ast.Name(id="readbuf",ctx=ast.Load())))
    class LoadsExtra(ast.NodeTransformer):
     count=0
     def visit_Expr(self,node):
      if ast.unparse(node)=="value_load(o, w, reg, slot)":
       self.count+=1
       return ast.parse("extra_cached_load(s,o,w,reg,slot)").body[0]
      return self.generic_visit(node)
    extra_loads=LoadsExtra();extra_loads.visit(func["scalar_cached_load"]);assert extra_loads.count==2
    func["scalar_cache_reset"].body[0:0]=ast.parse("extra_cache_clear(w)").body
    func["scalar_cache_result"].body[0:0]=ast.parse("extra_cache_forget(w,slot)").body
    const=next(n for n in ast.walk(func["instruction"]) if isinstance(n,ast.If) and ast.unparse(n.test)=="op == 32")
    const.body[0:0]=ast.parse("extra_cache_forget(w,word(s,at+8))").body

    helpers=r"""
    def dead_store_clear(s:readbuf, w:mutbuf) -> u64:
        count = (get(w,48)-get(w,40)) >> 6
        index = 0
        while index < count:
            put(w,900000+index*8,0)
            index = index + 1
        return 0

    def dead_store_list_read(s:readbuf, target:u64, list:u64, count:u64) -> u64:
        index = 0
        while index < count:
            if word(s,list+index*8) == target:
                return 1
            index = index + 1
        return 0

    def dead_store_edge_live(s:readbuf, w:mutbuf, target:u64, record:u64, stamp:u64, depth:u64, low:u64, high:u64) -> u64:
        list = word(s,record+8)
        count = word(s,record+16)
        if dead_store_list_read(s,target,list,count) == 1:
            return 1
        if target < count:
            return 0
        return dead_store_live(s,w,target,word(s,record),stamp,depth+1,low,high)

    def dead_store_live(s:readbuf, w:mutbuf, target:u64, node:u64, stamp:u64, depth:u64, low:u64, high:u64) -> u64:
        if depth >= 32:
            return 1
        while node >= low and node < high:
            if (node-get(w,40)) & 63 != 0:
                return 1
            cell = 900000+((node-get(w,40))>>6)*8
            if get(w,cell) == stamp:
                return 0
            put(w,cell,stamp)
            opcode = word(s,node)
            if opcode > 0 and opcode <= 27:
                if word(s,node+16) == target or word(s,node+24) == target:
                    return 1
                if opcode == 27 and word(s,node+32) == target:
                    return 1
                if word(s,node+8) == target:
                    return 0
            elif opcode == 32:
                if word(s,node+8) == target:
                    return 0
            elif opcode == 33:
                if dead_store_list_read(s,target,word(s,node+16),word(s,node+24)) == 1:
                    return 1
                if word(s,word(s,node+32)) == target:
                    return 0
            elif opcode == 34:
                return choose(word(s,word(s,node+8)) == target,1,0)
            elif opcode == 35:
                return 0
            elif opcode == 36:
                return dead_store_edge_live(s,w,target,word(s,node+8),stamp,depth,low,high)
            elif opcode == 37:
                if word(s,node+8) == target:
                    return 1
                if dead_store_edge_live(s,w,target,word(s,node+16),stamp,depth,low,high) == 1:
                    return 1
                return dead_store_edge_live(s,w,target,word(s,node+24),stamp,depth,low,high)
            elif opcode == 38:
                if dead_store_list_read(s,target,word(s,node+16),word(s,node+24)) == 1:
                    return 1
                if word(s,node+40) != 0 and dead_store_list_read(s,target,word(s,node+32),word(s,node+40)) == 1:
                    return 0
            else:
                return 1
            node = node + 64
        return 1

    def dead_store_required(s:readbuf, w:mutbuf, at:u64) -> u64:
        target = word(s,at+8)
        next = at + 64
        limit = get(w,48)
        skipped = 0
        while next < limit and skipped < 8:
            if get(w,700000+((next-get(w,40))>>6)*8) != 0:
                return 1
            opcode = word(s,next)
            if opcode == 32:
                if word(s,next+8) == target:
                    return 1
                next = next + 64
                skipped = skipped + 1
            else:
                if opcode == 0 or opcode > 27:
                    return 1
                left = word(s,next+16)
                right = word(s,next+24)
                eligible = 0
                if left == target and right != target:
                    eligible = 1
                if right == target and left != target:
                    if opcode == 1 or opcode == 3 or opcode == 12 or opcode == 13 or opcode == 14 or opcode == 16 or opcode == 17 or opcode == 22 or opcode == 23:
                        eligible = 1
                if opcode == 27 and word(s,next+32) == target:
                    return 1
                if eligible == 0:
                    return 1
                if word(s,next+8) == target:
                    return 0
                owner = 0
                low = get(w,272)
                high = limit
                while owner+1 < get(w,72):
                    boundary = get(w,304+owner*32)
                    if boundary > at:
                        high = boundary
                        owner = get(w,72)
                    else:
                        low = boundary
                        owner = owner + 1
                return dead_store_live(s,w,target,next+64,at+1,0,low,high)
        return 1
    """
    helpers += r"""
    def constant_store_required(s:readbuf, w:mutbuf, at:u64) -> u64:
        target = word(s,at+8)
        next = at+64
        limit = get(w,48)
        if next >= limit:
            return 1
        if get(w,700000+((next-get(w,40))>>6)*8) != 0:
            return 1
        opcode = word(s,next)
        if opcode == 0 or opcode > 27:
            return 1
        if word(s,next+24) != target or word(s,next+16) == target:
            return 1
        if opcode == 27 and word(s,next+32) == target:
            return 1
        if word(s,next+8) == target:
            return 0
        owner = 0
        low = get(w,272)
        high = limit
        while owner+1 < get(w,72):
            boundary = get(w,304+owner*32)
            if boundary > at:
                high = boundary
                owner = get(w,72)
            else:
                low = boundary
                owner = owner+1
        return dead_store_live(s,w,target,next+64,at+1,0,low,high)
    """

    helpers += r"""
    def extra_cache_clear(w:mutbuf) -> u64:
        put(w,834008,0)
        put(w,834032,0)
        put(w,834056,0)
        put(w,834096,0)
        return 0

    def extra_cache_forget(w:mutbuf, slot:u64) -> u64:
        index = 0
        while index < 3:
            row = 834000 + index*24
            if get(w,row) == slot:
                put(w,row+8,0)
            index = index + 1
        return 0

    def extra_cache_soon(s:readbuf, w:mutbuf, slot:u64) -> u64:
        at = get(w,834112)
        if word(s,at+8) == slot:
            return 0
        at = at + 64
        count = 0
        while at < get(w,48) and count < 48:
            if get(w,700000+((at-get(w,40))>>6)*8) != 0:
                return 0
            op = word(s,at)
            if op > 0 and op <= 27:
                if word(s,at+16) == slot or word(s,at+24) == slot:
                    return 1
                if op == 27 and word(s,at+32) == slot:
                    return 1
                if word(s,at+8) == slot:
                    return 0
            elif op == 32:
                if word(s,at+8) == slot:
                    return 0
            else:
                return 0
            at = at + 64
            count = count + 1
        return 0

    def extra_cached_load(s:readbuf, o:mutbuf, w:mutbuf, reg:u64, slot:u64) -> u64:
        index = 0
        while index < 3:
            row = 834000 + index*24
            if get(w,row+8) == 1 and get(w,row) == slot:
                enc(o,w,2,reg,8+index,0,0,0)
                put(w,834096,get(w,834096)+1)
                put(w,row+16,get(w,834096))
                return 0
            index = index + 1
        value_load(o,w,reg,slot)
        if extra_cache_soon(s,w,slot) == 1:
            chosen = 0
            oldest = 18446744073709551615
            index = 0
            while index < 3:
                row = 834000 + index*24
                if get(w,row+8) == 0:
                    chosen = index
                    index = 3
                else:
                    if get(w,row+16) < oldest:
                        chosen = index
                        oldest = get(w,row+16)
                    index = index + 1
            row = 834000 + chosen*24
            enc(o,w,2,8+chosen,reg,0,0,0)
            put(w,row,slot)
            put(w,row+8,1)
            put(w,834096,get(w,834096)+1)
            put(w,row+16,get(w,834096))
        return 0
    """

    module.body+=ast.parse(textwrap.dedent(helpers)).body
    inverse=copy.deepcopy(module);inverse.body=inverse.body[:-10]
    original_by_name={n.name:n for n in original.body}
    for i,n in enumerate(inverse.body):
     if n.name in ("generate","scalar","instruction","scalar_cache_reset","scalar_cache_result","scalar_cached_load"):inverse.body[i]=copy.deepcopy(original_by_name[n.name])
    assert ast.dump(inverse)==ast.dump(original)
    module.body[0].name="seed_cold_sha_backend"
    return ast.unparse(ast.fix_missing_locations(module))+"\n"


def program():
    return specialize(parent_program())


def render():
    return render_assembly(document(program(), "seed_cold_sha_backend")).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = Path(__file__).resolve().parents[1] / SOURCE
    raw = render()
    if args.check:
        if path.read_bytes() != raw:
            raise SystemExit("private cold SHA backend source differs")
    else:
        path.write_bytes(raw)
    print("COLD_SHA_BACKEND_SOURCE", len(raw), sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
