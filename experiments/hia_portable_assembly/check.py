"""Qualify one private Linux x64 install using only the fixed repository fixtures."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parent / 'hia_arm64_scalar_command'))
from abi import probe_objects
from audit import TAGS, EMITTERS, LINUX, android, bind, digest, fixtures, require, validate_arm64_scalar_object
from experiments.hia_arm64_scalar_assembly.audit import spellings
from experiments.hia_ios_scalar_abi.check import caller
from experiments.hia_native_rewrite_proof.check import check_bytes
from experiments.hia_portable_x64_check.rebuild import link_object
from experiments.hia_portable_x64_check.verify import check_bytes as check_x64
from hepta.hia_agent_assembly import assemble_program

X86 = 'x86_64-unknown-linux-gnu'
TARGETS = (X86, *TAGS)


def call(tool, target, raw=b'', refusal=()):
    p = subprocess.run([tool, target], input=raw, capture_output=True, timeout=45,
                       env={'PATH': '', 'LC_ALL': 'C'})
    if refusal:
        require(p.returncode in refusal and not p.stdout, ('unexpected acceptance', target, p.returncode))
    else:
        require(p.returncode == 0 and not p.stderr and p.stdout, (target, p.returncode, p.stderr[:180]))
    return p.stdout


def native(objects, folder):
    # C is only the caller. Compile and run fixed, independently constructed test vectors.
    rows = fixtures()
    code = [caller(r) for r in rows] + ['int main(void) {']
    names = []
    count = 0
    for r in rows:
        name = r['name']
        obj = folder / (name + '.o')
        obj.write_bytes(objects[name])
        names.append(obj.name)
        for case in r['cases']:
            args = ','.join(str(n) + 'ULL' for n in case['arguments'])
            code.append(f"if (probe_{name}({args}) != {case['expected']}ULL) return 1;")
            count += 1
    code.append('return 0; }')
    (folder / 'caller.c').write_text('\n'.join(code), encoding='ascii')
    subprocess.run(['/usr/bin/gcc', '-std=c11', '-Wall', '-Werror', '-O2', '-fno-optimize-sibling-calls',
                    '-Wl,-z,noexecstack', '-o', 'cases', 'caller.c', *names], cwd=folder,
                   check=True, timeout=60)
    subprocess.run([folder / 'cases'], cwd=folder, check=True, timeout=10, env={'PATH': '', 'LC_ALL': 'C'})
    require(count == 868, 'test count')
    return count


def controls(tool):
    src = (HERE / 'example.hepta').read_bytes()
    bad = [b'', src[:-4], src.replace(b'const 51', b'const 256'), src.replace(b'ret(result)', b'ret(bad)')]
    for target in TARGETS:
        for raw in bad:
            call(tool, target, raw, (2, 3))
    for target in ('', 'auto', 'arm64', 'arm64-apple-ios16.0-simulator'):
        call(tool, target, src, (64,))
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        for file in ('hia-assemble', 'elf', 'assembly', 'command'):
            (path / file).write_bytes((tool.parent / file).read_bytes())
            (path / file).chmod(0o700)
        for image in ('assembly', 'command', 'elf'):
            body = (path / image).read_bytes()
            (path / image).write_bytes(body + b'\0')
            call(path / tool.name, X86 if image == 'elf' else LINUX, src, (65,))
            (path / image).write_bytes(body)
    return {'invalid_source': len(bad) * len(TARGETS), 'unknown_target': 4, 'changed_image': 3}


def check(bin_dir, llvm):
    tool = bin_dir / 'hia-assemble'
    manifest = json.loads(call(tool, '--describe'))
    require(set(manifest['targets']) == set(TARGETS), 'discovery')
    objects = {target: {} for target in TARGETS}
    evidence = []
    for r in fixtures():
        name, doc = r['name'], r['document']
        doc['exports'] = [name]
        v1, v2 = spellings(doc)
        checked = assemble_program(v1)
        require(checked.canonical_bytes == assemble_program(v2).canonical_bytes, 'source mismatch')
        for target in TARGETS:
            obj = call(tool, target, v2)
            require(obj == call(tool, target, v1), (target, name, 'spelling'))
            objects[target][name] = obj
        require(objects[LINUX][name] == objects[android.TARGET][name], 'generic ELF mismatch')
        require(len({bind(objects[t][name], name, t) for t in TAGS}) == 1, 'ARM64 text mismatch')
        for target, emit in EMITTERS.items():
            obj = objects[target][name]
            require(obj == emit(checked).object_bytes, 'hosted comparison')
            proof = validate_arm64_scalar_object(checked.canonical_bytes, obj, target=target)
            require(proof['ok'] and proof['status'] == 'smt_validated_not_executed' and
                    proof['object_binding']['target'] == target and
                    proof['object_binding']['object_sha256'] == digest(obj) and
                    [x['result'] for x in proof['obligations']] == ['sat'] + ['unsat'] * 4, 'ARM64 proof')
        x64 = subprocess.run([bin_dir / 'elf', 'compile'], input=checked.canonical_bytes,
                             capture_output=True, timeout=20, check=True, env={'PATH': '', 'LC_ALL': 'C'})
        require(not x64.stderr and x64.stdout == objects[X86][name], 'x64 Core comparison')
        record = {'name': name, 'v1': digest(v1), 'v2': digest(v2), 'core': checked.sha256,
                  'objects': {t: digest(objects[t][name]) for t in TARGETS}}
        image = link_object(x64.stdout)
        outcome = check_x64(r, v1, x64.stdout, image)
        require(outcome['counterexample'] == 'unsat' and
                outcome['binding']['object_sha256'] == record['objects'][X86], 'x64 equivalence')
        record['x64_checked_final'] = digest(image)
        if r['type'] == 'u8':
            with TemporaryDirectory() as tmp:
                proof = check_bytes(v2, checked, name, bin_dir / 'elf', Path(tmp))
            require(proof['object_sha256'] == record['objects'][X86] and
                    proof['final_sha256'] == record['x64_checked_final'], 'x64 proof object or image')
            record['safe_core_u8_final'] = proof['final_sha256']
        evidence.append(record)
    arm = []
    for target in TAGS:
        with TemporaryDirectory() as tmp:
            arm.append(probe_objects(Path(tmp), target, llvm, objects[target]))
    require(all(row['calls'] == 868 for row in arm), 'arm cases')
    with TemporaryDirectory() as tmp:
        count = native(objects[X86], Path(tmp))
    return {'schema': 'hepta.hia.experiment.portable-assembly.v1', 'discovery': manifest,
            'tools': {f: digest((bin_dir / f).read_bytes()) for f in ('hia-assemble', 'elf', 'assembly', 'command')},
            'programs': evidence, 'assembly_requests': 2 * len(evidence) * len(TARGETS),
            'x86_64_native_calls': count, 'arm64_emulated': arm,
            'arm64_smt_obligations': len(EMITTERS) * 5 * len(evidence),
            'x64_experimental_return_proofs': len(evidence),
            'x64_safe_core_images': sum('safe_core_u8_final' in row for row in evidence),
            'refused_without_output': controls(tool), 'phone_executed': False}


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: check.py BIN_DIR LLVM_BIN')
    print(json.dumps(check(*(Path(p).resolve(strict=True) for p in sys.argv[1:])), indent=2, sort_keys=True))
