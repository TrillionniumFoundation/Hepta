"""Source and layout invariants for the separate keyword-module candidate."""
import ast
from copy import deepcopy
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools import generate_hia_selfhost as legacy
from tools import generate_hia_selfhost_keyword_modules as candidate
from tools.hia_selfhost_keyword_cases import lookup_source,values
from tools.hia_selfhost_limits import MAX_FUNCTIONS,MAX_BLOCKS,MAX_INSTRUCTIONS


class KeywordModuleSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=ast.parse(legacy.source_program()).body
        cls.variant=candidate.semantic_nodes()

    def test_complete_keyword_inventory_exact_lengths_ids_and_bytes(self):
        raw=candidate.table_bytes()
        self.assertEqual(struct.unpack_from("<8Q",raw),candidate.HEADER_WORDS)
        actual={}
        position=candidate.RECORD_START
        for length in range(33):
            begin,count=struct.unpack_from("<2Q",raw,64+length*16)
            self.assertEqual(begin,position)
            for _ in range(count):
                relative=position-candidate.TABLE_START
                recorded_length,token=struct.unpack_from("<2Q",raw,relative)
                payload=raw[relative+16:relative+48]
                self.assertEqual(recorded_length,length)
                self.assertEqual(payload[length:],bytes(32-length))
                self.assertNotIn(payload[:length],actual)
                actual[payload[:length]]=token
                position+=48
        self.assertEqual(position,candidate.TABLE_END)
        self.assertEqual(actual,{word.encode("ascii"):token for word,token in legacy.W.items()})
        self.assertEqual(set(actual.values()),set(range(300,398)))

    def test_existing_maximal_regions_do_not_overlap_table(self):
        previous_end=0
        for name,start,size in candidate.WORKSPACE_REGIONS:
            with self.subTest(region=name):
                self.assertGreaterEqual(start,previous_end)
                self.assertLessEqual(start+size,candidate.TABLE_START)
            previous_end=start+size
        self.assertEqual(previous_end,candidate.TABLE_START)
        self.assertEqual(candidate.TABLE_END-candidate.TABLE_START,5296)
        self.assertEqual(candidate.LIMIT-candidate.TABLE_END,26688)

    def test_only_entry_keyword_and_scanner_call_change(self):
        self.assertEqual([n.name for n in self.original],[n.name for n in self.variant])
        for left,right in zip(self.original,self.variant):
            if left.name not in ("compile","next_token","keyword"):
                with self.subTest(function=left.name):
                    self.assertEqual(ast.dump(left),ast.dump(right))
        self.assertEqual(self.variant[34].name,"match")

    def test_scanner_control_flow_and_first_refusal_order_preserved(self):
        before=next(n for n in self.original if n.name=="next_token")
        after=deepcopy(next(n for n in self.variant if n.name=="next_token"))
        calls=[n for n in ast.walk(after) if isinstance(n,ast.Call)
               and isinstance(n.func,ast.Name) and n.func.id=="keyword"]
        self.assertEqual(len(calls),1)
        self.assertEqual(ast.dump(calls[0].args[1]),ast.dump(ast.Name(id="w",ctx=ast.Load())))
        del calls[0].args[1]
        self.assertEqual(ast.dump(before),ast.dump(after))
        old,new=self.original[0].body,self.variant[0].body
        self.assertEqual([ast.dump(n) for n in old[:5]],[ast.dump(n) for n in new[:5]])
        self.assertEqual([ast.dump(n) for n in old[5:]],[ast.dump(n) for n in new[-len(old[5:]):]])

    def test_generated_sources_are_current_and_under_unchanged_caps(self):
        result=candidate.generate(check=True)
        for key in candidate.SOURCE_PATHS:
            row=result[key]
            with self.subTest(component=key):
                self.assertLessEqual(row["functions"],MAX_FUNCTIONS)
                self.assertLessEqual(row["blocks"],MAX_BLOCKS)
                self.assertLessEqual(row["instructions"],MAX_INSTRUCTIONS)
                self.assertLessEqual(row["maximum_SSA_names_per_function"],2048)
                self.assertTrue(all(fn["blocks"]<=256 for fn in row["per_function"]))
        old,_=legacy.document()
        baseline=candidate.counts(old)
        self.assertEqual(result["semantic"]["functions"],baseline["functions"])
        self.assertLess(result["semantic"]["instructions"],baseline["instructions"])
        self.assertLess(result["semantic"]["blocks"],baseline["blocks"])

    def test_generated_match_function_is_byte_identical(self):
        import re
        pattern=rb"(?ms)^fn f34\(.*?^end\n"
        original=(candidate.ROOT/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
        variant=(candidate.ROOT/candidate.SOURCE_PATHS["semantic"]).read_bytes()
        left=re.findall(pattern,original); right=re.findall(pattern,variant)
        self.assertEqual(len(left),1)
        self.assertEqual(left,right)

    def test_lookup_fixture_is_independently_admitted(self):
        for offset in (0,3):
            checked=assemble_program(lookup_source(offset))
            self.assertEqual(len(checked.as_dict()["functions"]),3)

    def test_keyword_subjects_cover_every_occupied_byte_and_length_policy(self):
        inventory=dict(values())
        for word,token in legacy.W.items():
            raw=word.encode("ascii")
            self.assertEqual(inventory[raw],token)
            for index in range(len(raw)):
                changed=raw[:index]+bytes([raw[index]^0x80])+raw[index+1:]
                self.assertEqual(inventory[changed],0)
        self.assertEqual(inventory[b"x"*32],0)
        self.assertEqual(inventory[b"x"*33],0)
        self.assertEqual(inventory[b"fn\0"],0)


if __name__=="__main__":
    unittest.main()
