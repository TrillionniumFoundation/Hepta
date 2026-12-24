"""Frozen positive/unknown grammar display controls, source preparation only."""
from pathlib import Path
import random
MAX_SOURCE=1<<20

def source(module='demo',function='calculate',param='a',block='entry',flag='flag',one='one',value='answer',version=1,newline=b'\n',comment=False,ops=True,target=None):
    h=f'hia-asm.v{version} hepta.hia.program.v9 {module}'.encode()
    f=f'fn {function}({param}:u8) -> (u8) effects() entry({block}) return_loans([null])'.encode()
    b=f'block {block}({param}:u8)'.encode()
    rows=[h,f,b]
    if comment:rows.insert(0,'# 原始源码 π'.encode())
    if ops:rows.extend([f'  {flag}:bool = const() {{"value":true}}'.encode(),f'  {one}:u8 = const() {{"value":1}}'.encode(),f'  {value}:u8 = int.add.wrap({param},{one})'.encode()])
    rows.extend([target if target is not None else f'  ret {value if ops else param}'.encode(),b'end',b''])
    return newline.join(rows)

def cases(fixture_root):
    fixture_root=Path(fixture_root)
    for version in (1,2):
        yield f'actual-syntax-{version}',(fixture_root/f'actual-syntax-{version}.hia').read_bytes(),True
    for p in sorted(fixture_root.glob('legacy-*.hia')):
        yield f'lexical-{p.stem}',p.read_bytes(),False
    yield 'actual-eof',(fixture_root/'actual-eof.hia').read_bytes(),False
    base=source()
    positive={
      'bare-return-lf':base,
      'bare-return-crlf':source(newline=b'\r\n'),
      'v2-comment-lead':source(version=2,comment=True),
      'v2-no-comment':source(version=2),
      'bare-no-operations':source(ops=False),
      'bare-tabs-trailing':source(target=b'\t ret answer\t  '),
      'bare-name128':source(target=b'ret '+b'A'*128),
      'name128-prefix':source(module='M'*128,function='F'*128,param='a'*128,block='b'*128,flag='c'*128,one='d'*128,value='e'*128),
      'negative-const':base.replace(b'{"value":1}',b'{"value":-123456789}'),
      'zero-const':base.replace(b'{"value":1}',b'{"value":0}'),
      'null-const':base.replace(b'{"value":1}',b'{"value":null}'),
      'false-const':base.replace(b'{"value":true}',b'{"value":false}'),
      'blank-rows':base.replace(b'block entry',b'\n\nblock entry'),
      'v2-whole-comment-mid':source(version=2).replace(b'  ret answer',b'# note \xf0\x9f\x98\x80\n  ret answer'),
      'suffix-unknown-grammar-after-target':base+b'??? invalid later\n'}
    # Exactly 1MiB raw source with valid global lexical structure. Later
    # grammar rows cannot displace the already earlier bare-return refusal.
    full=base
    while len(full)<MAX_SOURCE:
        remain=MAX_SOURCE-len(full)
        if remain==1:full+=b'\n'
        else:
            take=min(remain,16385);full+=b'x'*(take-1)+b'\n'
    assert len(full)==MAX_SOURCE
    positive['exact-raw-cap']=full
    for name,raw in positive.items():yield name,raw,True
    negative={
      'valid-return':source(target=b'  ret(answer)'),
      'ret-open-paren':source(target=b'  ret(answer'),
      'ret-close-paren':source(target=b'  ret answer)'),
      'ret-parentheses-whitespace':source(target=b'  ret (answer)'),
      'ret-two-names':source(target=b'  ret answer other'),
      'ret-tab-separator':source(target=b'  ret\tanswer'),
      'ret-name129':source(target=b'ret '+b'A'*129),
      'ret-unicode-name':source(target='ret π'.encode()),
      'ret-inline-comment-v2':source(version=2,target=b'ret answer # comment'),
      'ret-comma':source(target=b'ret answer,one'),
      'ret-name-dot':source(target=b'ret answer.x'),
      'ret-not-ret':source(target=b'return answer'),
      'malformed-jump':source(target=b'jump entry'),
      'malformed-branch':source(target=b'branch flag entry'),
      'malformed-trap':source(target=b'trap 12'),
      'missing-header':base.split(b'\n',1)[1],
      'wrong-schema':base.replace(b'program.v9',b'program.v8'),
      'header-name-too-long':source(module='A'*129),
      'malformed-header':base.replace(b'hia-asm.v1',b'hia-asm.v999'),
      'wrong-fn-param':base.replace(b'calculate(a:u8)',b'calculate(a)'),
      'two-formals':base.replace(b'calculate(a:u8)',b'calculate(a:u8,b:u8)'),
      'bad-loan':base.replace(b'[null]',b'[1]'),
      'missing-loan':base.replace(b' return_loans([null])',b''),
      'effects-other':base.replace(b'effects()',b'effects(read)'),
      'malformed-block':base.replace(b'block entry(a:u8)',b'block entry(a)'),
      'prior-block-terminated':base.replace(b'  ret answer',b'  ret(answer)\n  ret answer'),
      'prior-end-then-ret':base.replace(b'  ret answer',b'  ret(answer)\nend\n  ret answer'),
      'earlier-unknown-opcode-shape':base.replace(b'int.add.wrap(a,one)',b'foo.bar(a,one)'),
      'earlier-invalid-op-operand':base.replace(b'int.add.wrap(a,one)',b'int.add.wrap(a,22)'),
      'earlier-bad-const-json':base.replace(b'{"value":1}',b'{"value":01}'),
      'earlier-const-large':base.replace(b'{"value":1}',b'{"value":1234567890}'),
      'earlier-bad-attrs':base.replace(b'{"value":1}',b'{"value":1,}'),
      'earlier-other-ops':base.replace(b'  answer:u8 = int.add.wrap(a,one)',b'  answer:u8 = int.mul.wrap(a,one)'),
      'earlier-v2-short-const':source(version=2).replace(b'const() {"value":1}',b'const 1'),
      'v1-comment-lead':source(version=1,comment=True),
      'v2-inline-comment-earlier':source(version=2).replace(b'const() {"value":1}',b'const() {"value":1} # comment'),
      'unicode-space-before-header':b'\xc2\xa0'+base,
      'unknown-double-space-fn':base.replace(b'fn calculate',b'fn  calculate'),
      'lexical-invalid-utf8-later':base+b'\xff',
      'lexical-nul-later':base+b'\0',
      'lexical-bom-later':base+b'\xef\xbb\xbf',
      'lexical-cr-later':base+b'x\r',
      'lexical-line-width-later':base+b'x'*16385,
      'lexical-line-count-later':base+b'\n'*16384,
      'lexical-mixed-width-utf8':base+b'x'*16385+b'\n\xff',
      'exact-cap-invalid-last':full[:-1]+b'\xff'}
    for name,raw in negative.items():yield name,raw,False
    rng=random.Random(2014)
    alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_'
    rest=alphabet+'0123456789'
    def name():
        return rng.choice(alphabet)+''.join(rng.choice(rest) for _ in range(rng.randrange(1,32)))
    for i in range(64):
        version=rng.choice((1,2))
        raw=source(name(),name(),name(),name(),name(),name(),name(),version,rng.choice((b'\n',b'\r\n')),version==2 and rng.choice((True,False)),rng.choice((True,False)))
        yield f'random-canonical-{i}',raw,True
        yield f'random-earlier-fault-{i}',raw.replace(b' return_loans([null])',b' return_loans([1])'),False
