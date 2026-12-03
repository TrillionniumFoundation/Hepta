"""Adversarial source and independent full-byte VM controls for table zeroing."""
import ast,copy,json,random,struct,unittest
import preflight_zero_table_profile as p
PAIRS = None

def case(wire, *, maximum=32, depth=4, output_size=None, workspace_size=None):
    bound=min(maximum,len(wire)//4+1)
    slots=2
    while slots<bound*2:slots*=2
    count=slots*8
    output_size=count if output_size is None else output_size
    workspace_size=128+(depth+1)*32 if workspace_size is None else workspace_size
    state=bytearray([0x6b])*workspace_size
    if len(state)>=64:struct.pack_into("<QQ",state,48,maximum,depth)
    groups=(bytes(wire),bytes([0xa5])*output_size,bytes(state))
    layout=((0,0,len(wire),False),(1,0,output_size,True),(2,0,workspace_size,True))
    return groups,layout,count

class PreflightZeroTableControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not isinstance(PAIRS,dict) or set(PAIRS)!={"core","canonical"}:
            raise AssertionError("actual bound profile construction is required")
        cls.pairs=PAIRS

    def pair(self,label,groups,layout,expected=None,expired=None):
        answers=[]
        for name,pair in self.pairs.items():
            answers.append(p.paired_vm(pair,label+"-"+name,groups,layout,
                                      expected=expected,expired=expired))
        return answers

    def test_complete_actual_source_one_function_inverse(self):
        for pair in self.pairs.values():
            i=pair["preflight_index"]
            restored=copy.deepcopy(pair["new"])
            restored["functions"][i]=copy.deepcopy(pair["old"]["functions"][i])
            self.assertEqual(restored,pair["old"])
            self.assertEqual(len(pair["old"]["functions"]),len(pair["new"]["functions"]))
            for field in ("schema","module"):
                self.assertEqual(pair["old"][field],pair["new"][field])
            self.assertLess(pair["report"]["after_bounds"]["blocks"],
                            pair["report"]["before_bounds"]["blocks"])

    def test_whole_author_AST_inverse_and_same_guard(self):
        for pair in self.pairs.values():
            nodes=pair["nodes"];changed,i,at=p.transform(nodes)
            self.assertEqual(p.ast_key(changed[i].body[at-1]),p.ast_key(nodes[i].body[at-1]))
            changed[i].body[at:at+1]=copy.deepcopy(nodes[i].body[at:at+2])
            self.assertEqual(p.ast_key(ast.Module(body=changed,type_ignores=[])),
                             p.ast_key(ast.Module(body=nodes,type_ignores=[])))

    def test_original_loop_mutations_refused(self):
        bad=("clear = 8\nwhile clear < slots * 8:\n    put(o, clear, 0)\n    clear = clear + 8\n",
             "clear = 0\nwhile clear <= slots * 8:\n    put(o, clear, 0)\n    clear = clear + 8\n",
             "clear = 0\nwhile clear < slots * 8:\n    put(o, clear, 1)\n    clear = clear + 8\n",
             "clear = 0\nwhile clear < slots * 8:\n    put(o, clear + 1, 0)\n    clear = clear + 8\n",
             "clear = 0\nwhile clear < slots * 8:\n    put(o, clear, 0)\n    clear = clear + 16\n",
             "clear = 0\nwhile clear < slots * 8:\n    put(w, clear, 0)\n    clear = clear + 8\n")
        for pair in self.pairs.values():
            for text in bad:
                nodes=copy.deepcopy(pair["nodes"]);i=pair["preflight_index"]
                _,_,at=p.transform(nodes)
                nodes[i].body[at:at+2]=ast.parse(text).body
                with self.subTest(text=text),self.assertRaisesRegex(ValueError,"original contiguous"):
                    p.transform(nodes)

    def test_complete_guard_mutation_refused(self):
        for pair in self.pairs.values():
            nodes=copy.deepcopy(pair["nodes"]);_,i,at=p.transform(nodes)
            nodes[i].body[at-1]=ast.parse("if length(o) < slots * 4:\n    return 3\n").body[0]
            with self.assertRaisesRegex(ValueError,"complete-range guard"):p.transform(nodes)

    def test_actual_selected_preflight_drift_refused(self):
        for pair in self.pairs.values():
            i=pair["preflight_index"]
            authored=copy.deepcopy(pair["old"])
            authored["functions"][i]["returns"]=["u64"]
            with self.assertRaisesRegex(ValueError,"complete current author body"):
                p.replace_selected(pair["old"],authored,pair["new"],i)

    def test_other_authored_function_mutation_refused(self):
        for pair in self.pairs.values():
            i=pair["preflight_index"];wrong=copy.deepcopy(pair["new"])
            j=0 if i!=0 else 1
            wrong["functions"][j]["effects"]=[]
            with self.assertRaisesRegex(ValueError,"another authored function"):
                p.replace_selected(pair["old"],pair["old"],wrong,i)

    def test_valid_json_complete_bytes_and_reference_status(self):
        wires=(b'null',b'0',b'-0',b'true',b'false',b'[]',b'{}',b'[0,null]',
               b'{"z":1,"a":2}',b'{"z":{"q":0},"a":[]}',b'"plainASCII"',
               b'"\\u0061"',b'"\\ud83d\\ude00"',b'"\\u0000\\b\\n\\t\\f\\r"',
               '"Greek Ω and astral 𐐷"'.encode(),b' \t\r\n{"same":[],"next":[0]} ')
        for wire in wires:
            with self.subTest(wire=wire):
                groups,layout,_=case(wire,maximum=64,depth=8)
                self.pair("valid-"+wire.hex(),groups,layout,0)

    def test_invalid_and_duplicate_diagnostics_preserved(self):
        wires=(b'',b'{',b'[',b'[1,]',b'{"k":1,}',b'[,]',b'{"k" 1}',
               b'01',b'-01',b'-0.5',b'1e2',b'NaN',b'Infinity',b'[] []',
               b'"\\z"',b'"\\uG001"',b'"unterminated',b'"\x00"',
               b'"\\ud800"',b'"\\udc00"',b'"\xc0\x80"',
               b'{"a":0,"a":1}',b'{"a":0,"\\u0061":1}')
        for wire in wires:
            expected=4 if wire in (b'{"a":0,"a":1}',b'{"a":0,"\\u0061":1}') else 1
            with self.subTest(wire=wire):
                groups,layout,_=case(wire)
                self.pair("invalid-"+wire.hex(),groups,layout,expected)

    def test_node_and_depth_budget_order_preserved(self):
        for wire,nodes,depth in ((b'[0,0]',2,4),(b'[[0]]',32,1),
                                  (b'[0,"\\x"]',2,4),(b'[[0]]',1,8)):
            groups,layout,_=case(wire,maximum=nodes,depth=depth)
            self.pair("node-depth-"+wire.hex()+str((nodes,depth)),groups,layout,2)

    def test_short_workspaces_keep_original_no_write_return(self):
        for size in (0,1,31,32,47,48,55,56,63,64,95,127,128,159,160,255,287):
            groups,layout,_=case(b'0',workspace_size=size)
            answers=self.pair("short-workspace-"+str(size),groups,layout,3)
            for outcome,after,resources,steps in answers:
                self.assertEqual(after[1],groups[1])
                if size<128:self.assertEqual(after[2],groups[2])

    def test_original_output_guard_and_exact_boundary(self):
        for wire in (b'0',b'null',b'{"x":true}',b'{"a":0,"b":1}'):
            _,_,amount=case(wire)
            for size in (0,1,7,amount-1,amount,amount+1,amount+17):
                groups,layout,_=case(wire,output_size=size)
                answers=self.pair("output-"+wire.hex()+"-"+str(size),groups,layout,3 if size<amount else 0)
                if size<amount:
                    for _,after,_,_ in answers:self.assertEqual(after[1],groups[1])
                else:
                    for _,after,_,_ in answers:self.assertEqual(after[1][amount:],groups[1][amount:])

    def test_invalid_limits_keep_full_bytes_and_original_order(self):
        for maximum,depth in ((0,4),(1048577,4),((1<<64)-1,4),(32,129),(32,(1<<64)-1)):
            groups,layout,_=case(b'0',maximum=maximum,depth=depth,output_size=32,workspace_size=256)
            answers=self.pair("invalid-limits-"+str((maximum,depth)),groups,layout,3)
            for _,after,_,_ in answers:self.assertEqual(after[1],groups[1])
        groups,layout,_=case(b'0',maximum=1048576,depth=128,output_size=16,workspace_size=4256)
        self.pair("legal-maximum-small-input",groups,layout,0)
        groups,layout,_=case(b'0'*(8388608+1),output_size=16,workspace_size=288)
        answers=self.pair("input-byte-limit",groups,layout,3)
        for _,after,_,_ in answers:self.assertEqual(after,groups)

    def test_complete_and_partial_physical_aliases(self):
        # These are exact-source prefix models, deliberately separate from
        # the canonical bytearray VM. Real native ABI overlap is a later gate.
        def reference(label,groups,layout):
            for pair in self.pairs.values():
                p.alias_prefix_reference(pair,label,groups,layout)
        for shift in (0,1,8,15,32):
            shared=bytearray([0xa5])*128;shared[shift]=48
            state=bytearray(288);struct.pack_into("<QQ",state,48,32,4)
            groups=(bytes(shared),bytes(state))
            layout=((0,shift,1,False),(0,0,16,True),(1,0,288,True))
            reference("source-output-alias-"+str(shift),groups,layout)
        for shift in (0,8,16,32,64):
            shared=bytearray([0x6b])*512;struct.pack_into("<QQ",shared,48,32,4)
            groups=(b'0',bytes(shared))
            layout=((0,0,1,False),(1,shift,16,True),(1,0,288,True))
            reference("output-workspace-alias-"+str(shift),groups,layout)
        for shift in (0,8,64,128):
            shared=bytearray([0x6b])*512;shared[shift]=48
            struct.pack_into("<QQ",shared,48,32,4)
            groups=(bytes(shared),bytes([0xa5])*16)
            layout=((0,shift,1,False),(1,0,16,True),(0,0,288,True))
            reference("source-workspace-alias-"+str(shift),groups,layout)

    def test_expired_views_and_owners_preserve_first_refusal(self):
        groups,layout,_=case(b'0')
        for kind in ("owner","view"):
            for index in range(3):
                answers=self.pair("expired-"+kind+str(index),groups,layout,expired=(kind,index))
                for outcome,_,_,_ in answers:
                    self.assertEqual(outcome["kind"],"HIAProgramRejected")
                    self.assertIn("expired",outcome["message"])

    def test_seeded_json_and_decoded_key_equivalence(self):
        rng=random.Random(0x4849415A)
        strings=["", "x", "quote\"", "\\", "\n", "Ω", "𐐷", "same-prefix-a", "same-prefix-b"]
        for i in range(24):
            value={str(j)+rng.choice(strings):[rng.randrange(-99,100),rng.choice(strings),None]
                   for j in range(rng.randrange(1,5))}
            wire=json.dumps(value,ensure_ascii=bool(i&1),sort_keys=bool(i&2),separators=(",",":")).encode()
            groups,layout,_=case(wire,maximum=64,depth=8)
            self.pair("seeded-json-"+str(i),groups,layout,0)
