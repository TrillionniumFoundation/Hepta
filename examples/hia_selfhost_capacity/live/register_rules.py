"""Local arithmetic facts used in the register trace model, stated independently."""
from pathlib import Path
from hashlib import sha256
import json
import z3 as z


def solve(stmt, goal):
    solver = z.SolverFor("QF_BV")
    solver.set(timeout=30000)
    solver.add(stmt)
    result = solver.check()
    if result!=goal:
        raise ValueError(str(result))
    return str(result)


def verify():
    # Operands are arbitrary whole registers, including irrelevant high bits.
    x,y = z.BitVecs("x y",64)
    low = lambda v,w: z.Extract(w-1,0,v)
    # Two-operand IMUL discards the upper half of the signed product.
    product = z.SignExt(64,x)*z.SignExt(64,y)
    native = {1:x+y, 41:x-y, 33:x&y, 49:x^y, 9:x|y, 0x0faf:low(product,64)}
    checks,controls = {},{}
    for w in (8,32,64):
        a,b = low(x,w),low(y,w)
        model = {"int.add.wrap":a+b, "int.sub.wrap":a-b, "int.mul.wrap":a*b,
                 "bit.and":a&b, "bit.or":a|b, "bit.xor":a^b}
        binding = {"int.mul.wrap":0x0faf, "int.add.wrap":1, "int.sub.wrap":41,
                   "bit.and":33, "bit.or":9, "bit.xor":49}
        for name,ref in model.items():
            projected = low(native[binding[name]],w)
            checks[str(w)+"."+name] = solve(projected!=ref,z.unsat)
        # MOVZX EAX,AL / MOV EAX,EAX / native u64 value.
        report = z.ZeroExt(64-w,a) if w<64 else x
        mask = z.BitVecVal((1<<w)-1,64)
        checks[str(w)+".return"] = solve(report!=(x&mask),z.unsat)
        controls[str(w)+".reversed_sub"] = solve(low(native[41],w)!=(b-a),z.sat)
        if w<64:
            controls[str(w)+".no_zero_extension"] = solve(report!=x,z.sat)
    return dict(schema="hepta.hia.register-rules.v1",z3=z.get_version_string(),
                script=sha256(Path(__file__).read_bytes()).hexdigest(),
                rules=checks,controls=controls)


if __name__=="__main__":
    print(json.dumps(verify(),sort_keys=True,indent=2))
