"""Small, offline, non-executing checks of the published cross-run evidence."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent


def load(name):
    return json.loads((HERE / name).read_bytes())


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def need(ok):
    if not ok:
        raise ValueError("unexpected pair replay inventory")


def compare(m3, static, front, arm):
    need(m3["status"] == static["status"] == front["status"] == arm["status"] == "PASS")
    need(m3["schema"] == "hia.experiment.m3.native-pairs.v1"
         and m3["driver_sha256"] == sha256((HERE / "m3_replay.py").read_bytes()).hexdigest())
    need(m3["commit"] == "41176ad44c34bbbf8e59f9c8d19e46176e97d13e"
         and m3["tree"] == "869c31083b17dd304881b322425a88fc0ab7b8a2")
    need(static["cold_sha256"] == front["cold_sha256"] == m3["cold_sha256"]
         == "befbf05dd10e6e0808081a379dc2e278c00d71a663af0204e94fcff0013bc803")
    need(static["source_manifest_sha256"] == front["source_manifest_sha256"]
         == m3["support_manifest_sha256"] == "3bc8828e7e57cfeeb3a5dcb9358f80ec56ab226e618d38f46379fa538b917fa6")
    need(m3["m3_image_sha256"] == "e556fdf9a6829de204e92b91863025a78cc1918e294a037a04150ca8dc90b0ce"
         and m3["b3_image_sha256"] == static["compiler_sha256"] == front["compiler_sha256"]
         == "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96")
    need(m3["m3_generation_calls"] == 175 and m3["m3_installation_calls"] == 16
         and m3["worker_object_executions"] == 0 and m3["cold_qualification_inherited"] is False
         and m3["deployment_authority"] is False and m3["workspace_fills"] == [0, 90])
    need(m3["interruption"]["pairs_sha256"] == m3["recovery"]["pairs_sha256"]
         == "26146d1e85c3c9eb9d418c0bf4f08bbe5ec76c3cc630931c1487db63bb54dff7")
    for label, count in (("interruption", 0), ("recovery", 9)):
        stage = m3[label]
        need(stage["native_calls"] == 36 and stage["guarded_buffers"] == 72
             and stage["observed_echild"] is True and stage["admitted_products"] == count
             and stage["interrupted"] is (label == "interruption"))
    need(len(m3["components"]) == 9)
    for role, key in (("frontend", "native_frontend_sha256"), ("selector", "native_selector_sha256"),
                      ("x86", "encoder_sha256"), ("leaf", "object_writer_sha256"),
                      ("caller", "entry_writer_sha256")):
        need(m3["components"][role]["image_sha256"] == static[key])
    for role, (path, source, image) in static["linker_components"].items():
        row = m3["components"][role]
        need([row["source"], row["source_sha256"], row["image_sha256"]] == [path, source, image])
    need(m3["components"]["arm"]["image_sha256"] == front["a64_encoder_sha256"]
         and m3["components"]["arm-writer"]["source_sha256"] == arm["writer_source"]
         and m3["components"]["arm-writer"]["image_sha256"]
         == "8719dbd219db5bcb35f426dec07a570bdc976428684349ea1993b6f02e7b25b0")
    execution = m3["execution"]
    need(execution["assembly_count"] == front["accepted_assemblies"] == 36
         and execution["packed_linker_sha256"] == static["linker_sha256"]
         and execution["arm_writer_refusals"] == 301
         and execution["aarch64_hardware"] is execution["aarch64_kernel_exec"] is False)
    keys = [bytes([r, d]).hex() for r in range(6) for d in range(2)]
    need(sorted(execution["v2"]) == sorted(static["valid"]) == sorted(front["rows"]) == sorted(arm["cases"]) == keys)
    x86, a64, identity = [], [], {}
    for key in keys:
        row = static["valid"][key]
        item = front["rows"][key]["v2"]
        values = {"assembly_sha256": item["assembly_sha256"], "native_wire_sha256": item["wire_sha256"],
                  "core_sha256": item["core_sha256"], "text": item["x64"]}
        need(execution["v2"][key] == values == {field: row[field] for field in values})
        identity[key] = list(values.values())
        need(row["exit_codes"] == [65, 65, 64, 64] * 4 and len(row["executables"]) == 16)
        for i, code in enumerate(row["exit_codes"]):
            x86.append([key, i, row["executables"][i], code])
            packet, image, expected = arm["cases"][key][i]
            need(packet[:28] == key + item["arm64"] and expected == code)
            a64.append([packet, image, code])
    need(digest(identity) == "0a9b89ee8e7d9b1f5a15e21dfee164ea4e0dee92eee5b7c0965004fe88889f48")
    need(x86 == execution["x86"] and a64 == execution["arm"]
         and len({r[2] for r in x86}) == len({r[1] for r in a64}) == 192)


class CrossReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m3, cls.static, cls.front = load("m3.json"), load("b3-static.json"), load("b3-front.json")
        cls.arm = load("../arm64/linux256.json")

    def test_full_inventory(self):
        compare(self.m3, self.static, self.front, self.arm)

    def test_second_record(self):
        difference = load("repeat.json")
        self.assertEqual(difference["first_sha256"], sha256((HERE / "m3.json").read_bytes()).hexdigest())
        second = deepcopy(self.m3)
        updates = difference["changed_fields"]
        self.assertEqual(set(updates), {"interruption", "recovery"})
        for stage, fields in updates.items():
            self.assertEqual(set(fields), {"native_sha256", "owner_sha256"})
            for field, value in fields.items():
                self.assertNotEqual(second[stage][field], value)
                second[stage][field] = value
        raw = (json.dumps(second, sort_keys=True, indent=2) + "\n").encode()
        self.assertEqual(sha256(raw).hexdigest(), difference["second_sha256"])
        compare(second, self.static, self.front, self.arm)

    def test_changed_fields(self):
        for path, replacement in (
            (("execution", "v2", "0000", "native_wire_sha256"), "0" * 64),
            (("execution", "x86", 19, 3), 65), (("execution", "arm", 0, 2), 64),
            (("execution", "arm", 42, 1), self.m3["execution"]["arm"][41][1]),
            (("execution", "x86", 1, 2), self.m3["execution"]["x86"][0][2]),
            (("components", "x86", "image_sha256"), self.m3["components"]["arm"]["image_sha256"]),
            (("recovery", "observed_echild"), False), (("interruption", "admitted_products"), 9),
            (("m3_image_sha256",), self.m3["b3_image_sha256"]), (("worker_object_executions",), 1),
            (("deployment_authority",), True), (("execution", "aarch64_hardware"), True),
        ):
            other = deepcopy(self.m3)
            sub = other
            for field in path[:-1]:
                sub = sub[field]
            sub[path[-1]] = replacement
            with self.subTest(path=path), self.assertRaises(ValueError):
                compare(other, self.static, self.front, self.arm)


if __name__ == "__main__":
    unittest.main()
