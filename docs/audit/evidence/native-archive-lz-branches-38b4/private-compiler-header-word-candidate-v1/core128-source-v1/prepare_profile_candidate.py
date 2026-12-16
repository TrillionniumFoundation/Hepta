"""Create a separate explicit source contract; leave all retained files unchanged."""
from pathlib import Path
import ast,difflib,hashlib,json,time
P=Path(__file__).resolve().parent
O=P/'original'
C=P/'candidate'
R=Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def change(text,old,new,count=1):
 assert text.count(old)==count,(old,text.count(old),count)
 return text.replace(old,new)
original=(O/'hepta/hia_current_budgeted_core_contract.py').read_text()
assert pin(original.encode())['git_blob']=='c0a2ecb0c6b7470450d4aa48a85234cec03bfbe5'
text=original
text=change(text,'"""Complete current-compiler module requests, after one full Core admission.',
'"""Explicit 128-function private-header compiler requests after full Core admission.')
text=change(text,'from . import hia_admitted_core_projection as projection',
'from . import hia_admitted_core_projection as projection\nfrom . import hia_current_budgeted_core_contract as predecessor')
text=change(text,'REQUEST_SCHEMA = "hepta.hia.current-budgeted-core-requests.v1"',
'REQUEST_SCHEMA = "hepta.hia.private-header-core-requests.v1"')
text=change(text,'CURRENT_PROFILE = "hepta.hia.current-compiler-complete-modules.v1"',
'CURRENT_PROFILE = "hepta.hia.private-header-compiler-complete-modules.v1"')
text=change(text,'CURRENT_SOURCE = projection.CURRENT_SOURCE',"""CURRENT_SOURCE = {
    "path": "examples/hia_bootstrap/selfhost_private_header_word.hepta",
    "bytes": 477549,
    "sha256": "04cdb3aa1baf9cb0da7f14a58b47e30d74207cc637e62c38500d664578e0e2a7",
    "git_blob": "4bba48ea35f011df44377232ba46595290298138",
}
PREDECESSOR_SOURCE = dict(predecessor.CURRENT_SOURCE)
PREDECESSOR_CORE = {
    "bytes": 1189419,
    "sha256": "93397443abc75f0719edd595753ee79022a5f7e48e9c930f9b99b40706293b61",
    "git_blob": "aa9e47ca8e17fa67f7c6d16584a9ccc260e7e1ad",
}
CANDIDATE_CORE = {
    "bytes": 1190239,
    "sha256": "a9920787af573ecae4ae11030d4a1c3f4de08c641cf738e1447dfdfda6b79ff6",
    "git_blob": "4411ae7de7fb94ac192cdb5e07f388fd7016caa5",
}
PRIVATE_HELPER = {
    "bytes": 640,
    "sha256": "bf0f9b117be142e1a71d5176152fb46e70bcae9df6fd01f5bd0db4ba5c645a59",
    "git_blob": "2dc8f8a348cfd5ec1569e8aa113124458ae68df2",
}
PRIVATE_READ_OFFSETS = {0:6, 8:49, 24:8, 40:39, 56:41, 80:5, 88:11,
                        96:5, 112:3, 120:4, 224:4, 240:2, 248:2}
""".rstrip())
text=change(text,'CurrentBudgetedCoreRejected','PrivateHeaderCoreRejected',3)
text=change(text,'len(functions) == 127','len(functions) == 128',2)
text=change(text,'all_127_current_functions_projected_once','all_128_private_header_functions_projected_once')
old_project="""def project_current_compiler_core(source_bytes):
    raw = projection._bytes(source_bytes, "current compiler source")
    _require(_pin(raw) == {k: CURRENT_SOURCE[k] for k in ("bytes", "sha256", "git_blob")},
             "current source differs from the fixed complete-compiler profile")
    admitted = projection.assemble_program(raw)
    partition = _partition(admitted.as_dict())
    return projection._project_checked(admitted, _wire(partition),
                                       {"kind": CURRENT_PROFILE, "source": dict(CURRENT_SOURCE)})
"""
new_project="""def _admit_inverse_relation(admitted, baseline):
    current = admitted.canonical_bytes
    previous = baseline.canonical_core
    _require(_pin(current) == CANDIDATE_CORE and _pin(previous) == PREDECESSOR_CORE,
             "full current or retained admitted Core differs")
    inverse = admitted.as_dict()
    functions = inverse["functions"]
    _require(len(functions) == 128 and functions[-1]["name"] == "f127"
             and _pin(_wire(functions[-1])) == PRIVATE_HELPER,
             "private helper is not the complete fixed word-load/mask function")
    offsets, sites = {}, []
    for function in functions[:-1]:
        for block in function["blocks"]:
            constants = {op["out"][0]["name"]: op["attrs"]["value"]
                         for op in block["ops"] if op["op"] == "const"}
            for oi, operation in enumerate(block["ops"]):
                if operation["op"] == "call" and operation["attrs"]["function"] == "f127":
                    _require(len(operation["args"]) == 2
                             and operation["args"][1] in constants,
                             "private helper requires its actual block-local fixed offset")
                    offset = constants[operation["args"][1]]
                    _require(type(offset) is int and offset in PRIVATE_READ_OFFSETS
                             and 0 <= offset and offset + 8 <= 256,
                             "private load leaves the locally initialized header")
                    offsets[offset] = offsets.get(offset, 0) + 1
                    sites.append({"function": function["name"], "block": block["id"],
                                  "operation": oi, "offset": offset})
                    operation["attrs"]["function"] = "f39"
    _require(offsets == PRIVATE_READ_OFFSETS and len(sites) == 179,
             "the complete private fixed read domain differs")
    functions.pop()
    _require(_wire(inverse) == previous,
             "retargeting 179 reads and removing the helper must restore all retained Core bytes")
    return {"predecessor_source": dict(PREDECESSOR_SOURCE),
            "predecessor_core": _pin(previous), "candidate_core": _pin(current),
            "retargeted_call_sites": sites, "removed_helper": dict(PRIVATE_HELPER),
            "complete_canonical_inverse_equal": True,
            "generic_f39_and_eight_names_table_calls_unchanged": True,
            "read_precondition": {
                "public_entry": "f0", "workspace_minimum_bytes": 1048576,
                "local_initialization": "f0 b8 operation 5 fills workspace [0,256) before any reachable private read",
                "retained_initialization_source": "complete inverse preserves the f0 prefix and all resource forwarding",
                "caller_zero_fill_required_for_this_rewrite": False,
                "live_readable_writable_extent_and_no_external_invalidation_required": True,
                "uninitialized_high_bytes_justified_by_mask": False,
                "arbitrary_external_private_helper_calls_qualified": False},
            "budget_equivalence_proved": False, "full_compiler_equivalence_proved": False}


def project_private_header_compiler_core(source_bytes, predecessor_source_bytes):
    raw = projection._bytes(source_bytes, "private-header compiler source")
    _require(_pin(raw) == {k: CURRENT_SOURCE[k] for k in ("bytes", "sha256", "git_blob")},
             "source differs from the explicit private-header compiler profile")
    # Retain the complete original profile and actual original admission.
    baseline = predecessor.project_current_compiler_core(predecessor_source_bytes)
    admitted = projection.assemble_program(raw)
    inverse = _admit_inverse_relation(admitted, baseline)
    partition = _partition(admitted.as_dict())
    return projection._project_checked(admitted, _wire(partition),
        {"kind": CURRENT_PROFILE, "source": dict(CURRENT_SOURCE),
         "predecessor_source": dict(PREDECESSOR_SOURCE), "inverse_core_relation": inverse})
"""
text=change(text,old_project,new_project)
text=change(text,'def check_current_core_projection(source_bytes, projection_bytes):',
'def check_private_header_core_projection(source_bytes, predecessor_source_bytes, projection_bytes):')
text=change(text,'expected = project_current_compiler_core(source_bytes)',
'expected = project_private_header_compiler_core(source_bytes, predecessor_source_bytes)')
text=change(text,'def prepare_current_core_object_requests(source_bytes, projection_bytes):',
'def prepare_private_header_core_object_requests(source_bytes, predecessor_source_bytes, projection_bytes):')
text=change(text,'checked = check_current_core_projection(source_bytes, projection_bytes)',
'checked = check_private_header_core_projection(source_bytes, predecessor_source_bytes, projection_bytes)')
text=change(text,'"source": dict(CURRENT_SOURCE), "projection": _pin(checked.projection_bytes),',
'"source": dict(CURRENT_SOURCE), "source_profile": CURRENT_PROFILE,\n        "predecessor_source": dict(PREDECESSOR_SOURCE),\n        "inverse_core_relation": plan["origin"]["inverse_core_relation"],\n        "projection": _pin(checked.projection_bytes),')
text=change(text,'"frame_formula": "(local_slots + 2) * 16 + 640",',
'"frame_formula": "(maximum_dense_ssa_index + 2) * 16 + 640",')
text=change(text,'def check_current_core_object_requests(source_bytes, projection_bytes, request_bytes):',
'def check_private_header_core_object_requests(source_bytes, predecessor_source_bytes, projection_bytes, request_bytes):')
text=change(text,'expected = prepare_current_core_object_requests(source_bytes, projection_bytes)',
'expected = prepare_private_header_core_object_requests(source_bytes, predecessor_source_bytes, projection_bytes)')
# Both API source files are independent additions, not a widened old profile.
cli=(O/'tools/prepare_hia_current_budgeted_core_requests.py').read_text()
cli=change(cli,'complete 127-function compiler','complete 128-function private-header compiler')
cli=change(cli,'hepta.hia_current_budgeted_core_contract','hepta.hia_private_header_core_contract')
cli=change(cli,'prepare_current_core_object_requests','prepare_private_header_core_object_requests',2)
cli=change(cli,'parser.add_argument("--source", required=True, type=Path)',
'parser.add_argument("--source", required=True, type=Path)\n    parser.add_argument("--predecessor-source", required=True, type=Path)')
cli=change(cli,'bounded_file(args.source), bounded_file(args.projection))',
'bounded_file(args.source), bounded_file(args.predecessor_source), bounded_file(args.projection))')
files={'hepta/hia_private_header_core_contract.py':text.encode(),
 'tools/prepare_hia_private_header_core_requests.py':cli.encode(),
 'examples/hia_bootstrap/selfhost_private_header_word.hepta':(R/'candidate.hepta').read_bytes()}
for path,raw in files.items():
 target=C/path;target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('xb') as stream:stream.write(raw)
# Plain AST / byte comparisons only. Do not import any project or execute target data.
base_ast=ast.parse(original);new_ast=ast.parse(text)
def functions(t,s):
 lines=s.splitlines(keepends=True)
 return {n.name:''.join(lines[n.lineno-1:n.end_lineno]) for n in t.body if isinstance(n,ast.FunctionDef)}
bf,nf=functions(base_ast,original),functions(new_ast,text)
common=sorted(set(bf)&set(nf));equal=[n for n in common if bf[n]==nf[n]]
assert '_core_function' in equal and '_resource_positions' in equal
assert '_partition' in common and nf['_partition'].replace('len(functions) == 128','len(functions) == 127')==bf['_partition']
assert pin((O/'hepta/hia_current_budgeted_core_contract.py').read_bytes())['git_blob']=='c0a2ecb0c6b7470450d4aa48a85234cec03bfbe5'
diff=''.join(difflib.unified_diff(original.splitlines(keepends=True),text.splitlines(keepends=True),
 fromfile='retained/hepta/hia_current_budgeted_core_contract.py',tofile='candidate/hepta/hia_private_header_core_contract.py'))
(P/'CONTRACT.diff').write_text(diff)
(P/'REQUEST_CLI.diff').write_text(''.join(difflib.unified_diff((O/'tools/prepare_hia_current_budgeted_core_requests.py').read_text().splitlines(keepends=True),cli.splitlines(keepends=True),fromfile='retained/prepare_hia_current_budgeted_core_requests.py',tofile='candidate/prepare_hia_private_header_core_requests.py')))
result={'status':'SOURCE_CANDIDATE_STATIC_PREPARED_UNEXECUTED','source_base':'4a53fcfef34719ba55cb6491a5e1b84117e1d40f',
 'retained_contract':pin(original.encode()),'candidate_files':{p:pin(r) for p,r in files.items()},
 'shared_function_names':common,'shared_functions_byte_equal':equal,
 'partition_only_inventory_count_changed':True,'old_profile_unchanged':True,
 'component_abi_namespace_and_budget_unchanged':True,'new_profile_native_qualified':False,
 'project_imports':0,'native_calls':0}
(P/'CANDIDATE_STATIC.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print(json.dumps(result,ensure_ascii=False,sort_keys=True))
