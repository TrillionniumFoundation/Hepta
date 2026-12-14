"""Source controls for complete, separate keyword compiler profiles."""
from __future__ import annotations
import ast
from copy import deepcopy
import gzip
from hashlib import sha1,sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from hepta.hia_agent_assembly import assemble_program
from tools import generate_hia_selfhost as general_author
from tools import generate_hia_selfhost_keyword_modules as candidate
from tools import hia_selfhost_keyword_author as authors
from tools import hia_selfhost_keyword_profiles as profiles
from tools.hia_selfhost_keyword_profiles import V1,GENERAL,select
from tools.hia_selfhost_limits import MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS

class KeywordExplicitProfileTests(unittest.TestCase):
    def test_complete_retained_source_and_helpers_are_independent_of_current_author(self):
        record=authors.retained_source_record()
        archive=json.loads(gzip.decompress((profiles.ROOT/profiles.V1_INPUTS_PATH).read_bytes()))
        self.assertEqual(set(archive),set(record["source_inputs"]))
        self.assertEqual(len(archive),28)
        for name,row in archive.items():
            with self.subTest(source=name):
                raw=row["text"].encode()
                self.assertEqual({k:v for k,v in row.items() if k!="text"},record["source_inputs"][name])
                self.assertEqual(len(raw),row["bytes"])
                self.assertEqual(sha256(raw).hexdigest(),row["sha256"])
                self.assertEqual(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),row["git_blob"])
        self.assertEqual(sha256(authors.retained_baseline_bytes()).hexdigest(),profiles.V1_BASELINE_SHA256)
        with patch.object(general_author,"source_program",side_effect=AssertionError("current author used")), \
                patch.object(general_author,"W",{"not-the-retained-table":999}):
            self.assertEqual(authors.source_text(V1),record["source_program"])
            self.assertEqual(len(candidate.semantic_nodes(V1)),len(record["function_names"]))
        self.assertFalse(record["qualification_transferred"])
        self.assertFalse(record["native_executed"])

    def test_general_complete_table_and_new_constant_workspace_do_not_overlap(self):
        selected=select(GENERAL)
        self.assertEqual(dict(selected.word_tokens),general_author.W)
        self.assertEqual((selected.record_count,selected.token_min,selected.token_max),(106,300,405))
        self.assertEqual((selected.table_start,selected.table_end,selected.table_bytes),(1035032,1040712,5680))
        self.assertEqual(general_author.CONST_VALUES,1016600)
        self.assertEqual(general_author.CONST_FLAGS+2048,selected.table_start)
        self.assertEqual(general_author.SCHEMA_STATE+8,general_author.CONST_VALUES)
        raw=candidate.table_bytes(GENERAL)
        self.assertEqual(struct.unpack_from("<8Q",raw),selected.header_words)
        found={};at=selected.record_start
        for length in range(33):
            begin,count=struct.unpack_from("<2Q",raw,64+length*16)
            self.assertEqual(begin,at)
            for _ in range(count):
                offset=at-selected.table_start
                size,token=struct.unpack_from("<2Q",raw,offset)
                word=raw[offset+16:offset+16+size]
                self.assertEqual(size,length)
                self.assertEqual(raw[offset+16+size:offset+48],bytes(32-size))
                self.assertNotIn(word,found)
                found[word]=token;at+=48
        self.assertEqual(at,selected.table_end)
        self.assertEqual(found,{k.encode():v for k,v in general_author.W.items()})
        self.assertLessEqual(selected.table_end,1<<20)
        for name,start,size in selected.workspace_regions:
            self.assertLessEqual(start+size,selected.table_start,name)
        self.assertTrue(set(select(V1).source_paths.values()).isdisjoint(selected.source_paths.values()))

    def test_general_parser_and_checker_inverse_preserves_all_unselected_functions(self):
        original=ast.parse(authors.source_text(GENERAL)).body
        changed=candidate.semantic_nodes(GENERAL)
        self.assertEqual([n.name for n in original],[n.name for n in changed])
        for before,after in zip(original,changed):
            if before.name not in ("compile","keyword","next_token"):
                self.assertEqual(ast.dump(before),ast.dump(after),before.name)
        scanner=deepcopy(next(n for n in changed if n.name=="next_token"))
        calls=[n for n in ast.walk(scanner) if isinstance(n,ast.Call)
               and isinstance(n.func,ast.Name) and n.func.id=="keyword"]
        self.assertEqual(len(calls),1)
        self.assertEqual(ast.dump(calls[0].args[1]),ast.dump(ast.Name(id="w",ctx=ast.Load())))
        del calls[0].args[1]
        self.assertEqual(ast.dump(scanner),ast.dump(next(n for n in original if n.name=="next_token")))
        body=deepcopy(changed[0].body)
        guard=ast.parse(candidate.initialization_guard(GENERAL)).body
        self.assertEqual([ast.dump(n) for n in body[5:5+len(guard)]],[ast.dump(n) for n in guard])
        del body[5:5+len(guard)]
        self.assertEqual([ast.dump(n) for n in body],[ast.dump(n) for n in original[0].body])

    def test_general_generated_components_bind_current_author_and_original_caps(self):
        result=candidate.generate(check=True,profile=GENERAL)
        self.assertEqual(result["source_identity"],authors.source_identity(GENERAL))
        baseline,_=general_author.document()
        counts=candidate.counts(baseline)
        for component in select(GENERAL).source_paths:
            row=result[component]
            self.assertLessEqual(row["functions"],MAX_FUNCTIONS)
            self.assertLessEqual(row["blocks"],MAX_BLOCKS)
            self.assertLessEqual(row["instructions"],MAX_INSTRUCTIONS)
            self.assertLessEqual(row["maximum_SSA_names_per_function"],2048)
            self.assertTrue(all(fn["blocks"]<=256 for fn in row["per_function"]))
            checked=assemble_program((candidate.ROOT/row["path"]).read_bytes())
            self.assertEqual(checked.as_dict()["schema"],"hepta.hia.program.v9")
        self.assertEqual(result["semantic"]["functions"],counts["functions"])
        self.assertLess(result["semantic"]["instructions"],counts["instructions"])
        self.assertLess(result["semantic"]["blocks"],counts["blocks"])
        self.assertFalse(result["source_identity"]["qualification_transferred"])

    def test_fresh_v1_baseline_submits_complete_retained_source_to_current_compiler(self):
        from tools import build_hia_selfhost_keyword_bundle as builder
        directory,compiler,compiled=Path("owned-output"),Path("matching-current-B3"),Path("new-v1")
        with patch.object(builder,"compile_stage",return_value=(compiled,{"scope":"source-control"})) as native:
            self.assertEqual(builder.build_profile_baseline(directory,compiler,profile=V1)[0],compiled)
            native.assert_called_once_with(directory,"retained-v1-baseline",compiler,authors.retained_baseline_bytes())
        with patch.object(builder,"compile_stage") as native:
            self.assertEqual(builder.build_profile_baseline(directory,compiler,profile=GENERAL),(compiler,None))
            native.assert_not_called()

    def test_unknown_profiles_refuse_before_source_or_execution(self):
        from tools import build_hia_selfhost_keyword_bundle as builder
        from tools import qualify_hia_selfhost_keyword_bundle as qualifier
        for unknown in ("","keyword-modules-v2","classic",True,{},[]):
            with self.subTest(profile=unknown),patch.object(builder,"current_sources") as read, \
                    patch.object(builder,"compile_stage") as native:
                for call in (
                    lambda: select(unknown),
                    lambda: candidate.document("semantic",profile=unknown),
                    lambda: builder.build(Path("uncreated"),Path("compiler"),Path("cold"),profile=unknown),
                    lambda: qualifier.qualify(Path("uncreated"),Path("compiler"),Path("cold"),profile=unknown),
                ):
                    with self.assertRaises(ValueError):call()
                read.assert_not_called();native.assert_not_called()

    def test_child_cross_profile_request_refuses_before_image_mapping(self):
        from tools import hia_selfhost_keyword_child as child
        for name in profiles.PROFILES:
            selected=select(name);other=GENERAL if name==V1 else V1
            self.assertEqual(child.profile_identity(child.selected_profile(name)),selected.observer_identity)
            valid={"schema":"hepta.hia.keyword-module-observer-request.v1",
                   "profile":name,"profile_identity":selected.observer_identity,
                   "images":{"bundle":{"path":"/not-opened","sha256":"0"*64,"keyword_profile":name}},
                   "cases":[{"id":"unexecuted"}],"output":"/not-created"}
            self.assertEqual(child.admit_request_profile(valid).name,name)
            mutations=[]
            changed=deepcopy(valid);changed["profile"]=other;mutations.append(changed)
            changed=deepcopy(valid);changed["profile_identity"]["table_end"]+=1;mutations.append(changed)
            changed=deepcopy(valid);changed["images"]["bundle"]["keyword_profile"]=other;mutations.append(changed)
            changed=deepcopy(valid);changed["profile"]="unknown";mutations.append(changed)
            changed=deepcopy(valid);del changed["profile"];del changed["profile_identity"];mutations.append(changed)
            with tempfile.TemporaryDirectory() as temporary:
                request=Path(temporary)/"request.json"
                for index,changed in enumerate(mutations):
                    request.write_text(json.dumps(changed))
                    with self.subTest(profile=name,mutation=index), \
                            patch.object(child.sys,"argv",["observer",str(request)]), \
                            patch.object(child.resource,"setrlimit"), \
                            patch.object(child,"load_image") as mapping,self.assertRaises(ValueError):
                        child.main()
                    mapping.assert_not_called()

    def test_general_child_captures_full_table_constant_area_and_tail(self):
        from tools import hia_selfhost_keyword_child as child
        selected=select(GENERAL);calls=[]
        def initializer(s,n,o,c,w,extent):
            w[selected.table_start]=b"A";w[selected.table_end-1]=b"Z";calls.append("init")
            return selected.table_bytes
        def entry(s,n,o,c,w,extent):
            self.assertEqual(w[selected.table_start],b"A");self.assertEqual(w[selected.table_end-1],b"Z")
            w[selected.table_end-1]=b"Y";w[general_author.CONST_FLAGS]=b"C";w[child.LIMIT+7]=b"T"
            calls.append("entry");return 0
        row=child.invoke(entry,b"HIA",capacity=17,fill=0,initializer=initializer,
                         include_table_hex=True,workspace_size=child.LIMIT+64,profile=GENERAL)
        self.assertEqual(calls,["init","entry"])
        self.assertEqual(len(bytes.fromhex(row["table_hex"])),5680)
        self.assertEqual(bytes.fromhex(row["table_hex"])[-1:],b"Y")
        self.assertFalse(row["table_preserved_by_entry"])
        self.assertFalse(row["workspace_outside_table_unchanged"])
        self.assertFalse(row["workspace_after_required_span_unchanged"])
        self.assertTrue(row["source_unchanged"]);self.assertTrue(row["output_unchanged"])

    def test_reference_and_names_profiles_cannot_be_exchanged(self):
        from tools import hia_selfhost_references as refs
        from tools import hia_selfhost_keyword_names as names
        data={"source_control_fixture":True};reports=[]
        for profile in (refs.CLASSIC,V1,GENERAL):
            report={"schema":refs.profile_schema(profile),"family":"keyword","before_B0":True,
                    "source_manifest_sha256":"identity","reference":data,
                    "reference_sha256":refs.digest(data),"worker_pid":1}
            if profile!=refs.CLASSIC:report["profile"]=profile
            self.assertEqual(refs.validate_envelope(report,"keyword","identity",profile),data)
            reports.append((profile,report))
        for old,report in reports:
            for selected in (refs.CLASSIC,V1,GENERAL):
                if old!=selected:
                    with self.subTest(old=old,selected=selected),self.assertRaises(ValueError):
                        refs.validate_envelope(report,"keyword","identity",selected)
        ordinary={"cases":[],"refusals":[],"equal_hash_control":{}}
        raw=(json.dumps(ordinary,sort_keys=True,indent=2)+"\n").encode()
        for profile in (V1,GENERAL):
            component={"schema":names.REFERENCE_SCHEMA,"before_B1":True,"keyword_profile":profile,
                       "ordinary":ordinary,"ordinary_reference_sha256":names.digest(raw),
                       "components":{"original":{},"modified":{}}}
            payload={"schema":names.ORACLE_SCHEMA,"before_B1":True,"keyword_profile":profile,
                     "ordinary_reference":ordinary,"component_reference":component}
            with tempfile.TemporaryDirectory() as temporary:
                first,second=Path(temporary)/"ordinary",Path(temporary)/"component"
                with self.assertRaises(ValueError):
                    names.materialize_reference(payload,first,second,profile=GENERAL if profile==V1 else V1)
                self.assertFalse(first.exists());self.assertFalse(second.exists())

    def test_frame_and_component_schema_profiles_remain_closed(self):
        from tools import build_hia_selfhost_keyword_bundle as builder
        from tools.hia_selfhost_keyword_delivery_cases import profile_source
        for profile in (V1,GENERAL):
            layout=select(profile);wire=builder.frame(b"A",b"B",profile=profile)
            self.assertEqual(struct.unpack("<4Q",wire[:32]),(layout.frame_magic,1,1,layout.version))
            self.assertEqual(wire[32:],b"AB")
            other=GENERAL if profile==V1 else V1
            self.assertNotEqual(wire,builder.frame(b"A",b"B",profile=other))
            for output in ("flat","elf-object","elf-executable"):
                word=struct.unpack_from("<Q",builder.frame(b"A",b"B",profile=profile,output_format=output),24)[0]
                self.assertEqual(word&0xffffffff,layout.version)
        source=b"hia-asm.v1 hepta.hia.program.v9 selfhost\n"
        with self.assertRaises(ValueError):profile_source(source,"selfhost_elf",keyword_profile=V1)
        self.assertEqual(profile_source(source,"selfhost_elf",keyword_profile=GENERAL),
                         b"hia-asm.v1 hepta.hia.program.v9 selfhost_elf\n")


class RetainedKeywordFixtureSourceTests(unittest.TestCase):
    def test_archive_contains_full_source_and_closed_import_inventory(self):
        from tools import hia_selfhost_keyword_fixtures as fixture
        raw,record=fixture._record()
        self.assertEqual(sha256(raw).hexdigest(),fixture.ARCHIVE_SHA256)
        self.assertEqual(len(record["files"]),38)
        paths=set(record["files"])
        allowed=set(fixture._EXTERNAL_TOOLS)
        for path,row in record["files"].items():
            source=row["text"].encode()
            self.assertEqual(sha1(b"blob "+str(len(source)).encode()+b"\0"+source).hexdigest(),row["git_blob"])
            for node in ast.walk(ast.parse(source)):
                names=[]
                if isinstance(node,ast.Import):
                    names=[item.name for item in node.names if item.name.startswith("tools.")]
                elif isinstance(node,ast.ImportFrom) and node.module:
                    if node.module=="tools":
                        names=["tools."+item.name for item in node.names]
                    elif node.module.startswith("tools."):
                        names=[node.module]
                for name in names:
                    self.assertTrue(name in allowed or name.replace(".","/")+".py" in paths,(path,name))
                if isinstance(node,ast.ImportFrom):
                    self.assertFalse(any(x.name in ("NATIVE_OBSERVER","NATIVE_LINKED_OBSERVER") for x in node.names),path)
        self.assertFalse(record["reference_results_retained"])
        self.assertFalse(record["qualification_transferred"])

    def test_complete_retained_author_and_tuple_cli_tail_domains(self):
        import re
        from tools import hia_selfhost_keyword_fixtures as fixture
        from tools import hia_selfhost_multi_results as current_multi
        from tools import qualify_hia_selfhost_cli as current_cli
        def result_counts(rows):
            return {0 if not fields.strip() else len(fields.split(","))
                    for row in rows for fields in re.findall(r"->\s*\(([^)]*)\)",row["source"])}
        with fixture._RetainedScope() as scope:
            author=scope.module("tools.generate_hia_selfhost")
            self.assertEqual(author.source_program(),authors.retained_source_record()["source_program"])
            self.assertEqual(tuple(author.W),profiles.V1_WORDS)
            with patch.object(general_author,"Builder",side_effect=AssertionError("current author must not lower v1")):
                retained_document=candidate.document("initializer",profile=V1)
            self.assertEqual(retained_document["schema"],"hepta.hia.program.v8")
            old=scope.module("tools.hia_selfhost_multi_results")
            old_counts=result_counts(old.cases())
            self.assertIn(3,old_counts)
            self.assertTrue(all(n<=3 for n in old_counts))
            cli=scope.module("tools.qualify_hia_selfhost_cli")
            self.assertEqual(cli.output_capacity_source(),current_cli.output_capacity_source(8))
            self.assertNotEqual(cli.output_capacity_source(),current_cli.output_capacity_source())
            old_tail=scope.module("tools.hia_selfhost_tailcalls")
            self.assertTrue(old_tail.tail_refusals())
            self.assertNotIn("hia_selfhost_recursion",scope.record["files"]["tools/hia_selfhost_tailcalls.py"]["text"])
            retained_runtime=scope.module("tools.qualify_hia_selfhost")
            self.assertEqual(retained_runtime.SOURCE,profiles.ROOT/profiles.V1_BASELINE_PATH)
            self.assertEqual(retained_runtime.SOURCE.read_bytes(),authors.retained_baseline_bytes())
            self.assertTrue(scope.identity()["fresh_current_core_reference"])
        general_counts=result_counts(current_multi.cases())
        self.assertTrue({4,5,6}.issubset(general_counts),general_counts)

    def test_retained_core_reference_is_fresh_and_independent_of_current_author(self):
        from tools import hia_selfhost_keyword_fixtures as fixture
        from tools import hia_selfhost_multi_results as current_multi
        from tools import qualify_hia_selfhost as runtime
        sample=runtime.SAMPLE.read_bytes()
        with patch.object(general_author,"W",{"different":999}), \
             patch.object(current_multi,"SOURCE","unselected current source"), \
             patch.object(runtime,"compile_stage") as compile_native:
            first,identity=fixture.reference("core",sample)
            second,again=fixture.reference("core",sample)
        self.assertEqual(first,second)
        self.assertIsNot(first,second)
        self.assertEqual(identity,again)
        compile_native.assert_not_called()
        exclusions=[x for x in first["admission_differences"] if x.get("general_core")=="accepted"]
        self.assertTrue(exclusions)
        self.assertTrue(all(x["selfhost_profile_expected"]=="rejected: acyclic call graph required" for x in exclusions))
        self.assertFalse(identity["historical_vm_equivalence_claimed"])

    def test_original_phase_body_and_old_elf_global_use_current_native_bridges(self):
        from tools import hia_selfhost_keyword_fixtures as fixture
        from tools import qualify_hia_selfhost as runtime
        with fixture._RetainedScope(native=True) as scope:
            old=scope.module("tools.qualify_hia_selfhost")
            for name in fixture._NATIVE_BRIDGES:
                self.assertIs(getattr(old,name),getattr(runtime,name))
            view=scope.phase_view()
            self.assertIs(view.__code__,runtime.qualification_phase.__code__)
            self.assertIs(view.__defaults__,runtime.qualification_phase.__defaults__)
            self.assertIs(view.__kwdefaults__,runtime.qualification_phase.__kwdefaults__)
            self.assertIs(view.__closure__,runtime.qualification_phase.__closure__)
            self.assertIs(view.__globals__["qualify_elf_outputs"],old.qualify_elf_outputs)
            self.assertIn("mutual-recursion",old.qualify_elf_outputs.__code__.co_consts)
            hook=view.__globals__["__builtins__"]["__import__"]
            self.assertIs(hook("tools.qualify_hia_selfhost").qualify_hia_selfhost,runtime)
            self.assertIs(hook("tools.hia_selfhost_multi_results").hia_selfhost_multi_results,
                          scope.module("tools.hia_selfhost_multi_results"))
        with self.assertRaisesRegex(ValueError,"closed"):
            hook("tools.qualify_hia_selfhost")
        with fixture._RetainedScope(native=False) as scope:
            with patch.object(runtime,"compile_stage") as compile_native:
                with self.assertRaisesRegex(ValueError,"cannot invoke"):
                    scope.module("tools.qualify_hia_selfhost").compile_stage()
                compile_native.assert_not_called()

    def test_private_namespace_lifetime_and_unknown_import_refuse(self):
        import sys
        from tools import hia_selfhost_keyword_fixtures as fixture
        from tools import qualify_hia_selfhost as runtime
        original={name:module for name,module in sys.modules.items() if name=="tools" or name.startswith("tools.")}
        path=list(sys.path)
        scope=fixture._RetainedScope()
        prefix=scope.prefix
        with scope:
            with self.assertRaisesRegex(ValueError,"unknown retained"):
                scope._import("tools.not_a_registered_keyword_fixture")
            with self.assertRaisesRegex(ValueError,"relative imports"):
                scope._import("names",level=1)
            self.assertIsNot(scope.module("tools.qualify_hia_selfhost"),runtime)
        self.assertFalse(any(name==prefix or name.startswith(prefix+".") for name in sys.modules))
        for name,module in original.items():
            self.assertIs(sys.modules[name],module)
        self.assertEqual(sys.path,path)
        with self.assertRaisesRegex(ValueError,"closed"):
            scope.module("tools.hia_selfhost_names")

    def test_warm_source_module_class_and_import_changes_refuse(self):
        from tools import hia_selfhost_keyword_fixtures as fixture
        from tools import qualify_hia_selfhost as runtime
        with fixture._RetainedScope() as scope:
            author=scope.module("tools.generate_hia_selfhost")
            with patch.dict(author.W,{"extra":999}):
                with self.assertRaisesRegex(ValueError,"loaded author"):
                    scope.verify()
            with patch.object(author.Builder,"new_scalar_policy",17,create=True):
                with self.assertRaisesRegex(ValueError,"loaded author"):
                    scope.verify()
            with patch.object(author,"source_program",lambda:"changed"):
                with self.assertRaisesRegex(ValueError,"loaded author"):
                    scope.verify()
            with patch.dict(scope.builtins,{"__import__":__import__}):
                with self.assertRaisesRegex(ValueError,"import or package"):
                    scope.verify()
            with patch.object(scope.tools,"hia_selfhost_names",object()):
                with self.assertRaisesRegex(ValueError,"import or package"):
                    scope.verify()
            with patch.object(runtime,"invoke",lambda *a,**k:None):
                with self.assertRaisesRegex(ValueError,"transport function"):
                    scope.verify()
            scope.verify()
        with patch.object(Path,"read_bytes",return_value=b"changed"),patch("builtins.exec") as execute:
            with self.assertRaisesRegex(ValueError,"archive differs"):
                fixture._RetainedScope()
            execute.assert_not_called()

    def test_selected_phase_profile_mismatch_rejects_before_any_image_read_or_native(self):
        from tools import hia_selfhost_keyword_fixtures as fixture
        from tools import build_hia_selfhost_keyword_bundle as builder
        from tools import qualify_hia_selfhost as runtime
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/"request.json"
            for profile in profiles.PROFILES:
                other=GENERAL if profile==V1 else V1
                request={"schema":fixture.REQUEST_SCHEMA,"keyword_profile":other,
                         "profile_identity":select(other).observer_identity,
                         "phase":{},"component_images":{},"reference_envelope":None}
                path.write_text(json.dumps(request))
                with patch.object(fixture,"_read_pin") as read, \
                     patch.object(builder,"inspect_bundle") as inspect, \
                     patch.object(runtime,"qualification_phase") as run:
                    with self.assertRaisesRegex(ValueError,"request profile"):
                        fixture.qualification_phase(path,profile=profile)
                    read.assert_not_called();inspect.assert_not_called();run.assert_not_called()
            with patch.object(Path,"read_bytes") as read:
                with self.assertRaises(ValueError):
                    fixture.qualification_phase(path,profile="unregistered")
                read.assert_not_called()

if __name__=="__main__":
    unittest.main()
