"""Bounded local proposal checking. The caller supplies source and cost constraints only."""
from base64 import b64encode
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from examples.hia_assembler.prove import (FLAGS, MAX_OBJECT_BYTES, PIN, _explicit_selection,
                                          _inspect_executable, _run, _sealed_executable, digest, read)
from hepta.hia_agent_assembly import HIAAssemblyRejected, assemble_program_with_map
from hepta.hia_optimization import verify_optimization
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, _leaf_core_profile, _multi_u8_core_profile,
                                 _profile, validate_safe_core_artifact)
from hepta.hia_safe_core_selfhost_elf import SELFHOST_MULTI_U8_LAYOUT, SELFHOST_SCALAR_LAYOUT

COMPILERS = {
    'classic': PIN,
    'fused': '9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59',
}
TARGET = 'x86_64-unknown-linux-gnu'
MAX_SOURCE = 16384
PROFILE = 'hepta.hia.local-assembler.mcp.v1'
AUTHORITY = dict(generated_code_executed=False, service_changed=False, adoption_authorized=False,
                 performance_improvement_proved=False)


class Rejected(ValueError):
    def __init__(self, reason, **details):
        self.fields = dict(status='rejected', reason=reason, **details)
        super().__init__(reason)


def check(value, reason, **details):
    if not value:
        raise Rejected(reason, **details)


def guide():
    candidate = (ROOT / 'experiments/hia_assembler_android/sum.hepta').read_text(encoding='ascii')
    original = candidate.replace('  answer:u8 = int.add.wrap(a,b)',
        '  pair:u8 = int.add.wrap(a,b)\n  zero:u8 = const 0\n  answer:u8 = int.add.wrap(pair,zero)')
    return dict(status='available', target=TARGET, assembler_sha256=PIN, max_source_bytes=MAX_SOURCE,
                syntax=['hia-asm.v1', 'hia-asm.v2'],
                scope='Primitive Core v8, one explicit export, 1–6 u8 parameters, one pure block and u8 result.',
                operations=['const', 'int.add.wrap', 'int.sub.wrap', 'int.mul.wrap',
                            'bit.and', 'bit.or', 'bit.xor', 'bit.not'],
                edit_rule='Keep interface, block identifiers and return value names. Supply a complete candidate.',
                comparison='Minimize the linked .text bytes subject to a caller-supplied limit. Ties retain original.',
                limits='Trusted local development only. Requires GNU ld, Linux SysV AMD64 and the pinned checker. '
                       'No deployment, speed, whole-language, concurrency or side-channel claim.',
                example_build=dict(source=candidate, target=TARGET, source_sha256=digest(candidate.encode())),
                example_compare=dict(original=original, original_sha256=digest(original.encode()),
                                     candidate=candidate, target=TARGET, max_text_bytes=192))


def admit(text, role):
    check(type(text) is str, 'source_type', side=role)
    raw = text.encode('utf-8')
    check(0 < len(raw) <= MAX_SOURCE, 'source_size', side=role)
    try:
        verified, mapping = assemble_program_with_map(raw, source_name=role)
    except HIAAssemblyRejected as error:
        raise Rejected(error.code, side=role, phase=error.phase, line=error.line,
                       column=error.column, detail=str(error)[:320]) from None
    check(verified.sha256 == mapping['core_sha256'] and digest(raw) == mapping['source_sha256'],
          'source_map', side=role)
    doc = verified.as_dict()
    check(doc['schema'] == 'hepta.hia.program.v8' and len(doc['functions']) == 1 and
          doc.get('exports') == [doc['functions'][0]['name']], 'explicit_v8_export', side=role)
    try:
        fn, blocks = _profile(verified)
        if len(fn['params']) == 1:
            _leaf_core_profile(fn, blocks)
            layout = SELFHOST_SCALAR_LAYOUT
        else:
            _multi_u8_core_profile(verified, fn, blocks)
            layout = SELFHOST_MULTI_U8_LAYOUT
    except ValueError:
        raise Rejected('unsupported_core', side=role) from None
    return raw, verified, layout


LINK_SOURCE = '5479b1ed8cc0669446bdada53603a9123b1cae0bd40542de6e97d57753ee6418'
LINK_IMAGE = '9f5cd35da1c19efbf50177905a029cc5da446aed94c8f049a20e553ec113fb78'


class Backend:
    def __init__(self, assembler, compiler="classic", *, folds=False, linker="gnu"):
        _explicit_selection()
        self.code = read(assembler)
        self.pin = COMPILERS[compiler]
        check(digest(self.code) == self.pin, 'assembler_identity')
        self.folds = folds
        _inspect_executable(self.code)
        check(linker in ('gnu','hia'), 'linker_selection')
        self.linker = linker
        if linker == 'hia':
            from experiments.hia_multi_leaf.build import invoke
            raw = read(ROOT/'experiments/hia_multi_leaf/native/link.hepta')
            check(digest(raw)==LINK_SOURCE, 'hia_link_source')
            with TemporaryDirectory() as directory:
                self.program=invoke(self.code, raw, Path(directory))
            check(digest(self.program)==LINK_IMAGE, 'hia_link_identity')
            self.ld_pin=LINK_IMAGE
            self.version='HIA single export ET_DYN v1'
        else:
            self.ld = Path(shutil.which('ld') or '').resolve(strict=True)
            self.ld_pin = digest(self.ld.read_bytes())
            self.version = subprocess.check_output([self.ld, '--version'], timeout=5).splitlines()[0].decode()
            check(self.version.startswith('GNU ld '), 'linker_version')

    def check_linker(self):
        data = self.program if self.linker=='hia' else self.ld.read_bytes()
        check(digest(data)==self.ld_pin, 'linker_identity')

    def link(self, work, stem, obj):
        self.check_linker()
        (work/(stem+'.o')).write_bytes(obj)
        if self.linker=='hia':
            from experiments.hia_multi_leaf.build import invoke
            # Only the operator-pinned HIA linker is invoked. The candidate
            # ELF is data and is never loaded or called by the Agent bridge.
            check(656<=len(obj)<=5120, 'hia_link_extent')
            elf = invoke(self.program, obj, work)
            check(0<len(elf)<=13536, 'hia_link_image')
            (work/(stem+'.so')).write_bytes(elf)
        else:
            subprocess.run([self.ld, *FLAGS, stem+'.o', '-o', stem+'.so'], cwd=work, check=True,
                           timeout=30, env={'PATH':'', 'LC_ALL':'C'}, stdin=subprocess.DEVNULL,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.check_linker()
        return read(work/(stem+'.so'))

    def build(self, admitted, include_object=False):
        raw, core, layout = admitted
        with TemporaryDirectory() as directory:
            tmp = Path(directory)
            fd, _ = _sealed_executable(self.code)
            try:
                obj, receipt = _run(fd, raw, 30, tmp)
            finally:
                os.close(fd)
            check(0 < len(obj) <= MAX_OBJECT_BYTES and receipt['leader_reaped'] and
                  receipt['stdin_sha256'] == digest(raw) and receipt['stdout_sha256'] == digest(obj),
                  'assembler_capture')
            elf = self.link(tmp, 'unit', obj)
            proof = validate_safe_core_artifact(core, obj, elf, artifact_layout=layout,
                                                query_directory=tmp/'queries')
            rows = proof['obligations']
            subject, binding = proof['subject'], proof['image_binding']
            check(proof['status'] == 'smt_validated' and proof['complete'] and proof['ok'] and
                  subject['core_sha256'] == core.sha256 and subject['object_sha256'] == digest(obj) and
                  subject['final_image_sha256'] == digest(elf) and subject['artifact_layout'] == layout and
                  binding['layout'] == layout and not proof['checker']['producer_reemission_used'] and
                  tuple((r['name'], r['result']) for r in rows) == ARTIFACT_OBLIGATIONS and
                  all(digest((tmp/'queries'/r['query_file']).read_bytes()) == r['query_sha256'] for r in rows),
                  'incomplete_proof')
            self.check_linker()
            check(read(tmp/'unit.o') == obj and read(tmp/'unit.so') == elf, 'changed_output')
        result = dict(source_sha256=digest(raw), subject=subject, assembler_sha256=self.pin,
                      linker_sha256=self.ld_pin, linker=self.version, linker_flags=FLAGS if self.linker=='gnu' else [],
                      text_bytes=binding['public_wrapper_range'][1], object_bytes=len(obj), elf_bytes=len(elf),
                      proof_profile=proof['profile'], semantic_queries=[
                          dict(name=r['name'], result=r['result'], sha256=r['query_sha256']) for r in rows])
        if include_object:
            result['object_base64'] = b64encode(obj).decode('ascii')
        return result

    def dispatch(self, name, args):
        if name == 'hia_asm_guide':
            check(not args, 'unexpected_fields')
            result = guide()
            result['assembler_sha256'] = self.pin
            if self.linker=='hia':
                result['linker'] = dict(name=self.version,sha256=self.ld_pin,source_sha256=LINK_SOURCE,
                    max_text_bytes=4096,imports=False,relocations=False,exports=1)
            if self.folds:
                result['example_fold'] = dict(result['example_build'], plan='a+b', max_text_bytes=16)
                result['fold_rule'] = ('Use positional inputs a through f in SysV order, exactly once each. '
                                       'Join with + or -. The plan must implement the supplied source for all inputs.')
            return result
        check(args.get('target') == TARGET, 'target')
        if name == 'hia_asm_fold' and self.folds:
            from fold import propose
            return propose(self, args)
        if name == 'hia_asm_build':
            check(set(args) == {'target', 'source', 'source_sha256'}, 'build_shape')
            check(digest(args['source'].encode()) == args['source_sha256'], 'stale_source')
            return dict(status='verified', artifact=self.build(admit(args['source'], 'source'), True))
        check(name == 'hia_asm_compare', 'unknown_tool')
        check(set(args) == {'target', 'original', 'original_sha256', 'candidate', 'max_text_bytes'}, 'compare_shape')
        check(digest(args['original'].encode()) == args['original_sha256'], 'stale_source')
        limit = args['max_text_bytes']
        check(type(limit) is int and 1 <= limit <= 65536, 'budget')
        before = admit(args['original'], 'original')
        after = admit(args['candidate'], 'candidate')
        check(before[2] == after[2], 'changed_profile')
        edit = verify_optimization(before[1], after[1])
        check(edit['status'] == 'verified' and edit['base_sha256'] == before[1].sha256 and
              edit['candidate_sha256'] == after[1].sha256, 'unproved_change',
              verdict=edit['status'], detail=edit['reason'][:320])
        original, candidate = self.build(before), self.build(after)
        delta = candidate['text_bytes'] - original['text_bytes']
        decision = ('candidate' if delta < 0 and candidate['text_bytes'] <= limit else
                    'retain' if original['text_bytes'] <= limit else 'neither_fits')
        return dict(status='verified', original=original, candidate=candidate, text_byte_delta=delta,
                    core_queries=[r['smt2_sha256'] for r in edit['obligations']],
                    metric='linked_text_bytes', max_text_bytes=limit, decision=decision)
