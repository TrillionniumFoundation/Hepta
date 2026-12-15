"""Render fixed archive-author texts through the real shared HIA renderer.

This is a portable source-data observation. It does not invoke the author main,
generate its syscall carrier, compile native code, or execute a target program.
"""
from pathlib import Path
import gzip
import hashlib
import json
import os
import sys
import time

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT/'source'
INPUT_ROOT = ROOT.parent
BASE_MAP = ROOT.parents[1]/'normal61-original-review-001/original/SOURCE_BEFORE.json.gz'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def snapshot():
    return {p.relative_to(SOURCE).as_posix(): pin(p.read_bytes()) for p in sorted(SOURCE.rglob('*.py'))}


def metrics(document):
    counts = []
    for function in document['functions']:
        blocks = function['blocks']
        names = [p['name'] for p in function['params']]
        for block in blocks:
            names.extend(p['name'] for p in block['params'])
            for operation in block['ops']:
                names.extend(p['name'] for p in operation['out'])
        indexes = [int(name[1:]) for name in names if name.startswith('v') and name[1:].isdigit()]
        counts.append({'name':function['name'],'blocks':len(blocks),
                       'operations':sum(len(b['ops']) for b in blocks),
                       'ssa_high_water':max(indexes,default=-1)+1,
                       'parameters':len(function['params']),
                       'calls':sum(op['op']=='call' for b in blocks for op in b['ops']),
                       'word_loads':sum(op['op']=='buffer.load.u64.le' for b in blocks for op in b['ops'])})
    result = {'functions':len(counts),'blocks':sum(c['blocks'] for c in counts),
              'operations':sum(c['operations'] for c in counts),
              'operations_plus_terminators':sum(c['operations']+c['blocks'] for c in counts),
              'max_ssa_high_water':max(c['ssa_high_water'] for c in counts),
              'calls':sum(c['calls'] for c in counts),'word_loads':sum(c['word_loads'] for c in counts),
              'by_function':counts}
    assert result['functions'] <= 128 and result['blocks'] <= 1536
    assert result['operations_plus_terminators'] <= 8192 and result['max_ssa_high_water'] <= 2048
    return result


def main():
    started = time.monotonic()
    index = {row['path']:row for row in json.loads(gzip.decompress(BASE_MAP.read_bytes()))}
    before = snapshot()
    for name, actual in before.items():
        assert name in index and all(actual[k] == index[name][k] for k in actual), name
    sys.path.insert(0,str(SOURCE))
    from hepta import hia_native_helpers as helpers
    from hepta import hia_default_native_pin as selection
    from hepta.hia_program import _VERIFIED_ADMISSION
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    from tools.generate_hia_cold_document import bulk_word_document
    def portable():
        return (selection.RELEASE_PIN is None and not helpers.native_helpers_scope_active()
                and _VERIFIED_ADMISSION.get() is None
                and not any(k.startswith('HEPTA_HIA_') for k in os.environ))
    assert portable(), 'requires the unselected portable source profile'
    result = {'schema':'hepta.archive-get-render-admission.v1','input_source_head':'1c4823c96d1223ced35020124fc4467e92bdf9c5',
              'source_only':True,'normal_author_main_run':False,'native_target_compiled':False,
              'native_target_executed':False,'performance_claimed':False,'programs':{}}
    for label, name, expected in [
        ('original','original_author_text.py.txt','1a53b31468d66d0c63872ea21f89c8b4afdc6e49f3fa400d81e5308ab92f691f'),
        ('candidate','candidate_author_text.py.txt','43051395ad6c464ce1ddf353293e052872da0004fc288fdb6240ed7c6822f77f')]:
        raw = (INPUT_ROOT/name).read_bytes()
        assert pin(raw)['sha256'] == expected
        begin = time.monotonic()
        document = bulk_word_document(raw.decode('utf-8'), module='cold_master_archive')
        assembly = render_assembly(document).encode('utf-8')
        checked = assemble_program(assembly)
        stats = metrics(checked.as_dict())
        if label == 'original':
            assert pin(assembly) == {k:index['examples/hia_bootstrap/cold_master_archive.hepta'][k]
                                    for k in ('bytes','sha256','git_blob')}
        (ROOT/(label+'.hepta')).write_bytes(assembly)
        (ROOT/(label+'.core.json')).write_bytes(checked.canonical_bytes)
        result['programs'][label] = {'author_text':pin(raw),'assembly':pin(assembly),
                                     'core':pin(checked.canonical_bytes),'metrics':stats,
                                     'wall_seconds':time.monotonic()-begin}
    old, new = result['programs']['original']['metrics'], result['programs']['candidate']['metrics']
    assert old['functions'] == new['functions'] == 45
    assert old['calls'] - new['calls'] == new['word_loads'] - old['word_loads'] == 303
    after = snapshot()
    assert before == after and portable()
    result.update(status='PASS',complete_shared_renderer_source_count=len(before),
                  complete_sources_before_after_equal=True,portable_selection_before_after=True,
                  source_files=before,original_hia_exactly_reproduced=True,
                  actual_core_admission_both=True,wall_seconds=time.monotonic()-started,
                  scope='Real portable shared renderer and full Core admission; not whole normal author, machine emission, VM/native execution, arbitrary call-budget equivalence or cold qualification.')
    (ROOT/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('source_files','programs')},sort_keys=True))
    for label, value in result['programs'].items():
        print(json.dumps({'label':label,'assembly':value['assembly'],'core':value['core'],
                          'metrics':{k:v for k,v in value['metrics'].items() if k!='by_function'},
                          'wall_seconds':value['wall_seconds']},sort_keys=True))


if __name__=='__main__':
    main()
