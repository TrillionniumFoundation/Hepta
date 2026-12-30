"""Rebuild the fixed HIA source, extract selected guards and run Lean 4.19."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PROFILE = "074d5741f3efda21bc0731a9884ac9b16bd14a514a948ae20497dd51e1953059"
SHARED = "3f137dee15c36a999e1f3815a4a79acb75e882f7265cf393f292d9797e74188f"
SUPPORT = "823303f2f44547cdae2cfe65fb6e6f03b7b16c08ff786482dc9e5a6d26c8c382"
AUTHORS = {
    "hia_x64_additional/author.py": "0d9a8fe4581116336dea0aead321a73a7c878d985fbf979a67ea876758c92724",
    "hia_native_byte_exports/generate.py": "fcb98319064a15e24a824db0bc4c30da9258a4500a09b7b67de2681188eb15b2",
    "hia_a64_x86_replay/compiler.py": "dad7979ba8e4d411e0bb666f1896f4208c79deca7e278e35c09c9dce87ba01f5",
}
BASE = {
    "hepta/hia_agent_assembly.py": "2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7",
    "hepta/hia_program.py": "be01d89f00518a23ebd229a6fa906fec9fac00607f4b451b501a37c8b61ede11",
    "hepta/hia_program_runtime.py": "db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0",
    "tools/generate_hia_selfhost.py": "46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce",
    "tools/hia_selfhost_cli.py": "b81d8aa2406dde6943ad4ced4743de4f00e90102a830de7b35c6a13411b13730",
    "experiments/hia_wide_direct/generate.py": "d60b88eefcaaa0895b714c933409b28552f94975e4bfd9947e80ba929134f6b3",
    "experiments/hia_partition_next/backend.py": "3999eb74880a7254c42bd35114532a908e3cd52cb4c5a476d9fb1001ab124aaa",
}
FORMAL = {
    "HiaCapabilityRenaming": "8b427bae5f716c3a39945df652f63a75351aab12ee5f32a6b848fbec3997f4dc",
    "HiaCapabilityLifecycle": "e530f7e7bfbfd759a7ac27c81290a5ad1d0b4b524417d185981d47b3fb610020",
    "HiaCapabilityBorrow": "9435379c47d31f9d6c5349d2ded92bab5a5c145e0eca66a0479df55445924ae3",
    "HiaCapabilityCalls": "868938c36dc829537cb69e1b6f40896cda74007e7591c9f9c0a43d3c56a2bdb1",
}
PROOFS = ("HiaExtracted", "HiaSharedCalls", "HiaSharedLayout")


def digest(raw):
    return sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(path, pin):
    data = path.read_bytes()
    need(digest(data) == pin, path.name)
    return data


def bind(root, additional, shared):
    original = read(shared, SHARED)
    for name, pin in BASE.items():
        read(root/name, pin)
    need(additional.name == "hia_x64_additional", "additional package")
    for name, pin in AUTHORS.items():
        read(additional.parent/name, pin)
    ns = runpy.run_path(str(additional/"author.py"))
    profiles = []

    def record(text):
        result = ns["outputs"](text)
        profiles.append(result)
        return result

    # Observe the return of outputs() without changing the emitter input.
    ns["generate"].__globals__["outputs"] = record
    generated = ns["generate"](root)
    need(generated == original and len(profiles) == 1, "regenerated HIA bytes")
    text, = profiles
    need(digest(text.encode()) == PROFILE, "authoring profile")
    functions = re.split(rb"(?m)(?=^fn f\d+\()", original)[1:]
    need(len(functions) == 131, "function inventory")
    from extract import extract
    lean_source, origins = extract(text)
    need(lean_source == (HERE/"HiaExtracted.lean").read_bytes(), "Lean extraction changed")
    mapping = {}
    for name, symbol in origins.items():
        content = functions[int(symbol[1:])]
        need(content.startswith(b"fn "+symbol.encode()+b"("), "symbol mapping")
        mapping[name] = dict(fn=symbol, sha256=digest(content))
    return text, mapping


def support(formal, lean):
    lock = json.loads(read(formal/"toolchain-lock.json",
                           "af6824b79535fcf144ff823444649ef218b8af84a211cb2e9fa3082629003036"))
    need(lock["version"] == "4.19.0", "Lean version")
    read(lean, lock["lean_binary_sha256"])
    files = read(formal/"proof-dependencies.txt",
                 "77616e1c541092ffc3f6c32b02cf37746bef0466732c381e99e28de1b23310fa")
    paths = ["libInit_shared.so", "libleanshared.so", "libleanshared_1.so"]
    paths.extend(p for p in files.decode().splitlines() if p and not p.startswith("#"))
    hashes = {"lib/lean/"+p: digest((lean.parent.parent/"lib/lean"/p).read_bytes()) for p in paths}
    need(digest(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()) == SUPPORT,
         "Lean support files")
    return dict(lean=lock["version"], lean_sha256=lock["lean_binary_sha256"],
                support_sha256=SUPPORT, support_files=len(hashes))


# Alter only the selected intermediate expressions. The checker must prove
# opposite concrete decisions for these changes. No altered HIA is emitted.
MUTATIONS = (
    (1708, "48 + i * 8) != 6", "48 + i * 8) != 7", "first_writer"),
    (461, "typ != 7", "typ != 6", "mutable_to_reader"),
    (313, "n >= 25", "n >= 26", "edge_limit"),
    (223, "count * 8", "count * 4", "slot_stride"),
    (2464, "480, 512", "512, 512", "fifth_high_word"),
    (2632, "272", "216", "return_origins"),
)


def controls(text):
    from extract import extract
    lines = text.splitlines(keepends=True)
    for line, old, new, label in MUTATIONS:
        need(lines[line-1].count(old) == 1, label)
        lines[line-1] = lines[line-1].replace(old, new)
    bad, _ = extract("".join(lines))
    return bad.decode().replace("HiaShared", "Changed") + """
open HiaShared
example : aliasReject 7 7 7 6 42 42 ∧ ¬ Changed.aliasReject 7 7 7 6 42 42 := by decide
example : ¬ badType 7 6 ∧ Changed.badType 7 6 := by decide
example : argReject 25 1 1 ∧ ¬ Changed.argReject 25 1 1 := by decide
example : cfgType 1 0 + 4 ≤ cfgName 1 1 ∧ Changed.cfgName 1 1 = cfgType 1 0 := by decide
example : out1 5 4 + 8 ≤ 576 ∧ 576 < Changed.out1 5 4 + 8 := by decide
example : resultRoot 0 0 ≥ resultTag 0 4 + 8 ∧ Changed.resultRoot 0 0 = resultTag 0 3 := by decide
"""


def proof(work, formal, lean, profile, equations):
    modules = {name: read(formal/(name+".lean"), pin) for name, pin in FORMAL.items()}
    modules.update({name: (HERE/(name+".lean")).read_bytes() for name in PROOFS})
    env = dict(LEAN_PATH=str(work), LEAN_SYSROOT=str(lean.parent.parent), HOME=str(work),
               TMPDIR=str(work), LC_ALL="C", PATH="/usr/bin:/bin")

    def check(module, data, build=True):
        path = work/(module+".lean")
        path.write_bytes(data)
        command = [str(lean), "--trust=0", "-j1", "-DElab.async=false", "-DwarningAsError=true"]
        if build:
            command.extend(("-o", module+".olean"))
        process = subprocess.run([*command, path.name], cwd=work, env=env, capture_output=True,
                                 timeout=150, text=True)
        need(process.returncode == 0 and not process.stderr, (module, process.stdout, process.stderr))
        return process.stdout

    theorems = []
    for module, source in modules.items():
        need(not re.search(rb"\b(?:sorry|sorryAx|admit|axioms?|unsafe|native_decide|opaque|extern)\b",
                           source), "forbidden proof shortcut")
        need(not check(module, source), "unexpected diagnostics")
        if module in PROOFS:
            theorems.extend(re.findall(r"^theorem (\w+) ", source.decode(), flags=re.M))
    need(len(theorems) == len(set(theorems)) == 34, "named theorem count")
    audit = "import HiaSharedCalls\nimport HiaSharedLayout\n" + controls(profile) + equations
    audit += "".join("#print axioms HiaShared."+name+"\n" for name in theorems)
    outputs = check("Audit", audit.encode(), build=False).splitlines()
    need(len(outputs) == len(theorems), "dependency audit count")
    dependencies = set()
    for theorem, result in zip(theorems, outputs):
        pattern = r"'HiaShared\." + theorem + r"' depends on axioms: \[(.*)\]"
        match = re.fullmatch(pattern, result)
        need(match, result)
        deps = set(match[1].split(", "))
        need(deps <= {"propext", "Classical.choice", "Quot.sound"}, result)
        dependencies |= deps
    return dict(theorems=theorems, dependencies=sorted(dependencies),
                controls=[m[-1] for m in MUTATIONS], audit_sha256=digest(audit.encode()),
                modules={name:digest(data) for name, data in modules.items()})


def main(root, shared, lean, additional):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use Python -IB")
    sys.path.insert(0, str(HERE))
    import extract
    from samples import samples
    need(Path(extract.__file__).resolve() == HERE/"extract.py", "local extractor")
    profile, mapping = bind(root, additional, shared)
    equations, observations = samples(read(shared, SHARED), mapping)
    lock = support(root/"formal", lean)
    with TemporaryDirectory() as folder:
        proofs = proof(Path(folder).resolve(), root/"formal", lean, profile, equations)
    return dict(schema="hepta.hia.shared-profile-lean.v1", authoring_profile_sha256=PROFILE,
                shared_sha256=SHARED, author_sha256=AUTHORS["hia_x64_additional/author.py"],
                extract_sha256=digest((HERE/"extract.py").read_bytes()), source_mapping=mapping,
                vm=observations, samples_sha256=digest((HERE/"samples.py").read_bytes()),
                proof=proofs, toolchain=lock, full_hia_refinement=False, machine_proof=False)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("root", "shared", "lean"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--additional", type=Path, default=HERE.parent/"hia_x64_additional")
    args = parser.parse_args()
    answer = main(**{k:v.resolve(strict=True) for k,v in vars(args).items()})
    print(json.dumps(answer, sort_keys=True, indent=2))
