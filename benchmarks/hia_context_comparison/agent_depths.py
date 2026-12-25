"""Local layout sensitivity for eight fixed uint8 polynomial functions."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile


def main(checkout):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from agent_pair import HEPTA, prepare, result_byte, digest, require
    report = {"hepta": HEPTA, "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "pair_sha256": digest(Path(__file__).with_name("agent_pair.py").read_bytes()),
              "comparison": "same Core per row, direct x86-64 with GNU ld", "depths": []}
    with tempfile.TemporaryDirectory() as folder:
        for depth in range(8, 65, 8):
            program, migration, plan = prepare(checkout, depth)
            from hepta.hia_program_native import emit_program_machine, compile_program_machine
            row = {"degree": depth, "core_sha256": program.sha256, "input_sha256": migration["source_sha256"]}
            for name, choice in (("default", None), ("explicit", plan)):
                image = emit_program_machine(program, machine_plan=choice)
                path = Path(folder) / (str(depth) + "-" + name + ".so")
                compile_program_machine(image, program=program, output=path, machine_plan=choice, linker="ld")
                library = ctypes.CDLL(str(path))
                function = library.transform
                function.argtypes = [ctypes.c_uint8]
                function.restype = ctypes.c_uint8
                values = bytes(function(i) for i in range(256))
                require(values == bytes(result_byte(i, depth) for i in range(256)), "unexpected output")
                row[name] = {"checks": len(values), "outputs": digest(values),
                             "text": len(image.text_bytes), "object": len(image.object_bytes),
                             "object_sha256": image.sha256, "shared": path.stat().st_size,
                             "shared_sha256": digest(path.read_bytes())}
            report["depths"].append(row)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1])
