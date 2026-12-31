"""Complete ordinary-prelude wire, byte comparisons and publication controls."""
from hashlib import sha256
import struct
import unittest
from tools.hia_release_prelude_recipe import PreludeRecipe,decode_prelude
from tools.hia_native_worker_recipe import _capture_paths

def finite(raw,files=None,imports=None,on_capture=None):
    values,outputs={},{}
    for op,identity,args,payload in decode_prelude(raw)['nodes']:
        if op==12:value=payload
        elif op==1:
            if on_capture:on_capture(files)
            value=tuple(files[path] for _,path in _capture_paths(payload))
        elif op==4:value=values[args[0]][args[1]]
        elif op==11:value=imports[payload.decode()]
        elif op==13:value=sha256(values[args[0]]).digest()
        elif op==15:
            size=len(values[args[0]])-args[1] if args[2]==(1<<64)-1 else args[2]
            if args[1]+size>len(values[args[0]]):raise ValueError('slice bounds')
            value=values[args[0]][args[1]:args[1]+size]
        elif op==16:value=b''.join(values[x] for x in args)
        elif op==17:value=struct.pack('<Q',len(values[args[0]]))
        elif op==8:
            if values[args[0]]!=values[args[1]]:raise ValueError('complete bytes')
        elif op==9:
            if sha256(values[args[0]]).digest()!=payload:raise ValueError('complete digest')
        elif op==7:
            if args[1] and sha256(values[args[0]]).digest()!=values[args[1]]:raise ValueError('publication digest')
            outputs[payload.decode()]=values[args[0]]
        else:raise ValueError('finite control does not execute native products')
        if identity:values[identity]=value
    return outputs

class PreludeTests(unittest.TestCase):
    def test_full_extent_digest_recapture_and_output(self):
        raw=b'complete original data';path='prepared_products/private';r=PreludeRecipe();v=r.source(path)
        r.node(8,(r.length(v),r.q(len(raw))));r.node(9,(v,),sha256(raw).digest())
        r.recapture_paths((path,));r.publish('public',v,sha256(raw).hexdigest())
        body=r.binary();decoded=decode_prelude(body)
        self.assertEqual(decoded['imports'],());self.assertEqual(decoded['outputs'],('public',));self.assertEqual(len(decoded['captures']),2)
        self.assertEqual(finite(body,{path:raw}),{'public':raw})
        with self.assertRaises(ValueError):finite(body,{path:raw[:-1]+b'X'})
        calls=[]
        def mutate(files):
            calls.append(1)
            if len(calls)==2:files[path]=b'changed after digest'
        with self.assertRaises(ValueError):finite(body,{path:raw},on_capture=mutate)

    def test_plain_import_is_operation_11(self):
        r=PreludeRecipe();h=r.import_product('private');self.assertEqual(r.import_product('private'),h)
        r.publish('public',h);body=r.binary()
        self.assertEqual([op for op,_,_,_ in decode_prelude(body)['nodes'] if op==11],[11])
        self.assertEqual(finite(body,imports={'private':b'whole'}),{'public':b'whole'})

    def test_no_frame_run_or_worker_operations(self):
        for operation in (0,5,10,18,19,20,21,22,23,True):
            with self.subTest(operation=operation),self.assertRaises(ValueError):PreludeRecipe().node(operation)

    def test_plain_names_and_full_sha_are_required(self):
        for name in ('a/b','../x','@mcp-file/x','.git',''):
            for action in ('import','publish'):
                with self.subTest(name=name,action=action),self.assertRaises(ValueError):
                    r=PreludeRecipe();r.import_product(name) if action=='import' else r.publish(name,r.literal(b'x'))
        for value in ('a'*63,'A'*64,True,0):
            with self.subTest(value=value),self.assertRaises(ValueError):
                r=PreludeRecipe();r.publish('name',r.literal(b'x'),value)

    def test_duplicate_and_original_plain_publication_bound(self):
        r=PreludeRecipe();value=r.literal(b'x')
        for i in range(512):r.publish('p'+str(i),value)
        self.assertEqual(len(decode_prelude(r.binary())['outputs']),512)
        for name in ('p0','p512'):
            with self.subTest(name=name),self.assertRaises(ValueError):r.publish(name,value)

    def test_future_handles_bad_header_and_complete_hash_extent_refused(self):
        r=PreludeRecipe();r.node(8,(1,999));r.publish('p',1)
        with self.assertRaises(ValueError):r.binary()
        r=PreludeRecipe();r.node(9,(1,),bytes(31));r.publish('p',1)
        with self.assertRaises(ValueError):r.binary()
        r=PreludeRecipe();r.publish('p',r.literal(b'x'));good=r.binary()
        for body in (good+b'\0',good[:16]+bytes(8)+good[24:],good[:24]+struct.pack('<2Q',12,2)+good[40:]):
            with self.subTest(body=body[:40]),self.assertRaises(ValueError):decode_prelude(body)

    def test_expected_elf_uses_complete_parts_and_exact_call_offsets(self):
        prefix=b'\x7fELF'+bytes(172)+b'\xe8'+bytes(4)+b'\xe8'+bytes(4)
        r=PreludeRecipe();parts=(b'first body',b'second body');views=tuple(r.literal(x) for x in parts)
        result=r.expected_elf(prefix,{'first':177,'second':182},('first','second'),views)
        r.publish('elf',result);actual=finite(r.binary())['elf'];expected=bytearray(prefix+b''.join(parts))
        struct.pack_into('<Q',expected,96,len(expected));struct.pack_into('<Q',expected,104,len(expected))
        struct.pack_into('<i',expected,177,len(prefix)-181);struct.pack_into('<i',expected,182,len(prefix)+len(parts[0])-186)
        self.assertEqual(actual,bytes(expected))
        with self.assertRaises(ValueError):r.expected_elf(prefix,{'first':177,'second':177},('first','second'),views)

    def test_each_source_is_compiled_twice_with_complete_byte_checks(self):
        r=PreludeRecipe();images=r.compile_exact(('a.hepta','b.hepta'));count=len(r.nodes)
        self.assertEqual(r.compile_exact(('b.hepta','a.hepta')),images);self.assertEqual(len(r.nodes),count)
        r.publish('image',images['examples/hia_bootstrap/a.hepta'])
        nodes=decode_prelude(r.binary())['nodes'];self.assertEqual(sum(op==2 for op,_,_,_ in nodes),2)
        self.assertEqual(sum(op==8 for op,_,_,_ in nodes),4)

if __name__=='__main__':unittest.main()
