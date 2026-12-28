"""Author the standalone HIA packer-profile and publication-frame command."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import MAGIC, document
from tools.generate_hia_source_build import POLICY
from tools.generate_hia_source_build_bootstrap import words

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/publication_build.hepta'
BEFORE = b'hia-asm.v1 hepta.hia.program.v8 artifact_publication_packer\n'
AFTER = b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'


def source():
    text = f'''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    if byte(s, 0) == 80:
        return profile(s, o)
    if byte(s, 0) == 70:
        return frame(s, o)
    return 4294967295

def profile(s:readbuf, o:mutbuf) -> u32:
    if length(s) <= {1 + len(BEFORE)}:
        return 4294967295
'''
    for at, value, n in words(BEFORE):
        text += f'''    if uint(s, {1 + at}, {n}) != {value}:
        return 4294967295
'''
    text += f'''    n = length(s) - {1 + len(BEFORE)}
    if n + {len(AFTER)} > length(o):
        return 4294967294
'''
    for at, value, n in words(AFTER):
        text += f'    write(o, {at}, {value}, {n})\n'
    text += f'''    copy_bytes(s, o, {1 + len(BEFORE)}, {len(AFTER)}, n)
    return n + {len(AFTER)}

def frame(s:readbuf, o:mutbuf) -> u32:
    if length(s) < 19:
        return 4294967295
    policy = uint(s, 1, 8)
    if policy == 0 or policy > length(s) - 18:
        return 4294967295
    sha = uint(s, 9 + policy, 8)
    if sha == 0 or sha != length(s) - 17 - policy:
        return 4294967295
    if 24 + policy + sha > length(o) or 24 + policy + sha > 1048576:
        return 4294967294
    write(o, 0, {MAGIC}, 8)
    write(o, 8, policy, 8)
    write(o, 16, sha, 8)
    copy_bytes(s, o, 9, 24, policy)
    copy_bytes(s, o, 17 + policy, 24 + policy, sha)
    return 24 + policy + sha
'''
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
