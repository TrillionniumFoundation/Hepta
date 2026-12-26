"""Test the HIA selector, named compiler roles and checked, fixed static linkage."""
from __future__ import annotations

import json
import os
from pathlib import Path
import select
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_safe_core_elf import _ELF
from tools import generate_hia_tools_mcp as mcp
from tools.build_hia_agent_tools import (
    BOOT, ROOT, SLOTS, bootstrap, build, capture, frame, inspect_layout, link,
)
from tools.build_hia_primitive_import import digest
from tools.check_hia_agent_rebuild import source_stream
from tools.generate_hia_agent_rebuild import INPUTS, LARGE_START, MAXIMUM, heading
from tools.generate_hia_agent_tools import ROLES, adapter, author, catalog_bytes
from tools.qualify_hia_selfhost import build_seed, compile_stage


def request(rid, method, params=None):
    obj = dict(jsonrpc="2.0", method=method)
    if rid is not None:
        obj["id"] = rid
    if params is not None:
        obj["params"] = params
    return obj


def tool(rid, name, arguments):
    return request(rid, "tools/call", dict(name=name, arguments=arguments))


def initialize(version="2025-11-25"):
    return request(0, "initialize", dict(protocolVersion=version, capabilities={},
                                         clientInfo=dict(name="test", version="1")))


READY = request(None, "notifications/initialized")


class AgentToolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shared = tempfile.TemporaryDirectory(prefix="hia-unified-")
        cls.addClassCleanup(shared.cleanup)
        cls.work = Path(shared.name)
        cls.box = cls.work / "without-build-tree"
        cls.box.mkdir(mode=0o700)
        chosen = os.getenv("HEPTA_HIA_AGENT_TOOLS_TEST_COMPILER")
        if chosen:
            cls.compiler = Path(chosen)
        else:
            seed, _ = build_seed(cls.work)
            cls.compiler, _ = compile_stage(cls.work, "B1", seed, (BOOT / "selfhost.hepta").read_bytes(),
                                            image_format="seed-shared")
        cls.data, cls.record = bootstrap(cls.work, cls.compiler, capture())
        cls.exe = cls.box / "hia-tools"
        cls.exe.write_bytes(cls.data)
        cls.exe.chmod(0o500)
        cls.linker = cls.work / "linker.image.bin"
        cls.parts = {k: cls.data[v["offset"]:v["offset"]+v["bytes"]]
                     for k, v in cls.record["components"].items()}

    def invoke(self, args, raw=b""):
        return subprocess.run([self.exe, *args], input=raw, cwd=self.box, timeout=30,
                              capture_output=True, env={"LANG": "C", "PATH": ""})

    def get(self, args, raw=b""):
        reply = self.invoke(args, raw)
        self.assertEqual((reply.returncode, reply.stderr), (0, b""))
        self.assertTrue(reply.stdout)
        return reply.stdout

    def test_native_discovery(self):
        for path, data in author():
            self.assertEqual(path.read_bytes(), data)
        raw = self.get(["tools"])
        self.assertEqual(raw, catalog_bytes())
        self.assertEqual([r["role"] for r in json.loads(raw)["tools"]], list(ROLES))
        for profile, name in enumerate(("flat", "elf")):
            self.assertEqual(json.loads(self.get([name, "capabilities"]))["build_profile"], profile)
        self.assertEqual(list(self.box.iterdir()), [self.exe])

    def test_no_implicit_profile(self):
        for args in ([], [""], ["tools", "extra"], ["capabilities"], ["elf"], ["task", "assemble"],
                     ["scalar", ""], ["assemble"], ["asm-elfX"], ["flat", "capabilities", "extra"]):
            with self.subTest(args=args):
                bad = self.invoke(args)
                self.assertNotEqual(bad.returncode, 0)
                self.assertFalse(bad.stdout)
        for role in ROLES[2:]:
            with self.subTest(role=role):
                bad = self.invoke([role], b"{")
                self.assertIn(bad.returncode, (2, 3))
                self.assertFalse(bad.stdout)

    def test_syntax_pipeline(self):
        raw = (ROOT / "benchmarks/hia_upstream_factorial/c_stb_div_floor-before.hepta").read_bytes()
        for trial in (raw, raw.replace(b"c_stb_div_floor", b"custom_floor")):
            wire = self.get(["syntax"], trial)
            self.assertIn("schema", json.loads(wire))
            expected = self.get(["scalar"], wire)
            self.assertEqual(self.get(["asm-elf"], trial), expected)
            _ELF(expected, 1)

    def test_all_profiles(self):
        examples = [
            (["elf", "compile"], "examples/hia_program/parameter_loan_return_v8"),
            (["elf", "assemble"], "docs/evidence/hia-audit-20261206/mcp-cold-onboarding/baseline"),
            (["scalar"], "examples/hia_program/capability_borrow_access"),
            (["wide"], "tests/fixtures/hia_payload_bound/legacy_core.core"),
            (["borrow"], "examples/hia_safe_core/guarded_update.core"),
            (["task"], "examples/hia_recursive_chain/composite_v2"),
            (["record"], "examples/hia_program/partial_record"),
            (["enum"], "examples/hia_program/generic_owned_enum"),
        ]
        for args, path in examples:
            with self.subTest(args=args):
                result = self.get(args, (ROOT / (path + ".hepta")).read_bytes())
                _ELF(result, 1)
        self.assertEqual(self.get(["flat", "assemble"], (BOOT / "selfhost.hepta").read_bytes()),
                         self.compiler.read_bytes())
        self.assertEqual(digest(self.get(["large"], (BOOT / "selfhost_large.hepta").read_bytes())),
                         self.record["images"]["G4"])

    def test_hia_linker_replay(self):
        packet = frame(self.parts)
        replay = link(self.linker, packet)
        self.assertEqual((replay.returncode, replay.stderr), (0, b""))
        self.assertEqual(replay.stdout, self.data)
        self.assertEqual(digest(packet), self.record["packet_sha256"])
        self.assertEqual(set(self.parts), set(SLOTS))
        for at, value in ((0, 0), (8, 0), (16, 3), (24, 0), (40, (1 << 20) + 1)):
            wrong = bytearray(packet)
            struct.pack_into("<Q", wrong, at, value)
            bad = link(self.linker, wrong)
            self.assertIn(bad.returncode, (2, 3))
            self.assertFalse(bad.stdout)
        for raw in (packet[:-1], packet + b"0"):
            bad = link(self.linker, raw)
            self.assertIn(bad.returncode, (2, 3))
            self.assertFalse(bad.stdout)

    def test_layout_readback(self):
        prefix, sites = adapter()
        self.assertEqual(inspect_layout(self.data, self.parts)[0], self.record["executable"])
        # Compare readback only. Altered buffers are never executed.
        for at in (96, 177, *sites, len(prefix), len(self.data)-1):
            changed = bytearray(self.data)
            changed[at] ^= 1
            with self.subTest(at=at), self.assertRaises(ValueError):
                inspect_layout(bytes(changed), self.parts)

    def test_rebuild_source_contract(self):
        sources = capture()
        details = json.loads(self.get(["tools"]))["tools"]
        item = next(x for x in details if x["role"] == "rebuild")
        self.assertEqual(item["sources"], [name + ".hepta" for name in INPUTS])
        self.assertEqual(set(INPUTS), set(sources) - {"native_filter_packer"})
        self.assertTrue(all(sources[k].startswith(heading(k)) and sources[k].endswith(b"end\n")
                            for k in INPUTS))
        self.assertEqual(len(self.parts["large_entry"]), LARGE_START)
        self.assertEqual(digest(self.parts["selfhost_large"]), self.record["images"]["G4"])
        self.assertEqual(len(self.parts), 25)
        stream = source_stream(sources)
        for sample in (stream[:20], sources[INPUTS[1]], stream.replace(b"fn f0(", b"fn -0(", 1),
                       sources[INPUTS[0]]*2, b" " * (MAXIMUM+1)):
            with self.subTest(size=len(sample)):
                bad = self.invoke(["rebuild"], sample)
                self.assertIn(bad.returncode, (2, 3))
                self.assertEqual((bad.stdout, bad.stderr), (b"", b""))

    def test_native_successor(self):
        proc = subprocess.run([self.exe, "rebuild"], input=source_stream(capture()),
                              capture_output=True, cwd=self.box, timeout=120,
                              env={"LANG": "C", "PATH": ""})
        self.assertEqual((proc.returncode, proc.stderr), (0, b""))
        self.assertEqual(proc.stdout, self.data)
        self.assertEqual(list(self.box.iterdir()), [self.exe])

    def rpc(self, messages):
        wire = b"".join(x if isinstance(x, bytes) else json.dumps(
            x, separators=(",", ":"), ensure_ascii=False).encode() + b"\n" for x in messages)
        data = self.get(["mcp"], wire)
        self.assertTrue(data.endswith(b"\n"))
        return [json.loads(line) for line in data.split(b"\n")[:-1]]

    def test_mcp_learn_from_discovery(self):
        # Wait for each answer before deciding what to send next. Do not
        # close stdin between calls or load the example from the build tree.
        with subprocess.Popen([self.exe, "mcp"], cwd=self.box, env={"LANG": "C", "PATH": ""},
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as proc:

            def call(value):
                data = json.dumps(value, separators=(",", ":"), ensure_ascii=False).encode()
                for part in (data[:3], data[3:], b"\n"):
                    proc.stdin.write(part)
                    proc.stdin.flush()
                if "id" not in value:
                    return
                if not select.select([proc.stdout], [], [], 10)[0]:
                    proc.kill()
                    self.fail("MCP did not respond to a complete line")
                line = proc.stdout.readline()
                self.assertTrue(line.endswith(b"\n"))
                response = json.loads(line)
                self.assertEqual(response["id"], value["id"])
                self.assertEqual(response["jsonrpc"], "2.0")
                return response["result"]

            try:
                self.assertEqual(call(initialize())["protocolVersion"], "2025-11-25")
                call(READY)
                catalog = call(request(1, "tools/list"))
                self.assertEqual(catalog["tools"], mcp.descriptions())
                guide, verify, assemble, compare, leaf, affine = [t["name"] for t in catalog["tools"]]
                self.assertEqual(compare, "hia_compare_u8")
                self.assertEqual(leaf, "hia_plan_u8")
                self.assertEqual(affine, "hia_affine_u8")
                example = json.loads(call(tool(2, guide, {}))["content"][0]["text"])
                args = {k: example[k] for k in ("source", "target")}
                self.assertFalse(call(tool(3, verify, args))["isError"])
                raw = call(tool('x"中\n𠮷', assemble, args))["content"][0]["text"]
                compiled = bytes.fromhex(raw)
                _ELF(compiled, 1)
                self.assertEqual(compiled, self.get(["elf", "assemble"], args["source"].encode()))
                self.assertEqual(raw, compiled.hex())
                self.assertEqual(proc.communicate(timeout=10), (b"", b""))
                self.assertEqual(proc.returncode, 0)
            finally:
                if proc.poll() is None:
                    proc.kill()
        self.assertEqual(list(self.box.iterdir()), [self.exe])

    def test_mcp_session_and_negotiation(self):
        for version in (*mcp.PROTOCOLS, "unknown"):
            with self.subTest(version=version):
                ping = request(-1, "ping")
                listing = request("rpc", "tools/list")
                messages = [READY, ping, listing, request(0, "initialize"), initialize(version),
                            listing, initialize(version), READY, listing, READY, request(6, "other"),
                            request(7, "tools/list", {"cursor": "unavailable"}), ping]
                a, b, c, d, e, f, g, h, i, j = self.rpc(messages)
                self.assertEqual(a, j)
                self.assertEqual((a["result"], a["id"]), ({}, -1))
                self.assertEqual([x["error"]["code"] for x in (b,c,e,f,h,i)],
                                 [-32002, -32602, -32002, -32600, -32601, -32602])
                self.assertEqual(d["result"]["protocolVersion"],
                                 version if version in mcp.PROTOCOLS else mcp.LEGACY_FALLBACK)
                self.assertEqual(g["result"]["tools"], mcp.descriptions())

    def test_mcp_frame_correlation_and_recovery(self):
        args = dict(target="elf", source=mcp.EXAMPLE)
        bad = [("hia_guide", args), ("no_such_tool", {}), ("hia_assemble", {}),
               ("hia_assemble", dict(args, target="other")), ("hia_assemble", dict(args, extra=True)),
               ("hia_check_assembly", dict(args, source=None)), ("hia_check_assembly", dict(args, source="")),
               ("hia_check_assembly", dict(args, source=" "*(mcp.MIB+1)))]
        messages = [b"not json\n", b"[]\n", b'{"jsonrpc":"2.0","id":null,"method":"ping"}\n',
                    b'\xef\xbb\xbf{"jsonrpc":"2.0","id":"\\u0031","method":"ping"}\r\n',
                    initialize(), READY, request(None, "ping")]
        messages += [tool(k, name, p) for k, (name, p) in enumerate(bad)]
        messages += [tool(20, "hia_check_assembly", dict(args, target="flat")),
                     tool(21, "hia_assemble", dict(args, source="not a module")),
                     tool(22, "hia_assemble", args), request(-(1 << 63), "ping")]
        a,b,c,d,e,*rest = self.rpc(messages)
        self.assertEqual([r["error"]["code"] for r in (a,b,c)], [-32700,-32600,-32600])
        self.assertTrue(all(r["id"] is None for r in (a,b,c)))
        self.assertEqual(d, dict(jsonrpc="2.0", id="1", result={}))
        self.assertIn("serverInfo", e["result"])
        self.assertEqual(len(rest), len(bad)+4)
        for k, value in enumerate(rest[:-4]):
            self.assertEqual((value["id"], value["error"]["code"]), (k, -32602))
        self.assertEqual([r["result"]["isError"] for r in rest[-4:-1]], [True, True, False])
        self.assertEqual(rest[-1]["id"], -(1 << 63))

    def test_mcp_multiblock(self):
        # More than one transport block in each direction, followed by a
        # shorter program in the same process. Compare the complete bytes.
        files = ["selfhost", "agent_tools_mcp", "bytesum"]
        messages = [initialize(), READY]
        for i, name in enumerate(files):
            src = (BOOT / (name + ".hepta")).read_text()
            messages.append(tool(i+1, "hia_assemble", dict(target="flat", source=src)))
        data = self.rpc(messages)
        self.assertEqual(len(data), 4)
        for i, name in enumerate(files):
            result = data[i+1]
            self.assertEqual(result["id"], i+1)
            self.assertEqual(result["result"]["content"][0]["text"], self.parts[name].hex()
                             if name in self.parts else self.get(
                                 ["flat", "assemble"], (BOOT / (name + ".hepta")).read_bytes()).hex())

    def test_mcp_line_boundary(self):
        ping = b'{"jsonrpc":"2.0","id":0,"method":"ping"}'
        exact = ping.ljust(mcp.LINE, b" ")
        self.assertEqual(self.rpc([exact + b"\n"]), [dict(jsonrpc="2.0", id=0, result={})])
        for args, data, code in ((["mcp"], b"", 0), (["mcp"], ping, 2),
                                 (["mcp"], exact + b" \n", 3), (["mcp", "extra"], b"", 64)):
            response = self.invoke(args, data)
            self.assertEqual((response.returncode, response.stdout, response.stderr), (code,b"",b""))

    def test_mcp_plan_register_and_form_choices(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_scalar_leaf import emit_scalar_leaf, PLAN_SCHEMA_V2, PROFILE_V2

        guide = self.rpc([initialize(), READY, tool(1, "hia_guide", {})])[1]
        usage = json.loads(guide["result"]["content"][0]["text"])
        plan = usage["plan"]
        self.assertEqual(plan["tool"], "hia_plan_u8")
        rows = []

        def case(source, registers, forms):
            program = assemble_program(source)
            ops = program.as_dict()["functions"][0]["blocks"][0]["ops"]
            names = ["x"] + [op["out"][0]["name"] for op in ops]
            machine = dict(schema=PLAN_SCHEMA_V2, profile=PROFILE_V2,
                           core_sha256=program.sha256,
                           value_registers=dict(zip(names, registers, strict=True)),
                           constant_forms={}, operation_forms={})
            for op, name, form in zip(ops, names[1:], forms, strict=True):
                field = "constant_forms" if op["op"] == "const" else "operation_forms"
                machine[field][name] = form
            expected = emit_scalar_leaf(program, machine_plan=machine)
            rows.append((dict(source=source, registers=registers, forms=forms), expected.object_bytes))

        case(usage["source"], plan["registers"], plan["forms"])
        for op in ("int.add.wrap", "int.sub.wrap", "bit.and", "bit.or", "bit.xor"):
            for value, form in ((0, "rhs_simm8"), (127, "rhs_simm8"), (128, "rhs_simm32"),
                                (255, "rhs_simm32")):
                src = mcp.EXAMPLE.replace("int.add.wrap", op).replace('":1}', '":%d}' % value)
                case(src, ["r8", "r9", "rdx"], ["embedded_only", form])
        case(mcp.EXAMPLE.replace("int.add.wrap", "int.mul.wrap"),
             ["r9", "rdx", "r8"], ["materialize64", "register"])
        start = mcp.EXAMPLE.partition("  one:")[0]
        case(start+"  ret(x)\nend\n", ["rdx"], [])
        lines = ["  v%d:u8 = bit.not(%s)\n" % (i, "x" if i == 0 else "v%d" % (i-1))
                 for i in range(64)]
        case(start+"".join(lines)+"  ret(v63)\nend\n", ["rdx"]+["r8","rdx"]*32, ["register"]*64)
        replies = self.rpc([initialize(), READY] + [
            tool(i, plan["tool"], args) for i, (args, _) in enumerate(rows, 1)])[1:]
        self.assertEqual(len(replies), len(rows))
        for i, (reply, (_, product)) in enumerate(zip(replies, rows), 1):
            with self.subTest(i=i):
                self.assertEqual(reply["id"], i)
                result = reply["result"]
                self.assertFalse(result["isError"], result)
                self.assertEqual(result["content"][0]["text"], product.hex())

    def test_mcp_plan_refusals_leave_session_ready(self):
        valid = dict(source=mcp.EXAMPLE, registers=["rdx", "r8", "r9"],
                     forms=["embedded_only", "rhs_simm8"])
        invalid = [
            {}, dict(valid, extra=1), dict(valid, source=""), dict(valid, forms="register"),
            dict(valid, registers=["rdx", "r8", "r8"]),
            dict(valid, registers=["rdx", "rdx", "r9"]),
            dict(valid, registers=["rax", "r8", "r9"]),
            dict(valid, registers=["rdx", "r8", 9]),
            dict(valid, registers=["rdx", "r8"]),
            dict(valid, registers=["rdx"], forms=[]),
            dict(valid, registers=["rdx"]*66, forms=["register"]*65),
            dict(valid, forms=["register", "rhs_simm8"]),
            dict(valid, forms=["embedded_only", "embedded_only"]),
            dict(valid, forms=["embedded_only", "register"]),
            dict(valid, forms=["embedded_only", "rhs_simm16"]),
            dict(valid, forms=["materialize64", 1]),
            dict(valid, source=mcp.EXAMPLE.replace('":1}', '":128}')),
            dict(valid, source=mcp.EXAMPLE.replace("int.add.wrap", "int.mul.wrap")),
            dict(valid, source=mcp.EXAMPLE.replace("u8", "u32")),
            dict(valid, source=mcp.EXAMPLE.replace("x,one", "one,x")),
        ]
        args = [valid] + invalid + [valid]
        replies = self.rpc([initialize(), READY] + [
            tool(i, "hia_plan_u8", obj) for i, obj in enumerate(args, 1)])[1:]
        self.assertEqual(len(replies), len(args))
        for i, reply in enumerate(replies, 1):
            self.assertEqual(reply["id"], i)
            if i in (2, 3, 4, 5, 8, 9, 10, 12, 16, 17):
                self.assertEqual(reply["error"]["code"], -32602, i)
                self.assertNotIn("result", reply)
            else:
                self.assertNotIn("error", reply, i)
                self.assertEqual(reply["result"]["isError"], 1 < i < len(args), i)
        self.assertEqual(replies[0]["result"], replies[-1]["result"])

    def test_mcp_affine_full_output(self):
        from hepta.hia_machine_elf import write_elf_object
        from hepta.hia_safe_core_x64 import decode, SafeCoreMachineRejected

        start = mcp.EXAMPLE.partition("  one:")[0]
        cases = []
        for factor,sib in [(2,63), (3,127), (5,191), (9,255)]:
            for bias in [0,1,127,128,255]:
                source = start + (
                    '  a:u8 = const() {"value":%d}\n  b:u8 = const() {"value":%d}\n' % (factor,bias)
                    + '  t:u8 = int.mul.wrap(x,a)\n  v:u8 = int.add.wrap(t,b)\n  ret(v)\nend\n')
                args = dict(source=source, factor=factor, bias=bias)
                text = bytes([141,68,sib,bias,15,182,192,195])
                cases.append((args,text))
        replies = self.rpc([initialize(),READY] + [
            tool(i, "hia_affine_u8", args) for i, (args, _) in enumerate(cases,1)])[1:]
        self.assertEqual(len(replies),len(cases))
        for reply,(args,text) in zip(replies,cases,strict=True):
            with self.subTest(factor=args["factor"],bias=args["bias"]):
                data = reply["result"]
                self.assertFalse(data["isError"], data)
                expected = write_elf_object(text, [
                    {"name":"inc","offset":0,"size":len(text),"global":True}], [])
                self.assertEqual(data["content"][0]["text"],expected.hex())
                code = decode(text, affine_leaf=True)
                self.assertEqual(code[0].args, (args["factor"]-1,
                                 args["bias"] if args["bias"]<128 else args["bias"]-256))
                self.assertEqual([i.op for i in code.values()], ["lea_eax_di","movzx_eax_al","ret"])
                with self.assertRaises(SafeCoreMachineRejected):
                    decode(text)

    def test_mcp_affine_only_after_full_agreement(self):
        start = mcp.EXAMPLE.partition("  one:")[0]
        args = dict(source=start+"  y:u8 = int.add.wrap(x,x)\n  ret(y)\nend\n", factor=2,bias=0)
        invalid = [{},dict(args, extra=1),dict(args, factor=4),dict(args, bias=256),
                   dict(args, factor="2"),dict(args,bias=0.5),dict(args,bias=-1),
                   dict(args,bias=None),dict(args,bias=False)]
        # This source agrees at inputs 0..254, then toggles bit 7 at 255.
        last = start + """  one:u8 = const() {"value":1}
  mask:u8 = const() {"value":128}
  sum:u8 = int.add.wrap(x,one)
  flip:u8 = bit.not(sum)
  high:u8 = bit.and(x,flip)
  flag:u8 = bit.and(high,mask)
  y:u8 = int.add.wrap(x,x)
  z:u8 = bit.xor(y,flag)
  ret(z)
end
"""
        wrong = [dict(args,factor=3),dict(args,bias=1),dict(args,source=last),
                 dict(args,source=mcp.EXAMPLE),dict(args,source=mcp.EXAMPLE.replace("u8","u64"))]
        cases = [args]+invalid+wrong+[args]
        replies = self.rpc([initialize(),READY] + [
            tool(i, "hia_affine_u8", obj) for i,obj in enumerate(cases,1)])[1:]
        self.assertEqual(len(replies),len(cases))
        for i,reply in enumerate(replies):
            self.assertEqual(reply["id"],i+1)
            if 1 <= i <= len(invalid):
                self.assertEqual(reply["error"]["code"],-32602)
            else:
                self.assertEqual(reply["result"]["isError"],0 < i < len(cases)-1,i)
        self.assertEqual(replies[0]["result"],replies[-1]["result"])

    def test_mcp_portable_scalar_objects(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
        from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
        from tools.qualify_hia_macos_arm64_scalar import fixtures

        expected = []
        messages = [initialize(), READY]
        for fixture in fixtures():
            source = render_assembly(fixture["document"])
            explicit = render_assembly(dict(fixture["document"], exports=[fixture["name"]]))
            # Both spellings designate the same unique exported scalar.
            program = assemble_program(source)
            for target, emitter in zip(mcp.TARGETS[2:], (emit_android_arm64_scalar_object,
                                                         emit_macos_arm64_scalar_object), strict=True):
                expected.append((target,fixture["name"],emitter(program).object_bytes))
                for verb, src in [("hia_check_assembly",source),("hia_assemble",source),
                                  ("hia_assemble",explicit)]:
                    messages.append(tool(len(messages),verb,dict(source=src,target=target)))
        replies = self.rpc(messages)[1:]
        self.assertEqual(len(expected),22)
        self.assertEqual(len(replies),66)
        for i,(target,name,reference) in enumerate(expected):
            with self.subTest(target=target,name=name):
                check, implicit, explicit = replies[i*3:i*3+3]
                self.assertEqual([r["id"] for r in (check,implicit,explicit)],
                                 [2+3*i,3+3*i,4+3*i])
                self.assertFalse(check["result"]["isError"],check)
                self.assertFalse(implicit["result"]["isError"],implicit)
                self.assertEqual(implicit["result"],explicit["result"])
                self.assertEqual(implicit["result"]["content"][0]["text"],reference.hex())

    def test_mcp_arm_target_scope_and_sequential_reuse(self):
        source = mcp.EXAMPLE
        invalid = [
            source.replace("inc(", "__internal(").replace("exports(inc)", "exports(__internal)"),
            source.replace("inc(", "main(").replace("exports(inc)", "exports(main)"),
            source.replace("exports(inc)", "exports(other)"),
            source.replace("effects()", "effects(trap)"),
            source.replace("int.add.wrap","bit.xor"),
            source.replace("int.add.wrap(x,one)", "int.add.wrap(x,missing)"),
            source.replace("u8", "u16"),
            source.replace("answer:u8", "x:u8"),
            source.replace("ret(answer)", "ret(one,answer)"),
            source.replace('":1}', '":256}'),
        ]
        args = [dict(source=src,target=target) for target in mcp.TARGETS[2:]
                for src in [source]+invalid+[source]]
        messages = [initialize(), READY] + [
            tool(i,"hia_assemble",item) for i,item in enumerate(args)]
        messages.append(tool("original","hia_assemble",dict(source=source,target="elf")))
        rows = self.rpc(messages)[1:]
        self.assertEqual(len(rows),len(args)+1)
        step = 2+len(invalid)
        for i,item in enumerate(args):
            self.assertEqual(rows[i]["id"],i)
            self.assertEqual(rows[i]["result"]["isError"],item["source"]!=source,i)
        for n in (0,step):
            self.assertEqual(rows[n]["result"],rows[n+step-1]["result"])
        original = bytes.fromhex(rows[-1]["result"]["content"][0]["text"])
        self.assertEqual(original,self.get(["elf","assemble"],source.encode()))

    def test_mcp_comparison_and_first_difference(self):
        base = ROOT / "docs/evidence/hia-audit-20261206/mcp-cold-onboarding"
        source = (base / "baseline.hepta").read_text()
        shorter = source.replace("  twice:u8 = int.add.wrap(x,x)", '  three:u8 = const() {"value":3}')
        shorter = shorter.replace("int.add.wrap(twice,x)", "int.mul.wrap(x,three)")
        args = [source, (base / "candidate.hepta").read_text(),
                (base / "negative.hepta").read_text(), shorter]
        messages = [initialize(), READY] + [tool(i+1, "hia_compare_u8", dict(
            baseline=source, candidate=other)) for i,other in enumerate(args)]
        observations = self.rpc(messages)[1:]
        self.assertEqual(len(observations), 4)
        for i, (row, text) in enumerate(zip(observations,args)):
            self.assertEqual(row["id"], i+1)
            self.assertFalse(row["result"]["isError"])
            data = json.loads(row["result"]["content"][0]["text"])
            self.assertFalse(data["machine_proof"])
            self.assertEqual((data["domain"], data["baseline_bytes"]), ("u8",848))
            self.assertEqual(data["candidate_bytes"], len(self.get(["elf","assemble"],text.encode())))
            if i == 2:
                self.assertEqual((data["status"], data["checked"]), ("refuted",1))
                self.assertEqual(data["counterexample"], {"input":0,"baseline":1,"candidate":2})
            else:
                self.assertEqual((data["status"], data["checked"]), ("equivalent",256))
                self.assertNotIn("counterexample", data)

    def test_mcp_u8_ops_and_boundaries(self):
        front = mcp.EXAMPLE.split("  one:")[0]

        def fn(body, name):
            return front + body + "  ret(" + name + ")\nend\n"

        identity = fn("", "x")
        zero = fn('  z:u8 = const() {"value":0}\n', "z")
        # (x | ~x) xor (x & ~x) is all ones. Two's complement subtraction
        # of 255, then addition of 255, gives identity for all byte inputs.
        alternate = fn("""  nx:u8 = bit.not(x)
  ones:u8 = bit.or(x,nx)
  z:u8 = bit.and(x,nx)
  m:u8 = bit.xor(ones,z)
  t:u8 = int.sub.wrap(x,m)
  r:u8 = int.add.wrap(t,m)
""", "r")
        last = fn("""  one:u8 = const() {"value":1}
  next:u8 = int.add.wrap(x,one)
  shifted:u8 = bit.not(next)
  a:u8 = bit.and(x,shifted)
  mask:u8 = const() {"value":128}
  h:u8 = bit.and(a,mask)
""", "h")
        # The high bit changes from one to zero only on 255 -> 0.
        def chain(n):
            body, prev = "", "x"
            for i in range(n):
                body += f"  a{i}:u8 = bit.not({prev})\n"
                prev = f"a{i}"
            return fn(body, prev)

        good = [(identity,alternate), (zero,last), (identity,chain(64))]
        invalid = [(identity,identity.replace("inc","other")), (identity,chain(65)),
                   (identity.replace("u8","u32"),identity), (identity,"x"),
                   (identity,identity.replace("u8","u32"))]
        cases = good+invalid+[(identity,alternate)]
        replies = self.rpc([initialize(), READY] + [
            tool(i+1,"hia_compare_u8",dict(baseline=a,candidate=b))
            for i,(a,b) in enumerate(cases)])[1:]
        self.assertEqual(len(replies), len(cases))
        for i, row in enumerate(replies):
            self.assertEqual(row["id"], i+1)
            refusal = len(good) <= i < len(good)+len(invalid)
            self.assertEqual(row["result"]["isError"], refusal)
            if not refusal:
                data = json.loads(row["result"]["content"][0]["text"])
                self.assertEqual(data["checked"],256)
                if i == 1:
                    self.assertEqual(data["status"], "refuted")
                    self.assertEqual(data["counterexample"], dict(input=255,baseline=0,candidate=128))
                else:
                    self.assertEqual(data["status"], "equivalent")

    def test_mcp_compare_request_bounds(self):
        compare = "hia_compare_u8"
        missing = {"baseline":mcp.EXAMPLE}
        too_long = {"baseline":" "*65537,"candidate":mcp.EXAMPLE}
        excess = dict(too_long, extra=True)
        self.assertEqual([r["error"]["code"] for r in self.rpc(
            [initialize(),READY,tool(1,compare,missing),tool(2,compare,too_long),tool(3,compare,excess)]
        )[1:]], [-32602]*3)

    def test_unqualified(self):
        cold = self.work / "empty.json"
        cold.write_bytes(b"{}")
        output = self.work / "absent"
        with self.assertRaises(ValueError):
            build(output, self.compiler, cold)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
