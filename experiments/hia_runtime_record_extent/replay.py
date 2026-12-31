"""Specialize only private copies of the fixed 467 Linux test fixture."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/'hia_runtime_linux_replay')]
from catalog import EXP, pin

FILES = (
    ('hia_runtime_large_arrays', 'caller.S',
     '8db0101eaa3dc4b8237cce1bdf4659bd6c2bf5c85adea655487ae72eeef089a9',
     '8aea6a5d402df5096ec8ed181034310d002d35842bb22bc1a9eaae1182d1d6db'),
    ('hia_runtime_large_arrays', 'large.py',
     'e57a757fa4c204e41d62e0c86484398e7c03be5d697e1be70ef0676bfea84bfc',
     '085439c44821b558e1cfaedc9492c62037cedcab940dc3fa64f816430dc168ea'),
    ('hia_runtime_layout_projection', 'static_batch.py',
     '7efba90bbef7e41384b72ef28ddd9d4013f47ec6cfc41e90b55eef8d71f3e3f2',
     '4dec173be2c3cf61eb98c50af7e0fcb116604e30d1b0fde9c8378bae75d98e2b'),
)


@contextmanager
def fixture():
    patch = pin(HERE/'fixture.patch', '822d3d7369a72517d51bc8f9af3a55f5178558be06209602228fddb72bb7f612')
    pin(HERE/'extent_math.py', '081a31f496801e0adac855214154d55c8a5e8bff136fddc80cb66498a3b4fcb7')
    with TemporaryDirectory(prefix='hia-record-extent-') as tmp:
        work = Path(tmp)
        for folder, name, before, _ in FILES:
            with (work/name).open('xb') as out:
                out.write(pin(EXP/folder/name, before))
        subprocess.run(['/usr/bin/patch', '--batch', '--fuzz=0', '-p1'],
                       cwd=work, input=patch, check=True, timeout=10, stdout=subprocess.PIPE,
                       env={'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'})
        for _, name, _, after in FILES:
            pin(work/name, after)
        helpers = runpy.run_path(str(work/'static_batch.py'))
        import extent_math
        yield helpers['Batch'](
            HERE, extent_math,
            portable='230c1ed3f5d54dc7b86adab3f3cffa7f4835c8b2d291ca26a577a355fd2ea1d1',
            script='39fd929d425b3432a69f3154e3bd84470ad7ed09aaac4a484b03882107e7c782',
            before='ec396a84724448c432e9a0b5b2b079914abe2f903f821a92a6f0d7d070c99763',
            after='d6879743bde8c2832ff4a2fb0e95c9f239921f6e79f05ff7cef50719816c533d',
            counts=dict(positive=2, handoff=18, reject=1),
            steps=277271, compared=176252832,
            previous=('text', 'public', 'state', 'archive', 'wire', 'numeric',
                      'segment', 'frame', 'record', 'layout', 'catalog'))


if __name__ == '__main__':
    with fixture() as batch:
        batch.main()
