#!/usr/bin/env python3
"""Author a selected HIA hia_describe body; storage and opcode catalog stay named foreign owners."""
from __future__ import annotations
import argparse, ast, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
 sys.path.insert(0, str(ROOT))
SOURCE_PATH="examples/hia_bootstrap/agent_describe.hepta"
FIELDS=("phase","arguments","environment","language_profile","language_artifact",
"catalog_sha256","manifest","profiles","profile_artifacts","resources",
"hosted_scalar","checked_execution","hosted_scalar_proof",
"section","cursor","backend_profile","language_schema","observation_key","max_bytes",
"id","sha256","uri","backend","artifact","lowering","target","validation","plan",
"validation_scalar_calls","tool_catalog","schema_registry","assembly_grammar",
"core_language","language_registry","language_registry_guide","module_interfaces_guide",
"module_packages_guide","scalar_cfg_optimization_guide","resource_cfg_optimization_guide",
"byte_bootstrap_guide","self_hosting_core_guide","self_hosting_core_support",
"machine_validation_guide","proof_contract_guide","scalar_call_validation",
"scalar_call_validation_guide","scalar_call_execution_guide","buffer_lifecycle_guide",
"typed_scalar_modules_guide","examples","verification_examples","diagnostics",
"plan_schema","machine_plan_guide","macro_policy","macro_policy_guide",
"hosted_arm64_object_guide","checked_release","checked_release_objective",
"hosted_arm64_object_proof_guide")
SECTIONS=("manifest","language","backend","examples","diagnostics","plans")
LANGUAGES=tuple("hepta.hia.program.v"+str(i) for i in range(1,10))
ERRORS={
"custody":("E_HIA_DESCRIBE_NATIVE_CUSTODY","native discovery input or foreign result differs","stop"),
"cursor":("E_HIA_CURSOR","discovery has no further page for this bounded manifest","correct_input"),
"profile":("E_HIA_PROFILE","requested backend profile is unavailable","correct_input"),
"typed":("E_HIA_PROFILE","typed scalar modules are a source-tree component, not an installed Agent backend; request manifest or backend without backend_profile and read typed_scalar_modules_guide","choose_supported_profile")}
ENTRY=r'''
def agent_describe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    bound = (length(s) + 1) >> 1
    bound = bound + 1
    if bound > 262144:
        bound = 262144
    if length(s) > 8388608 or length(o) < 16777728 or length(w) < 64 + bound * 56 + length(s) + 32768:
        return 4294967293
    put(o, 48, 262144)
    put(o, 56, 128)
    status = widen(decode_json(s, w, o))
    if status >= 4294967000:
        return status
    index = 0
    while index < get(w, 8):
        record = 64 + index * 56
        if get(w, record) == 7:
            if widen(decimal_convert(s, w, get(w, record + 24), get(w, record + 32))) != 8:
                return 4294967293
        index = index + 1
    result = describe_fields(s, o, w)
    restore_order(w)
    return result

def fail(o:mutbuf, w:mutbuf, code:u64) -> u64:
    put(w, 56, 0)
    if code == 1:
        error_cursor(o, w)
    elif code == 2:
        error_profile(o, w)
    elif code == 3:
        error_typed(o, w)
    else:
        error_custody(o, w)
    return get(w, 56)

def named(w:mutbuf, node:u64, which:u64) -> u64:
    if kind(w, node) != 4:
        return 0
    start = get(w, 64 + node * 56 + 24)
    size = get(w, 64 + node * 56 + 32)
    if which == 1:
        return section_code(w, start, size)
    if which == 2:
        return language_code(w, start, size)
    if which == 3:
        return forbidden_profile(w, start, size)
    return catalog_code(w, start, size)

def describe_fields(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    if exact_keys(w, 0, 62, 5) == 0:
        return fail(o, w, 0)
    p = length(w) - 32768
    phase = field(w, 0, @phase@)
    arguments = field(w, 0, @arguments@)
    environment = field(w, 0, @environment@)
    if kind(w, phase) != 3 or get(w, 64 + phase * 56 + 32) != 1:
        return fail(o, w, 0)
    phase_value = byte(s, get(w, 64 + phase * 56 + 24))
    if phase_value != 48 and phase_value != 49:
        return fail(o, w, 0)
    if kind(w, arguments) != 6 or kind(w, environment) != 6:
        return fail(o, w, 0)
    catalog = field(w, environment, @catalog_sha256@)
    if named(w, catalog, 4) != 1:
        return fail(o, w, 0)
    profiles = field(w, environment, @profiles@)
    profile = field(w, profiles, @backend@)
    if field(w, arguments, @cursor@) != 18446744073709551615:
        return fail(o, w, 1)
    requested = field(w, arguments, @backend_profile@)
    if requested != 18446744073709551615:
        if string_equal(w, requested, field(w, profile, @id@)) == 0:
            if named(w, requested, 3) == 1:
                return fail(o, w, 3)
            return fail(o, w, 2)
    language = field(w, arguments, @language_schema@)
    language_index = 8
    if language != 18446744073709551615:
        if kind(w, language) != 4:
            return fail(o, w, 0)
        language_index = named(w, language, 2)
    section = named(w, field(w, arguments, @section@), 1)
    if section == 0:
        return fail(o, w, 0)
    key = field(w, arguments, @observation_key@)
    if key != 18446744073709551615 and kind(w, key) != 4:
        return fail(o, w, 0)
    put(w, p, language_index)
    put(w, p + 8, section)
    put(w, p + 16, arguments)
    put(w, p + 24, environment)
    if phase_value == 48:
        if kind(w, field(w, 0, @language_profile@)) != 0 or kind(w, field(w, 0, @language_artifact@)) != 0:
            return fail(o, w, 0)
        put(w, 56, 0)
        text_language_open(o, w)
        if language == 18446744073709551615:
            language_literal(o, w, language_index)
        else:
            if emit_node(s, o, w, language) >= 4294967000:
                return 4294967293
        append_byte(o, w, 125)
        return get(w, 56)
    if language_index == 0:
        return fail(o, w, 0)
    language_profile = field(w, 0, @language_profile@)
    language_artifact = field(w, 0, @language_artifact@)
    if exact_keys(w, language_profile, @PROFILE_MASK@, 2) == 0 or exact_keys(w, language_artifact, @ARTIFACT_MASK@, 3) == 0:
        return fail(o, w, 0)
    if named(w, field(w, language_profile, @id@), 2) != language_index:
        return fail(o, w, 0)
    if string_equal(w, field(w, language_profile, @sha256@), field(w, language_artifact, @sha256@)) == 0:
        return fail(o, w, 0)
    for_flag = @hosted_scalar@
    while for_flag <= @hosted_scalar_proof@:
        flag = kind(w, field(w, environment, for_flag))
        if flag != 1 and flag != 2:
            return fail(o, w, 0)
        for_flag = for_flag + 1
    return render_result(s, o, w)

def language_literal(o:mutbuf, w:mutbuf, index:u64) -> u64:
    text_language_prefix(o, w)
    append_byte(o, w, 48 + index)
    append_byte(o, w, 34)
    return 0

def resource(s:readbuf, o:mutbuf, w:mutbuf, namespace:u64, code:u64) -> u64:
    p = length(w) - 32768
    environment = get(w, p + 24)
    value = 18446744073709551615
    if namespace == 0:
        value = field(w, environment, @manifest@)
    elif namespace == 1:
        value = field(w, field(w, environment, @resources@), code)
    elif namespace == 2:
        value = field(w, field(w, environment, @profile_artifacts@), code)
    else:
        value = field(w, 0, @language_artifact@)
    if value == 18446744073709551615 or exact_keys(w, value, @ARTIFACT_MASK@, 3) == 0:
        return 1
    if get(w, p + 32) != 0:
        append_byte(o, w, 44)
    if emit_node(s, o, w, value) >= 4294967000:
        return 1
    put(w, p + 32, 1)
    return 0

def render_result(s:readbuf, o:mutbuf, w:mutbuf) -> u64:
    p = length(w) - 32768
    environment = get(w, p + 24)
    arguments = get(w, p + 16)
    profiles = field(w, environment, @profiles@)
    section = get(w, p + 8)
    put(w, 56, 0)
    text_artifacts(o, w)
    emit_node(s, o, w, field(w, profiles, @artifact@))
    text_backends(o, w)
    emit_node(s, o, w, field(w, profiles, @backend@))
    text_catalog(o, w)
    emit_node(s, o, w, field(w, environment, @catalog_sha256@))
    text_languages(o, w)
    emit_node(s, o, w, field(w, 0, @language_profile@))
    text_manifest(o, w)
    emit_node(s, o, w, field(w, environment, @manifest@))
    text_next(o, w)
    key = field(w, arguments, @observation_key@)
    if key != 18446744073709551615:
        text_key(o, w)
        emit_node(s, o, w, key)
    text_resources(o, w)
    put(w, p + 32, 0)
    if base_resources(s, o, w, section) != 0:
        return fail(o, w, 0)
    if kind(w, field(w, environment, @hosted_scalar@)) == 2 and (section == 3 or section == 4 or section == 6):
        if resource(s, o, w, 1, @hosted_arm64_object_guide@) != 0:
            return fail(o, w, 0)
    if section == 3 or section == 4:
        if resource(s, o, w, 1, @checked_release@) != 0:
            return fail(o, w, 0)
        if kind(w, field(w, environment, @checked_execution@)) == 2:
            if resource(s, o, w, 1, @checked_release_objective@) != 0:
                return fail(o, w, 0)
    if section == 3 and field(w, field(w, environment, @profile_artifacts@), @validation_scalar_calls@) != 18446744073709551615:
        if resource(s, o, w, 2, @validation_scalar_calls@) != 0:
            return fail(o, w, 0)
    if kind(w, field(w, environment, @hosted_scalar_proof@)) == 2 and (section == 3 or section == 4):
        if resource(s, o, w, 1, @hosted_arm64_object_proof_guide@) != 0:
            return fail(o, w, 0)
    text_close(o, w)
    if get(w, 56) > 8388608:
        return 4294967293
    return get(w, 56)
'''

BASE=(
 ((0,"manifest"),(1,"tool_catalog")),
 ((1,"schema_registry"),(1,"assembly_grammar"),(1,"core_language"),(3,"language_artifact"),(1,"language_registry"),(1,"language_registry_guide"),(1,"module_interfaces_guide"),(1,"module_packages_guide"),(1,"scalar_cfg_optimization_guide"),(1,"resource_cfg_optimization_guide")),
 ((2,"backend"),(2,"lowering"),(2,"target"),(1,"byte_bootstrap_guide"),(1,"self_hosting_core_guide"),(1,"self_hosting_core_support"),(2,"validation"),(1,"machine_validation_guide"),(1,"proof_contract_guide"),(1,"scalar_call_validation"),(1,"scalar_call_validation_guide"),(1,"scalar_call_execution_guide"),(1,"buffer_lifecycle_guide"),(1,"typed_scalar_modules_guide")),
 ((1,"examples"),(1,"verification_examples")),
 ((1,"diagnostics"),),
 ((2,"plan"),(1,"plan_schema"),(1,"machine_plan_guide"),(1,"macro_policy"),(1,"macro_policy_guide")))
LITERALS={
 "text_language_open":b'{"language_schema":',
 "text_language_prefix":b'"hepta.hia.program.v',
 "text_artifacts":b'{"artifact_profiles":[',
 "text_backends":b'],"backend_profiles":[',
 "text_catalog":b'],"catalog_sha256":',
 "text_languages":b',"language_catalogs":[',
 "text_manifest":b'],"manifest":',
 "text_next":b',"next_cursor":null',
 "text_key":b',"observation_key":',
 "text_resources":b',"resources":[',
 "text_close":b']}'}
def _functions(source,names):
 tree=ast.parse(source)
 found={n.name:ast.get_source_segment(source,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names}
 if set(found)!=set(names):raise ValueError("original explicit HIA support functions changed")
 return "\n".join(found[n] for n in names)

def language_matcher():
 # The original closed nine-language domain shares every prefix byte.
 # Match that complete prefix once; retain exact length and 1..9 admission.
 prefix=b"hepta.hia.program.v"
 if LANGUAGES != tuple(prefix.decode()+str(i) for i in range(1,10)):
  raise ValueError("native describe closed language domain changed")
 source="\ndef language_code(w:mutbuf, start:u64, size:u64) -> u64:\n"
 source+=f"    if size != {len(prefix)+1}:\n        return 0\n"
 for offset in range(0,len(prefix),8):
  part=prefix[offset:offset+8]
  source+=f"    if word_at(w, start + {offset}, {len(part)}) != {int.from_bytes(part,'little')}:\n        return 0\n"
 source+=f"    version = word_at(w, start + {len(prefix)}, 1)\n"
 source+="    if version < 49 or version > 57:\n        return 0\n"
 return source+"    return version - 48\n"

def source_program():
 from tools.generate_hia_agent_journal import matcher,literal,journal_data_source,ENTRY as journal
 from tools.generate_hia_worker_request import ENTRY as worker,canonical_program,decimal_program,format_program,replace_once
 from tools.generate_hia_slot_result import ENTRY as slot
 ids={name:i for i,name in enumerate(FIELDS,1)}
 literals={**LITERALS,**{"error_"+key:json.dumps({"native_error":{"code":v[0],"message":v[1],"retry_action":v[2]}},sort_keys=True,separators=(",",":")).encode() for key,v in ERRORS.items()}}
 source=ENTRY.replace("@PROFILE_MASK@",str((1<<ids["id"])|(1<<ids["sha256"]))).replace("@ARTIFACT_MASK@",str((1<<ids["id"])|(1<<ids["sha256"])|(1<<ids["uri"])))
 for key,value in ids.items():source=source.replace("@"+key+"@",str(value))
 if "@" in source:raise ValueError("unexpanded describe constant")
 base="def base_resources(s:readbuf, o:mutbuf, w:mutbuf, section:u64) -> u64:\n"
 for i,items in enumerate(BASE,1):
  base+=("    if" if i==1 else "    elif")+f" section == {i}:\n"
  for ns,key in items:base+=f"        if resource(s, o, w, {ns}, {ids[key]}) != 0:\n            return 1\n"
 base+="    else:\n        return 1\n    return 0\n"
 canonical=canonical_program()
 canonical=replace_once(canonical,"def serialize(s:readbuf, o:mutbuf, w:mutbuf) -> u64:","def serialize(s:readbuf, o:mutbuf, w:mutbuf, root:u64) -> u64:")
 canonical=replace_once(canonical,"    put(w, 56, 0)\n    node = 0\n","    node = root\n")
 groups=[];lookup="def field_code(w:mutbuf, start:u64, size:u64) -> u64:\n"
 for i in range(0,len(FIELDS),12):
  name="field_group_"+str(i)
  groups.append(matcher(name,FIELDS[i:i+12]))
  lookup+=f"    code = {name}(w, start, size)\n    if code != 0:\n        return code + {i}\n"
 lookup+="    return 0\n"
 catalog=(ROOT/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
 return "\n".join((source,base,_functions(slot.replace("@RESULT_MAGIC@", str(int.from_bytes(b"HIASLRS1", "little"))),("kind","exact_keys","string_equal","emit_node")),
  _functions(journal,("field","word_at")),_functions(worker,("restore_order",)),lookup,*groups,
  matcher("section_code",SECTIONS),language_matcher(),
  matcher("forbidden_profile",("hia.scalar-module-slots.v1-linux-x86_64",)),
  matcher("catalog_code",(hashlib.sha256(catalog).hexdigest(),)),
  *(literal(name,raw) for name,raw in literals.items()),canonical,journal_data_source(),decimal_program(),format_program()))

def document():
 from tools.generate_hia_artifact_publication import document as build
 return build(source_program(),"agent_describe")

def render():
 from hepta.hia_agent_assembly import render_assembly
 from hepta.hia_program import verify_program
 doc=document();verify_program(doc)
 return render_assembly(doc).encode()

def main():
 p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");args=p.parse_args()
 raw=render();path=ROOT/SOURCE_PATH
 if args.check:
  if path.read_bytes()!=raw:raise SystemExit("native describe source differs from its complete author")
 else:path.write_bytes(raw)
 print(SOURCE_PATH,len(raw))
if __name__=="__main__":main()
