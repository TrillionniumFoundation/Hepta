"""Actual callback ABI controls; private native receivers do not qualify a release."""
from __future__ import annotations
import ctypes,json,mmap,os,struct,unittest
from hashlib import sha256
from pathlib import Path
from hepta.hia_json_preflight_native import NativeHiaJsonImage
ROOT=Path(__file__).resolve().parents[1]
PROBE_SOURCE="def f0(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n    if length(w) != 256 or length(s) > 192 or length(o) < 80:\n        return 18446744073709551615\n    status = word(w, 0)\n    reason = word(w, 16)\n    value = word(w, 24)\n    scalar = word(w, 32)\n    identity = word(w, 40)\n    put(w, 48, length(s))\n    put(w, 56, length(o))\n    i = 0\n    while i < length(s):\n        store(w, 64 + i, byte(s, i))\n        i = i + 1\n    if (status & 4294967295) != 0:\n        return status\n    i = 0\n    while i < 80:\n        store(o, i, 0)\n        i = i + 1\n    put(o, 8, reason)\n    put(o, 24, value)\n    put(o, 32, scalar)\n    put(o, 64, identity)\n    return status\n\ndef word(w:mutbuf, at:u64) -> u64:\n    value = 0\n    i = 0\n    while i < 8:\n        value = value | (byte(w, at + i) << (i * 8))\n        i = i + 1\n    return value\n\ndef put(w:mutbuf, at:u64, value:u64) -> u64:\n    i = 0\n    while i < 8:\n        store(w, at + i, (value >> (i * 8)) & 255)\n        i = i + 1\n    return 0\n"
OFFSETS={'notify':0x845,'cleanup':0x8cc,'bridge':0x948}
def pin(raw):return sha256(raw).hexdigest()

class SidecarCallbackTransportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=Path(os.environ['HIA_SIDECAR_CALLBACK_TRANSPORT_BUILD'])
        cls.out=Path(os.environ['HIA_SIDECAR_CALLBACK_TRANSPORT_OBSERVATIONS'])
        cls.out.mkdir(parents=True,exist_ok=False)
        report=json.loads((cls.build/'RESULT.json').read_bytes())
        if not report['passed'] or len(report['probe_compiles'])!=2:raise ValueError('actual HIA probe double compile required')
        cls.images={label:NativeHiaJsonImage((cls.build/(label+'-instrumented.flat')).read_bytes(),
            report['instrumented'][label]['sha256']) for label in ('old','new')}
        cls.records=[];cls.serial=0
        cls.libc=ctypes.CDLL(None,use_errno=True)
        cls.protect=cls.libc.mprotect
        cls.protect.argtypes=(ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int)
        cls.protect.restype=ctypes.c_int
        cls.captured={p:p.read_bytes() for p in cls.build.iterdir() if p.is_file()}
    @classmethod
    def tearDownClass(cls):
        unchanged=all(p.read_bytes()==raw for p,raw in cls.captured.items())
        (cls.out/'observations.json').write_text(json.dumps({'component_only':True,'whole_cold_qualified':False,
            'instrumented_receivers_are_controls_only':True,'images_unchanged':unchanged,
            'observations':cls.records},sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('native callback control images changed')
    def pair(self,kind,*,first=0,status=0,reason=0,value=0,scalar=0,match=True,flag=0,protected=False):
        mapping=mmap.mmap(-1,40960,prot=mmap.PROT_READ|mmap.PROT_WRITE) if protected else None
        context=ctypes.create_string_buffer(33824) if mapping is None else None
        base=ctypes.addressof(ctypes.c_char.from_buffer(mapping)) if mapping is not None else 0
        address=base+3072 if mapping is not None else ctypes.addressof(context)
        workspace=ctypes.create_string_buffer(288);work_address=ctypes.addressof(workspace)
        self.assertEqual(work_address&1,0)
        native=ctypes.CFUNCTYPE(ctypes.c_uint64,*([ctypes.c_uint64]*(1 if kind=='cleanup' else 2)))
        result_rows=[];number=type(self).serial;type(self).serial+=1
        try:
            for label,image in self.images.items():
                ctypes.memset(address,0,33824);ctypes.memset(work_address,0,288)
                ctypes.memmove(address+33792,b'Z'*32,32);ctypes.memmove(work_address+256,b'W'*32,32)
                ctypes.c_uint64.from_address(address+184).value=work_address
                body=bytearray(256)
                struct.pack_into('<Q',body,0,status)
                struct.pack_into('<4Q',body,16,reason,value,scalar,address if match else address^16)
                ctypes.memmove(work_address,bytes(body),256)
                if protected:
                    self.assertNotEqual(status&0xffffffff,0)
                    self.assertEqual(self.protect(base+4096,32768,0),0)
                try:
                    call=native(image._image_address+OFFSETS[kind])
                    result=call(address) if kind=='cleanup' else call(first,(work_address|flag) if kind=='bridge' else address)
                finally:
                    if protected:self.assertEqual(self.protect(base+4096,32768,mmap.PROT_READ|mmap.PROT_WRITE),0)
                actual_context=ctypes.string_at(address,33824);actual_workspace=workspace.raw
                self.assertEqual(actual_context[33792:],b'Z'*32)
                self.assertEqual(actual_workspace[256:],b'W'*32)
                request=bytearray(64 if kind=='bridge' else 192)
                if kind=='bridge':
                    struct.pack_into('<2Q',request,0,int.from_bytes(b'HIABFN02','little')|((flag&1)<<58),first)
                    expected=2 if status&0xffffffff or reason else scalar
                    expected_effect=0
                else:
                    struct.pack_into('<3Q',request,0,int.from_bytes(b'HIAPFC01','little'),
                        1 if kind=='notify' else 2,address)
                    if kind=='notify':struct.pack_into('<Q',request,24,first)
                    expected=(2 if status&0xffffffff else value&0xffffffff) if kind=='notify' else 0
                    expected_effect=int(kind=='cleanup' and status&0xffffffff==0 and match)
                    self.assertEqual(actual_context[512:704],bytes(request))
                self.assertEqual(struct.unpack_from('<2Q',actual_workspace,48),
                    (len(request),8192 if kind=='bridge' else 32768))
                self.assertEqual(actual_workspace[64:64+len(request)],bytes(request))
                self.assertEqual(result,expected)
                self.assertEqual(struct.unpack_from('<Q',actual_context,192)[0],expected_effect)
                result_rows.append((result,actual_context,actual_workspace))
                self.records.append({'test':self._testMethodName,'pair':number,'implementation':label,
                    'kind':kind,'first':first,'status':status,'reason':reason,'value':value,'scalar':scalar,
                    'identity_match':match,'flag':flag,'unreadable_response':protected,'result':result,
                    'cleanup_effect':expected_effect,'context_sha256':pin(actual_context),
                    'workspace_sha256':pin(actual_workspace),'request_sha256':pin(bytes(request))})
            self.assertEqual(result_rows[0],result_rows[1])
        finally:
            if mapping is not None:mapping.close()
    def test_actual_notify_status_and_scalar_boundaries(self):
        statuses=(0,1,2,0xffffffff,1<<32,(1<<32)+1,1<<63,(1<<64)-1)
        values=(0,1,2,0xffffffff,1<<32,1<<63,(1<<64)-1)
        for i,status in enumerate(statuses):
            for value in values:self.pair('notify',first=(i*0x123456789abcdef)&((1<<64)-1),status=status,value=value)
        for bit in range(64):self.pair('notify',first=1<<bit,status=1<<bit,value=(1<<64)-1)
    def test_actual_cleanup_identity_and_low_status_bits(self):
        for status in (0,1,2,0xffffffff,1<<32,1<<63,(1<<64)-1):
            for match in (False,True):self.pair('cleanup',status=status,match=match)
        for bit in range(64):self.pair('cleanup',status=1<<bit,match=True)
    def test_actual_bridge_flags_reasons_and_full_scalar(self):
        statuses=(0,1,2,0xffffffff,1<<32,1<<63,(1<<64)-1)
        reasons=(0,1,1<<32,(1<<64)-1)
        scalars=(0,1,0xffffffff,1<<32,1<<63,(1<<64)-1)
        for flag in (0,1):
            for i,status in enumerate(statuses):
                for reason in reasons:
                    self.pair('bridge',first=(1<<63)+i,flag=flag,status=status,reason=reason,
                        scalar=scalars[(i+reason)%len(scalars)])
        for bit in range(64):self.pair('bridge',first=1<<bit,flag=bit&1,status=0,scalar=1<<bit)
    def test_native_error_does_not_read_unavailable_notify_response(self):
        for status in (1,2,0xffffffff,(1<<32)+1,(1<<63)+1,(1<<64)-1):
            self.pair('notify',first=42,status=status,protected=True)
    def test_native_error_does_not_read_unavailable_cleanup_response(self):
        for status in (1,2,0xffffffff,(1<<32)+1,(1<<63)+1,(1<<64)-1):
            self.pair('cleanup',status=status,protected=True)

if __name__=='__main__':unittest.main()
