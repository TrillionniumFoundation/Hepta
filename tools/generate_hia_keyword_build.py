"""Author the keyword component framing command and standalone original packer."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_runtime_manifest import source as runtime_source
from tools.generate_hia_selfhost_keyword_modules import FRAME_MAGIC, LAYOUT_VERSION, SOURCE_PATHS, LIMIT, adapter_template

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'examples/hia_bootstrap/keyword_frame.hepta'
PACKER = OUTPUT.with_name('keyword_packer_cli.hepta')


def source():
    # Input is delivery tag, initializer length, initializer and semantic bytes.
    text = f'''def frame(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 11 or length(s) > {LIMIT - len(adapter_template()[0]) + 9}:
        return 4294967295
    tag = byte(s, 0)
    if tag > 2:
        return 4294967295
    initial = 0
    i = 0
    while i < 8:
        initial = initial | (byte(s, i + 1) << (8 * i))
        i = i + 1
    body = length(s) - 9
    if initial == 0 or initial >= body:
        return 4294967295
    if length(o) < body + 32:
        return 4294967294
    write(o, 0, {FRAME_MAGIC}, 8)
    write(o, 8, initial, 8)
    write(o, 16, body - initial, 8)
    write(o, 24, {LAYOUT_VERSION} | (tag << 32), 8)
    at = 0
    while at < body:
        store(o, at + 32, byte(s, at + 9))
        at = at + 1
    return body + 32
'''
    helpers = runtime_source()
    return text + helpers[helpers.index('\ndef write('):]


def generate():
    source_bytes = (ROOT / SOURCE_PATHS['packer']).read_bytes()
    header, code = source_bytes.split(b'\n', 1)
    if header != b'hia-asm.v1 hepta.hia.program.v9 selfhost_keyword_bundle_packer':
        raise ValueError('unexpected HIA keyword packer source')
    command = b'hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n' + code
    return render_assembly(document(source(), 'selfhost_exec')).encode(), command


if __name__ == '__main__':
    framing, standalone = generate()
    OUTPUT.write_bytes(framing)
    PACKER.write_bytes(standalone)