"""Actual selected diagnostic comparison; malformed programs are never emitted."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import os
import struct
import unittest

from hepta.hia_source_map import locate_diagnostic, _locate_diagnostic_reference
from hepta.hia_source_diagnostic_selection_native import (
    _encode, installed_diagnostic_selection, DiagnosticSelectionUnsupported, SELECTOR,
)
from hepta.hia_agent_assembly import diagnose_assembly
from tests.test_hia_source_map import (
    duplicate_function_source, structural_refusal_sources, cfg_refusal_sources,
    loan_refusal_sources, returned_loan_refusal_sources,
)

MANIFEST="HEPTA_HIA_SOURCE_DIAGNOSTIC_SELECTION_TEST_MANIFEST"

def row(kind,path,function="f",block=None,value=None,line=1,**extra):
    result={"kind":kind,"path":path,"line":line,"column":1,"end_line":line,
            "end_column":2,"byte_start":line,"byte_end":line+1}
    if function is not None:result["function"]=function
    if block is not None:result["block"]=block
    if value is not None:result["value"]=value
    result.update(extra)
    return result


class DiagnosticSourceControls(unittest.TestCase):
    def test_ordinary_default_retains_original_reference(self):
        rows=[row("function","/functions/0")]
        error=SimpleNamespace(location={"function":"f","kind":"function"},related_values=())
        with patch.dict(os.environ,{},clear=True):
            self.assertEqual(locate_diagnostic(error,rows,"src"),_locate_diagnostic_reference(error,rows,"src"))

    def test_explicit_invalid_selector_never_retries(self):
        error=SimpleNamespace(location={"function":"f","kind":"function"},related_values=())
        with patch.dict(os.environ,{SELECTOR:""},clear=True), patch(
                "hepta.hia_source_map._locate_diagnostic_reference",side_effect=AssertionError("reference retry")):
            with self.assertRaises(DiagnosticSelectionUnsupported):
                locate_diagnostic(error,[],"src")

    def test_host_profile_refusals_precede_native(self):
        good=SimpleNamespace(location={"function":"f"},related_values=())
        for err,rows in (
            (good,[row("function","/x")]*1025),
            (SimpleNamespace(location={"function_index":True},related_values=()),[]),
            (SimpleNamespace(location={"function_index":1<<32},related_values=()),[]),
            (good,[{"path":"/x","kind":"function","line":1,"column":1,"other":{}}]),
            (good,[row("function","x"*4097)]),
            (good,[row("function","\ud800")]),
            (SimpleNamespace(location={"function":"f"},related_values=("x",)*1025),[]),
        ):
            with self.subTest(rows=len(rows)),self.assertRaises(DiagnosticSelectionUnsupported):
                _encode(err,rows)


@unittest.skipUnless(os.environ.get(MANIFEST),"explicit actual native selector fixture required")
class ActualNativeDiagnosticSelectionTests(unittest.TestCase):
    def setUp(self):
        self.manifest=os.environ[MANIFEST]
        self.native=installed_diagnostic_selection(self.manifest)

    def compare(self,error,rows):
        expected=_locate_diagnostic_reference(error,rows,"src π")
        with patch.dict(os.environ,{SELECTOR:self.manifest},clear=True), patch(
            "hepta.hia_source_map._locate_diagnostic_reference",side_effect=AssertionError("reference retry")):
            actual=locate_diagnostic(error,rows,"src π")
        self.assertEqual(actual,expected)
        return actual

    def test_all_original_selection_modes_order_and_duplicates(self):
        r=[
            row("function","/functions/0",line=1),
            row("value_definition","/functions/0/params/0",value="x",line=2),
            row("block","/functions/0/blocks/0",block="a",line=3),
            row("expanded_value_definition","/functions/0/blocks/0/params/0",block="a",value="x",line=4),
            row("instruction","/functions/0/blocks/0/ops/0",block="a",line=5),
            row("value_definition","/functions/0/blocks/0/ops/0/out/0",block="a",value="x",line=5),
            row("value_definition","/functions/0/blocks/0/ops/1/out/0",block="a",value="x",line=6),
            row("terminator","/functions/0/blocks/0/term",block="a",line=7),
            row("block","/functions/0/blocks/1",block="a",line=8),
            row("block","/functions/0/blocks/2",block="a",line=9),
            row("function","/functions/1",line=10),
            row("value_definition","/functions/1/blocks/0/params/0",block="a",value="x",line=11),
            row("value_definition","/functions/10/blocks/0/params/0",block="a",value="x",line=12),
            row("function","/functions/2",function="other",line=13),
        ]
        # Keep an actual duplicate dict at a distinct index.
        r.insert(5,deepcopy(r[5]))
        cases=(
            {},
            {"unknown":"foreign ordinary field"},
            {"function":"f","kind":"function","function_index":1},
            {"function":"f","kind":"duplicate_function","function_index":1,"previous_function_index":0},
            {"function":"f","kind":"duplicate_block","function_index":0,"block":"a","block_index":2,"previous_block_index":1},
            {"function":"f","kind":"duplicate_definition","function_index":0,"definition_list":"/blocks/0/ops","definition_index":0,"previous_definition_index":1,"block":"a"},
            {"function":"f","kind":"duplicate_definition","block":"a","value":"x"},
            {"function":"f","kind":"duplicate_definition","block":"a","value":"x","function_index":1},
            {"function":"f","kind":"duplicate_definition","function_index":0,"relative_path":"/blocks/0/params/0","previous_relative_path":"/params/0"},
            {"function":"wrong","kind":"duplicate_definition","path":"/functions/0/blocks/0/params/0","previous_path":"/functions/0/params/0"},
            {"function":"f","kind":"instruction","block":"a","operation":0,"function_index":0},
            {"function":"f","kind":"terminator","block":"a"},
            {"function":"f","kind":"value_definition","path":"/functions/0/blocks/0/ops/0/out/0"},
            {"function":"f","kind":"unknown","path":"/missing"},
            {"function":"f","kind":"block","block":None},
        )
        for context in cases:
            for related in ((),("x","x"),("missing",None)):
                with self.subTest(context=context,related=related):
                    self.compare(SimpleNamespace(location=context,related_values=related),r)

    def test_independent_expected_first_repeat_and_structural_override(self):
        rows=[row("function","/functions/0",line=1),
              row("value_definition","/functions/0/params/0",value="x",line=2),
              row("expanded_value_definition","/functions/0/blocks/0/params/0",block="a",value="x",line=3),
              row("value_definition","/functions/0/blocks/0/ops/0/out/0",block="a",value="x",line=4),
              row("value_definition","/functions/0/blocks/0/ops/1/out/0",block="a",value="x",line=5),
              row("function","/functions/1",line=6),
              row("value_definition","/functions/1/blocks/0/params/0",block="a",value="x",line=7),
              row("value_definition","/functions/10/blocks/0/params/0",block="a",value="x",line=8)]
        # First duplicate must not move to the third spelling, or join a
        # different structurally indexed function with the same name.
        context={"function":"f","kind":"duplicate_definition","block":"a","value":"x"}
        result=self.compare(SimpleNamespace(location=context,related_values=("x",)),rows)
        self.assertEqual(result["span"],rows[3])
        self.assertEqual(result["related"],[rows[1],rows[2]])
        context={"function":"f","kind":"duplicate_definition","block":"a","value":"x","function_index":1}
        result=self.compare(SimpleNamespace(location=context,related_values=("x",)),rows)
        self.assertEqual(result,{"core_location":context})
        # Exact structural path overrides the mismatched display function.
        context={"function":"wrong","kind":"duplicate_definition","path":rows[2]["path"],"previous_path":rows[1]["path"]}
        result=self.compare(SimpleNamespace(location=context,related_values=()),rows)
        self.assertEqual(result["span"],rows[2])
        self.assertEqual(result["related"],[rows[1]])

    def test_indexed_definition_and_previous_override_exact_positions(self):
        rows=[row("function","/functions/0",line=1),
              row("value_definition","/functions/0/params/0",value="x",line=2),
              row("value_definition","/functions/0/params/1",value="x",line=2,column=4),
              row("expanded_value_definition","/functions/0/params/1",value="x",line=3)]
        context={"function":"f","kind":"duplicate_definition","function_index":0,
                 "definition_list":"/params","definition_index":1,"previous_definition_index":0}
        result=self.compare(SimpleNamespace(location=context,related_values=("x",)),rows)
        self.assertEqual(result["span"]["column"],4)
        self.assertEqual(result["related"],[rows[1]])

    def test_deterministic_adversarial_ordered_profile(self):
        import random
        rng=random.Random(1822)
        kinds=("function","block","instruction","terminator","value_definition",
               "expanded_value_definition","value_use","function_reference","unknown")
        for case in range(256):
            rows=[]
            for i in range(18):
                fn=rng.choice((0,1,10));bn=rng.choice((0,1,2));op=rng.choice((0,1,10))
                kind=rng.choice(kinds)
                paths=(f"/functions/{fn}",f"/functions/{fn}/params/{op}",
                       f"/functions/{fn}/blocks/{bn}",f"/functions/{fn}/blocks/{bn}/ops/{op}",
                       f"/functions/{fn}/blocks/{bn}/ops/{op}/out/0",
                       f"/functions/{fn}/blocks/{bn}/term","/未知")
                selected=row(kind,rng.choice(paths),rng.choice(("f","other",None)),
                             rng.choice(("a","b",None)),rng.choice(("x","y",None)),line=i+1)
                if rng.randrange(4)==0:selected["value"]=None
                rows.append(selected)
            rows.extend([deepcopy(rows[3]),deepcopy(rows[6])]);rng.shuffle(rows)
            base={"function":"f","block":"a"}
            contexts=(
                {}, {"unknown":"π"},
                {**base,"kind":"duplicate_definition","value":"x"},
                {**base,"kind":"duplicate_definition","value":"x","function_index":1},
                {**base,"kind":"duplicate_definition","function_index":0,"definition_list":"/params",
                 "definition_index":1,"previous_definition_index":0},
                {**base,"kind":"duplicate_function","function_index":1,"previous_function_index":0},
                {**base,"kind":"duplicate_block","function_index":0,"block_index":1,"previous_block_index":0},
                {**base,"kind":"instruction","operation":1,"function_index":10},
                {**base,"kind":"value_definition","path":"/functions/1/params/1","previous_path":"/functions/0/params/0"},
                {**base,"kind":"duplicate_definition","function_index":0,"relative_path":"/blocks/1/params/0","previous_relative_path":"/params/0"},
                {**base,"kind":rng.choice(kinds)},
                {"function":None,"block":None,"kind":rng.choice(kinds)},
            )
            error=SimpleNamespace(location=contexts[case%len(contexts)],related_values=rng.choice(((),("x",),("x","x","y"),(None,))))
            with self.subTest(case=case):
                # Some deliberately mixed structural kinds omit a checker
                # field required by the original branch. The reference
                # itself raises KeyError; selected bounded wire must refuse,
                # not produce a diagnostic or retry the reference.
                try:
                    _locate_diagnostic_reference(error,rows,"src π")
                except KeyError:
                    with patch.dict(os.environ,{SELECTOR:self.manifest},clear=True),patch(
                            "hepta.hia_source_map._locate_diagnostic_reference",side_effect=AssertionError("reference retry")):
                        with self.assertRaises(DiagnosticSelectionUnsupported):
                            locate_diagnostic(error,rows,"src π")
                else:
                    self.compare(error,rows)

    def test_exact_maximum_row_and_related_index_order(self):
        rows=[row("value_definition",f"/functions/0/blocks/0/ops/{i}/out/0",
                  block="a",value="x",line=i+1) for i in range(1023)]
        rows.append(row("instruction","/functions/0/blocks/0/ops/1023",block="a",line=1024))
        context={"function":"f","block":"a","kind":"instruction","operation":1023,"function_index":0}
        result=self.compare(SimpleNamespace(location=context,related_values=("x",)),rows)
        self.assertEqual(result["span"],rows[-1])
        self.assertEqual(result["related"],rows[:-1])

    def test_actual_ordinary_invalid_checker_parser_fixtures(self):
        cases=[]
        for version in (1,2):
            cases.extend(c["source"] for c in cfg_refusal_sources(version))
            cases.extend(c["source"] for c in structural_refusal_sources(version))
            cases.extend(c["source"] for c in loan_refusal_sources(version))
            cases.append(duplicate_function_source(version)[0])
            cases.append(duplicate_function_source(version,invalid_type=True)[0])
        cases.extend(c["source"] for c in returned_loan_refusal_sources())
        self.assertGreaterEqual(len(cases),20)
        for i,source in enumerate(cases):
            with patch.dict(os.environ,{},clear=True):
                expected=diagnose_assembly(source,source_name="case π")
            self.assertFalse(expected["accepted"])
            with patch.dict(os.environ,{SELECTOR:self.manifest},clear=True),patch(
                    "hepta.hia_source_map._locate_diagnostic_reference",side_effect=AssertionError("reference retry")):
                actual=diagnose_assembly(source,source_name="case π")
            self.assertEqual(actual,expected,i)

    def test_selected_manifest_identity_refusal_no_reference_retry(self):
        import json
        import tempfile
        original=Path(self.manifest).read_bytes()
        error=SimpleNamespace(location={"function":"f","kind":"function"},related_values=())
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"manifest.json"
            data=json.loads(original)
            data["source_sha256"]="0"*64
            path.write_text(json.dumps(data))
            with patch.dict(os.environ,{SELECTOR:str(path)},clear=True),patch(
                    "hepta.hia_source_map._locate_diagnostic_reference",side_effect=AssertionError("reference retry")):
                with self.assertRaisesRegex(ValueError,"source identity mismatch"):
                    locate_diagnostic(error,[row("function","/functions/0")],"src")

    def test_malformed_native_wire_refuses(self):
        error=SimpleNamespace(location={"function":"f","kind":"function"},related_values=())
        wire,rows,_=_encode(error,[row("function","/functions/0")])
        self.assertEqual(self.native.indices(wire,len(rows)),(2,1,()))
        for offset,value in ((0,0),(8,1025),(32,len(wire)-1),(48,0),(56,0),
                             (64,1),(320,len(wire)+1),(328,8193)):
            bad=bytearray(wire);struct.pack_into("<Q",bad,offset,value)
            with self.subTest(offset=offset),self.assertRaises(DiagnosticSelectionUnsupported):
                self.native.indices(bytes(bad),len(rows))
        with self.assertRaises(DiagnosticSelectionUnsupported):
            self.native.indices(wire+b"x",len(rows))
        from hepta.hia_json_preflight_native import ctypes
        inp=ctypes.create_string_buffer(wire)
        for cap,scratch,expected in ((23,41088,0xfffffffe),(32,41087,0xffffffff)):
            out=ctypes.create_string_buffer(b"Z"*cap,cap)
            work=ctypes.create_string_buffer(scratch)
            status=self.native._checked_default_entry(inp,len(wire),out,cap,work,scratch)
            self.assertEqual(status,expected)
            self.assertEqual(out.raw,b"Z"*cap)

if __name__=="__main__":unittest.main()
