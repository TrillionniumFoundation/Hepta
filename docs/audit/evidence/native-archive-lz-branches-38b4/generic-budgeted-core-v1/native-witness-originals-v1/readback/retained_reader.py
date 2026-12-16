"""Independent standard-library readback of existing core compilation originals.

No project import, compiler call, VM, code mapping, target execution or workflow
is performed. All comparisons operate on already produced bytes.
"""
from pathlib import Path
import hashlib
import json
import stat
import struct
import re

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
BUILD = BASE / "native-audit-v1"
CONFIG = json.loads((BUILD / "INPUTS.json").read_bytes())
EMISSION = Path(CONFIG["roles"]["frontend"]["producer_report"]).parent
OUT = BUILD / "attempt001"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def raw(path):
    return path.read_bytes()


def doc(path):
    return json.loads(raw(path))


def fixed(path, expected):
    value = raw(path)
    assert pin(value) == {k: expected[k] for k in ("bytes", "sha256", "git_blob")}, str(path)
    return value


def physical(path):
    s = path.lstat()
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def complete_record(path, expected):
    fixed(path, expected)
    assert stat.S_IMODE(path.lstat().st_mode) == expected["mode"]
    assert physical(path) == expected["physical"]
    for key, value in expected["parents"].items():
        s = Path(key).lstat()
        assert [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid] == value


def source_map(snapshot, root):
    assert snapshot["errors"] == {}
    for name, expected in snapshot["files"].items():
        complete_record(root / name, expected)


def paths_map(snapshot):
    assert snapshot["errors"] == {}
    for path, expected in snapshot["files"].items():
        complete_record(Path(path), expected)


def object_data(data):
    assert data[:7] == b"\x7fELF\x02\x01\x01"
    assert struct.unpack_from("<HHI", data, 16) == (1, 62, 1)
    assert data[48:52] == b"HCP1"
    table = struct.unpack_from("<Q", data, 40)[0]
    assert struct.unpack_from("<3H", data, 58) == (64, 7, 4)
    assert table + 7 * 64 <= len(data)
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, table + i * 64) for i in range(7)]
    for section in sections:
        assert section[4] + section[5] <= len(data)
    text, sym, names, rela = [sections[i] for i in (1, 2, 3, 6)]
    assert text[1:5] == (1, 6, 0, 64)
    assert sym[1] == 2 and sym[6] == 3 and sym[9] == 24 and sym[5] % 24 == 0
    assert names[1] == 3 and rela[1] == 4 and rela[6:8] == (2, 1) and rela[9] == 24 and rela[5] % 24 == 0
    symbols = []
    for offset in range(sym[4], sym[4] + sym[5], 24):
        fields = struct.unpack_from("<IBBHQQ", data, offset)
        name_at = names[4] + fields[0]
        assert fields[0] < names[5]
        end = data.index(b"\0", name_at, names[4] + names[5])
        symbols.append({"name": data[name_at:end].decode("ascii"), "fields": list(fields)})
    relocations = [struct.unpack_from("<QQq", data, offset)
                   for offset in range(rela[4], rela[4] + rela[5], 24)]
    return data[text[4]:text[4] + text[5]], symbols, relocations



def source_function_bodies(value):
    # This is a closed-byte comparison for the pinned source grammar, not a
    # substitute parser or a theorem about arbitrary HIA text.
    matches=list(re.finditer(rb'^fn ([A-Za-z_][A-Za-z0-9_]*)\(',value,re.M))
    rows={}
    for index,match in enumerate(matches):
        name=match.group(1).decode('ascii')
        assert name not in rows
        rows[name]=value[match.start():matches[index+1].start() if index+1<len(matches) else len(value)]
    return rows


def typed_symbol(module,function,signature):
    code={'u64':1,'usize':2,'u32':3,'u8':4,'bool':5,'readbuf':6,'mutbuf':7}
    effect={'read':2,'write':4,'trap':8}
    params=signature['params'];returns=signature['returns']
    assert len(returns)==1 and all(x in code for x in params+returns)
    assert set(signature['effects'])<=set(effect)
    mask=sum(effect[x] for x in signature['effects'])
    return ('.hia_budget_core_slots_v1.m'+format(len(module),'04x')+module+
            'f'+format(len(function),'04x')+function+'p'+format(len(params),'02x')+
            ''.join(format(code[x],'02x') for x in params)+'r'+format(code[returns[0]],'02x')+
            'e'+format(mask,'02x'))


def complete_source_and_interfaces(source,decoded,relocations):
    source_bytes=raw(source/CONFIG['actual_compiler_source'])
    assert pin(source_bytes)['git_blob']=='4bba48ea35f011df44377232ba46595290298138'
    original=source_function_bodies(source_bytes)
    assert set(original)=={'f'+str(i) for i in range(128)}
    requests=doc(OUT/'00-prepare/requests.json')
    core_bytes=raw(OUT/'00-prepare/projection/complete-private-header.core.json')
    assert pin(core_bytes)['git_blob']=='4411ae7de7fb94ac192cdb5e07f388fd7016caa5'
    core=json.loads(core_bytes)
    core_by_name={f['name']:f for f in core['functions']}
    assert len(core_by_name)==128
    signatures={}
    for name,function in core_by_name.items():
        signature={'params':[p['type'] for p in function['params']],
                   'param_names':[p['name'] for p in function['params']],
                   'returns':function['returns'],'effects':function['effects']}
        if 'return_loans' in function:signature['return_loans']=function['return_loans']
        assert requests['actual_signatures'][name]==signature
        signatures[name]=signature
    assert requests['all_128_private_header_functions_projected_once'] is True
    seen={};function_records=[];expected_external_order=[]
    for index,request in enumerate(requests['module_requests']):
        module=request['module'];data=request['json_input'];definitions=data['core']['functions']
        declared_names=[f['name'] for f in definitions]
        actual_body=source_function_bodies(raw(OUT/(f'{index+1:02d}-frontend{index}')/'packet-assembly.hepta'))
        assert list(actual_body)==declared_names
        assert len(definitions)==64
        for function in definitions:
            name=function['name']
            assert name not in seen and function==core_by_name[name]
            assert actual_body[name]==original[name]
            seen[name]=index
            function_records.append({'name':name,'module':index,'original_and_actual_body':pin(original[name])})
        expected_globals={}
        for export in data['exports']:
            name=typed_symbol(module,export['symbol'],signatures[export['local']])
            expected_globals[name]=(18,2,1)
        if index==0:expected_globals['.hia_budget_core_v1_r6m7m7_r3_e0e_p03.f0']=(18,0,1)
        imports={}
        for item in data['imports']:
            signature=signatures[item['symbol']]
            assert {k:item[k] for k in ('params','returns','effects')}=={k:signature[k] for k in ('params','returns','effects')}
            name=typed_symbol(item['module'],item['symbol'],signature)
            expected_globals[name]=(18,2,0);imports[item['alias']]=name
        actual_globals={s['name']:tuple(s['fields'][1:4]) for s in decoded[index][1] if s['fields'][1]==18}
        assert actual_globals==expected_globals
        assert len(imports)==(53 if index==0 else 0)
        for function in definitions:
            for block in function['blocks']:
                for op in block['ops']:
                    if op['op']=='call' and op['attrs']['function'] in imports:
                        expected_external_order.append({'object':index,'symbol':imports[op['attrs']['function']]})
    assert set(seen)==set(original)==set(core_by_name)
    assert [{'object':r['object'],'symbol':r['symbol']} for r in relocations]==expected_external_order
    assert len(expected_external_order)==1116 and len({r['symbol'] for r in relocations})==53
    return {'functions':128,'blocks':sum(len(f['blocks']) for f in core['functions']),
            'operations':sum(len(b['ops']) for f in core['functions'] for b in f['blocks']),
            'original_hia_function_bodies_all_byte_equal_to_actual_frontend_outputs':True,
            'actual_projected_json_functions_all_equal_to_full_original_core':True,
            'all_actual_full_import_interfaces_preserved':True,
            'all_typed_object_global_symbols_equal_actual_source_interfaces':True,
            'all_1116_external_relocations_in_exact_source_call_order':True,
            'external_import_symbols':53,'function_body_pins':function_records}


def main():
    summary = {"schema": "hepta.audit.private-header128-module-independent-readback.v1",
               "status": "FAIL", "project_imported": False, "native_calls_run": 0,
               "target_executed": False, "whole_compiler_qualified": False,
               "physical_disjointness_or_ownership_established": False}
    emission = doc(EMISSION / "RESULT.json")
    assert pin(raw(EMISSION / "RESULT.json"))["git_blob"] == "a2005789107fe005b77a0bc8a99aeb37a93a5c4e"
    assert emission["status"] == "NATIVE_CORE_OWNER_EMISSION_PASS" and len(emission["calls"]) == 9
    assert all(emission[k] is True for k in ("source_unchanged", "frozen_unchanged", "images_unchanged"))
    assert emission["finally_errors"] == {} and emission["generated_target_executed"] is False
    emission_inputs = CONFIG
    assert emission["source_candidate"] == CONFIG["component_producer_source_candidate"]
    assert emission["source_tree"] == CONFIG["component_producer_source_tree"]
    for retained in CONFIG["producer_files"]:
        fixed(Path(retained["path"]), retained)
        assert stat.S_IMODE(Path(retained["path"]).stat().st_mode) == retained["mode"]
    for call in emission["calls"]:
        assert call["returncode"] == 0 and not call["timed_out"] and call["root_reaped"] and not call["group_present_after_cleanup"]
        for suffix, field in (("stdin", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
            fixed(EMISSION / "calls" / (call["label"] + "." + suffix + ".bin"), call[field])
    for role in ("frontend", "object", "linker"):
        core = raw(EMISSION / "calls" / (role + "-core.stdout.bin"))
        assert core == fixed(Path(emission_inputs["canonical_core"][role]["path"]), emission_inputs["canonical_core"][role])
        assert raw(EMISSION / "calls" / (role + "-project.stdin.bin")) == b"[" + core + b',"f0",1]'
        assert raw(EMISSION / "calls" / (role + "-project.stdout.bin")) == raw(EMISSION / "calls" / (role + "-flat.stdin.bin"))
    for name in emission["images"]:
        fixed(EMISSION / "images" / name, emission["images_before"][name])
        assert emission["images_after"][name] == emission["images_before"][name]
    assert raw(EMISSION / "SOURCE_BEFORE.json") == raw(EMISSION / "SOURCE_AFTER.json")
    assert raw(EMISSION / "FROZEN_BEFORE.json") == raw(EMISSION / "FROZEN_AFTER.json")
    retained_source = doc(EMISSION / "SOURCE_BEFORE.json")
    assert not retained_source["errors"] and len(retained_source["files"]) == 147
    for name, row in retained_source["files"].items():
        fixed(Path(CONFIG["source_root"]) / name, row)
        assert stat.S_IMODE((Path(CONFIG["source_root"]) / name).stat().st_mode) == row["mode"]
    # Historical original physical stamps remain evidence data; recovery never
    # claims that these copied files retain the old inode or device identity.
    result = doc(OUT / "RESULT.json")
    assert result["schema"] == "hepta.audit.private-header-module-build-observation.v1"
    assert result["inputs_pin"] == pin(raw(BUILD / "INPUTS.json"))
    assert result["observation_domain"] == "isolated-private-header-128-module-experiment"
    assert result["normal_component_production_created"] is False
    assert result["normal_128_compiler_publication_created"] is False
    assert result["success"] is True and result["completed_native_component_calls"] == 5
    assert result["source_unchanged"] and result["frozen_inputs_unchanged"] and not result["finally_errors"]
    assert result["target_executed"] is False and result["installed_entry_executed"] is False
    phases = ["prepare", "frontend0", "frontend1", "object0", "object1", "link", "inspect"]
    assert [p["phase"] for p in result["phases"]] == phases
    source = Path(doc(BUILD / "INPUTS.json")["source_root"])
    source_initial, frozen_initial = doc(OUT / "SOURCE_INITIAL.json"), doc(OUT / "FROZEN_INITIAL.json")
    assert source_initial == doc(OUT / "SOURCE_FINAL.json")
    assert frozen_initial == doc(OUT / "FROZEN_FINAL.json")
    source_map(source_initial, source)
    paths_map(frozen_initial)
    for index, phase in enumerate(phases):
        path = OUT / (str(index).zfill(2) + "-" + phase)
        process = doc(path / "PROCESS.json")
        assert result["phases"][index] == process
        child = doc(path / "CHILD_RESULT.json")
        assert process["success"] and process["returncode"] == 0 and not process["timed_out"]
        assert process["budget_seconds"] == (60 if phase in ("prepare", "inspect") else 30)
        assert process["term_seconds"] == process["kill_seconds"] == 3
        assert process["root_reaped"] and process["group_absent_after_cleanup"] and process["echild_after_reap"]
        assert not process["group_present_after_wait"] and not process["finally_errors"]
        assert child["success"] and child["native_component_calls"] == (0 if phase in ("prepare", "inspect") else 1)
        assert child["target_executed"] is False and child["installed_entry_executed"] is False
        for filename in ("stdout", "stderr", "SPEC.json", "CHILD_RESULT.json"):
            complete_record(path / filename, process[filename])
        assert doc(path / "SOURCE_BEFORE.json") == doc(path / "SOURCE_AFTER.json") == source_initial
        assert doc(path / "FROZEN_BEFORE.json") == doc(path / "FROZEN_AFTER.json") == frozen_initial
        assert doc(path / "INPUTS_BEFORE.json") == doc(path / "INPUTS_AFTER.json")
        paths_map(doc(path / "INPUTS_AFTER.json"))
        source_map(doc(path / "OUTPUTS.json"), path)
    source_map(doc(OUT / "OUTPUT_MANIFEST.json"), OUT)
    module_paths = [OUT / (f"{3+i:02d}-object{i}") for i in range(2)]
    objects = []
    for i, path in enumerate(module_paths):
        front = OUT / (f"{1+i:02d}-frontend{i}")
        child = doc(path / "CHILD_RESULT.json")
        packet = raw(front / "output.bin")
        assert pin(packet) == child["input_pin"]
        assert fixed(Path(doc(path / "SPEC.json")["input"]["path"]), child["input_pin"]) == packet
        assert packet[:8] == b"HIACPC01"
        objects.append(fixed(path / "output.bin", child["output_pin"]))
    link = OUT / "05-link"
    link_child = doc(link / "CHILD_RESULT.json")
    entry = b".hia_budget_core_v1_r6m7m7_r3_e0e_p03.f0"
    frame = struct.pack("<4Q", int.from_bytes(b"HIACPL01", "little"), 2, len(entry), 3) + entry
    frame += b"".join(struct.pack("<Q", len(o)) + o for o in objects)
    assert raw(link / "normal-link-frame.bin") == frame
    assert link_child["object_pins"] == [pin(o) for o in objects]
    inspect = OUT / "06-inspect"
    payload, image, descriptor = (raw(p) for p in (link / "output.bin", inspect / "linked-image.elf", inspect / "descriptor.bin"))
    assert payload == image + descriptor and len(descriptor) == 256
    words = struct.unpack("<32Q", descriptor)
    assert words[:2] == (int.from_bytes(b"HIACPA01", "little"), 1)
    assert words[2:4] == (len(image), 232) and words[5:7] == (18, 256)
    assert words[8:12] == (3, 16, 3, 14)
    # Entry and RX-end are independently reconstructed below from complete actual
    # object symbols and aligned text extents, not copied old127 byte offsets.
    assert words[12:28] == (6, 7, 7) + (0,) * 13
    assert words[28:] == (int.from_bytes(b"HCP1", "little"), 0, 256, 3)
    assert image[:7] == b"\x7fELF\x02\x01\x01" and image[48:52] == b"HCP1"
    assert image[232:256] == b"\x0f\x0b" + bytes(22)
    decoded = [object_data(o) for o in objects]
    offsets, cursor = [], 256
    for text, _, _ in decoded:
        cursor = (cursor + 15) & ~15
        offsets.append(cursor)
        cursor += len(text)
    assert cursor == words[7]
    definitions = {}
    for i, (_, symbols, _) in enumerate(decoded):
        for symbol in symbols:
            fields = symbol["fields"]
            if fields[1] == 18 and fields[3] == 1:
                assert symbol["name"] not in definitions
                definitions[symbol["name"]] = offsets[i] + fields[4]
    assert definitions[entry.decode("ascii")] == words[4]
    relocations = []
    for i, (text, symbols, relas) in enumerate(decoded):
        amended = bytearray(text)
        for position, info, addend in relas:
            assert info & 0xffffffff == 4 and addend == -4 and position + 4 <= len(text)
            symbol = symbols[info >> 32]
            assert symbol["fields"][3] == 0
            target = definitions[symbol["name"]]
            field = offsets[i] + position
            value = target - field - 4
            assert -(1 << 31) <= value < 1 << 31
            amended[position:position+4] = struct.pack("<i", value)
            relocations.append({"object": i, "offset": position, "linked_field": field,
                                "target": target, "rel32": value, "symbol": symbol["name"]})
        assert image[offsets[i]:offsets[i]+len(text)] == bytes(amended)
    assert len(relocations) == 1116 and [len(x[2]) for x in decoded] == [1116, 0]
    wrapper = image[words[4]:words[4]+18]
    assert wrapper[:5] == b"\x55\x48\x89\xe5\xba" and wrapper[9] == 0xe8 and wrapper[14:] == b"\x31\xc0\xc9\xc3"
    assert struct.unpack_from("<I", wrapper, 5)[0] == ((6 << 20) << 9) | 256
    target = words[4] + 14 + struct.unpack_from("<i", wrapper, 10)[0]
    assert target == 256
    source_relation=complete_source_and_interfaces(source,decoded,relocations)
    requests = doc(OUT / "00-prepare/requests.json")
    prepared = doc(OUT / "00-prepare/CHILD_RESULT.json")
    assert prepared["source_profile"] == CONFIG["source_profile"]
    assert prepared["predecessor_source_pin"] == CONFIG["predecessor_compiler_source_pin"]
    assert raw(OUT / "00-prepare/projection/projection.json") == raw(BASE / "admission-attempt001/candidate.projection.json")
    assert raw(OUT / "00-prepare/requests.json") == raw(BASE / "admission-attempt001/candidate.requests.json")
    for i, name in enumerate(("frontend", "helpers")):
        assert raw(OUT / "00-prepare" / ("module" + str(i) + ".json")) == raw(BASE / ("candidate.compiler_core_" + name + ".request-data.json"))
    helper_name = typed_symbol("compiler_core_helpers", "f127", requests["actual_signatures"]["f127"])
    symbols = [s for s in decoded[1][1] if s["name"] == helper_name]
    assert len(symbols) == 1
    fields = symbols[0]["fields"]
    assert fields[1:4] == [18, 2, 1] and fields[5] > 0 and fields[4] + fields[5] <= len(decoded[1][0])
    helper_text = decoded[1][0][fields[4]:fields[4]+fields[5]]
    helper_relas = [list(r) for r in decoded[1][2] if fields[4] <= r[0] < fields[4]+fields[5]]
    assert helper_relas == []
    helper_at = offsets[1] + fields[4]
    assert image[helper_at:helper_at+len(helper_text)] == helper_text
    core = doc(OUT / "00-prepare/projection/complete-private-header.core.json")
    function = next(f for f in core["functions"] if f["name"] == "f127")
    assert len(function["blocks"]) == 1 and function["blocks"][0]["term"]["op"] == "ret"
    assert [op["op"] for op in function["blocks"][0]["ops"]] == ["int.cast", "buffer.load.u64.le", "const", "bit.and"]
    assert function["params"] == [{"name":"v0","type":"mutbuf"},{"name":"v1","type":"u64"}]
    (HERE / "F127.text.bin").write_bytes(helper_text)
    helper = {"symbol": helper_name, "object_index": 1, "object": pin(objects[1]),
              "object_text_offset": fields[4], "object_file_offset": 64 + fields[4],
              "linked_image_offset": helper_at, "text": pin(helper_text), "text_hex": helper_text.hex(),
              "all_object_relocations_inside_function": helper_relas,
              "incoming_external_relocations": [r for r in relocations if r["symbol"] == helper_name],
              "linked_text_is_full_actual_object_text": True,
              "core": function, "source_cfg_acyclic": True, "source_calls": 0,
              "source_borrow_parameters": ["mutbuf"], "source_scalar_parameters": ["u64"],
              "machine_code_decoder_or_proof_run": False,
              "local_initialization_and_budget_preconditions_still_required": True}
    (HERE / "F127_CODE_RELATION.json").write_text(json.dumps(helper,sort_keys=True,indent=2)+"\n")
    (HERE/"SOURCE_RELATION.json").write_text(json.dumps(source_relation,sort_keys=True,indent=2)+"\n")
    (HERE/"RELOCATIONS.json").write_text(json.dumps(relocations,sort_keys=True,indent=2)+"\n")
    summary.update(source_relation={k:v for k,v in source_relation.items() if k!="function_body_pins"},status="COMPLETE_ORIGINAL_DATA_READBACK_PASS", original_owner_calls=9,
                   original_component_calls=5, original_phases=7, program_termination_proved=False,
                   original_owner_calls_repeated=0, historical_physical_stamps_inherited=False,
                   normal_component_production_or_cold_qualification_claimed=False,
                   private_helper_code_relation=pin(raw(HERE/"F127_CODE_RELATION.json")),
                   complete_source_files=len(source_initial["files"]), frozen_files=len(frozen_initial["files"]),
                   complete_declared_output_files=len(doc(OUT / "OUTPUT_MANIFEST.json")["files"]),
                   all_current_source_and_frozen_full_physical_records_equal=True,
                   object_pins=[pin(o) for o in objects], object_text_offsets=offsets,
                   complete_object_text_with_only_real_relocations_matches_final_image=True,
                   relocations=relocations, wrapper_offset=words[4], wrapper_target=target,
                   root_initial_budget=struct.unpack_from("<I", wrapper, 5)[0],
                   payload=pin(payload), image=pin(image), descriptor=pin(descriptor),
                   owner_result=pin(raw(EMISSION / "RESULT.json")), component_result=pin(raw(OUT / "RESULT.json")))
    (HERE / "READBACK.json").write_text(json.dumps(summary, sort_keys=True, indent=2) + "\n")
    print(json.dumps({k:summary[k] for k in ("status","original_component_calls","original_phases","complete_source_files","frozen_files","image","descriptor","private_helper_code_relation")}, sort_keys=True))


if __name__ == "__main__":
    main()
