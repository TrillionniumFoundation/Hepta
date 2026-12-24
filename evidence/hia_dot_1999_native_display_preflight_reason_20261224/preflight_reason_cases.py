"""Frozen display-only cases, prepare now; do not execute until CPU release."""
from pathlib import Path
import random

# Actual earlier source fixtures include valid preflight/invalid grammar; those
# must return reason 'unknown', never new parser authority or a guessed message.
def cases(prior_fixture_dir):
    prior_fixture_dir=Path(prior_fixture_dir)
    for p in sorted(prior_fixture_dir.glob('*.hia')):
        yield 'actual-'+p.stem,p.read_bytes()
    fixed={
      'empty':b'','lf':b'\n','crlf':b'\r\n','final-cr':b'x\r','embedded-cr':b'x\ry',
      'crcrlf':b'x\r\r\n','empty-final-line':b'x\r\n','valid-del':b'\x7f',
      'valid-c1':'\u0085\u009f\u2028\u2029'.encode(),'bom-start':b'\xef\xbb\xbf',
      'bom-middle':b'x\xef\xbb\xbfy','normal-unicode':'é😀\u0080\u07ff\u0800\ud7ff\ue000\uffff\U0010ffff'.encode(),
      'nul':b'\0','tab':b'\t','vt':b'\x0b','ff':b'\x0c','escape':b'\x1b',
      'invalid-utf8':b'\xff','invalid-overlong':b'\xc0\xaf','invalid-surrogate':b'\xed\xa0\x80',
      'invalid-truncated':b'\xf0\x90\x80','invalid-high':b'\xf4\x90\x80\x80',
      'row-limit-exact':b'x'*16384,'row-plus-one':b'x'*16385,
      'row-limit-includes-cr':b'x'*16384+b'\r\n','row-limit-valid-crlf':b'x'*16383+b'\r\n',
      'multibyte-row-exact':'é'.encode()*8192,'multibyte-row-plus-one':'é'.encode()*8192+b'x',
      'rows-exact':b'\n'*16383,'rows-plus-one':b'\n'*16384,
      'utf8-over-control':b'\x00\xff','utf8-over-bom':b'\xef\xbb\xbf\xff',
      'utf8-over-width':b'x'*16385+b'\n\xff','utf8-over-cr':b'x\r\ny\rz\n\xff',
      'utf8-over-row-count':b'\n'*16384+b'\xff',
      'control-over-width':b'x'*16385+b'\n\x00','control-over-cr':b'x\ry\n\x00',
      'control-over-row-count':b'\n'*16384+b'\x00',
      'bom-over-width':b'x'*16385+b'\n\xef\xbb\xbf',
      'row-count-over-width':b'x'*16385+b'\n'*16384,'row-count-over-cr':b'x\ry'+b'\n'*16384,
      'first-row-cr-before-later-width':b'a\rb\n'+b'x'*16385,
      'first-row-width-before-later-cr':b'x'*16385+b'\na\rb',
      'same-row-width-before-cr':b'\r'+b'x'*16384,
      'unicode-before-cr':'π😀'.encode()+b'\ra\r\n',
      'unicode-before-budget':'π😀\n'.encode()+b'x'*16385,
      'full-source-cap-width':b'x'*(1<<20),
      'full-source-cap-invalid-last':b'x'*((1<<20)-1)+b'\xff',
      'full-source-cap-control-last':b'x'*((1<<20)-1)+b'\x00',
      'full-source-cap-cr-last':b'x'*((1<<20)-1)+b'\r',
      'full-source-cap-valid':(b'x'*16383+b'\n')*64,
    }
    for ch in range(32):fixed[f'control-{ch}']=bytes([ch])
    for ch in (0x7f,0x80,0xbf,0xc0,0xc1,0xc2,0xdf,0xe0,0xed,0xef,0xf0,0xf4,0xf5,0xff):
        fixed[f'lead-{ch}']=bytes([ch])
    for name,raw in fixed.items():yield name,raw
    rng=random.Random(1998)
    for i in range(128):
        rows=[]
        for j in range(rng.randrange(1,8)):
            if rng.randrange(3)==0:row=rng.randbytes(rng.randrange(0,64))
            else:
                scalars=[rng.choice((rng.randrange(128),rng.randrange(128,0xd800),rng.randrange(0xe000,0x110000))) for _ in range(rng.randrange(0,35))]
                row=''.join(chr(c) for c in scalars).encode()
            rows.append(row+rng.choice((b'',b'\r',b'\r\r')))
        yield f'random-{i}',b'\n'.join(rows)
