"""Generate the Linux ARM64 startup with distinct invalid and capacity status codes."""
import ast
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hia_a64_driver'))
from driver_source import assembly as original,src,need


def statements():
    seq=src.statements()
    pos=seq.index(('blr',9,0,0))+1
    # f0 returns u32. UINT32_MAX alone means invalid. A larger-than-buffer
    # length, including UINT32_MAX-1 and UINT32_MAX-2, means capacity.
    j=seq.index(('jump','invalid',0,0),pos)
    need(seq[j-1]==('skip',9,0,0),'capacity guard')
    seq[j]=('jump','oversize',0,0)
    return seq[:pos]+[('movz',10,0,65535),('movk',10,1,65535),('cmp',0,10,0),
                     ('skip',1,0,0),('jump','invalid',0,0)]+seq[pos:]


def runtime():
    rows=statements()
    labels=[name for op,name,_,_ in rows if op=='label']
    need(len(set(labels))==len(labels),'duplicate')
    text=['def runtime(o:mutbuf, w:mutbuf) -> u64:']
    for op,d,a,b in rows:
        if op in ('label','jump','call'):
            d=labels.index(d)
        else:
            need(d!=18,'platform register')
        need(all(type(n) is int and 0<=n<65536 for n in (d,a,b)),'field')
        word=(src.cold.TAGS.index(op)<<48)|(d<<32)|(a<<16)|b
        text.append(f'    ins(o, w, {word})')
    return ast.parse('\n'.join([*text,'    return 0'])).body


def assembly():
    return original(runtime)


if __name__=='__main__':
    sys.stdout.buffer.write(assembly())
