# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Eight-target in-memory object review. No platform loader or machine-code invocation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys


HERE = Path(__file__).resolve().parent
MODULES = {
    "trial.py": "75c89ac615438361966e44f6e4f486d249522498386db084d162d38074a4e2d8",
    "matrix.py": "295e3e3876f2f2891131954e288a836fd86766a4de37d6983a1f36d59ba202ef",
    "windows.py": "af2b5643ce9c415975fe87f54aab3e1567c570133ea8e8dd0e1ff0a303df0d16",
    "check_windows.py": "c234c7b9473d4294c4324a512acc65572a4845bdecb4cbdf71595b7612e04320"
}
FILES = {
    "hepta/hia_machine_x64.py": "8f0ee4e739c56c2465594e49f2da0f007a57236c06a1a70832af99e5d6aae875",
    "experiments/hia_scalar_windows/scalar_coff.py": "82607f83194ced7b87916f1785f20d52ac3c0365130610fc1a285ebbaea8cae9",
    "experiments/hia_windows_kit/windows_check.py": "a08ae32bcd74e6903beef3a3db9705789cdc6361ae6da6b1768d29eb377323ad",
    "hepta/object_structure.py": "4fb0b3d962e4b7f6ba508257bf605f4403d402e4f3d7e05cffa084b91651f5a8",
    "hepta/object_symbols.py": "aff81d724d08ed4a8c3189e3370f75e234daa010ec9e9855aedc1019d55a693f"
}


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def digest(data):
    return sha256(data).hexdigest()


def sources(trial, matrix):
    for file, (pin, core_pin) in trial["SOURCES"].items():
        name = Path(file).stem
        text = trial["checked"](HERE / file, pin).decode("ascii")
        yield name, text, core_pin, list(trial["cases"](name))
    for name, text, cases in matrix["programs"]():
        yield name, text, None, cases
    # Preserve the second argument across RDX:RAX division, and read both
    # tail slots at precisely the declared 32- or 64-bit width.
    for width in (32, 64):
        typ = "u" + str(width)
        symbol = "divided_stack_" + typ
        text = (f"hia-asm.v2 hepta.hia.program.v8 stack_test\nexports({symbol})\n"
                f"fn {symbol}(a:{typ},b:{typ},c:{typ},d:{typ},e:{typ},f:{typ}) -> ({typ}) "
                "effects(trap) entry(start)\nblock start(*)\n"
                f"  three:{typ} = const 3\n"
                f"  q:{typ} = int.div.checked(a,three)\n"
                f"  first:{typ} = int.add.wrap(q,b)\n"
                f"  second:{typ} = int.mul.wrap(c,d)\n"
                f"  third:{typ} = int.sub.wrap(e,f)\n"
                f"  sum:{typ} = int.add.wrap(first,second)\n"
                f"  result:{typ} = int.add.wrap(sum,third)\n"
                "  ret(result)\nend\n")
        top = (1 << width)-1
        cases = []
        for v in (0, 1, 2, 3, top//2, top-1, top):
            args = [top-v,v,top,3,top//2,v//2]
            a,b,c,d,e,f = args
            cases.append((args,(a//3+b+c*d+e-f) & top))
        yield symbol, text, None, cases


def setup(root):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not any(k.startswith("HEPTA_") for k in os.environ), "clean -IB")
    for file, pin in MODULES.items():
        path = HERE / file
        need(not path.is_symlink() and digest(path.read_bytes()) == pin, "module pin")
    trial = runpy.run_path(str(HERE / "trial.py"))
    for file, pin in {**trial["FILES"], **FILES}.items():
        trial["checked"](root / file, pin)
    for file, pin in trial["MODULES"].items():
        trial["checked"](HERE / file, pin)
    sys.path.insert(0, str(root))
    return (trial, *(runpy.run_path(str(HERE / name)) for name in
                     ("matrix.py", "windows.py", "check.py", "check_windows.py")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--prove", action="store_true")
    args = parser.parse_args()
    trial, matrix, win, arm, check = setup(args.hepta.resolve(strict=True))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program

    targets = win["targets"]()
    machines, emit = win["MACHINES"], win["emit"]
    need(len(targets) == len(set(targets)) == 8, "target list")
    rows, mismatches = [], []
    totals = dict(objects=0, libraries=0, interpreter_cases=0, windows_proofs=0)
    for name, text, pin, cases in sources(trial, matrix):
        core = assemble_program(text)
        need(pin is None or core.sha256 == pin, "source identity")
        fn, = core.as_dict()["functions"]
        for values, expected in cases:
            need(execute_program(core, fn["name"], values)["result"] == expected, name)
        totals["interpreter_cases"] += len(cases)
        items, a64 = {}, []
        for target in targets:
            image = emit(core, target=target)
            need(image.core_sha256 == core.sha256 and image.target == target, "emitter binding")
            data = image.object_bytes
            row = dict(object_sha256=digest(data), text_sha256=digest(image.text_bytes),
                       text_bytes=len(image.text_bytes), producer=image.producer)
            if target in machines:
                machine = machines[target]
                need(image == emit(core, target=target), "Windows re-emission")
                lib = image.library_bytes
                need(check["read_library"](lib, fn["name"]) == data and
                     check["read_object"](data, machine, fn["name"]) == image.text_bytes,
                     "library and COFF round trip")
                row.update(library_sha256=digest(lib), library_bytes=len(lib))
                totals["libraries"] += 1
                if machine == win["ARM64"]:
                    a64.append(image.text_bytes)
                if args.prove:
                    proof = check["validate"](arm, core, data, machine)
                    need(proof["result"] == "unsat" and proof["core_sha256"] == core.sha256 and
                         proof["object_sha256"] == row["object_sha256"] and
                         proof["text_sha256"] == row["text_sha256"], (name, target, proof))
                    row["proof"] = proof
                    totals["windows_proofs"] += 1
                    if name == "gray8":
                        wrong = assemble_program(text.replace("const 32640", "const 32639"))
                        alternative = emit(wrong, target=target)
                        different = check["validate"](arm, core, alternative.object_bytes, machine)
                        need(different["result"] == "sat", "incorrect rounding not distinguished")
                        mismatches.append(dict(target=target, **different))
            elif image.producer == win["word"]["PROFILE"]:
                a64.append(arm["extract"](data, target, fn["name"]))
            items[target] = row
            totals["objects"] += 1
        need(len(a64) == 5 and len(set(a64)) == 1, "Windows ARM64 text disagreement")
        rows.append(dict(name=name, core_sha256=core.sha256, source_sha256=digest(text.encode()),
                         cases=len(cases), targets=items))
    need(len(rows) == 42 and totals == dict(objects=336, libraries=84, interpreter_cases=1931,
         windows_proofs=84 if args.prove else 0), "inventory")
    need(len(mismatches) == (2 if args.prove else 0), "counterexample count")
    return dict(schema="hepta.experiment.unsigned-word-windows-trial.v1", module_sha256=MODULES,
                generated_programs=len(rows)-4, fixed_programs=4, targets=targets, **totals,
                wrong_rounding=mismatches, matching_a64_sections_per_program=5,
                solver="Z3 4.15.4" if args.prove else None, rows=rows,
                scope=dict(loaded_image=False, linked_pe=False, windows_execution=False,
                           full_windows_abi_proved=False, native_execution=False,
                           deployment_authorized=False, production_changed=False))


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
