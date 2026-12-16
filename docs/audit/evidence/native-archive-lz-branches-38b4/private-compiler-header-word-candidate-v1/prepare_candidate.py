"""Materialize an isolated opt-in author; preserve the original generic reader."""
from pathlib import Path
import ast,difflib,hashlib,importlib.util,json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def replace(text,a,b):
    assert text.count(a)==1
    return text.replace(a,b,1)
def main():
    original=(ROOT/'render-source/tools/generate_hia_selfhost.py').read_bytes()
    assert pin(original)['git_blob']=='a44802ed7a96e21f4efa031980aaf12bec6ffdee'
    source=(HERE/'ORIGINAL_SOURCE.py.txt').read_bytes()
    assert pin(source)['git_blob']=='2262c014646b20267206418d4835a09c8c0da197'
    domain=json.loads((HERE/'DOMAIN_READBACK_v2.json').read_bytes())
    assert domain['status']=='PRIVATE_SOURCE_WORKSPACE_DOMAIN_READBACK_PASS'
    assert domain['read_site_count']==179 and len(domain['excluded_calls_preserved_in_candidate'])==8
    assert not domain['workspace_reassignments'] and domain['largest_read_extent_exclusive']==256
    assert domain['entry_workspace_minimum']==1048576
    helper=HERE/'candidate/tools/hia_selfhost_private_header_words.py'
    spec=importlib.util.spec_from_file_location('fixed_private_header_helper',helper)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    candidate=mod.specialize_private_header_reads(source.decode())
    assert mod.original_source(candidate).encode()==source
    oldnodes=ast.parse(source).body;newnodes=ast.parse(candidate).body
    assert len(oldnodes)==127 and len(newnodes)==128
    def function_map(text,nodes):return {n.name:ast.get_source_segment(text,n) for n in nodes}
    oldf=function_map(source.decode(),oldnodes);newf=function_map(candidate,newnodes)
    assert list(newf)[:-1]==list(oldf) and list(newf)[-1]=='private_header_word32'
    assert newf['state_get32']==oldf['state_get32'] and newf['get']==oldf['get'] and newf['put']==oldf['put']
    retained=[]
    for fn in newnodes:
        for n in ast.walk(fn):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='state_get32':
                retained.append({'caller':fn.name,'source':ast.get_source_segment(candidate,n)})
    expected=[{k:r[k] for k in ('caller','source')} for r in domain['excluded_calls_preserved_in_candidate']]
    assert sorted(retained,key=lambda x:(x['caller'],x['source']))==sorted(expected,key=lambda x:(x['caller'],x['source']))
    changes=[
      ('def source_program(*, entry_profile="borrowed-u64-v96"):\n',
       'def source_program(*, entry_profile="borrowed-u64-v96", private_header_words=False):\n'),
      ('    if entry_profile not in ("borrowed-u64-v96", "borrowed-u32-v95"):\n',
       '    if type(private_header_words) is not bool:\n        raise ValueError("private header word selector must be boolean")\n    if private_header_words and entry_profile != "borrowed-u64-v96":\n        raise ValueError("private header word candidate is limited to the current entry profile")\n    if entry_profile not in ("borrowed-u64-v96", "borrowed-u32-v95"):\n'),
      ('    return text\n\n\nclass Builder:',
       '    if private_header_words:\n        from tools.hia_selfhost_private_header_words import specialize_private_header_reads\n        text = specialize_private_header_reads(text)\n    return text\n\n\nclass Builder:'),
    ]
    author=original.decode()
    for a,b in changes:author=replace(author,a,b)
    inverse=author
    for a,b in reversed(changes):inverse=replace(inverse,b,a)
    assert inverse.encode()==original
    out=HERE/'candidate/tools/generate_hia_selfhost.py'
    with out.open('xb') as f:f.write(author.encode())
    with (HERE/'CANDIDATE_SOURCE.py.txt').open('xb') as f:f.write(candidate.encode())
    diff=''.join(difflib.unified_diff(original.decode().splitlines(True),author.splitlines(True),fromfile='original/tools/generate_hia_selfhost.py',tofile='candidate/tools/generate_hia_selfhost.py'))
    diff+=''.join(difflib.unified_diff(source.decode().splitlines(True),candidate.splitlines(True),fromfile='original-source-program',tofile='private-header-source-program'))
    (HERE/'SOURCE.diff').write_text(diff)
    report={'schema':'hepta.private-header-word-source-candidate.v1','status':'SOURCE_ONLY_CANDIDATE',
      'native_calls':0,'normal_author_render_executed':False,'default_flag':False,'source_head':domain['source_head'],
      'original_author':pin(original),'candidate_author':pin(author.encode()),'helper':pin(helper.read_bytes()),
      'original_source_program':pin(source),'candidate_source_program':pin(candidate.encode()),
      'full_source_inverse_exact':True,'full_author_inverse_exact':True,
      'old_functions':127,'candidate_functions':128,'changed_original_functions':[n for n in oldf if oldf[n]!=newf[n]],
      'unchanged_original_functions':[n for n in oldf if oldf[n]==newf[n]],
      'private_read_replacements':179,'retained_names_table_reads':retained,
      'generic_state_get32_get_put_full_bytes_retained':True,
      'fixed_header_extent_exclusive':256,'entry_workspace_minimum':1048576,
      'uses_full_word_mask_not_high_bytes_zero_assumption':True,
      'all_arbitrary_private_helper_input_domains_qualified':False,'budget_equivalence_claimed':False,
      'formal_theorem_checker_executed':False,'native_core_capacity_not_yet_verified':True,
      'performance_claimed':False,'whole_cold_qualified':False}
    (HERE/'SOURCE_REVIEW.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('changed_original_functions','unchanged_original_functions','retained_names_table_reads')}))
if __name__=='__main__':main()
