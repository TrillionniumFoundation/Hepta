"""Build exact optional author version without modifying original generator."""
import argparse,hashlib,importlib.util
from pathlib import Path
GENERATOR_PIN="46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
UNROLL_AUTHOR_PIN="00edcf798a687da1ff4a83d5d5b5e3c257d6ad61e52c8468070ca6a7d38246aa"
LOOKUP='''def lookup_identifier(s:readbuf, w:mutbuf, base:u64, stride:u64, count:u64) -> u64:
    i = 0
    record = base
    if count == 0:
        return 0
    target_hash = state_get32(w, 472)
    # One loop and one original complete hash read site. Only guard-certified
    # complete hash spans can use the short-circuit low-byte prefilter.
    n = length(w)
    fast = 0
    if n >= 20 and n <= 1048576 and count <= 128:
        if base <= n - 20 and stride <= n:
            if base + (count - 1) * stride <= n - 20:
                fast = 1
    target_low = target_hash & 255
    while i < count:
        if fast == 0 or byte(w, record + 16) == target_low:
            if state_get32(w, record + 16) == target_hash:
                if same_identifier(s, w, record) == 1:
                    return i
        # Unsigned modular identity: rolling record equals base+i*stride
        # also on the arbitrary fallback domain. The extra final unused
        # arithmetic has no effect/trap.
        record = record + stride
        i = i + 1
    return count

'''
COMPACT=r'''
def _compact_lookup_terminal_returns(document, names):
    """Explicit restricted pure return merge of the candidate's two author functions."""
    from copy import deepcopy
    from hepta.hia_program import verify_program
    verify_program(document)
    result = deepcopy(document)
    reports = {}
    wanted = {names['same_identifier'], names['lookup_identifier']}
    for function in result['functions']:
        if function['name'] not in wanted:
            continue
        representatives, redirected = {}, {}
        for block in function['blocks']:
            if block['id'] == function['entry'] or block['term']['op'] != 'ret':
                continue
            values = block['term']['values']
            if len(values) != 1:
                continue
            types = tuple(p['type'] for p in block['params'])
            ops = block['ops']
            key = None
            if not ops:
                slots = [i for i,p in enumerate(block['params'])
                         if p['name'] == values[0] and p['type'] == 'u64']
                if len(slots) == 1:
                    key = (types, 'parameter', slots[0])
            elif len(ops) == 1:
                op = ops[0]
                outs = op['out']
                if (op['op'] == 'const' and not op['args'] and len(outs) == 1
                        and outs[0]['type'] == 'u64' and outs[0]['name'] == values[0]
                        and set(op['attrs']) == {'value'} and op['attrs']['value'] in (0,1)):
                    key = (types, 'constant', op['attrs']['value'])
            if key is None:
                continue
            if key in representatives:
                redirected[block['id']] = representatives[key]
            else:
                representatives[key] = block['id']
        seen = set()
        for block in function['blocks']:
            term = block['term']
            edges = [term] if term['op']=='jump' else [term['then'],term['else']] if term['op']=='branch' else []
            for edge in edges:
                old = edge['target']
                if old in redirected:
                    edge['target'] = redirected[old]
                    seen.add(old)
        if seen != set(redirected):
            raise ValueError('optional terminal compaction requires actual incoming redirects')
        function['blocks'] = [b for b in function['blocks'] if b['id'] not in redirected]
        reports[function['name']] = redirected
    verify_program(result)
    return result, reports

'''
def build(author,unroll,output):
    raw=author.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=GENERATOR_PIN:raise ValueError("exact original generator")
    if hashlib.sha256(unroll.read_bytes()).hexdigest()!=UNROLL_AUTHOR_PIN:raise ValueError("exact prior unroll source author")
    spec=importlib.util.spec_from_file_location("prior_unroll",unroll);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    s=raw.decode();needle='def source_program(*, byte_word_io=False):'
    assert s.count(needle)==1
    s=s.replace(needle,'LOOKUP_SINGLE_LOOP_SOURCE = '+repr(m.NEW+LOOKUP)+'\n\n\ndef source_program(*, byte_word_io=False, lookup_single_loop=False):',1)
    needle="    if type(byte_word_io) is not bool:\n        raise ValueError('byte-word authoring selection must be explicit bool')\n"
    assert s.count(needle)==1;s=s.replace(needle,needle+"    if type(lookup_single_loop) is not bool:\n        raise ValueError('lookup authoring selection must be explicit bool')\n",1)
    needle='    return text\n\n\nclass Builder:'
    assert s.count(needle)==1
    s=s.replace(needle,'''    if lookup_single_loop:
        for node in ast.parse(LOOKUP_SINGLE_LOOP_SOURCE).body:
            replacement = ast.get_source_segment(LOOKUP_SINGLE_LOOP_SOURCE, node) + '\\n\\n'
            text, count = re.subn(rf'(?ms)^def {node.name}\\(.*?(?=^def |\\Z)',
                                 lambda _: replacement, text, count=1)
            if count != 1:
                raise ValueError('missing explicit lookup authoring helper: ' + node.name)
    return text


class Builder:''',1)
    needle='def document(*, compact=True):\n    nodes=ast.parse(source_program()).body'
    assert s.count(needle)==1
    s=s.replace(needle,COMPACT+'def document(*, compact=True, lookup_single_loop=False):\n    nodes=ast.parse(source_program(lookup_single_loop=lookup_single_loop)).body',1)
    needle='    return (fold_authoring_constants(compact_authoring_cfg(doc)) if compact else doc), names'
    assert s.count(needle)==1
    s=s.replace(needle,'''    if compact:
        doc = fold_authoring_constants(compact_authoring_cfg(doc))
        if lookup_single_loop:
            doc, _ = _compact_lookup_terminal_returns(doc, names)
    return doc, names''',1)
    output.write_text(s)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--author",type=Path,required=True);p.add_argument("--unroll",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();build(a.author,a.unroll,a.output)
