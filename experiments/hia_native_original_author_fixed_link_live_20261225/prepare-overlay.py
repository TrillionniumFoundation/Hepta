"""Source-only exact custody + independent overlay construction. No native call."""
from pathlib import Path
import ast,gzip,hashlib,json,shutil,zipfile,struct
P=Path(__file__).resolve().parent
ROOT=P.parent
W33=ROOT/'hia-wave33-operation-envelope-joint/source'
ORIGINAL=ROOT/'hia-author-static-leaf-link-prep'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def read(p,pin):
    b=p.read_bytes();assert sha(b)==pin,(p,sha(b),pin);return b
def main():
    w33=read(W33/'docs/HIA_SELFHOST_CORE_SUPPORT.json','9c1baefe9a781a8dad8880bbd5140e38670d4c35a2f9576b2a4bd5ead90b6fd0')
    # Connector independently fetched these exact Git blobs by immutable
    # #2243 head a53379fe3a80cb9f6035f8de905c1cff814bddb7.
    remote={'MANIFEST.json':'cc89842f9b3977f9b5f4af898e05e860d96bd038','PLAN.json':'df394b3ae84345bbb7a561638e0a1a055c680cb0','REPORT.json':'9df2025057443a2ed0786ca7e8d693231bfa6c49','PUBLIC-RAW.zip.part000':'b53f4f604988772ba18d9fe1b116eed3312243e8','PUBLIC-RAW.zip.part001':'91d8bc757dbd53019fa6f77ecae6560cf114bcd5','PUBLIC-RAW.zip.part002':'c2c51145a260a60247f2733204d902984c1978a4','PUBLIC-RAW.zip.part003':'c0cd7ff910e826ee53270921b36e8d0d556559f7','PUBLIC-RAW.zip.part004':'a7618c9d0c5e70985ad59f2e51c4c60357d140c8','PUBLIC-RAW.zip.part005':'8552401090a18758d34470bff903010019718b46'}
    pub=ORIGINAL/'publication';assert all(blob((pub/k).read_bytes())==v for k,v in remote.items())
    m=json.loads((pub/'MANIFEST.json').read_bytes());pl=json.loads((pub/'PLAN.json').read_bytes());rp=json.loads((pub/'REPORT.json').read_bytes())
    assert pl['closed_verified_core_sha256']=='552715b9e224408d4003b18eca9c0ca3720f7b18235f4c20d0af8c2554c44230'
    assert rp['actual_leaf_rows']==14636 and rp['actual_original_env_fragments']==5584 and rp['actual_original_op_records']==9052 and rp['actual_original_op_emit_rows']==8227 and rp['actual_reuse_no_row']==825 and rp['all_actual_leaf_output_status_and_canaries_exact'] is True
    assert rp['current_cold_admission'] is False and rp['generated_program_execution'] is False
    original=read(ORIGINAL/'EXACT-RAW.zip',m['original_exact_archive_sha256'])
    public=read(ORIGINAL/'PUBLIC-RAW.zip',m['published_archive_sha256'])
    pieces=[]
    for x in m['parts']:
        b=read(pub/x['name'],x['sha256']);assert len(b)==x['bytes'];pieces.append(b)
    assert b''.join(pieces)==public
    orig_members={x['name']:x['sha256'] for x in m['original_member_hashes']}
    changed={x['name']:x for x in m['path_only_changes']}
    assert len(orig_members)==43
    with zipfile.ZipFile(ORIGINAL/'EXACT-RAW.zip') as a,zipfile.ZipFile(ORIGINAL/'PUBLIC-RAW.zip') as b:
        assert set(a.namelist())==set(b.namelist())==set(orig_members)
        assert len(a.namelist())==len(b.namelist())==len(orig_members)
        assert a.testzip() is None and b.testzip() is None
        for name,pin in orig_members.items():
            old=a.read(name);new=b.read(name)
            assert sha(old)==pin and old==(ORIGINAL/name).read_bytes(),name
            if name in changed:
                assert changed[name]['original_sha256']==pin and changed[name]['published_sha256']==sha(new) and old!=new,name
            else:assert old==new,name
        payload=a.read('proof/LINKED.payload');entry=a.read('plan/author_fixed_json_tool.hepta');elf=a.read('proof/LINKED.elf')
        assert sha(gzip.decompress(a.read('proof/ROWS.json.gz')))==rp['rows_raw_sha256']
        assert a.read('proof/REPORT.json')==(pub/'REPORT.json').read_bytes()
        assert a.read('plan/PLAN.json')==(pub/'PLAN.json').read_bytes()
    fixed=json.loads((P/'delta/hepta/FIXED-LINK-MANIFEST.json').read_bytes())
    assert len(payload)==fixed['payload_bytes']==213248 and sha(payload)==fixed['payload_sha256']==rp['linked_payload_sha256']
    assert len(elf)==212992 and payload[:len(elf)]==elf and sha(elf)==fixed['elf_sha256']==rp['linked_elf_sha256']
    assert len(entry)==994 and sha(entry)==fixed['entry_source_sha256']==pl['modules'][2]['source_sha256']
    rawdesc=struct.unpack('<32Q',payload[-256:]);desc=rp['descriptor'];assert desc==fixed['descriptor'] and rawdesc[4]==desc['entry'] and rawdesc[2]==desc['image_bytes'] and tuple(rawdesc[12:15])==tuple(desc['parameters'])
    helper=read(W33/'experiments/hia_hcl2_finite_self_emission_20261224/self_emit.py',fixed['qualified_helper_source_sha256'])
    der=read(W33/'experiments/hia_hcl2_explicit_v9_20261224/linker-derivation.json',fixed['historical_linker_derivation_sha256'])
    assert sha(der)=='cb481a11afae9e7042f2122b229b0a1f84b792ef2c91aa49f446ad8dde90d69f'
    # Independent source-only descriptor readback, not a callable qualification.
    dv=json.loads(der);assert rawdesc[0]==dv['new_callable_descriptor'] and rawdesc[1]==2 and rawdesc[3]==232 and rawdesc[5]==13 and rawdesc[6]==desc['rx_start'] and rawdesc[7]==desc['rx_end'] and rawdesc[8:12]==(3,16,3,14) and not any(rawdesc[15:28]) and rawdesc[28]==dv['new_elf_flags'] and rawdesc[29]<64 and rawdesc[30]==256 and rawdesc[31]<32768 and struct.unpack_from('<I',payload,48)[0]==dv['new_elf_flags']
    assert payload[232:234]==b'\x0f\x0b'
    audit=json.loads((P/'SOURCE-ONLY-AUDIT.json').read_bytes());assert audit['all_prior_public_composition_API_AST_exact'] is True
    for rel,pin in audit['sha256'].items():read(P/rel,pin)
    prior=ROOT/'hia-wave36-direct-native-core-verification-prep/delta/hepta/hia_original_author_source_envelope_native.py'
    read(prior,audit['direct_byte_2242_base_sha256'])
    prior_report=ROOT/'hia-wave36-direct-native-core-verification-prep/actual-overlay312/REPORT.json.gz'
    assert sha(prior_report.read_bytes())=='cb8ef90b60b34b80b33b6fb7d8bf9d8a2480a66c6c58eea075e1bd3b77d54a86'
    g=read(W33/'tools/generate_hia_selfhost.py','ff5d0966635cc95ed875d65f440e100c19240fde9b31047d704537999eb27915').decode('utf8');assert g.count('\ndef main():')==1
    g=g.replace('\ndef main():','\n'+(P/'generator-insertion.py').read_text()+'\n\ndef main():');ast.parse(g)
    # Construct only the small isolated overlay. W33 base remains untouched.
    out=P/'overlay';assert not out.exists()
    (out/'hepta').mkdir(parents=True);(out/'tools').mkdir()
    for f in sorted((P/'delta/hepta').iterdir()):shutil.copyfile(f,out/'hepta'/f.name)
    (out/'hepta/LINKED.payload').write_bytes(payload)
    (out/'hepta/FIXED-ENTRY.hepta').write_bytes(entry)
    for name,key in [('hia_author_envelope_writer.hepta','envelope_source_sha256'),('hia_author_operation_json.hepta','operation_json_source_sha256')]:
        b=read(W33/'hepta'/name,fixed[key]);(out/'hepta'/name).write_bytes(b)
    (out/'tools/generate_hia_selfhost.py').write_text(g)
    files={}
    for f in sorted(out.rglob('*')):
        if f.is_file():
            files[str(f.relative_to(out))]={'bytes':f.stat().st_size,'sha256':sha(f.read_bytes())}
            if f.suffix=='.py':ast.parse(f.read_text())
    q={'status':'EXACT_SOURCE_ONLY_FIXED_LINK_OVERLAY_PREPARED_NO_EXECUTION','actual_base_W33_tree':'345e290a6a026112e7b79db9d127027f9e2756d8','actual_base_support_sha256':sha(w33),'remote_2243_head':'a53379fe3a80cb9f6035f8de905c1cff814bddb7','remote_exact_git_blob_ids':remote,'original_archive_sha256':sha(original),'published_archive_sha256':sha(public),'all_43_original_members_and_published_path_only_changes_verified':True,'source_payload_and_entry_original_exact':True,'fixed_payload_sha256':sha(payload),'fixed_elf_sha256':sha(elf),'fixed_entry_source_sha256':sha(entry),'fixed_helper_sha256':sha(helper),'fixed_derivation_sha256':sha(der),'actual_prior_2242_report_gzip_sha256':sha(prior_report.read_bytes()),'fixed_descriptor':desc,'overlay':files,'overlay_bytes':sum(f['bytes'] for f in files.values()),'no_new_native_mapping_compile_or_execution':True}
    (P/'OVERLAY-CUSTODY.json').write_text(json.dumps(q,sort_keys=True,indent=2)+'\n');print(json.dumps(q,sort_keys=True,indent=2))
if __name__=='__main__':main()
