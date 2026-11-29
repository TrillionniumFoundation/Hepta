"""Execute closed dictionary operations in the actual native Value image.

The host constructs original Python oracle values and observes actual native
calls.  It does not implement production object operations or synthesize
capabilities, hashes, ownership acknowledgements, or deferred-release facts.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
import struct
import sys
import time
import traceback


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',required=True,type=Path)
    ap.add_argument('--image',required=True,type=Path)
    ap.add_argument('--original-image',required=True,type=Path)
    ap.add_argument('--output',required=True,type=Path)
    args=ap.parse_args()
    assert platform.python_version()=='3.14.4'
    sys.path.insert(0,str(args.source))
    from tools.qualify_hia_result_value_records import Values,NativeEngine,frame,word,ZERO
    from tools.qualify_hia_result_value_dict_iterator import StringAlias
    args.output.mkdir(parents=True,exist_ok=False)
    original=args.original_image.read_bytes()
    assert len(original)==4005339 and sha256(original).hexdigest()=='9598fa02a0dc8c57517fddd784b3b6e84186acd734cd6b27062efa65c2013d1f'
    candidate=args.image.read_bytes()
    assert 0<len(candidate)<=4194304
    rows=[]
    report=dict(schema='hia.heap.private-value.actual-native-controls.v1',passed=False,
                native_image_executed=True,public_heap_or_static_qualified=False,
                whole_native_release_qualified=False,private_protocol='HIAHVP01',
                original_public_protocols='Q01..Q22',oracle=platform.python_version(),cases=rows,
                image=dict(bytes=len(candidate),sha256=sha256(candidate).hexdigest()),
                original_image=dict(bytes=len(original),sha256=sha256(original).hexdigest()))
    def save():
        (args.output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    def request(op,**kw):
        data=bytearray(frame(op,**kw));data[:8]=b'HIAHVP01';return bytes(data)
    class V(Values):
        def private(self,op,*,want=0,**kw):
            rc,out=self.engine.call(request(op,**kw))
            assert rc==0 and out[:8]==b'HIABVR01',(op,rc,out[:176].hex())
            assert word(out,8)==want,(op,word(out,8),want,out[:176].hex())
            assert out[128:136]==b'HIABVD01'
            assert tuple(word(out,n)for n in (136,144,152,160))==(1,0,0,1),out[128:176].hex()
            return out
        def clone(self,cap,keys=False):
            return self.keep(self.private(2 if keys else 1,a=cap))
        def key_rows(self,cap):
            found=[];cursor=0
            while True:
                raw=self.private(3,a=cap,arg0=cursor)
                flag=word(raw,64)
                assert flag in (0,1)
                if flag==0:
                    assert raw[24:48]==bytes(24)
                    return found
                physical=word(raw,72)
                assert physical>=cursor and physical<(1<<64)-1
                found.append((self.keep(raw),word(raw,56),physical))
                cursor=physical+1
        def clear(self):
            for cap in list(self.held):self.drop(cap)
            assert word(self.raw(47),48)==0
    v=V(NativeEngine(args.image));before=time.monotonic()
    try:
        rng=random.Random(974018)
        for count in (0,1,2,3,4,7,8,17,31,63,127,128,129,255,256,257,4097):
            source={('key-'+str(i)+'-\ud800-λ'):i-(count//2) for i in range(count)}
            native=v.dictionary(list(source.items()))
            for i in range(0,count,5):
                key='key-'+str(i)+'-\ud800-λ'
                v.delete(native,key);del source[key]
            clone=v.clone(native)
            keys=v.clone(native,keys=True)
            assert v.same(native,clone) is False and v.same(native,keys) is False
            assert v.python_value(clone)==source.copy()
            assert v.python_value(keys)==dict.fromkeys(source)
            a,b,c=v.key_rows(native),v.key_rows(clone),v.key_rows(keys)
            assert len(a)==len(b)==len(c)==len(source)
            for left,right,keyrow in zip(a,b,c):
                assert left[1:]==right[1:]==keyrow[1:]
                assert v.same(left[0],right[0]) and v.same(left[0],keyrow[0])
            v.set(native,'after-copy',-1);source['after-copy']=-1
            assert 'after-copy' not in v.python_value(clone)
            assert 'after-copy' not in v.python_value(keys)
            rows.append(dict(case='original-shallow-dict-copy-and-cached-key-snapshot',input_count=count,
                             remaining=len(a),real_native_row_calls=3*(len(a)+1)))
            v.clear()
        scalar_keys=[None,False,True,0,1,-1,2**200,-2**200,0.0,-0.0,1.5,'','λ','\ud800',b'',b'\x00\xff',StringAlias('alias')]
        for number in range(48):
            order=list(scalar_keys);rng.shuffle(order)
            pairs=[(key,number*100+i) for i,key in enumerate(order)]
            original_dict=dict(pairs)
            native=v.dictionary(pairs);clone=v.clone(native);keys=v.clone(native,keys=True)
            assert v.python_value(clone)==original_dict.copy()
            assert list(v.python_value(clone))==list(original_dict)
            assert v.python_value(keys)==dict.fromkeys(original_dict)
            a,b,c=v.key_rows(native),v.key_rows(clone),v.key_rows(keys)
            assert len(a)==len(b)==len(c)==len(original_dict)
            for x,y,z in zip(a,b,c):assert x[1:]==y[1:]==z[1:] and v.same(x[0],y[0]) and v.same(x[0],z[0])
            rows.append(dict(case='mixed-exact-and-native-string-alias-key-copy',case_index=number,entries=len(a)))
            v.clear()
        # Values remain shared; the dictionary structure itself is detached.
        outer=v.keep(v.raw(4));key=v.scalar('nested');item=v.scalar(7);nested=v.lst([item])
        v.raw(10,a=outer,b=key,c=nested);copy_cap=v.clone(outer);snapshot=v.clone(outer,keys=True)
        returned=v.keep(v.raw(9,a=copy_cap,b=key));assert v.same(returned,nested)
        second=v.scalar(9);v.raw(16,a=nested,b=second)
        assert v.python_value(copy_cap)=={'nested':[7,9]}
        assert v.python_value(snapshot)=={'nested':None}
        rows.append(dict(case='shallow-value-identity-retained-and-keys-copy-holds-none'));v.clear()
        for count in (1,4,17,129,257):
            original_dict={str(i):i for i in range(count)}
            native=v.dictionary(list(original_dict.items()));snapshot=v.clone(native,keys=True)
            entries=v.key_rows(snapshot)
            for index,(key,hash_value,row) in enumerate(entries):
                wrong=v.scalar('never-present-'+str(index))
                v.private(4,a=snapshot,b=wrong,arg0=row,arg1=hash_value,want=3)
                v.private(4,a=snapshot,b=key,arg0=row,arg1=hash_value^1,want=3)
                assert word(v.raw(7,a=snapshot),48)==count-index
                v.private(4,a=snapshot,b=key,arg0=row,arg1=hash_value)
                v.private(4,a=snapshot,b=key,arg0=row,arg1=hash_value,want=3)
                assert word(v.raw(7,a=snapshot),48)==count-index-1
                rows.append(dict(case='captured-physical-key-and-hash-delete-once',input_count=count,index=index,row=row))
            assert v.python_value(snapshot)=={} and v.python_value(native)==original_dict
            assert v.key_rows(snapshot)==[]
            v.clear()
        for value in [None,False,42,2**200,'λ',b'bytes',0.5]:
            cap=v.scalar(value)
            for op in (1,2,3):
                v.private(op,a=cap,want=2)
                rows.append(dict(case='exact-dict-required',operation=op,original_type=type(value).__name__))
            v.clear()
        listcap=v.lst([])
        for op in (1,2,3):
            v.private(op,a=listcap,want=2);rows.append(dict(case='list-refused-as-dictionary',operation=op))
        v.clear()
        native=v.dictionary([('key',4)]);key=v.scalar('key')
        for op in (1,2,3,4):
            kwargs=dict(a=native)
            if op==4:kwargs.update(b=key)
            good=request(op,**kwargs)
            reserved=list(range(16,24))+list(range(72,104))+list(range(120,128))
            if op!=4:reserved+=list(range(48,72))+list(range(112,120))
            if op<3:reserved+=list(range(104,112))
            for at in reserved:
                bad=bytearray(good);bad[at]^=1
                context_before=v.engine.context.raw
                rc,out=v.engine.call(bytes(bad))
                assert rc==4294967293 and out[:128]==bytes(128),(op,at,rc,out[:176].hex())
                assert v.engine.context.raw==context_before
                rows.append(dict(case='private-canonical-header-before-effect',operation=op,byte=at))
            for magic in range(1,23):
                bad=bytearray(good);bad[:8]=('HIABVQ'+str(magic).zfill(2)).encode()
                context_before=v.engine.context.raw
                rc,out=v.engine.call(bytes(bad))
                assert rc==4294967293 and out[:128]==bytes(128),(op,magic,rc,out[:176].hex())
                assert v.engine.context.raw==context_before
                rows.append(dict(case='private-request-refused-by-existing-public-domain',operation=op,public_magic=magic))
        for op in (0,5,6,19,31,62,116,117,143,(1<<64)-1):
            rc,out=v.engine.call(request(op,a=native))
            assert rc==4294967293 and out[:128]==bytes(128)
            rows.append(dict(case='private-operation-set-closed',operation=op))
        for op in (1,2,3):
            v.private(op,want=1)
            badcap=(native[0],native[1]^1,native[2])
            v.private(op,a=badcap,want=1)
            rows.append(dict(case='actual-capability-authentication',operation=op))
        for cursor in (1,2,257,(1<<64)-1):
            raw=v.private(3,a=native,arg0=cursor)
            assert word(raw,64)==0 and raw[24:48]==bytes(24)
            rows.append(dict(case='empty-cursor-does-not-mint-capability',cursor=cursor))
        v.clear();v.finish()
        assert args.image.read_bytes()==candidate and args.original_image.read_bytes()==original
        report.update(passed=True,case_count=len(rows),actual_native_calls=v.engine.calls,
                      seconds=time.monotonic()-before,all_capabilities_retired=True,
                      actual_arena_address=word(v.engine.context.raw,16),
                      actual_arena_bytes=word(v.engine.context.raw,40),inputs_unchanged=True)
        save()
        print(json.dumps({k:report[k]for k in ('passed','case_count','actual_native_calls','seconds','all_capabilities_retired')}),flush=True)
    except BaseException:
        report.update(error=traceback.format_exc(),seconds=time.monotonic()-before,actual_native_calls=v.engine.calls)
        save();raise


if __name__=='__main__':main()
