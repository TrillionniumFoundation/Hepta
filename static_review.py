from __future__ import annotations
import ast
import copy
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'source'


def pin(raw):
    return {'bytes': len(raw), 'git_blob': hashlib.sha1(
        b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest(),
        'sha256': hashlib.sha256(raw).hexdigest()}


def shape(node):
    return ast.dump(node, include_attributes=False)


def assigned(tree, name):
    return next(n.value for n in tree.body if isinstance(n, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in n.targets))


def active_assembly(text):
    active = True
    stack = []
    selected = []
    for number, line in enumerate(text.splitlines(), 1):
        m = re.fullmatch(r'\s*\.(ifdef|ifndef)\s+(\w+)\s*', line)
        if m:
            directive, symbol = m.groups()
            if symbol not in {'HIA_NOMINAL_BUILD', 'HIA_NOMINAL_EXTERNAL_OBJECTS'}:
                raise ValueError(('unreviewed assembly condition', symbol))
            # The only external-object conditional lies in the inactive
            # non-build branch; its value cannot affect the build selection.
            if symbol == 'HIA_NOMINAL_EXTERNAL_OBJECTS' and active:
                raise ValueError('unexpected active external-object condition')
            value = symbol == 'HIA_NOMINAL_BUILD'
            value = value if directive == 'ifdef' else not value
            stack.append((active, value))
            active = active and value
        elif re.fullmatch(r'\s*\.else\s*', line):
            outer, value = stack[-1]
            active = outer and not value
        elif re.fullmatch(r'\s*\.endif\s*', line):
            active, _ = stack.pop()
        elif re.match(r'\s*\.if', line):
            raise ValueError(('unsupported assembly directive', line))
        elif active:
            selected.append((number, line))
    if stack:
        raise ValueError('unbalanced assembly condition')
    return selected


def main():
    previous = json.loads((SOURCE / 'previous-static-review.json').read_bytes())
    assembly = []
    for row in previous['assembly_scan']:
        raw = (SOURCE / row['path']).read_bytes()
        identity = pin(raw)
        assert identity['git_blob'] == row['sha'], row['path']
        text = raw.decode()
        active = active_assembly(text) if 'public_presentation_start' in text else list(enumerate(text.splitlines(),1))
        calls = []
        for index, (number, line) in enumerate(active):
            if re.match(r'\s*(?:call|jmp)\s+public_presentation_start\b', line):
                calls.append({'source_line': number, 'instruction': line,
                    'active_context': [{'source_line': n, 'text': t}
                                      for n, t in active[max(0,index-12):index+1]]})
        assembly.append({'path': row['path'], **identity,
                         'active_presentation_calls': calls})
    live = {r['path']: r['active_presentation_calls'] for r in assembly
            if r['active_presentation_calls']}
    assert {p: len(v) for p,v in live.items()} == {
        'tools/hia_core_edit_batch_capture.S': 1,
        'tools/hia_core_edit_response.S': 1,
        'tools/hia_nominal_constructor.S': 2,
    }
    assert [r['source_line'] for r in live['tools/hia_nominal_constructor.S']] == [1534,1757]

    candidate_tree = ast.parse((SOURCE / 'tools/generate_hia_nominal_build_hash.py').read_text())
    entry = ast.parse(ast.literal_eval(assigned(candidate_tree, 'ENTRY'))).body[0]
    public_tree = ast.parse((SOURCE / 'tools/generate_hia_core_inspect_json.py').read_text())
    policy = ast.parse(ast.literal_eval(assigned(public_tree, 'POLICY')))
    owner = next(n for n in policy.body if isinstance(n, ast.FunctionDef) and n.name == 'inspect_core')
    class NominalDriverPrefix(ast.NodeTransformer):
        def visit_If(self, node):
            if isinstance(node.test, ast.Name) and node.test.id in {'NOMINAL', 'CLI_DRIVER'}:
                return self.visit(ast.Module(body=node.body,type_ignores=[])).body
            return self.generic_visit(node)
    expanded = NominalDriverPrefix().visit(copy.deepcopy(owner))
    assert shape(entry.args) == shape(expanded.args)
    assert shape(entry.returns) == shape(expanded.returns)
    assert list(map(shape,entry.body[:5])) == list(map(shape,expanded.body[:5]))
    assert len(entry.body)==6 and shape(entry.body[-1]) == shape(ast.Return(ast.Constant(4294967293)))
    source_fn = next(n for n in candidate_tree.body if isinstance(n,ast.FunctionDef) and n.name=='source_program')
    calls = [n for n in ast.walk(source_fn) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name)
             and n.func.id=='report_source']
    assert len(calls)==1 and not calls[0].args
    assert {k.arg:ast.unparse(k.value) for k in calls[0].keywords} == {'nominal':'True','entry':'ENTRY'}
    public_source_fn = next(n for n in public_tree.body if isinstance(n,ast.FunctionDef) and n.name=='source_program')
    defaults = {a.arg:ast.literal_eval(v) for a,v in zip(public_source_fn.args.kwonlyargs,
                                                        public_source_fn.args.kw_defaults)}
    assert defaults['compact'] is False

    # Decode the static byte-writing declarations from the checked-in HIA
    # filter. This reads data and authors comparison bytes; it never executes
    # the HIA program or any decoded native instruction.
    filter_text = (SOURCE / 'examples/hia_bootstrap/elf_linker_filter_packer.hepta').read_text()
    block = filter_text[filter_text.index('block b12('):filter_text.index('\nend\n')]
    constants = {}
    output = bytearray(886)
    seen = set()
    writes = []
    skipped = []
    for line in block.splitlines():
        m = re.fullmatch(r'\s*(v\d+):u64 = const\(\) \{"value":(\d+)\}',line)
        if m:
            constants[m[1]]=int(m[2])
            continue
        m = re.fullmatch(r'\s*v\d+:u64 = call\(v82,(v\d+),(v\d+),(v\d+)\) \{"function":"f3"\}',line)
        if not m:
            continue
        at,value,size=m.groups()
        if any(k not in constants for k in m.groups()):
            skipped.append(line)
            continue
        at,value,size=(constants[k] for k in m.groups())
        assert 0<=at and 0<size<=8 and at+size<=len(output)
        output[at:at+size]=value.to_bytes(8,'little')[:size]
        seen.update(range(at,at+size))
        writes.append({'offset':at,'size':size,'value':value})
    assert seen==set(range(886)) and len(skipped)==2
    assert all('v85' in x for x in skipped)
    generator_tree=ast.parse((SOURCE / 'tools/generate_hia_native_filter.py').read_text())
    funcs=[n for n in generator_tree.body if isinstance(n,ast.FunctionDef) and n.name in {'elf_header','template'}]
    assert len(funcs)==2
    # Only the two pure byte-authoring functions are compiled as Python. No
    # repository imports, assembler, native compiler, worker or binary runs.
    ns={'struct':struct,'WIRE_BYTES':8<<20,'OUTPUT_BYTES':8<<20,'WORKSPACE_BYTES':16<<20,
        'LINK_WIRE_MAGIC':int.from_bytes(b'HIALNK01','little')}
    exec(compile(ast.Module(body=funcs,type_ignores=[]),'<original-pure-filter-byte-author>','exec'),ns)
    expected,holes=ns['template'](object_files=True)
    assert len(expected)==886 and holes==(735,)
    expected=bytearray(expected)
    for hole in holes:
        struct.pack_into('<i',expected,hole,len(expected)-hole-4)
    assert output==expected
    (ROOT / 'checked-filter-static-prefix.bin').write_bytes(output)

    source_text=(SOURCE/'tools/generate_hia_elf_linker.py').read_text()
    linker_ast=ast.parse(ast.literal_eval(assigned(ast.parse(source_text),'SOURCE')))
    link=next(n for n in linker_ast.body if isinstance(n,ast.FunctionDef) and n.name=='link')
    no_space=[]
    for n in ast.walk(link):
        if isinstance(n,ast.If) and len(n.body)==1 and isinstance(n.body[0],ast.Return):
            value=n.body[0].value
            if isinstance(value,ast.Constant) and value.value==4294967294:
                no_space.append(ast.unparse(n.test))
    assert no_space==['length(w) < 16777216',
                      'data > 8388608 or get(w, 48) > 8388608 - data',
                      'length(o) < total']
    f19=(SOURCE/'tools/build_hia_core_edit.f19.py').read_bytes()
    f20=(SOURCE/'tools/build_hia_core_edit.py').read_bytes()
    override=b"    'public-presentation': BOOTSTRAP + 'core_nominal_build_hash.hepta',\n"
    assert f19.count(override)==1 and f19.replace(override,b'')==f20

    sources={str(p.relative_to(SOURCE)):pin(p.read_bytes()) for p in sorted(SOURCE.rglob('*')) if p.is_file()}
    report={
        'schema':'hepta.hia.f21-presentation-independent-static-review.v1',
        'scope':'Read-only source/AST and static byte-declaration comparison. No native execution, product mutation, CI run, output-size measurement or installed acceptance.',
        'source_commit':'7e7cbedc96730317de8a62b5d104f0a4651d8176',
        'candidate_generator':sources['tools/generate_hia_nominal_build_hash.py'],
        'candidate_tests':sources['tests/test_hia_nominal_build_presentation.py'],
        'f19_mapping_restore_pin':pin(f19),
        'source_assessment':'SOURCE_GO for exact retained build-call mode scope; final native generation, cold and original package acceptance remain required.',
        'fresh_full_assembly_files':len(assembly),
        'all_30_original_source_blobs_equal_prior_review':True,
        'assembly':assembly,
        'live_modes':{'tools/hia_nominal_constructor.S':['PRESENTATION_HASH','PRESENTATION_DRIVER_ERROR'],
                      'tools/hia_core_edit_response.S':['EDIT_SYNTAX'],
                      'tools/hia_core_edit_batch_capture.S':['EDIT_SYNTAX']},
        'candidate_retains_additional_CORE_DRIVER_REPORT_MODE':True,
        'public_guard_and_first_five_statements_whole_AST_equal':True,
        'other_modes_explicitly_rejected':4294967293,
        'compact_profile':False,
        'reachable_source_review':'Original reachable_source walks direct named calls and selects unchanged FunctionDef nodes. It does not rewrite helper bodies; source_program uses the same nominal=True, compact=False public helper expansion.',
        'native_header':'Candidate renders module core_nominal_report_json and keeps the existing private source path. Checked candidate native file was not yet provided; no full generated-byte equivalence is claimed here.',
        'checked_in_filter_prefix':{'bytes':len(output),'pin':pin(output),'constant_writes':len(writes),
            'whole_original_template_equal_after_original_call_relocation':True,'call_holes':holes,
            'original_dynamic_ELF_length_words_not_substituted':[96,104]},
        'linker_exit_3':{'category':'space','wrapper_stdin_bound':8<<20,'wrapper_output_bound':8<<20,
            'wrapper_workspace_bytes':16<<20,'inner_no_space_conditions':no_space,
            'important_distinction':'objects() section extent refusal returns 0, then INVALID 0xffffffff, mapped to exit2; it is not the exit3 branch.',
            'actual_failure_disambiguation':'Root reports original call(linker,None,wire) exit3. The original wire bytes/extent and output layout were not read by this review, so stdin overflow versus aligned RX+RW/output capacity is unresolved.',
            'input_source_or_image_size_inference':'No inference from textual source length to compiled image, wire or final ELF size.'},
        'preserved_limits':[1048576,8388608,16777216,4198400],
        'budgets_changed':False,
        'native_executed':False,
        'all_4_candidate_tests_executed':False,
        'required_actual_gates':['exact generated native source and fresh contract binding','same original cold qualification','same complete original package including installed Core edit and existing refusal/cancel coverage'],
        'sources':sources,
    }
    report['source_manifest_paths_are_review_materialization_paths']=True
    report['repository_path_aliases']={
        'tools/build_hia_core_edit.f19.py':'F19 tools/build_hia_core_edit.py',
        'previous-static-review.json':'previous review blob26ce5ffcc69c737cf43992014fe373ea4840b678',
        'tests/test_hia_nominal_build_presentation.py':'candidate test blobea7e67ab23315d2eff2aee98ffa21bed7de8ed7b; repository filename not asserted by this review',
    }
    (ROOT/'REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'assessment':report['source_assessment'],'active_calls':{k:len(v) for k,v in live.items()},
        'checked_prefix':report['checked_in_filter_prefix'],'f19_builder':pin(f19),'sources':len(sources),
        'no_native_executed':True},indent=2))


if __name__=='__main__':
    main()
