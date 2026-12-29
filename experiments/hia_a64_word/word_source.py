"""Teach only the A64 unsigned reader that usize and u64 have the same width."""
from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/hia_compact'))
import compat_source as prior

BASE='176b3630c9308fe4b35fa7127dae32062925f4312615eb8a3366bdc70c632c46'
OLD='if load_word(o, 858112 + 8 * first) != 65 or load_word(o, 858112 + 8 * d) != 32:'
NEW="""incoming_kind = load_word(o, 858112 + 8 * first)
        outgoing_kind = load_word(o, 858112 + 8 * d)
        if incoming_kind == 65 and outgoing_kind == 64:
            return 7
        if incoming_kind == 64 and outgoing_kind == 65:
            return 7
        if incoming_kind != 65 or outgoing_kind != 32:"""


def derive():
    # Keep the two argument and loan checks before consulting either slot.
    # Only those two exact unsigned type pairs may share the no-op wrap tag.
    baseline=prior.derive()
    if sha256(baseline).hexdigest()!=BASE:
        raise ValueError('previous generator')
    saved=prior.unit.stages
    def stages():
        branch,nodes=saved()
        prior.bind.edit(nodes,'result_tag',OLD,NEW)
        return branch,nodes
    try:
        prior.unit.stages=stages
        result=prior.derive()
    finally:
        prior.unit.stages=saved
    if result==baseline:
        raise ValueError('reader unchanged')
    return result


if __name__=='__main__':
    sys.stdout.buffer.write(derive())
