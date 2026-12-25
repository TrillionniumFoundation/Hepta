"""Experimental original-source-only fixed linked compiler byte producer pair.

No external target, symbol, entry, packet or general loader API. This source
overlay reuses only the exact already qualified historical helper context.
The adjacent actual linked artifact and entry source must be independently
recovered from the original #2243 proof before this route can run.
"""
from hashlib import sha256
from pathlib import Path
import json
from .hia_native_admission_io import regular_bytes
from .hia_json_preflight_native import _unique_manifest_pairs
from . import hia_author_envelope_native as _env
from . import hia_author_operation_json_native as _op

_HERE=Path(__file__).resolve().parent
_MANIFEST_SHA='262099789c1aec7c123f268f87ee29459c2f8e27934382354333976361b4abe3'
_PAYLOAD_SHA='93b59a7a3280d91669f1a5a471d2cad3826defe2434efd36664212ff1e00f66e'
_ELF_SHA='988266bbf3f846610d9bd57e67a594e19b44c16d618382ef29865d78bdcef207'
_ENTRY_SHA='c11e0c931dcae8a7249c46dcb15f70dc215bc6177c2e55d0218cb413f87e1f88'
_HELPER_SHA='d6f783858b1af6f171f172873dec10e2450b7b10ccc522ad0017065a30f557c1'
_DER_SHA='cb481a11afae9e7042f2122b229b0a1f84b792ef2c91aa49f446ad8dde90d69f'
_DESC={'effects':14,'entry':212285,'image_bytes':212992,'parameters':[6,7,7],'result':3,'rx_end':212298,'rx_start':256}
_HELPER_MODULE='experiments.hia_hcl2_finite_self_emission_20261224.self_emit'
_GUARD=bytes(range(32))
def _sha(b):return sha256(b).hexdigest()
def _need(ok,msg):
    if not ok:raise ValueError('fixed original author linked compiler pair: '+msg)

def _admit_fixed():
    """Fixed sibling resources; no caller-supplied path or selector."""
    _need(__debug__,'active assertions required')
    raw=regular_bytes(_HERE/'FIXED-LINK-MANIFEST.json',4096)
    _need(_sha(raw)==_MANIFEST_SHA,'fixed manifest differs')
    m=json.loads(raw.decode('utf8'),object_pairs_hook=_unique_manifest_pairs)
    _need(m['payload_sha256']==_PAYLOAD_SHA and m['elf_sha256']==_ELF_SHA and m['descriptor']==_DESC and m['current_matching_cold'] is False,'exact historical fixed link tuple')
    _need(m['envelope_source_sha256']==_env.SOURCE_SHA256 and m['operation_json_source_sha256']==_op.SOURCE_SHA256,'exact original leaf source pin pair')
    _need(_sha(regular_bytes(_env.SOURCE,1<<20))==_env.SOURCE_SHA256 and _sha(regular_bytes(_op.SOURCE,1<<20))==_op.SOURCE_SHA256,'actual original leaf source bytes')
    entry=regular_bytes(_HERE/'FIXED-ENTRY.hepta',994)
    _need(len(entry)==994 and _sha(entry)==_ENTRY_SHA,'historical fixed entry source bytes')
    payload=regular_bytes(_HERE/'LINKED.payload',213248)
    _need(len(payload)==213248 and _sha(payload)==_PAYLOAD_SHA and _sha(payload[:_DESC['image_bytes']])==_ELF_SHA,'historical fixed linked artifact bytes')
    # Source checkout only. Never discover or select an external helper path.
    from . import hia_program
    root=Path(hia_program.__file__).resolve().parent.parent
    helper=root/'experiments/hia_hcl2_finite_self_emission_20261224/self_emit.py'
    der=regular_bytes(root/'experiments/hia_hcl2_explicit_v9_20261224/linker-derivation.json',4096)
    _need(_sha(regular_bytes(helper,1<<20))==_HELPER_SHA and _sha(der)==_DER_SHA,'exact historical qualified helper and derivation')
    return raw,payload,entry,helper,der

class _FixedAuthorLink:
    """One fixed qualified helper context, two internal leaf views; no reuse."""
    def __init__(self):
        self._admitted=_admit_fixed();self._fn=None;self._complete=False;self._used=False
        self._operation_count=0;self._envelope_count=0
    def __enter__(self):
        _need(not self._used and _admit_fixed()==self._admitted,'fixed context admission changed or reused')
        self._used=True
        from importlib import import_module,util
        import ctypes
        raw,payload,entry,expected_helper,der=self._admitted
        spec=util.find_spec(_HELPER_MODULE)
        _need(spec is not None and spec.origin is not None and Path(spec.origin).resolve()==expected_helper.resolve(),'exact qualified source helper origin')
        helper=import_module(_HELPER_MODULE)
        _need(Path(helper.__file__).resolve()==expected_helper.resolve() and _sha(regular_bytes(expected_helper,1<<20))==_HELPER_SHA,'qualified source helper identity changed')
        desc=helper.payload_descriptor(payload,json.loads(der.decode('utf8'),object_pairs_hook=_unique_manifest_pairs))
        _need(desc==_DESC,'exact actual fixed callable descriptor')
        self._image=payload[:_DESC['image_bytes']]
        self._context=helper.native_target(payload,desc)
        self._fn=self._context.__enter__()
        try:
            addr=ctypes.cast(self._fn,ctypes.c_void_p).value
            _need(type(addr) is int and addr>_DESC['entry'],'actual fixed helper entry')
            self._base=addr-_DESC['entry']
            _need(ctypes.string_at(self._base,len(self._image))==self._image,'actual fixed linked mapped bytes')
        except BaseException:
            import sys
            self._fn=None;self._context.__exit__(*sys.exc_info());raise
        return self
    def __exit__(self,kind,error,tb):
        try:
            self._context.__exit__(kind,error,tb)
        finally:
            self._fn=None
        if kind is None:
            _need(self._operation_count==9052 and self._envelope_count==5584,'complete fixed original leaf call inventory')
            _need(_admit_fixed()==self._admitted,'fixed link admission changed')
            self._complete=True
    def _operation(self,packet):
        _need(self._envelope_count==0 and self._operation_count<9052 and type(packet) is bytes and 136<=len(packet)<=392 and packet[:8]==b'HIAOPJ01','fixed original operation packet context')
        v=self._invoke_internal(packet,513,32);self._operation_count+=1;return v
    def _envelope(self,packet):
        _need(self._operation_count==9052 and self._envelope_count<5584 and type(packet) is bytes and 128<=len(packet)<=1<<20 and packet[:8]==b'HIAENV01','fixed original envelope packet context')
        v=self._invoke_internal(packet,1024,16);self._envelope_count+=1;return v
    def _invoke_internal(self,packet,cap,workspace):
        # Only the above two private fixed-owner calls lead here; never used
        # as an externally callable packet or target interface. Guarded slot
        # marshalling is the original #2243 observation ABI.
        import ctypes
        _need(self._fn is not None and type(packet) is bytes and (
            ((cap,workspace)==(513,32) and packet[:8]==b'HIAOPJ01' and 136<=len(packet)<=392 and self._envelope_count==0 and self._operation_count<9052)
            or ((cap,workspace)==(1024,16) and packet[:8]==b'HIAENV01' and 128<=len(packet)<=1<<20 and self._operation_count==9052 and self._envelope_count<5584)
        ),'fixed context, private original leaf and original caps required')
        initial=(packet,b'\xa5'*cap,b'\x6b'*workspace)
        buffers=[ctypes.create_string_buffer(_GUARD+x+_GUARD) for x in initial]
        words=[v for b,x in zip(buffers,initial) for v in (ctypes.addressof(b)+32,len(x))]
        slots=(ctypes.c_uint64*6)(*words);ret=(ctypes.c_uint64*2)(0xdeadbeef,0xabcdef)
        _need(ctypes.string_at(self._base,len(self._image))==self._image,'fixed linked mapped bytes differ before call')
        abi=int(self._fn(slots,ret));status=int(ret[0])
        _need(ctypes.string_at(self._base,len(self._image))==self._image,'fixed linked mapped bytes differ after call')
        actual=[bytes(b.raw[:-1]) for b in buffers]
        _need(abi==0 and list(slots)==words and ret[1]==0xabcdef and 0<=status<=0xffffffff,'fixed original slot ABI')
        _need(all(x[:32]==_GUARD and x[-32:]==_GUARD for x in actual),'fixed original buffer guards')
        source,out,work=(x[32:-32] for x in actual)
        _need(source==packet and work==initial[2],'immutable input and workspace')
        return status,out,work
    def _receipt(self):
        _need(self._complete and self._fn is None,'completed fixed link context required')
        return {'schema':'hepta.experimental.fixed-original-author-linked-byte-producers.v1','manifest_sha256':_MANIFEST_SHA,'linked_payload_sha256':_PAYLOAD_SHA,'linked_elf_sha256':_ELF_SHA,'descriptor':json.loads(json.dumps(_DESC)),'actual_envelope_calls':self._envelope_count,'actual_operation_json_calls':self._operation_count,'shared_link_context_count':1,'historical_link_pr':2243,'current_matching_cold':False,'source_only_selected':True}

def _linked_receipt(old,shared,leaf):
    return {**old,'schema':old['schema']+'.fixed-linked-experimental','reference_flat_manifest_sha256':old['manifest_sha256'],'reference_flat_image_sha256':old['image_sha256'],'image_sha256':_ELF_SHA,'manifest_sha256':_MANIFEST_SHA,'actual_fixed_linked_owner':leaf,'actual_fixed_linked_context':shared._receipt()}

class _LinkedEnvelopeImage(_env.AuthorEnvelopeImage):
    def __init__(self,shared,**kw):
        _need(type(shared) is _FixedAuthorLink,'single fixed shared context')
        super().__init__(**kw);self._shared=shared
    def __enter__(self):
        _need(not self.used and self._shared._fn is not None,'active fixed context')
        self.used=True
        # The old leaf files are admitted as immutable reference evidence only;
        # no standalone executable mapping is constructed here.
        self.raw,self.image=_env._admit(self.manifest,self.manifest_sha256)
        return self
    def __exit__(self,kind,error,tb):
        if kind is None:
            _need(_env._admit(self.manifest,self.manifest_sha256)==(self.raw,self.image),'reference envelope pin changed')
            self.complete=True
    def _call_packet(self,p):
        return self._shared._envelope(p)
    def receipt(self,assembled):
        return _linked_receipt(super().receipt(assembled),self._shared,'envelope')

class _LinkedOperationJsonImage(_op.AuthorOperationJsonImage):
    def __init__(self,shared,**kw):
        _need(type(shared) is _FixedAuthorLink,'single fixed shared context')
        super().__init__(**kw);self._shared=shared
    def __enter__(self):
        _need(not self._used and self._shared._fn is not None,'active fixed context')
        self._raw,self._image=_op._admit(self.manifest,self.manifest_sha256)
        self._used=True;self._owner=self._shared
        return self
    def __exit__(self,kind,error,tb):
        self._owner=None
        if kind is None:
            _need(_op._admit(self.manifest,self.manifest_sha256)==(self._raw,self._image),'reference operation JSON pin changed')
            self._complete=True
    def _call_packet(self,packet):
        return self._shared._operation(packet)
    def receipt(self):
        return _linked_receipt(super().receipt(),self._shared,'operation_json')
