"""Real v9 admission, VM byte oracles, and bounded resource semantics."""
from copy import deepcopy
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_heap_bound import (
    HIAHeapBoundRejected, qualify_entry_live_heap_budget, qualify_finite_entry_live_heap_budget_v9)
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_llvm import emit_program_llvm, _can_elide_zero_initialization
from hepta.hia_program_native import emit_program_machine
from hepta.hia_program_runtime import HIAProgramTrap, execute_program
from hepta.hia_static_budget import analyze_static_budget, qualify_vm_call_depth
from tools.hia_word_memory_cases import (
    ORDERS, WORD_OPS, acyclic_program, expected, owned_program)


class WordMemoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = owned_program()
        cls.checked = verify_program(cls.document)

    def test_exact_bytes_orders_alignment_and_full_u64_values(self):
        for order in ORDERS:
            for n in (8, 9, 17, 32):
                for offset in sorted({0, min(1, n - 8), n - 8}):
                    for value in (0, 0x0123456789ABCDEF, (1 << 64) - 1):
                        result = execute_program(self.checked, "load_" + order,
                                                 [n, offset, value, 0])
                        self.assertEqual(result["result"], expected("load", order, n, offset, value, 0))
                        probes = sorted({0, n - 1, offset, offset + 7,
                                         max(0, offset - 1), min(n - 1, offset + 8)})
                        for probe in probes:
                            result = execute_program(self.checked, "store_" + order,
                                                     [n, offset, value, probe])
                            self.assertEqual(result["result"],
                                             expected("store", order, n, offset, value, probe))
                            self.assertEqual(result["resources"]["live_owners"], 0)
                            self.assertEqual(result["resources"]["live_local_loans"], 0)

    def test_bounds_keep_all_offset_bits_and_trap_before_return(self):
        for mode in ("load", "store"):
            for order in ORDERS:
                for n, offset in [(n, 0) for n in range(8)] + [
                    (8, 1), (9, 2), (17, 10), (17, 17), (17, 18),
                    (32, 1 << 32), (32, (1 << 32) + 1),
                    (32, (1 << 63) + 1), (32, (1 << 64) - 1),
                ]:
                    with self.subTest(mode=mode, order=order, n=n, offset=offset):
                        with self.assertRaises(HIAProgramTrap) as caught:
                            execute_program(self.checked, mode + "_" + order, [n, offset, 91, 0])
                        self.assertEqual(caught.exception.code, "bounds")
                        self.assertEqual(caught.exception.report["status"], "trapped")

    def test_failing_vm_store_retains_every_byte_and_load_accepts_readonly(self):
        from hepta.hia_program_runtime import _Machine, _Owner, _View
        from tools.hia_word_memory_cases import instruction
        for order in ORDERS:
            for n in range(24):
                for offset in {n, n + 1, max(0, n - 7), (1 << 32) + 1, (1 << 64) - 1}:
                    machine = _Machine(self.checked, 100, 100, None, 10)
                    owner = _Owner(1, bytearray([0xA5] * n))
                    view = _View(owner, True)
                    before = bytes(owner.data)
                    op = instruction("buffer.store.u64." + order, ["view", "offset", "value"])
                    with self.assertRaises(HIAProgramTrap):
                        machine.operation(op, {"view": view, "offset": offset,
                                               "value": 0x0123456789ABCDEF}, 0)
                    self.assertEqual(bytes(owner.data), before)
        source = acyclic_program()
        ops = source["functions"][0]["blocks"][0]["ops"]
        ops[6:7] = [
            instruction("loan.end", ["view"]),
            instruction("borrow.read", ["owner"], [("reader", "readbuf")]),
            instruction("buffer.load.u64.be", ["reader", "offset"], [("result", "u64")]),
        ]
        ops[9]["args"] = ["reader"]
        self.assertEqual(execute_program(source, "probe", [])["result"], 0x1032547698BADCFE)

    def test_version_types_effects_attributes_and_loan_guards(self):
        for version in range(1, 9):
            bad = deepcopy(self.document)
            bad["schema"] = f"hepta.hia.program.v{version}"
            with self.assertRaises(HIAProgramRejected):
                verify_program(bad)
        for opcode in WORD_OPS:
            for kind in ("missing_effect", "attributes", "offset_type", "loan_type"):
                bad = deepcopy(self.document)
                fn = next(f for f in bad["functions"] if any(
                    op["op"] == opcode for b in f["blocks"] for op in b["ops"]))
                op = next(op for b in fn["blocks"] for op in b["ops"] if op["op"] == opcode)
                if kind == "missing_effect":
                    fn["effects"].remove("read" if ".load." in opcode else "write")
                elif kind == "attributes":
                    op["attrs"] = {"unchecked": True}
                elif kind == "offset_type":
                    op["args"][1] = "rvalue"
                else:
                    op["args"][0] = "rowner"
                with self.subTest(opcode=opcode, kind=kind), self.assertRaises(HIAProgramRejected):
                    verify_program(bad)

    def test_assembly_roundtrip_both_native_lowerings_and_zero_initialization(self):
        rendered = render_assembly(self.checked)
        self.assertEqual(assemble_program(rendered).canonical_bytes, self.checked.canonical_bytes)
        machine = emit_program_machine(self.checked)
        self.assertEqual(set(machine.exports), set(self.document["exports"]))
        for target in ("x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu",
                       "riscv64-unknown-linux-gnu"):
            ir = emit_program_llvm(self.checked, target=target).text
            self.assertIn("call i64 @llvm.bswap.i64", ir)
            self.assertIn("icmp ule i64", ir)
            self.assertIn("icmp uge i64", ir)
            self.assertIn("load i64", ir)
            self.assertIn("align 1", ir)
        # A new memory reader cannot accidentally join the "unread" whitelist.
        for fn in self.document["functions"]:
            self.assertFalse(_can_elide_zero_initialization(fn))

    def test_word_access_has_one_tick_no_new_payload_or_frame(self):
        doc = acyclic_program()
        report = execute_program(doc, "probe", [])
        self.assertEqual(report["result"], 0x1032547698BADCFE)
        bounds = analyze_static_budget(doc)
        row = bounds["functions"][0]
        self.assertEqual(row["max_vm_ticks"], report["steps"])
        self.assertEqual(row["max_allocator_interactions"], 2)
        self.assertEqual(row["max_call_depth"], 1)
        self.assertEqual(qualify_vm_call_depth(doc, max_call_depth=1)["core_schema"], doc["schema"])
        for bound in (qualify_entry_live_heap_budget(doc, "probe", max_live_heap_bytes=17),
                      qualify_finite_entry_live_heap_budget_v9(doc, "probe", [], max_live_heap_bytes=17)):
            self.assertEqual(bound["peak_bound_bytes"], 17)
            self.assertFalse(bound["claims"]["fixed_width_memory_allocates_payload"])

    def test_loaded_word_does_not_authorize_an_allocation_bound(self):
        from tools.hia_word_memory_cases import instruction
        document = acyclic_program()
        ops = document["functions"][0]["blocks"][0]["ops"]
        ops[2]["attrs"]["value"] = 8
        ops[6]["op"] = "buffer.load.u64.le"
        ops[7:7] = [
            instruction("int.cast", ["result"], [("requested", "usize")], mode="wrap"),
            instruction("buffer.new", ["requested"], [("extra", "buffer")]),
            instruction("owner.drop", ["extra"]),
        ]
        # Execution may observe the stored eight. Static resource admission
        # cannot use that observation as proof of an allocation extent.
        self.assertEqual(execute_program(document, "probe", [])["result"], 8)
        for qualifier in (
                lambda: qualify_entry_live_heap_budget(document, "probe", max_live_heap_bytes=25),
                lambda: qualify_finite_entry_live_heap_budget_v9(
                    document, "probe", [], max_live_heap_bytes=25)):
            with self.assertRaises(HIAHeapBoundRejected):
                qualifier()


# Exact helper Core extracted from acac's retained normal-author document,
# SHA256 114d0848ba69fc948a2da2b32a430eb20ea74abb058049d42f0c1448fc86c7bb.
# That full compiler exceeded its source operation cap; it is an immutable
# semantic reference here, not a qualified native compiler.
_ACAC_PUT_CORE = r'''
{
  "blocks": [
    {
      "id": "b0",
      "ops": [
        {
          "args": [
            "v1"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v3",
              "type": "usize"
            }
          ]
        },
        {
          "args": [
            "v2"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v4",
              "type": "u8"
            }
          ]
        },
        {
          "args": [
            "v0",
            "v3",
            "v4"
          ],
          "attrs": {},
          "op": "buffer.store",
          "out": []
        },
        {
          "args": [],
          "attrs": {
            "value": 1
          },
          "op": "const",
          "out": [
            {
              "name": "v5",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v1",
            "v5"
          ],
          "attrs": {},
          "op": "int.add.wrap",
          "out": [
            {
              "name": "v6",
              "type": "u64"
            }
          ]
        },
        {
          "args": [],
          "attrs": {
            "value": 8
          },
          "op": "const",
          "out": [
            {
              "name": "v7",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v2",
            "v7"
          ],
          "attrs": {},
          "op": "int.shr.checked",
          "out": [
            {
              "name": "v8",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v6"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v9",
              "type": "usize"
            }
          ]
        },
        {
          "args": [
            "v8"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v10",
              "type": "u8"
            }
          ]
        },
        {
          "args": [
            "v0",
            "v9",
            "v10"
          ],
          "attrs": {},
          "op": "buffer.store",
          "out": []
        },
        {
          "args": [],
          "attrs": {
            "value": 2
          },
          "op": "const",
          "out": [
            {
              "name": "v11",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v1",
            "v11"
          ],
          "attrs": {},
          "op": "int.add.wrap",
          "out": [
            {
              "name": "v12",
              "type": "u64"
            }
          ]
        },
        {
          "args": [],
          "attrs": {
            "value": 16
          },
          "op": "const",
          "out": [
            {
              "name": "v13",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v2",
            "v13"
          ],
          "attrs": {},
          "op": "int.shr.checked",
          "out": [
            {
              "name": "v14",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v12"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v15",
              "type": "usize"
            }
          ]
        },
        {
          "args": [
            "v14"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v16",
              "type": "u8"
            }
          ]
        },
        {
          "args": [
            "v0",
            "v15",
            "v16"
          ],
          "attrs": {},
          "op": "buffer.store",
          "out": []
        },
        {
          "args": [],
          "attrs": {
            "value": 3
          },
          "op": "const",
          "out": [
            {
              "name": "v17",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v1",
            "v17"
          ],
          "attrs": {},
          "op": "int.add.wrap",
          "out": [
            {
              "name": "v18",
              "type": "u64"
            }
          ]
        },
        {
          "args": [],
          "attrs": {
            "value": 24
          },
          "op": "const",
          "out": [
            {
              "name": "v19",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v2",
            "v19"
          ],
          "attrs": {},
          "op": "int.shr.checked",
          "out": [
            {
              "name": "v20",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v18"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v21",
              "type": "usize"
            }
          ]
        },
        {
          "args": [
            "v20"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v22",
              "type": "u8"
            }
          ]
        },
        {
          "args": [
            "v0",
            "v21",
            "v22"
          ],
          "attrs": {},
          "op": "buffer.store",
          "out": []
        },
        {
          "args": [],
          "attrs": {
            "value": 4
          },
          "op": "const",
          "out": [
            {
              "name": "v23",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v1",
            "v23"
          ],
          "attrs": {},
          "op": "int.add.wrap",
          "out": [
            {
              "name": "v24",
              "type": "u64"
            }
          ]
        },
        {
          "args": [],
          "attrs": {
            "value": 32
          },
          "op": "const",
          "out": [
            {
              "name": "v25",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v2",
            "v25"
          ],
          "attrs": {},
          "op": "int.shr.checked",
          "out": [
            {
              "name": "v26",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v24"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v27",
              "type": "usize"
            }
          ]
        },
        {
          "args": [
            "v26"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v28",
              "type": "u8"
            }
          ]
        },
        {
          "args": [
            "v0",
            "v27",
            "v28"
          ],
          "attrs": {},
          "op": "buffer.store",
          "out": []
        },
        {
          "args": [],
          "attrs": {
            "value": 5
          },
          "op": "const",
          "out": [
            {
              "name": "v29",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v1",
            "v29"
          ],
          "attrs": {},
          "op": "int.add.wrap",
          "out": [
            {
              "name": "v30",
              "type": "u64"
            }
          ]
        },
        {
          "args": [],
          "attrs": {
            "value": 40
          },
          "op": "const",
          "out": [
            {
              "name": "v31",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v2",
            "v31"
          ],
          "attrs": {},
          "op": "int.shr.checked",
          "out": [
            {
              "name": "v32",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v30"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v33",
              "type": "usize"
            }
          ]
        },
        {
          "args": [
            "v32"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v34",
              "type": "u8"
            }
          ]
        },
        {
          "args": [
            "v0",
            "v33",
            "v34"
          ],
          "attrs": {},
          "op": "buffer.store",
          "out": []
        },
        {
          "args": [],
          "attrs": {
            "value": 6
          },
          "op": "const",
          "out": [
            {
              "name": "v35",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v1",
            "v35"
          ],
          "attrs": {},
          "op": "int.add.wrap",
          "out": [
            {
              "name": "v36",
              "type": "u64"
            }
          ]
        },
        {
          "args": [],
          "attrs": {
            "value": 48
          },
          "op": "const",
          "out": [
            {
              "name": "v37",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v2",
            "v37"
          ],
          "attrs": {},
          "op": "int.shr.checked",
          "out": [
            {
              "name": "v38",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v36"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v39",
              "type": "usize"
            }
          ]
        },
        {
          "args": [
            "v38"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v40",
              "type": "u8"
            }
          ]
        },
        {
          "args": [
            "v0",
            "v39",
            "v40"
          ],
          "attrs": {},
          "op": "buffer.store",
          "out": []
        },
        {
          "args": [],
          "attrs": {
            "value": 7
          },
          "op": "const",
          "out": [
            {
              "name": "v41",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v1",
            "v41"
          ],
          "attrs": {},
          "op": "int.add.wrap",
          "out": [
            {
              "name": "v42",
              "type": "u64"
            }
          ]
        },
        {
          "args": [],
          "attrs": {
            "value": 56
          },
          "op": "const",
          "out": [
            {
              "name": "v43",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v2",
            "v43"
          ],
          "attrs": {},
          "op": "int.shr.checked",
          "out": [
            {
              "name": "v44",
              "type": "u64"
            }
          ]
        },
        {
          "args": [
            "v42"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v45",
              "type": "usize"
            }
          ]
        },
        {
          "args": [
            "v44"
          ],
          "attrs": {
            "mode": "wrap"
          },
          "op": "int.cast",
          "out": [
            {
              "name": "v46",
              "type": "u8"
            }
          ]
        },
        {
          "args": [
            "v0",
            "v45",
            "v46"
          ],
          "attrs": {},
          "op": "buffer.store",
          "out": []
        },
        {
          "args": [],
          "attrs": {
            "value": 0
          },
          "op": "const",
          "out": [
            {
              "name": "v47",
              "type": "u64"
            }
          ]
        }
      ],
      "params": [
        {
          "name": "v0",
          "type": "mutbuf"
        },
        {
          "name": "v1",
          "type": "u64"
        },
        {
          "name": "v2",
          "type": "u64"
        }
      ],
      "term": {
        "op": "ret",
        "values": [
          "v47"
        ]
      }
    }
  ],
  "effects": [
    "read",
    "write",
    "trap"
  ],
  "entry": "b0",
  "name": "f36",
  "params": [
    {
      "name": "v0",
      "type": "mutbuf"
    },
    {
      "name": "v1",
      "type": "u64"
    },
    {
      "name": "v2",
      "type": "u64"
    }
  ],
  "returns": [
    "u64"
  ]
}
'''
_ACAC_HELPER_PINS = {
    "emit": {
        "id": "f25",
        "sha256": "a59d25409523f965ae701598321a0cb822edce939bad14c52d7f76f34e75dd63"
    },
    "emit4": {
        "id": "f24",
        "sha256": "27b72464564556e1ffd0b47c7cf6f0a51b41d54e0ddb4fba3ff0b2a4e9423057"
    },
    "emit8": {
        "id": "f23",
        "sha256": "bbff9f25eab2cec030ff3722331ea5365c4e43882b5798a191ed59d0e32351f7"
    },
    "emit_bytes": {
        "id": "f45",
        "sha256": "d4325a8f3237d935a33e41633eb05d9df77755e514f412b67dc33fd2ed860d13"
    },
    "state_get32": {
        "id": "f39",
        "sha256": "eaaa37066d173265a89d141bae4397a101f9e3ebc99db4ca80b0788172b61ce0"
    },
    "state_put32": {
        "id": "f38",
        "sha256": "1419666cd7422ec789b16b2c3d819b90c77be0cbffd8331d904ee71411afbf4e"
    }
}


class SelfhostPutCompactionSourceTests(unittest.TestCase):
    """Finite actual Core VM controls, with sufficient evaluator budgets.

    The unchanged original helper closure is restored for the left-hand VM.
    Every invocation owns fresh buffers and machine state. Step counts and
    interruptions under smaller budgets are intentionally not equated.
    """

    @classmethod
    def setUpClass(cls):
        import json
        from hashlib import sha256
        from hepta import hia_default_native, hia_default_native_pin
        from hepta.hia_program_runtime_prepared import prepare_runtime_program
        from tools import generate_hia_selfhost as generator
        from tools import hia_selfhost_limits as limits

        # This class qualifies the ordinary Core interpreter, not an installed
        # or explicitly selected native evaluator.
        if hia_default_native_pin.RELEASE_PIN is not None or hia_default_native._capture_package() is not None:
            raise AssertionError("source VM controls require the portable package")
        document, names = generator.document()
        expected = {"functions": 128, "blocks": 1536, "ops": 8192}
        actual_limits = {"functions": limits.MAX_FUNCTIONS,
                         "blocks": limits.MAX_BLOCKS,
                         "ops": limits.MAX_INSTRUCTIONS}
        if actual_limits != expected:
            raise AssertionError("original selfhost source limits changed")
        counts = {"functions": len(document["functions"]),
                  "blocks": sum(len(f["blocks"]) for f in document["functions"]),
                  "ops": sum(len(block["ops"]) for f in document["functions"]
                             for block in f["blocks"])}
        if any(counts[key] > expected[key] for key in expected):
            raise AssertionError("normal author exceeds the original source limits")

        def canonical(value):
            return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()

        original_put = json.loads(_ACAC_PUT_CORE)
        if sha256(canonical(original_put)).hexdigest() != "4c2be134505eb7d6f275e0e98ee9b9ee4fc67f69a57180fdd0c142be0e805690":
            raise AssertionError("fixed original eight-byte put Core changed")
        if names["put"] != "f36" or original_put["name"] != names["put"]:
            raise AssertionError("original helper function identity changed")
        by_name = {f["name"]: f for f in document["functions"]}
        for author_name, pin in _ACAC_HELPER_PINS.items():
            if (names[author_name] != pin["id"]
                    or sha256(canonical(by_name[pin["id"]])).hexdigest() != pin["sha256"]):
                raise AssertionError("original emit helper closure changed: " + author_name)
        if any(op["op"] == "call" for block in original_put["blocks"] for op in block["ops"]):
            raise AssertionError("original put reference unexpectedly calls another function")
        current_put = by_name[names["put"]]
        word_ops = [op["op"] for block in current_put["blocks"] for op in block["ops"]
                    if op["op"].startswith("buffer.store.u64.")]
        if word_ops != ["buffer.store.u64.le"]:
            raise AssertionError("put no longer uses its one checked little-endian word store")
        original = deepcopy(document)
        original["functions"] = [
            deepcopy(original_put) if f["name"] == names["put"] else f
            for f in original["functions"]
        ]
        cls.names = names
        cls.programs = tuple(prepare_runtime_program(verify_program(doc))
                             for doc in (original, document))
        cls.source_counts = counts

    def _invoke(self, program, name, buffers, scalars):
        from hepta.hia_program_runtime import _Machine, _Owner, _View, _underlying

        class RecordingMachine(_Machine):
            def __init__(self, *arguments):
                super().__init__(*arguments)
                self.writes = []
                self.first_fault = None
                self.word_writes = 0
                if self.scalar_reference is not None or self.package_scalar_reference() is not None:
                    raise AssertionError("source control unexpectedly selected a native evaluator")

            def operation(self, instruction, environment, depth):
                opcode = instruction["op"]
                if opcode not in ("buffer.store", "buffer.store.u64.le"):
                    return super().operation(instruction, environment, depth)
                values = [environment[name] for name in instruction["args"]]
                owner, offset, value = _underlying(values[0]), values[1], values[2]
                try:
                    result = super().operation(instruction, environment, depth)
                except HIAProgramTrap as error:
                    if self.first_fault is not None:
                        raise AssertionError("execution continued past its first fault")
                    self.first_fault = (owner.ident, opcode, offset, value, error.code, str(error))
                    raise
                if opcode == "buffer.store":
                    self.writes.append((owner.ident, offset, value))
                else:
                    self.word_writes += 1
                    self.writes.extend((owner.ident, offset + i, (value >> (8 * i)) & 255)
                                       for i in range(8))
                return result

        owners = [_Owner(index + 1, bytearray(raw)) for index, raw in enumerate(buffers)]
        arguments = [_View(owner, True) for owner in owners] + list(scalars)
        machine = RecordingMachine(program, 4_000_000, 16 << 20, None, 128)
        try:
            outcome = ("returned", tuple(machine.invoke(machine.functions[self.names[name]], arguments)))
        except HIAProgramTrap as error:
            outcome = ("trapped", type(error).__name__, error.code, str(error))
        observed = (outcome, tuple(bytes(owner.data) for owner in owners),
                    machine.resources(), tuple(machine.writes), machine.first_fault)
        return observed, machine.word_writes

    def _compare(self, before_name, after_name, buffers, before_scalars, after_scalars):
        before, old_words = self._invoke(self.programs[0], before_name, buffers, before_scalars)
        after, new_words = self._invoke(self.programs[1], after_name, buffers, after_scalars)
        self.assertEqual(after, before)
        return after, old_words, new_words

    def test_original_byte_prefix_and_first_fault_match_actual_checked_word_put(self):
        mask = (1 << 64) - 1
        values = (0, 1, 0x0123456789ABCDEF, 0x0102030405060708,
                  0x8000000000000000, 0xFFFFFFFF, 0x100000003, mask)
        count = complete = trapped = 0
        tails = set()
        for length in (*range(18), 24, 32, 65):
            raw = bytes((i * 29 + 17) & 255 for i in range(length))
            offsets = sorted({*range(min(length + 2, 20)), max(0, length - 8),
                              max(0, length - 7), length, length + 1,
                              1 << 32, (1 << 32) + 1, (1 << 63) + 1, mask})
            for offset in offsets:
                for value in values:
                    with self.subTest(length=length, offset=offset, value=value):
                        observed, old_words, new_words = self._compare(
                            "put", "put", (raw,), (offset, value), (offset, value))
                        available = min(8, max(0, length - offset))
                        expected = bytearray(raw)
                        if available:
                            expected[offset:offset + available] = value.to_bytes(8, "little")[:available]
                        self.assertEqual(observed[1], (bytes(expected),))
                        self.assertEqual(observed[3], tuple(
                            (1, offset + i, (value >> (8 * i)) & 255) for i in range(available)))
                        self.assertEqual(old_words, 0)
                        if available == 8:
                            self.assertEqual(observed[0], ("returned", (0,)))
                            self.assertIsNone(observed[4])
                            self.assertEqual(new_words, 1)
                            complete += 1
                        else:
                            self.assertEqual(observed[0][:3], ("trapped", "HIAProgramTrap", "bounds"))
                            self.assertEqual(observed[4][:5],
                                             (1, "buffer.store", offset + available,
                                              (value >> (available * 8)) & 255, "bounds"))
                            self.assertEqual(new_words, 0)
                            trapped += 1
                            if offset <= length:
                                tails.add(length - offset)
                        count += 1
        self.assertEqual((count, complete, trapped), (2744, 912, 1832))
        self.assertEqual(tails, set(range(8)))

    def test_all_thirteen_literal_emit_wrappers_keep_bytes_cursor_and_first_fault(self):
        # Exact original widths/values of all changed call sites. The six
        # current emit/state helper bodies are separately pinned above.
        sites = (
            (4, 32539464), (4, 3233157056), (4, 3249475400),
            (8, 681169443673326327), (4, 185533043),
            (4, 3233681224), (4, 3233746760), (8, 17580931357438440445),
            (8, 4683743612527902513), (8, 13891151839996420794),
            (8, 13315227950015053823), (8, 4415784996619419657),
            (8, 13872499789363462193),
        )
        count = 0
        for width, value in sites:
            for phase in (0, 1, 2):
                for length in (0, width - 1, width, width + 1):
                    for cursor in sorted({0, 1, length, length + 1, 0xFFFFFFFF}):
                        with self.subTest(width=width, value=value, phase=phase,
                                          length=length, cursor=cursor):
                            output = bytes((i * 13 + 71) & 255 for i in range(length))
                            workspace = bytearray(128)
                            workspace[48:56] = phase.to_bytes(8, "little")
                            workspace[56:64] = cursor.to_bytes(8, "little")
                            observed, _, _ = self._compare(
                                "emit_bytes", "emit" + str(width), (output, bytes(workspace)),
                                (value, width), (value,))
                            expected_output = bytearray(output)
                            expected_workspace = bytearray(workspace)
                            written = min(width, max(0, length - cursor)) if phase == 2 else 0
                            if written:
                                expected_output[cursor:cursor + written] = value.to_bytes(8, "little")[:written]
                            delta = width if phase == 1 else written if phase == 2 else 0
                            if delta:
                                expected_workspace[56:60] = ((cursor + delta) & 0xFFFFFFFF).to_bytes(4, "little")
                            self.assertEqual(observed[1], (bytes(expected_output), bytes(expected_workspace)))
                            if phase != 2 or written == width:
                                self.assertEqual(observed[0], ("returned", (0,)))
                            else:
                                self.assertEqual(observed[0][:3], ("trapped", "HIAProgramTrap", "bounds"))
                                self.assertEqual(observed[4][0], 1)
                                self.assertEqual(observed[4][2], cursor + written)
                            count += 1
        self.assertEqual(count, 702)


if __name__ == "__main__":
    unittest.main()
