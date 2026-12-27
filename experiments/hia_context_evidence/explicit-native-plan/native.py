"""Build, verify, seal and observe ten fixed HIA helper functions, never their output."""
import _ctypes
import ctypes
from contextlib import ExitStack,contextmanager
from hashlib import sha256
import os
from pathlib import Path
import struct
from tempfile import TemporaryDirectory

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_plan import MACHINE_V3
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_safe_core import validate_safe_core_artifact
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def sanitized(value):
    if type(value) is dict:
        return {k:sanitized(v) for k,v in value.items() if k not in ("elapsed_seconds","solver_timeout_ms")}
    if type(value) is list:
        return [sanitized(i) for i in value]
    return value


def compile_all(folder,sources):
    result = {}
    for name,raw in sources.items():
        core = assemble_program(raw)
        fn, = core.as_dict()["functions"]
        block, = fn["blocks"]
        check(fn["name"]==name and 1<=len(fn["params"])<=6 and all(a["type"]=="u64" for a in fn["params"])
              and fn["effects"]==[] and fn["returns"]==["u64"] and block["term"]["op"]=="ret"
              and len(block["ops"])<=64 and all(op["op"] in (
              "const","bit.and","int.add.wrap","int.mul.wrap","compare.lt","compare.le","compare.gt",
              "compare.ge","compare.eq","compare.ne","bool.and","bool.or","bool.not","select")
              for op in block["ops"]),"unexpected helper profile")
        plan = {"schema":MACHINE_V3,"core_sha256":core.sha256,"function_order":[name],"block_order":{},
                "scratch_registers":{"r10":"r10","r11":"r11"},"function_alignment":1,"value_registers":{},
                "instruction_selection":{"move_immediate":"movabs","alu_immediate":"imm32",
                                         "scalar_select":"cmov_scalar"}}
        image = emit_program_machine(core,machine_plan=plan)
        path = folder/(name+".so")
        compile_program_machine(image,program=core,output=path,linker="ld",machine_plan=plan,timeout_seconds=15)
        shared = path.read_bytes()
        proof = validate_safe_core_artifact(core,image.object_bytes,shared,timeout_ms=15000)
        check(proof["ok"] and proof["complete"] and proof["status"]=="smt_validated"
              and [item["result"] for item in proof["obligations"]]==["sat"]+["unsat"]*4
              and proof["core_sha256"]==core.sha256 and proof["image_binding"]["object_sha256"]==digest(image.object_bytes)
              and proof["image_binding"]["final_image_sha256"]==digest(shared),"helper validation failed")
        row = {"name":name,"source_sha256":digest(raw),"core_ops":len(block["ops"]),"arity":len(fn["params"]),
               "helper_plan":plan,"validation":sanitized(proof),"text_bytes":len(image.text_bytes)}
        result[name] = core,path,image.object_bytes,shared,row
    return result


@contextmanager
def loaded(case):
    core,path,obj,shared,row = case
    name = row["name"]
    pinned,_,descriptor = _pin_native_artifact(path)
    lib = None
    try:
        check(pinned==shared,"unverified bytes")
        lib = ctypes.CDLL("/proc/self/fd/"+str(descriptor),mode=os.RTLD_LOCAL|os.RTLD_NOW)
        function = getattr(lib,name)
        function.argtypes = [ctypes.c_uint64]*row["arity"]
        function.restype = ctypes.c_uint64
        def observe():
            snap = bind_loaded_safe_core_artifact(obj,shared,name,descriptor,function)
            check(snap["image_binding"]==row["validation"]["image_binding"] and
                  snap["exact_sealed_file_bytes_observed"] and snap["exact_live_executable_bytes_observed"],
                  "live image not bound to semantic validation")
            return snap
        before = observe()
        yield function
        check(before==observe(),"loaded bytes changed")
        row["loaded"] = {k:before[k] for k in ("executable_ranges","loaded_executable_sha256",
             "loaded_executable_bytes","entry_file_offset","exact_sealed_file_bytes_observed",
             "exact_live_executable_bytes_observed")}
        row["loaded"]["same_before_and_after"] = True
    finally:
        try:
            if lib is not None:
                _ctypes.dlclose(lib._handle)
        finally:
            os.close(descriptor)
    row["resources_closed"] = True


@contextmanager
def session(sources,pins,*,static):
    with TemporaryDirectory(prefix="pure-plan-") as tmp,ExitStack() as stack:
        cases = compile_all(Path(tmp),sources)
        check({name:digest(case[3]) for name,case in cases.items()}==pins,"helper image pin mismatch")
        rows = {name:case[-1] for name,case in cases.items()}
        import spec
        for name,case in cases.items():
            result = spec.prove(name,case[0])
            check(result["core_sha256"]==case[0].sha256 and
                  [c["result"] for c in result["checks"]]==["sat","unsat"],"helper specification")
            rows[name]["specification"] = result
        controls = spec.negative_controls({name:case[0] for name,case in cases.items()})
        check(len(controls)==10 and all(c["result"]=="sat" for c in controls),"rule controls")
        if static:
            yield None,rows,controls
            return
        functions = {name:stack.enter_context(loaded(case)) for name,case in cases.items()}
        accum = {name:sha256() for name in rows}
        for row in rows.values():
            row["invocations"] = 0
        def invoke(key,*args):
            name = "plan_"+key
            row = rows[name]
            check(len(args)==row["arity"] and all(type(n) is int and 0<=n<1<<64 for n in args),
                  "only bounded u64 arguments")
            check(row["invocations"]<1000000,"test call budget")
            value = functions[name](*args)
            row["invocations"] += 1
            accum[name].update(struct.pack("<"+"Q"*(len(args)+1),*args,value))
            return value
        yield invoke,rows,controls
        for name,row in rows.items():
            row["calls_sha256"] = accum[name].hexdigest()
