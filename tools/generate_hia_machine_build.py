"""Author the HIA manifest command for the machine, execution and Core backend images."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_candidate_build import literals
from tools.generate_hia_runtime_manifest import source as runtime_source

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/machine_build.hepta'
BACKEND_OUTPUT = OUTPUT.with_name('backend_build.hepta')
BACKEND_OWNERS = (('core_lowering', 32), ('core_emitter', 8), ('byte_wrapper', 8))
OWNERS = (('machine_object', 12), ('execution_observation', 7))


def unit(path, schema):
    return (b'{\n  "compiler_sha256": "',
            f'",\n  "image_path": "{path}.image.bin",\n  "image_sha256": "'.encode(),
            f'",\n  "schema": "hepta.hia.{schema}-native.v1",\n  "source_sha256": "'.encode(),
            b'"\n}\n')


def templates(backend=False):
    if not backend:
        yield 'machine_state', unit('machine-state', 'machine-state')
        yield 'machine_instructions', unit('machine-instructions', 'machine-instructions')
    for owner, count in (BACKEND_OWNERS if backend else OWNERS):
        schema = owner.replace('_', '-')
        names = [owner + '_pool'] + [f'{owner}_{index:03d}' for index in range(count)]
        for name in names:
            yield name, unit(name, schema + '-unit')
        paths = ',\n'.join(f'    "{name}": "{name}/manifest.json"' for name in sorted(names))
        yield owner, (b'{\n  "abi_sha256": "', b'",\n  "compiler_sha256": "',
                      (f'",\n  "schema": "hepta.hia.{schema}-native.v1",\n'
                       '  "unit_manifests": {\n' + paths + '\n  }\n}\n').encode())


def source(backend=False):
    return manifest_source(list(templates(backend)), 65 if backend else 1)


def manifest_source(programs, first):
    text = '''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) == 0:
        return 4294967295
    tag = byte(s, 0)
'''
    for i, _ in enumerate(programs, first):
        text += f'''    if tag == {i}:
        return render{i}(s, o)
'''
    text += '    return 4294967295\n'
    for i, (_, chunks) in enumerate(programs, first):
        count = len(chunks)-1
        size = sum(map(len, chunks)) + count*64
        text += f'''
def render{i}(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {1 + 32*count}:
        return 4294967295
    if length(o) < {size}:
        return 4294967294
'''
        at = 0
        for j, piece in enumerate(chunks):
            if j:
                text += f'    digest_hex(s, o, {1 + 32*(j-1)}, {at})\n'
                at += 64
            text += literals('o', at, piece)
            at += len(piece)
        text += f'    return {size}\n'
    helpers = runtime_source()
    return text + helpers[helpers.index('\ndef digest_hex('):]


def generate(backend=False):
    return render_assembly(document(source(backend), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
    BACKEND_OUTPUT.write_bytes(generate(backend=True))
