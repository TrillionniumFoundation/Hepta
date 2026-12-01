"""Exercise the production Worker controller's descriptor and digest binding.

The outer release is HIASET01.  The controller's private packages still use its
declared HIAREL tools, so their request descriptors must come from the same
resolved products as the corresponding hashes.  These tests execute unchanged
production HIA function bodies; complete installation is a separate gate.
"""
import ast
from functools import lru_cache
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_worker_install_owner as author
from tools.generate_hia_worker_config_json import document

PROTOCOLS = ("01", "02", "03")
ENTRY = """def probe(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    worker_constants(w)
    return worker_controller(s, o, w, get(w, 0), get(w, 8))
"""


@lru_cache(maxsize=3)
def production_controller_wire(protocol):
    functions = {}
    for source in (author.policy_source(protocol=protocol),
                   author.policy_source(stage=True, protocol=protocol)):
        for node in ast.parse(source).body:
            if node.name in functions:
                assert ast.dump(functions[node.name][0]) == ast.dump(node), node.name
            else:
                functions[node.name] = (node, ast.get_source_segment(source, node))
    needed = {"worker_constants", "worker_controller", "get"}
    pending = list(needed)
    while pending:
        name = pending.pop()
        for node in ast.walk(functions[name][0]):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id in functions and node.func.id not in needed):
                needed.add(node.func.id)
                pending.append(node.func.id)
    source = ENTRY + "\n" + "\n\n".join(
        raw for name, (_, raw) in functions.items() if name in needed) + "\n"
    return render_assembly(document(source, "worker_controller_fd_binding_probe")).encode()


@lru_cache(maxsize=3)
def production_controller_program(protocol):
    return assemble_program(production_controller_wire(protocol))


def controller_inputs(index, present=True):
    request, output, state = bytearray(288), bytearray(128), bytearray(4194304)

    def put(offset, value):
        struct.pack_into("<Q", state, offset, value)

    put(0, 7046)
    put(1800480, index)
    # The outer collection tools must not leak into the private controller request.
    put(1530040, 901)
    put(1530056, 902)
    put(1900056, 901)
    put(1900064, 902)
    put(1599904, 2 if present else 0)
    if present:
        for i, (name, fd) in enumerate((
                (b"hia-directory-package-build", 171), (b"hia-release", 172))):
            offset = 1600000 + i * 160
            put(offset, fd)
            put(offset + 8, 4096)
            put(offset + 16, len(name))
            state[offset + 32:offset + 32 + len(name)] = name
    return request, output, state


def execute_vm(protocol, inputs):
    owners = [_Owner(i, bytearray(value)) for i, value in enumerate(inputs)]
    machine = _Machine(production_controller_program(protocol),
                       2_000_000, 16 << 20, None, 128)
    result = machine.invoke(machine.functions["f0"], [
        _View(owner, i != 0) for i, owner in enumerate(owners)])[0]
    return result, tuple(bytes(owner.data) for owner in owners)


def word(raw, offset):
    return struct.unpack_from("<Q", raw, offset)[0]


class WorkerCollectionControllerBindingTests(unittest.TestCase):
    def test_descriptors_match_the_actual_products_selected_for_hashing(self):
        for protocol in PROTOCOLS:
            for index, fd, offset, other, old_other in (
                    (1, 171, 1900056, 1900064, 902),
                    (2, 172, 1900064, 1900056, 901)):
                with self.subTest(protocol=protocol, index=index):
                    inputs = controller_inputs(index)
                    code, (request, output, state) = execute_vm(protocol, inputs)
                    self.assertEqual(request, inputs[0])
                    self.assertEqual(code, 3)
                    self.assertEqual(word(state, 0), 250)
                    self.assertEqual(word(state, 40), fd)  # Actual hash input.
                    self.assertEqual(word(state, 48), 4096)
                    self.assertEqual(word(state, 1800400), fd)
                    self.assertEqual(word(state, offset), fd)
                    self.assertEqual(word(state, other), old_other)
                    self.assertEqual((word(state, 1530040), word(state, 1530056)),
                                     (901, 902))
                    self.assertEqual(word(output, 0), 1)

    def test_missing_private_tool_refuses_without_using_a_collection_descriptor(self):
        for protocol in PROTOCOLS:
            for index in (1, 2):
                with self.subTest(protocol=protocol, index=index):
                    inputs = controller_inputs(index, present=False)
                    code, (request, output, state) = execute_vm(protocol, inputs)
                    self.assertEqual(request, inputs[0])
                    self.assertEqual(code, 1)
                    self.assertEqual(word(state, 0), 99999)
                    self.assertEqual((word(output, 0), word(output, 8)), (60, 65))
                    self.assertEqual(word(state, 40), 0)
                    self.assertEqual((word(state, 1900056), word(state, 1900064)),
                                     (901, 902))


if __name__ == "__main__":
    unittest.main()
