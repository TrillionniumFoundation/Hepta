"""Fixed layout and arithmetic replay. Only the reviewed local batch is selectable."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
for name, expected in (
    ('static_batch.py', '7efba90bbef7e41384b72ef28ddd9d4013f47ec6cfc41e90b55eef8d71f3e3f2'),
    ('layout_math.py', 'd2ade15b00cd4089674c821d0e432aa5eb96c6d5974515b30b402808f49c64ca'),
):
    if sha256((HERE/name).read_bytes()).hexdigest() != expected:
        raise ValueError(name)
sys.path.insert(0, str(HERE))
from static_batch import Batch
import layout_math

suite = Batch(HERE, layout_math,
              portable='fa8757b2c40315692915c90930781485e2de022ed5b208f10f81a04049ae5017',
              script='ad45468a65099f907fe8b4b86996f297a5ebe3b1b92036d719d583f887f0f8c0',
              before='c0f19c7efcb6047dd6449dcb97ebc45324ab9f98a1693a1be05722cc06dac4b0',
              after='706d2387ddd82e61d62eabda3087212be1d6b481cddd4fc77b2241b0e4f48c37',
              counts=dict(positive=24, handoff=10, control=2, reject=10),
              steps=639884, compared=103042,
              previous=('text', 'public', 'state', 'archive', 'wire', 'numeric',
                        'segment', 'frame', 'record'))

if __name__ == '__main__':
    suite.main()
