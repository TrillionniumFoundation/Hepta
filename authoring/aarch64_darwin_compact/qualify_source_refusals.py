"""Exercise current Mach-O source and executable drift before fixed-point execution."""
from __future__ import annotations
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def changed(raw):
    assert raw
    return raw[:-1] + bytes([raw[-1] ^ 1])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--archive-sha256',required=True)
    p.add_argument('--cross-sha256',required=True)
    p.add_argument('--source-head',required=True)
    p.add_argument('--source-tree',required=True)
    p.add_argument('--macho-native-root',type=Path,required=True)
    p.add_argument('--positive',type=Path,required=True)
    p.add_argument('--positive-sha256',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--qualifier',type=Path,required=True)
    a=p.parse_args()
    assert sha256(a.archive.read_bytes()).hexdigest()==a.archive_sha256
    positive_raw=a.positive.read_bytes()
    assert sha256(positive_raw).hexdigest()==a.positive_sha256
    positive=json.loads(positive_raw)
    assert positive['status']=='PASS' and positive['native_fixed_point_qualified'] is True
    assert positive['source_head']==a.source_head and positive['source_tree']==a.source_tree
    assert len(positive['rows'])==20 and len(positive['observer_refusals'])==7
    assert positive['whole_output_equal_bytes']==1<<20 and positive['whole_scratch_equal_bytes']==1<<20
    assert positive['current_source_cold_qualified'] is False and positive['whole_delivery_qualified'] is False
    out=a.output.resolve();out.mkdir()
    with tarfile.open(a.archive,'r:gz')as tar:
        members=tar.getmembers()
        assert len(members)==len({m.name for m in members})
        assert all(m.isfile() and Path(m.name).name==m.name for m in members)
        original={m.name:tar.extractfile(m).read() for m in members}
    cross=json.loads(original['CROSS.json'])
    assert sha256(original['CROSS.json']).hexdigest()==a.cross_sha256
    qualifier=a.qualifier
    assert pin(qualifier.read_bytes())==cross['native_qualifier']
    source_member=cross['current_macho_source_files']['examples/hia_bootstrap/darwin_macho_current.hepta']
    scenarios=[
        ('source-byte',source_member,'assert pin((inputs/filename).read_bytes())==expected,name'),
        ('linux-receipt','current-macho-linux-qualification.json','assert pin(linux_raw)==profile["linux_qualification"]'),
        ('native-receipt',None,'assert pin(native_report_raw)==profile["darwin_qualification"]'),
        ('native-executable',None,'assert old_report["executable"]==packer_pin and pin(packer.read_bytes())==packer_pin'),
    ]
    complete=cross['complete_compact_source_inputs']
    complete_guard='assert pin((inputs/filename).read_bytes())=={k:expected[k] for k in ("bytes","sha256")}'
    scenarios += [
        ('compact-compiler-source',complete['examples/hia_bootstrap/selfhost_aarch64_compact.hepta']['filename'],complete_guard),
        ('compact-compiler-observer','darwin_compact_compiler_observer.c','assert pin(observer.read_bytes())==cross["compiler_observer"]'),
        ('compact-complete-definition',complete['authoring/aarch64_darwin_compact/origin.json']['filename'],complete_guard),
    ]
    rows=[]
    for label,member,expected_guard in scenarios:
        case=out/label;case.mkdir();selected=a.macho_native_root
        if member is not None:
            altered=dict(original);altered[member]=changed(altered[member])
            archive=case/'altered.tar.gz'
            with tarfile.open(archive,'w:gz')as tar:
                for name,raw in sorted(altered.items()):
                    info=tarfile.TarInfo(name);info.mode=0o600;info.size=len(raw)
                    tar.addfile(info,io.BytesIO(raw))
        else:
            archive=a.archive
            selected=case/'component';selected.mkdir()
            report=(a.macho_native_root/'QUALIFICATION.json').read_bytes()
            (selected/'QUALIFICATION.json').write_bytes(changed(report) if label=='native-receipt' else report)
            if label=='native-executable':
                binary=(a.macho_native_root/'darwin-hia-observer').read_bytes()
                (selected/'darwin-hia-observer').write_bytes(changed(binary))
        dest=case/'attempt'
        argv=[sys.executable,'-B',str(qualifier),'--archive',str(archive),
              '--archive-sha256',sha256(archive.read_bytes()).hexdigest(),
              '--cross-sha256',a.cross_sha256,'--source-head',a.source_head,'--source-tree',a.source_tree,
              '--macho-native-root',str(selected),'--output',str(dest)]
        r=subprocess.run(argv,capture_output=True,timeout=20)
        (case/'stdout').write_bytes(r.stdout);(case/'stderr').write_bytes(r.stderr)
        assert r.returncode==1 and b'AssertionError' in r.stderr and expected_guard.encode() in r.stderr,label
        assert not (dest/'B1').exists() and not (dest/'B1-to-B2').exists(),label
        rows.append({'name':label,'returncode':r.returncode,'timeout_seconds':20,
            'original_cross_pin_unchanged':True,'expected_source_guard':expected_guard,
            'stdout':pin(r.stdout),'stderr':pin(r.stderr),'no_compiler_execution_started':True})
    assert sha256(a.archive.read_bytes()).hexdigest()==a.archive_sha256
    assert a.positive.read_bytes()==positive_raw
    result={'schema':'hepta.hia.current-darwin-compact-fixedpoint-source-refusals.v1','status':'PASS',
        'source_head':a.source_head,'source_tree':a.source_tree,'positive':pin(positive_raw),
        'qualifier':pin(qualifier.read_bytes()),'original_archive':pin(a.archive.read_bytes()),
        'controls':rows,'whole_delivery_qualified':False}
    report=out/'REFUSALS.json';report.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':'PASS','controls':len(rows),'report':pin(report.read_bytes())}))


if __name__=='__main__':
    main()
