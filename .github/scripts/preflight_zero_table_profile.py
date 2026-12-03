"""Private exact-D93 preflight zero-table profile; default source is untouched.

Only the contiguous zero table loop after its original full-range guard is
replaced by the existing buffer.fill_range primitive. Parsing, diagnostics,
stage scratch ownership and every other selected function remain unchanged.
"""
from __future__ import annotations
import ast,copy,hashlib,json
from pathlib import Path

AUTHORITY = json.loads(r'''{
  "examples/hia_bootstrap/seed_front_bulk/core_admission.hepta": {
    "bytes": 464026,
    "sha256": "68ea794f201e19ca118536085fe4261323fce1fd79783bd3a71a4eed39b1018c"
  },
  "examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta": {
    "bytes": 113768,
    "sha256": "531e090f776f9b39a722fe64269e947672f334c0a20efeff217ae3b4fa83439d"
  },
  "tools/generate_hia_json_preflight.py": {
    "bytes": 13717,
    "sha256": "ab47a55d755005f78277fc981062ff3512845a40a83fb5f5f52e8e5c602f20bc"
  },
  "tools/generate_hia_json_decode.py": {
    "bytes": 10900,
    "sha256": "f5cd30229bc0cf205f62ed1fd3439b8263ed14817cdc120a365ccbdc48380313"
  },
  "tools/generate_hia_selfhost.py": {
    "bytes": 91105,
    "sha256": "87c9da8680311da05243e62e4652d006f6cbd89d862cf5b5319f0f5b4aff64d1"
  },
  "tools/generate_hia_core_admission.py": {
    "bytes": 30787,
    "sha256": "2585c24855a498cbca714af156db659d1a37720d82bd785488ecc709e9a1036e"
  },
  "tools/generate_hia_json_canonical.py": {
    "bytes": 8877,
    "sha256": "484b193542dbd06f1b11253ad12716dae9ef0426f6e9de97f9eb12a50a8fa7e2"
  },
  "tools/generate_hia_seed_front_bulk.py": {
    "bytes": 9649,
    "sha256": "3b1508a996d5ba81e8f25ae0639d8743dfa2c206a8419ff96cd7e0e01e56c8c0"
  },
  "tools/hia_seed_front_hot.py": {
    "bytes": 14016,
    "sha256": "b6061166cb8e3ee061a1b9fb86a4adf85b7af48a9e6f6a454761ba1730dfef91"
  },
  "tests/hia_independent_vm.py": {
    "bytes": 331,
    "sha256": "f51700bc8bb36f3eaacc1fdb092c19d9db2d498342e8fbd4f73f6b5b416cb3cb"
  }
}''')
ORIGINAL_LOOP = "clear = 0\nwhile clear < slots * 8:\n    put(o, clear, 0)\n    clear = clear + 8\n"
REPLACEMENT = "fill_range(o, 0, slots * 8, 0)\n"
MODULES = (
    ("core", "examples/hia_bootstrap/seed_front_bulk/core_admission.hepta", "core_admission"),
    ("canonical", "examples/hia_bootstrap/seed_front_bulk/json_canonical.hepta", "json_canonical"),
)
VM_OBSERVATIONS = []
ALIAS_PREFIX_OBSERVATIONS = []

def need(ok, label):
    if not ok:
        raise ValueError(label)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def ast_key(node):
    return ast.dump(node, include_attributes=False)

def transform(nodes):
    result = copy.deepcopy(nodes)
    matches = [i for i, node in enumerate(result) if node.name == "preflight"]
    need(len(matches) == 1, "one exact preflight")
    index = matches[0]
    old = ast.parse(ORIGINAL_LOOP).body
    new = ast.parse(REPLACEMENT).body
    body = result[index].body
    positions = [i for i in range(len(body)-1)
                 if [ast_key(x) for x in body[i:i+2]] == [ast_key(x) for x in old]]
    need(len(positions) == 1, "one original contiguous zero-table loop")
    at = positions[0]
    expected_guard = ast.parse("if length(o) < slots * 8:\n    return 3\n").body[0]
    need(at > 0 and ast_key(body[at-1]) == ast_key(expected_guard),
         "original complete-range guard immediately precedes clear")
    # Entire preflight has the fixed original prefix and suffix from the
    # captured source. No bounds, status, input-read or refusal is hoisted.
    result[index].body = body[:at] + new + body[at+2:]
    inverse = copy.deepcopy(result)
    inverse[index].body[at:at+1] = copy.deepcopy(nodes[index].body[at:at+2])
    need(ast_key(ast.Module(body=inverse, type_ignores=[])) ==
         ast_key(ast.Module(body=nodes, type_ignores=[])), "whole source AST inverse")
    need(sum(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
             and n.func.id == "fill_range" for n in ast.walk(result[index])) == 1,
         "exact single bulk fill")
    return result, index, at

def compile_document(nodes, module):
    from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    names = {n.name: "f"+str(i) for i,n in enumerate(nodes)}
    need(len(names) == len(nodes), "unique author functions")
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = Builder(node, names, signatures, total)
        b.statements(node.body)
        functions.append({"name": names[node.name], "params": [b.param(v) for v in b.params],
                          "returns": [b.returns], "effects": ["read","write","trap"],
                          "entry": "b0", "blocks": b.blocks})
    doc = compact_authoring_cfg({"schema":"hepta.hia.program.v9", "module":module,
                                 "functions":functions})
    return json.loads(assemble_program(render_assembly(doc)).canonical_bytes)

def bounds(doc):
    blocks = [b for f in doc["functions"] for b in f["blocks"]]
    return {"functions":len(doc["functions"]), "blocks":len(blocks),
            "instructions":sum(len(b["ops"]) for b in blocks),
            "max_function_blocks":max(len(f["blocks"]) for f in doc["functions"]),
            "max_block_params":max(len(b["params"]) for b in blocks)}

def replace_selected(actual, old_authored, new_authored, index):
    need(actual["functions"][index] == old_authored["functions"][index],
         "actual selected preflight must equal complete current author body")
    need(len(actual["functions"]) >= len(old_authored["functions"]) ==
         len(new_authored["functions"]), "author function inventory preserved")
    for i, (old,new) in enumerate(zip(old_authored["functions"],new_authored["functions"])):
        if i != index:
            need(old == new, "another authored function changed")
    need(old_authored["functions"][index] != new_authored["functions"][index],
         "zero-table profile must change the target")
    candidate = copy.deepcopy(actual)
    candidate["functions"][index] = copy.deepcopy(new_authored["functions"][index])
    inverse = copy.deepcopy(candidate)
    inverse["functions"][index] = copy.deepcopy(actual["functions"][index])
    need(inverse == actual, "complete actual selected document inverse")
    before,after = bounds(actual),bounds(candidate)
    for key,limit in (("functions",128),("blocks",1536),("instructions",8192),
                      ("max_function_blocks",256),("max_block_params",16)):
        need(before[key] <= limit and after[key] <= limit, "unchanged native bound "+key)
    return candidate

def build(root, read):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from tools import generate_hia_core_admission as core
    from tools import generate_hia_json_canonical as canonical
    from tools.generate_hia_json_decode import source_program as decoder_source
    root = Path(root)
    held = {name: read(root/name, expected) for name, expected in AUTHORITY.items()}
    texts = {"core":core.source_program(), "canonical":canonical.SOURCE+decoder_source()}
    results = {}
    for label,path,module in MODULES:
        actual_raw = held[path]
        actual = json.loads(assemble_program(actual_raw).canonical_bytes)
        need(render_assembly(actual).encode() == actual_raw, "exact selected assembly roundtrip")
        nodes = ast.parse(texts[label]).body
        changed,index,at = transform(nodes)
        authored = compile_document(nodes,module)
        next_authored = compile_document(changed,module)
        candidate = replace_selected(actual,authored,next_authored,index)
        candidate_raw = render_assembly(candidate).encode()
        need(json.loads(assemble_program(candidate_raw).canonical_bytes) == candidate,
             "independent full candidate assembly admission")
        selected_function = actual["functions"][index]["name"]
        need(candidate["functions"][index]["name"] == selected_function, "same entry spelling")
        report = {"source_path":path,"baseline":pin(actual_raw),"candidate":pin(candidate_raw),
                  "preflight_function":selected_function,"source_statement_index":at,
                  "before_bounds":bounds(actual),"after_bounds":bounds(candidate),
                  "only_one_selected_function_changed":True,"whole_author_AST_inverse":True,
                  "whole_actual_document_inverse":True,"old_clear_loop":ORIGINAL_LOOP,
                  "replacement":REPLACEMENT,
                  "guard_scope":"same complete length/overflow guards before first table write",
                  "native_gain_claimed":False,"default_changed":False}
        results[label] = {"old":actual, "new":candidate, "old_raw":actual_raw,
                          "new_raw":candidate_raw, "nodes":nodes,
                          "changed_nodes":changed, "preflight_index":index,"report":report,
                          "old_program":assemble_program(actual_raw),
                          "new_program":assemble_program(candidate_raw)}
    return results

def vm_outcome(program, function, groups, layout, *, expired=None):
    """Independent VM observation of actual bytearray-owned complete buffers.

    Partial physical-overlap models are separate and never passed as a
    memoryview-backed VM owner. No interpreter input invariant is extended.
    """
    from tests.hia_independent_vm import IndependentMachine
    from hepta.hia_program_runtime import _Owner, _View, HIAProgramBudgetExceeded
    data = [bytearray(raw) for raw in groups]
    machine = IndependentMachine(program,2_000_000,64<<20,None,256)
    need(machine.scalar_reference is None, "strict independent interpreter")
    arguments = []
    for i,(which,offset,size,mutable) in enumerate(layout):
        need(0 <= offset <= len(data[which]) and 0 <= size <= len(data[which])-offset,
             "physical VM view range")
        need(offset == 0 and size == len(data[which]), "canonical complete bytearray owner")
        owner = _Owner(-(i+1),data[which])
        view = _View(owner,mutable)
        if expired == ("owner",i): owner.active = False
        if expired == ("view",i): view.active = False
        arguments.append(view)
    try:
        values = machine.invoke(machine.functions[function],arguments)
        outcome = {"kind":"returned","values":values}
    except HIAProgramBudgetExceeded:
        raise
    except BaseException as error:
        outcome = {"kind":type(error).__name__,"message":str(error),
                   "code":getattr(error,"code",None)}
    return outcome,tuple(bytes(x) for x in data),machine.resources(),machine.steps

def paired_vm(pair,label,groups,layout,*,expired=None,expected=None):
    function = pair["report"]["preflight_function"]
    old = vm_outcome(pair["old_program"],function,groups,layout,expired=expired)
    new = vm_outcome(pair["new_program"],function,groups,layout,expired=expired)
    need(old[:3] == new[:3],"full VM return/trap, all backing bytes and resources: "+label)
    if expected is not None:
        need(old[0] == {"kind":"returned","values":[expected]}, "independent expected status "+label)
    row = {"case":label,"module":pair["report"]["source_path"],"layout":[list(v) for v in layout],
           "expired":expired,"inputs":[pin(bytes(v)) for v in groups],"outcome":old[0],
           "all_final_backing_bytes":[pin(v) for v in old[1]],"resources":old[2],
           "old_steps":old[3],"new_steps":new[3],"whole_bytes_equal":True,
           "native_qualified":False,"steps_are_not_performance":True}
    VM_OBSERVATIONS.append(row)
    return old

def alias_prefix_reference(pair,label,groups,layout):
    """Explicit source-prefix byte model; not a VM/native acceptance result.

    Each exact authored prefix is executed with an independent byte-indexed
    model of borrowed ranges. The model stops immediately after table clearing,
    before all unchanged parsing code. Native ABI overlaps remain a later gate.
    """
    def run(nodes,stop):
        data=[bytearray(raw) for raw in groups]
        views=[]
        for which,offset,size,mutable in layout:
            need(0<=offset<=len(data[which]) and 0<=size<=len(data[which])-offset,
                 "model physical view extent")
            views.append((data[which],offset,size,mutable))
        def read(view,index):
            if not 0<=index<view[2]:raise IndexError("model byte read bounds")
            return view[0][view[1]+index]
        def write(view,index,value):
            if not view[3]:raise ValueError("model mutable view required")
            if not 0<=index<view[2]:raise IndexError("model byte write bounds")
            view[0][view[1]+index]=value&255
        def get(view,index):
            result=0
            for j in range(8):result|=read(view,index+j)<<(8*j)
            return result
        def put(view,index,value):
            for j in range(8):write(view,index+j,value>>(8*j))
            return value
        def fill(view,offset,count,value):
            if not view[3]:raise ValueError("model mutable view required")
            if offset<0 or offset>view[2] or count<0 or count>view[2]-offset:
                raise IndexError("model complete fill range")
            for j in range(count):write(view,offset+j,value)
        fn=copy.deepcopy(nodes[pair["preflight_index"]])
        fn.body=fn.body[:stop]+[ast.Return(ast.Constant(0))]
        for arg in fn.args.args:arg.annotation=None
        fn.returns=None
        module=ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))
        namespace={"length":lambda view:view[2],"get":get,"put":put,
                   "choose":lambda condition,yes,no:yes if condition else no,"fill_range":fill}
        exec(compile(module,"<exact-zero-table-prefix-reference>","exec"),namespace)
        result=namespace["preflight"](*views)
        return result,tuple(bytes(value) for value in data)
    at=pair["report"]["source_statement_index"]
    before=run(pair["nodes"],at+2)
    after=run(pair["changed_nodes"],at+1)
    need(before==after,"complete source-prefix alias model bytes "+label)
    ALIAS_PREFIX_OBSERVATIONS.append({"case":label,"module":pair["report"]["source_path"],
        "inputs":[pin(bytes(x)) for x in groups],"layout":[list(v) for v in layout],
        "returned":before[0],"all_final_backing_bytes":[pin(v) for v in before[1]],
        "scope":"exact authored prefix through clearing only; explicit byte-reference model",
        "actual_VM":False,"native_qualified":False,"complete_backing_bytes_equal":True})
    return before
