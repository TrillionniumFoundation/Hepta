"""Build isolated W41-based source-only opt-in delta; never overwrite W41."""
from pathlib import Path
import ast,hashlib,json
W=Path(__file__).resolve().parent;R=Path('/tmp/hia-wave41-extracted/hia_core-0.3.0');O=W/'overlay'
H=lambda b:hashlib.sha256(b).hexdigest()
def once(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def old(name,expected):
    raw=(R/name).read_bytes();assert H(raw)==expected,(name,H(raw));return raw.decode()
rows=[]
def put(name,text):p=O/name;p.write_text(text);ast.parse(text);rows.append({'path':name,'base_sha256':H((R/name).read_bytes()),'overlay_sha256':H(p.read_bytes())})
n='hepta/hia_author_statement_action_native.py';s=old(n,'23336460c19c44e38b5c8d73d05aa04a7ae4acdd49354e7eb2806a2f63c85c42')
s=once(s,'def make_statement_action_author_builder(base,owner,ret_relay=None):','def make_statement_action_author_builder(base,owner,ret_relay=None,return_adapt=None):')
s=once(s,"                    val=self.cast(self.expr(s.value),self.returns)","                    if return_adapt is None:val=self.cast(self.expr(s.value),self.returns)\n                    else:val=return_adapt(self,s,plan,self.expr(s.value),1,owner)")
s=once(s,"                    condition=self.expr(s.test);yes=self.cast(self.expr(owner.binding.stmt(f,plan['arm']).value),self.returns);no=self.cast(self.expr(owner.binding.stmt(f,plan['other']).value),self.returns)","                    condition=self.expr(s.test)\n                    if return_adapt is None:\n                        yes=self.cast(self.expr(owner.binding.stmt(f,plan['arm']).value),self.returns);no=self.cast(self.expr(owner.binding.stmt(f,plan['other']).value),self.returns)\n                    else:\n                        yes=return_adapt(self,s,plan,self.expr(owner.binding.stmt(f,plan['arm']).value),2,owner,condition)\n                        no=return_adapt(self,s,plan,self.expr(owner.binding.stmt(f,plan['other']).value),3,owner,condition)")
put(n,s)
n='hepta/hia_original_author_source_envelope_native.py';s=old(n,'0d42cfa443e2fb79e695b39bc28ef22d3c1bed11e0a73b0e5a9bd4f79bc43111')
s=once(s,'operation_json_manifest_sha256=None,verify_selected_bytes=False):','operation_json_manifest_sha256=None,verify_selected_bytes=False,return_adaptation_v2=False):')
s=once(s,'    from .hia_author_expression_plan_native import _admit as admit_expression',"    require(type(return_adaptation_v2) is bool and (not return_adaptation_v2 or (verify_selected_bytes is True and operation_json_manifest is not None and operation_json_manifest_sha256 is not None)),'explicit selected19 immutable-byte return v2 scope')\n    if return_adaptation_v2:\n        from .hia_author_expression_plan_v2_native import OriginalExpressionV2 as ExpressionOwner,_admit as admit_expression\n    else:\n        from .hia_author_expression_plan_native import _admit as admit_expression\n        ExpressionOwner=_Expression")
s=once(s,"expr=_Expression(native['serializer'],manifest=expression_manifest,manifest_sha256=expression_manifest_sha256)","expr=ExpressionOwner(native['serializer'],manifest=expression_manifest,manifest_sha256=expression_manifest_sha256)")
s=once(s,'Builder=make_statement_action_author_builder(ExpressionBuilder,action,ret_relay=ret_relay)','Builder=make_statement_action_author_builder(ExpressionBuilder,action,ret_relay=ret_relay,return_adapt=expr.adapt_return if return_adaptation_v2 else None)')
s=once(s,'    return (*prior,opjson.receipt()) if json_selected else prior','    if return_adaptation_v2:return (*prior,opjson.receipt(),expr.return_receipt())\n    return (*prior,opjson.receipt()) if json_selected else prior')
anchor=s.index('def document_original_source_layout_envelope_operation_json_verify_bytes(')
sig=s[anchor:s.index('\n',anchor)].replace('verify_bytes(','verify_bytes_return_v2(')
s+='\n\n'+sig+"\n    \"\"\"Explicit original-source selected19 with native typed expression owner v2 return adaptation.\"\"\"\n    return _document_original_source_layout_envelope(**locals(),verify_selected_bytes=True,return_adaptation_v2=True)\n"
put(n,s)
n='tools/generate_hia_selfhost.py';s=old(n,'9454004c21dff109b6022ac55311613dd88a8714f3bb5de8c06307dd548b404a')
marker='\n\ndef main():\n'
insert="""

def document_native_original_author_source_envelope_operation_json_verify_bytes_return_v2(**manifest_pins):
    \"\"\"Explicit existing expression owner v2, both native byte producers and original immutable verification.\"\"\"
    if not __debug__:
        raise ValueError('original author native route requires active assertions')
    from hepta.hia_original_author_source_envelope_native import document_original_source_layout_envelope_operation_json_verify_bytes_return_v2
    return document_original_source_layout_envelope_operation_json_verify_bytes_return_v2(sys.modules[__name__],
        source=source_program(byte_word_io=False).encode('ascii'),**manifest_pins)
"""
s=once(s,marker,insert+marker);put(n,s)
n='hepta/hia_author_statement_action.hepta';physical=(R/n).read_bytes();assert H(physical)=='ef3caae8944377799261ab5865a9e953293a96932dda362147fac21195637896';(O/n).write_bytes(physical);rows.append({'path':n,'base_sha256':H(physical),'overlay_sha256':H(physical)})
for n in ('hepta/hia_author_expression_plan_v2_native.py','hepta/hia_author_expression_plan_return_v2.hepta'):
    p=O/n;assert not (R/n).exists();rows.append({'path':n,'base_sha256':None,'overlay_sha256':H(p.read_bytes())})
    if n.endswith('.py'):ast.parse(p.read_bytes())
out={'status':'SOURCE_ONLY_OPT_IN_EXISTING_EXPRESSION_OWNER_V2_DELTA','w41_base_support_sha256':H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'existing_owner_v2_selection_manifest_sha256':H((W/'selection/manifest.json').read_bytes()),'overlay_rows':rows,'live_native_execution':False,'current_source_changed':False,'old_apis_and_default_retained':True,'new_owner_count':0}
(W/'DELTA-PINS.json').write_text(json.dumps(out,sort_keys=True,indent=2)+'\n');print(json.dumps(out,sort_keys=True))
