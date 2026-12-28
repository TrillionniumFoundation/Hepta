"""Generate the four-component workspace frame and its two HIA filter transports."""
from pathlib import Path

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_artifact_publication import document
from tools.generate_hia_core_workspace_pipeline import BUNDLE_LIMIT, MAGIC
from tools.generate_hia_filter_build import source as filter_source
from tools.generate_hia_source_build import POLICY

DIRECTORY = Path(__file__).resolve().parents[1] / 'examples/hia_bootstrap'
FRAMER = DIRECTORY / 'workspace_build.hepta'
BRIDGE = DIRECTORY / 'workspace_bridge.hepta'
EXTENTS = (358526, 516444, 225392, 628108)
ROLES = {
    'M': ('native_filter_packer', b'HIAFLT01', 9141),
    'B': ('native_filter_packer', b'HIAFLT01', 20517),
}


def source():
    # The four independently qualified images use the same bounded length
    # records as the source builder. Validate every record before writing.
    text = f'''def frame(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != {sum(EXTENTS) + 32} or length(s) > {BUNDLE_LIMIT}:
        return 4294967295
'''
    at = 0
    for n in EXTENTS:
        text += f'''    if uint(s, {at}, 8) != {n}:
        return 4294967295
'''
        at += n + 8
    text += f'''    if length(o) < {sum(EXTENTS) + 48}:
        return 4294967294
'''
    for i, n in enumerate((MAGIC, *EXTENTS, 1)):
        text += f'    write(o, {8*i}, {n}, 8)\n'
    at, dest = 8, 48
    for n in EXTENTS:
        text += f'    copy_bytes(s, o, {at}, {dest}, {n})\n'
        at += n + 8
        dest += n
    text += f'    return {dest}\n'
    return text + POLICY[POLICY.index('\ndef copy_bytes('):]


def generate():
    return (render_assembly(document(source(), 'workspace_build')).encode(),
            render_assembly(document(filter_source(ROLES), 'selfhost_exec')).encode())


if __name__ == '__main__':
    framer, bridge = generate()
    FRAMER.write_bytes(framer)
    BRIDGE.write_bytes(bridge)
