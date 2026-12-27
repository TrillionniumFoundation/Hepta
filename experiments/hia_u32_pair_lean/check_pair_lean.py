"""Recheck the fixed Lean proof, including four rejected perturbations."""
from hashlib import sha256
import json
from pathlib import Path
import re
from subprocess import PIPE, STDOUT, run
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
PIN = "6f8b419621ef0365c1d7db15f5b4c7211d1ad55c904db8917bacfe52890afa66"
EXPECT = {
    'literal_layout': ['propext'],
    'flags_match': ['propext', 'Classical.choice', 'Quot.sound'],
    'execute_program': ['propext', 'Quot.sound'],
    'all_inputs': ['propext', 'Classical.choice', 'Quot.sound'],
}
# Check rejection in the intended theorem, not just a nonzero compiler exit.
MUTATIONS = [
    ('literal_layout', 'SETNE for EQ in body_0_0', '0x94, 0xc1', '0x95, 0xc1'),
    ('mask_is_u32', 'clear input bit 0', '0xffffffff#32', '0xfffffffe#32'),
    ('condition_nat', 'test CF alone for BE', 'f.cf || f.zf', 'f.cf'),
    ('execute_program', 'invert CMOVNE', 'if !s.flags.zf', 'if s.flags.zf'),
]


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check():
    source = (ROOT / 'PairSelect.lean').read_bytes()
    require(sha256(source).hexdigest() == PIN, 'changed proof file')
    original = source.decode('utf-8')
    version = run(['lean', '--version'], stdout=PIPE, check=True, text=True, timeout=15).stdout.strip()
    require(version.startswith('Lean (version 4.19.0,'), 'Lean 4.19.0 required')
    result = {'lean': version, 'proof_sha256': PIN, 'rejected_changes': []}
    with TemporaryDirectory(dir=ROOT) as tmp:
        def check_text(text):
            (Path(tmp) / 'PairSelect.lean').write_bytes(text.encode('utf-8'))
            return run(['lean', '-DwarningAsError=true', 'PairSelect.lean'], cwd=tmp,
                       timeout=60, stdout=PIPE, stderr=STDOUT, text=True)

        verified = check_text(original)
        require(verified.returncode == 0, verified.stdout)
        wanted = [f"'PairSelect.{n}' depends on axioms: [{', '.join(deps)}]"
                  for n, deps in EXPECT.items()]
        require(verified.stdout.splitlines() == wanted, 'unexpected axiom report')
        result['axioms'] = EXPECT
        for theorem, label, before, after in MUTATIONS:
            require(before in original, 'missing mutation site')
            response = check_text(original.replace(before, after, 1))
            at = re.search(r'PairSelect\.lean:(\d+):\d+: error:', response.stdout)
            require(response.returncode == 1 and at, 'expected theorem failure for ' + label)
            line = int(at.group(1))
            preceding = original.splitlines()[:line]
            owner = [s.split()[1] for s in preceding if s.startswith('theorem ')][-1]
            require(owner == theorem, f'{label} rejected in {owner} instead of {theorem}')
            result['rejected_changes'].append({'change': label, 'theorem': owner, 'line': line})
    return {'status': 'PASS', **result}


if __name__ == '__main__':
    print(json.dumps(check(), sort_keys=True, indent=2))
