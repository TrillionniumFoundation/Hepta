"""Bind the fixed HIA pair encoder to 12 Lean literals, final ELF and observed RX text."""
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT)]

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_safe_core_leaf_elf import PAIR_LAYOUT, bind_pair_artifact
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from checker8 import verify, negative_controls
from encoder8 import ENCODER_SHA256, SOURCE, build_encoder, encode
from tools.qualify_hia_pair_select import RELATIONS, _link, request_for

PROOF = HERE / 'PairSelect8.lean'
MODEL_SHA256 = '20687a884a522a3ac3489f57423534a287deaa1411af82ee22002338863b465a'
CASES = (0, 1, 2, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff)
CONDITIONS = ('eq', 'ne', 'lt', 'le', 'gt', 'ge')
BASE = ROOT / 'benchmarks/hia_checked_plan/minimum.hepta'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def proof_bodies(raw):
    pattern = (r'^def body_([0-5])_([01]) : List UInt8 := '
               r'\[((?:0x[0-9a-f]{2}, ){7}0x[0-9a-f]{2})\]$')
    pairs = re.findall(pattern, raw.decode('utf8'), re.MULTILINE)
    result = {(int(r), int(d)): bytes(int(b, 16) for b in row.split(', ')) for r, d, row in pairs}
    require(len(pairs) == len(result) == len(set(result.values())) == 12, 'incomplete Lean table')
    return result


def kernel(lean, raw, work):
    require(digest(raw) == MODEL_SHA256, 'unreviewed proof source')
    expected = json.loads((ROOT / 'formal/toolchain-lock.json').read_bytes())['lean_binary_sha256']
    require(digest(lean.read_bytes()) == expected, 'use the pinned Lean 4.19.0 binary')
    source = work / PROOF.name
    source.write_bytes(raw)
    call = subprocess.run([str(lean), '-j1', source.name], cwd=work, env={'PATH': str(lean.parent)},
                          check=True, capture_output=True, timeout=120, text=True)
    require(not call.stderr and source.read_bytes() == raw and digest(lean.read_bytes()) == expected,
            'proof check was not stable')
    out = call.stdout.strip()
    require(out.splitlines() == [
        "'PairSelect8.literal_layout' depends on axioms: [propext]",
        "'PairSelect8.cmov_result' depends on axioms: [propext, Quot.sound]",
        "'PairSelect8.flags_match' depends on axioms: [propext, Classical.choice, Quot.sound]",
        "'PairSelect8.execute_program' depends on axioms: [propext, Quot.sound]",
        "'PairSelect8.all_inputs' depends on axioms: [propext, Classical.choice, Quot.sound]"],
        'unexpected proof diagnostics or axioms')
    return out


def observe(proof, obj, raw, fd, fn, body):
    seen = bind_loaded_safe_core_artifact(obj, raw, 'calculate', fd, fn, artifact_layout=PAIR_LAYOUT)
    require(seen['image_binding'] == proof['image_binding']
            and seen['exact_live_executable_bytes_observed']
            and seen['image_binding']['linked_text_sha256'] == digest(body)
            and seen['image_binding']['entry_offset'] == 0
            and seen['loaded_executable_bytes'] == len(body)
            and seen['loaded_executable_sha256'] == digest(body), 'loaded text differs from theorem')
    return seen['loaded_executable_sha256']


def exercise(fn, r, d):
    fn.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
    fn.restype = ctypes.c_uint64
    calls = 0
    for x in CASES:
        for y in CASES:
            flag = (x == y, x != y, x < y, x <= y, x > y, x >= y)[r]
            expected = x if flag != bool(d) else y
            for a, b in ((0, 0), (0x12345678, 0xfedcba98), (0xffffffff, 0)):
                require(fn(x | (a << 32), y | (b << 32)) == expected, 'native mismatch')
                calls += 1
    return calls


def run(work, bodies):
    require(tuple(RELATIONS) == CONDITIONS, 'unexpected condition order')
    base = BASE.read_text(encoding='utf8')
    encoder = build_encoder(work)
    rows = []
    # Keep all libraries and descriptors alive so dlopen never sees a reused path.
    functions = []
    with ExitStack() as stack:
        for r, condition in enumerate(CONDITIONS):
            for d in (0, 1):
                source = base.replace('compare.lt', 'compare.' + condition)
                if d:
                    source = source.replace('select(lt,x,y)', 'select(lt,y,x)')
                checked, name, request = request_for(assemble_program(source))
                require(name == 'calculate' and request == bytes([r, d]), 'Core input mismatch')
                body = bodies[r, d]
                text = encode(encoder, request)
                require(text == body, 'HIA output differs from Lean for ' + request.hex())
                area = work / request.hex()
                area.mkdir()
                obj, dst, linked, _ = _link(area, name, text)
                proof = verify(checked, obj, linked, body)
                raw, _, fd = _pin_native_artifact(dst)
                stack.callback(os.close, fd)
                bound = bind_pair_artifact(obj, raw, name)
                require(bound['text'] == body and bound['binding'] == proof['image_binding']
                        and digest(raw) == proof['subject']['final_image_sha256']
                        and digest(obj) == proof['subject']['object_sha256'], 'ELF binding failed')
                lib = ctypes.CDLL('/proc/self/fd/' + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
                fn = lib.calculate
                functions.append(fn)
                before = observe(proof, obj, raw, fd, fn, body)
                calls = exercise(fn, r, d)
                require(before == observe(proof, obj, raw, fd, fn, body), 'RX observation changed')
                rows.append({'condition': condition, 'reverse': bool(d), 'request': request.hex(),
                             'body': body.hex(), 'linked_and_live_text_sha256': before, 'cases': calls,
                             'subject': proof['subject'], 'solver_profile': proof['profile'],
                             'queries': [[q['name'], q['result']] for q in proof['obligations']]})
    return rows


def main(lean):
    inputs = {p: p.read_bytes() for p in (BASE, SOURCE, PROOF)}
    model = inputs[PROOF]
    with TemporaryDirectory(prefix='hia-pair-lean-') as directory:
        work = Path(directory)
        axioms = kernel(lean, model, work)
        bodies = proof_bodies(model)
        controls = negative_controls(bodies)
        rows = run(work, bodies)
    require(all(p.read_bytes() == content for p, content in inputs.items()), 'input drift')
    require(len(rows) == 12 and sum(row['cases'] for row in rows) == 1764, 'case count')
    print(json.dumps({'schema': 'hia.pair8-lean-replay.v1', 'status': 'PASS',
                      'encoder_sha256': ENCODER_SHA256, 'lean_source_sha256': digest(model),
                      'lean_kernel_output': axioms, 'lean_proves_x86_implementation': False,
                      'lean_proves_loader': False, 'whole_language_proved': False,
                      'inputs': {str(p.relative_to(ROOT)): digest(v) for p, v in inputs.items()},
                      'bodies': rows, 'refusal_checks': controls, 'native_cases': 1764}, indent=2, sort_keys=True))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: replay.py /absolute/path/to/lean')
    main(Path(sys.argv[1]).resolve(strict=True))
