"""Emit five matched HIA pairs, independently prove both routes and retain exact files."""
from base64 import b64encode
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from examples.hia_assembler.prove import (PIN, FLAGS, read, digest, require, _explicit_selection,
                                          _inspect_executable, _sealed_executable, _run)
from experiments.hia_assembler_android.multi_u8 import source
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_elf import write_elf_object
from hepta.hia_safe_core import (validate_safe_core_artifact, ARTIFACT_OBLIGATIONS,
                                 LEAF_ACCUMULATOR_POLICY, LEAF_ACCUMULATOR_ARTIFACT_PROFILE,
                                 LEAF_LAYOUT, SELFHOST_MULTI_U8_LAYOUT, SafeCoreRejected)

FUSED = '9a30762e5d68da1394f36a8168df5eccfe21c99413d971ea38b131bc6d918e59'
EMITTER = '5d6888d2cfdd2bd6174dcb4a4d650e7b7d04ea1a50f5f6b27abe5474a6377e1e'
PLANS = ('a+b', 'a+b-c', 'a+b-c+d', 'a+b-c+d-e', 'a+b-c+d-e+f')
POLICY = dict(artifact_layout=LEAF_LAYOUT, scalar_instruction_profile=LEAF_ACCUMULATOR_POLICY)


def invoke(executable, data, work):
    _inspect_executable(executable)
    fd, _ = _sealed_executable(executable)
    try:
        output, obs = _run(fd, data, 30, work)
    finally:
        os.close(fd)
    require(obs['leader_reaped'] and obs['stdin_sha256'] == digest(data)
            and obs['stdout_sha256'] == digest(output), 'native assembly capture')
    return output


def object_for(text):
    symbols = [{'name':'combine', 'offset':0, 'size':len(text), 'global':True}]
    return write_elf_object(text, symbols, [])


def link(directory, stem, linker, obj):
    (directory/(stem+'.o')).write_bytes(obj)
    subprocess.run([linker, *FLAGS, stem+'.o', '-o', stem+'.so'], cwd=directory,
                   stdin=subprocess.DEVNULL, timeout=15, env={'PATH':'', 'LC_ALL':'C'}, check=True)
    return read(directory/(stem+'.so'))


def verify(core, work, stem, obj, elf, n, options):
    out = work/(stem+'.queries')
    v = validate_safe_core_artifact(core, obj, elf, query_directory=out, **options)
    rows = v['obligations']
    require(v['complete'] and v['ok'] and not v['checker']['producer_reemission_used'] and
            tuple((r['name'],r['result']) for r in rows) == ARTIFACT_OBLIGATIONS and
            all(digest((out/r['query_file']).read_bytes()) == r['query_sha256'] for r in rows)
            and v['subject']['u8_argument_count'] == n and v['subject']['core_sha256'] == core.sha256
            and v['subject']['object_sha256'] == digest(obj) and v['subject']['final_image_sha256'] == digest(elf),
            'incomplete or unrelated proof')
    if options == POLICY:
        require(v['profile'] == LEAF_ACCUMULATOR_ARTIFACT_PROFILE and
                v['claims']['no_explicit_stack_or_caller_memory_access'] and
                v['claims']['no_calls_imports_or_relocations'] and v['model_counts']['decoded_instructions'] == n+2,
                'wrong instruction policy')
    return dict(subject=v['subject'], profile=v['profile'], model=v['model_counts'],
                queries=[r['query_sha256'] for r in rows], checker=v['checker']['source_identity']['hia_safe_core.py'])


def build(classic, fused, work):
    _explicit_selection()
    seeds = read(classic), read(fused)
    require([digest(b) for b in seeds] == [PIN, FUSED], 'compiler selection')
    require(not work.is_relative_to(ROOT), 'external directory required')
    work.mkdir(mode=0o700, exist_ok=False)
    ld = Path(shutil.which('ld') or '').resolve(strict=True)
    ld_pin = digest(ld.read_bytes())
    raw = read(HERE/'emit.hepta')
    verified = assemble_program(raw)
    encoder, other = [invoke(seed, raw, work) for seed in seeds]
    require(encoder == other and digest(encoder) == EMITTER, 'encoder disagreement')
    rejected = []
    path = work/'emit'
    path.write_bytes(encoder)
    path.chmod(0o500)
    for bad in (b'a', b'a+', b'a+a', b'b+a', b'a+c', b'a+b+c+d+e+f+g', b'a*b', b'a+b-c+d+x', b'a+b\n'):
        child = subprocess.run([path], input=bad, cwd=work, capture_output=True, timeout=5, env={'PATH':''})
        require(child.returncode == 2 and not child.stdout and not child.stderr, 'bad plan accepted')
        rejected.append(bad.decode())
    rows, files = [], {}
    for n, plan in enumerate(PLANS, start=2):
        wire = source(n)
        core = assemble_program(wire)
        baseline, reference = [invoke(seed, wire, work) for seed in seeds]
        require(baseline == reference, 'baseline disagreement')
        text = invoke(encoder, plan.encode(), work)
        optimized = object_for(text)
        row = dict(arity=n, source_sha256=digest(wire), plan=plan)
        (work/f'core{n}.json').write_bytes(core.canonical_bytes)
        for label, obj, opts in [('ordinary', baseline, dict(artifact_layout=SELFHOST_MULTI_U8_LAYOUT)),
                                  ('fold', optimized, POLICY)]:
            stem = label+str(n)
            elf = link(work, stem, ld, obj)
            row[label] = verify(core, work, stem, obj, elf, n, opts)
            # Read the real .text length, not section padding or the entire file.
            from hepta.hia_safe_core_elf import _ELF
            section = _ELF(elf, 3).section('.text', 1)
            row[label]['text_bytes'] = section['size']
            files[stem+'.so'] = b64encode(elf).decode()
        try:
            validate_safe_core_artifact(core, optimized, elf, artifact_layout=LEAF_LAYOUT)
        except SafeCoreRejected as exc:
            require('one pure u8' in str(exc), 'unrelated profile failure')
        else:
            raise ValueError('implicit leaf policy widened')
        wrong = plan.replace('+', '-', 1)
        bad = object_for(invoke(encoder, wrong.encode(), work))
        different = link(work, f'control{n}', ld, bad)
        try:
            validate_safe_core_artifact(core, bad, different, **POLICY)
        except SafeCoreRejected as exc:
            require(exc.validation and exc.validation['status'] == 'refuted' and
                    (2*exc.counterexample['abi_words'][1]) & 255, 'no concrete counterexample')
            row['wrong_plan_refuted'] = True
        else:
            raise ValueError('non-equivalent fold accepted')
        rows.append(row)
    require(digest(ld.read_bytes()) == ld_pin and seeds == (read(classic),read(fused)) and
            read(HERE/'emit.hepta') == raw, 'changed input')
    result = dict(schema='hia.experimental.multi-leaf-build.v1', assembler=PIN, fused=FUSED,
                  source=digest(raw), core=verified.sha256, encoder=EMITTER, linker=ld_pin,
                  driver=digest(Path(__file__).read_bytes()), rows=rows, refused_plans=rejected,
                  generated_leaf_executed=False, elf_container='host reference', production_adopted=False)
    (work/'images.json').write_text(json.dumps(files, sort_keys=True))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    build(*(Path(p).resolve() for p in sys.argv[1:]))
