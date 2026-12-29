"""Author bounded selector, image and link frames for the admitted Store cost unit."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_source_build import POLICY

OUTPUT = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap/store_cost_build.hepta'
IMAGE_BYTES = 46526
OBJECT_BYTES = (1976, 992, 47352)


def header(magic, first, second, label):
    words = [int.from_bytes(magic, 'little'), first, second, 0]
    text = ''.join(f'    write(o, {8*i}, {value}, 8)\n' for i, value in enumerate(words))
    for i, value in enumerate(label):
        text += f'    write(o, {32+i}, {value}, 1)\n'
    return text


def source():
    records = 8 * len(OBJECT_BYTES) + sum(OBJECT_BYTES)
    text = f'''def dispatch(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 2 or length(s) > 1048576:
        return 4294967295
    if byte(s, 0) == 65:
        if length(s) != 2 or byte(s, 1) > 1:
            return 4294967295
        if length(o) < 8:
            return 4294967294
        write(o, 0, byte(s, 1), 8)
        return 8
    if byte(s, 0) == 69:
        return embed(s, o)
    if byte(s, 0) == 76:
        return link(s, o)
    return 4294967295

def embed(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {9 + IMAGE_BYTES}:
        return 4294967295
    if uint(s, 1, 8) != {IMAGE_BYTES}:
        return 4294967295
    if length(o) < {47 + IMAGE_BYTES}:
        return 4294967294
'''
    text += header(b'HIAEMB01', 15, IMAGE_BYTES, b'component_image')
    text += f'''    copy_bytes(s, o, 9, 47, {IMAGE_BYTES})
    return {47 + IMAGE_BYTES}

def link(s:readbuf, o:mutbuf) -> u32:
    if length(s) != {1 + records}:
        return 4294967295
'''
    cursor = 1
    for length in OBJECT_BYTES:
        text += f'''    if uint(s, {cursor}, 8) != {length}:
        return 4294967295
'''
        cursor += 8 + length
    text += f'''    if length(o) < {38 + records}:
        return 4294967294
'''
    text += header(b'HIALNK01', len(OBJECT_BYTES), 6, b'_start')
    text += f'''    copy_bytes(s, o, 1, 38, {records})
    return {38 + records}
'''
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return render_assembly(document(source(), 'selfhost_exec')).encode()


if __name__ == '__main__':
    OUTPUT.write_bytes(generate())
