"""Extract only existing journal result bytes; no target execution."""
import hashlib, importlib.util, inspect, json, pathlib, struct, textwrap, zipfile
ROOT=pathlib.Path(__file__).resolve().parent
OLD=ROOT.parent/'fullcold-original-001/analysis'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
p=OLD/'read_journals_actual.py';assert pin(p.read_bytes())['git_blob']=='f0d7e4662b45ec17ceb59148f89103cd59ce9d24'
spec=importlib.util.spec_from_file_location('existing_data_only_decoder',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
Original=m.Replay
class Complete(Exception):pass
class Extract(Original):
    wanted={};saved={}
    def __init__(self,nodes):super().__init__(nodes);self.parts={}
    def capture(self,c,b):
        if c['index'] in self.wanted:self.parts.setdefault(c['index'],bytearray()).extend(b)
    def finish(self):
        c=self.current;i=c['index']
        if i in self.wanted:
            b=bytes(self.parts.pop(i));name,expected=self.wanted[i]
            assert len(b)==c['result_bytes'] and (expected is None or pin(b)['git_blob']==expected) and c['status']==0
            path=ROOT/'vm-build-originals-001'/name;path.parent.mkdir(exist_ok=True);path.write_bytes(b);path.chmod(0o600)
            self.saved[i]={'path':str(path),'node':i,**pin(b)}
        super().finish()
        if set(self.saved)==set(self.wanted):raise Complete
source=textwrap.dedent(inspect.getsource(Original.feed))
needle="c['hash'].update(result);c['git'].update(result);c['prefix'].extend"
assert source.count(needle)==1
changed=source.replace(needle,"self.capture(c,result);"+needle)
assert changed.replace("self.capture(c,result);",'',1)==source
env={'struct':struct,'base64':__import__('base64'),'hashlib':hashlib};exec(compile(changed,'data-reader-feed-capture','exec'),env)
Extract.feed=env['feed'];m.Replay=Extract

archive=ROOT.parent/'construct-original-recovery-001/original.zip'
assert pin(archive.read_bytes())['git_blob']=='a5cb7020a2b63c638f0abf73f8f0a3f36d24d1ac'
wanted={2:('tmp-cold-assembly.elf',None),6:('seed-vm.elf',None),7:('cold_reference_kernel_linker.hepta','8cda072664c278b18c574913834263f505f83e42'),43:('cold_reference_kernel_linker.elf',None),49:('owned_reference_cli_packer.hepta','547b984c9eb50359f3538537e047ccab3c70bc8e'),85:('owned_reference_cli_packer.elf',None)}
with zipfile.ZipFile(archive) as z:
 jp='build/toolchain/build-evidence/s3/evidence.hiaqj';pp='export/run/source/examples/hia_bootstrap/cold_build_plans/03-complete-vms.hiacases'
 jb=z.read(jp);pb=z.read(pp);nodes=m.plan(pb)
 assert nodes[2]['op']==1 and nodes[2]['payload']==b'tmp-cold-assembly'
 assert nodes[6]['op']==1 and nodes[6]['payload']==b'tmp-seed-vm'
 assert nodes[43]['op']==nodes[85]['op']==14 and nodes[43]['args']==[17,1] and nodes[85]['args']==[20,1]
 Extract.wanted=wanted;Extract.saved={}
 try:m.read_journal(jb,nodes)
 except Complete:pass
 assert set(Extract.saved)==set(wanted)
 rows=[{'journal':pin(jb),'plan':pin(pb),'outputs':list(Extract.saved.values())}]
result={'schema':'hepta.actual-construct-vm-build-images.v1','artifact_id':16941138882,'source_head':'27cf72205df9af0c740f13c1f54acc078ee2b0df','product_executed':False,'original_cold_gate_accepted':False,'image_output_mode':'0600','rows':rows,'reader':pin(pathlib.Path(__file__).read_bytes())}
raw=(json.dumps(result,indent=2,sort_keys=True)+'\n').encode();(ROOT/'vm-build-originals-001/READBACK.json').write_bytes(raw);print(json.dumps(result));print(json.dumps(pin(raw)))
