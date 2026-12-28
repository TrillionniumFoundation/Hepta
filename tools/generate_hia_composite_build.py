"""Author the HIA runtime manifest command for composite application groups."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_candidate_build import literals
from tools.generate_hia_runtime_manifest import source as runtime_source

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/composite_build.hepta'
FUNCTIONS = ('admit', 'advanced', 'records', 'render', 'terms')
GROUPS = {'F': 'functions', 'C': 'constructor', 'O': 'outer'}


def parts(tag):
    # The template separator denotes a raw 32-byte dependency digest in wire order.
    text = '{\n'
    if tag == 'O':
        text += '  "function_sources_sha256": {\n'
        text += ',\n'.join(f'    "{name}": "@"' for name in FUNCTIONS)
        text += '\n  },\n'
    if tag != 'C':
        text += '  "helpers_source_sha256": "@",\n'
    names = FUNCTIONS if tag == 'F' else ('owner', 'render')
    text += '  "kernels": {\n'
    text += ',\n'.join(f'    "{name}": "{name}/manifest.json"' for name in names)
    text += '\n  },\n'
    text += f'  "schema": "hepta.hia.composite-{GROUPS[tag]}-native.v1",\n'
    text += '  "types_source_sha256": "@"\n}\n'
    return text.encode('ascii').split(b'@')


def source():
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0:
        return 4294967295
    tag = byte(s, 0)
'''
    for tag in GROUPS:
        text += f'''    if tag == {ord(tag)}:
        return group{tag}(s, o)
'''
    text += '    return 4294967295\n'
    for tag in GROUPS:
        chunks = parts(tag)
        digests = len(chunks)-1
        size = sum(map(len, chunks)) + 64*digests
        text += f'''
def group{tag}(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {1 + 32*digests}:
        return 4294967295
    if length(o) < {size}:
        return 4294967294
'''
        at = 0
        for i, chunk in enumerate(chunks):
            if i:
                text += f'    digest_hex(s, o, {1 + 32*(i-1)}, {at})\n'
                at += 64
            text += literals('o', at, chunk)
            at += len(chunk)
        text += f'    return {size}\n'
    helpers = runtime_source()
    return text + helpers[helpers.index('\ndef digest_hex('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
