"""Read original derived images and two construction streams; execute nothing."""
from pathlib import Path
import hashlib
import io
import json
import struct
import sys
import tarfile
import time
import zipfile

sys.dont_write_bytecode = True
from decode_cold_receipts import source_manifest

ROOT = Path(__file__).resolve().parent
PREFIX = '/home/runner/work/_temp/hia-native-source-derivation/'
ROOT_NAMES = ('hia-seed-assembly','hia-seed-projector','hia-seed-backend','hia-seed-filter-pack',
              'hia-cold-qualification-driver','hia-independent-subprocess','hia-cold-process-owner')


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def short(raw):
    return {k:v for k,v in pin(raw).items() if k != 'git_blob'}


def elf(raw):
    assert len(raw) >= 64 and raw[:7] == b'\x7fELF\x02\x01\x01'
    assert struct.unpack_from('<H',raw,18)[0] == 62
    offset = struct.unpack_from('<Q',raw,32)[0]
    extent,count = struct.unpack_from('<HH',raw,54)
    assert extent == 56 and count <= 128 and offset+extent*count <= len(raw)
    headers = [list(struct.unpack_from('<II6Q',raw,offset+extent*i)) for i in range(count)]
    assert all(row[0] != 3 for row in headers)
    return {'complete_x86_64_elf_header':True,'no_PT_INTERP':True,'program_headers':headers,
            'scope':'Original adapter header predicates only; not an ISA semantic proof.'}


def main():
    start=time.monotonic_ns()
    inventory={r['path']:r for r in json.loads((ROOT/'evidence/all-raw-members.json').read_bytes())}
    checked={}
    with zipfile.ZipFile(ROOT/'evidence.zip') as evidence, zipfile.ZipFile(ROOT/'delivery.zip') as delivery:
        def read(name):
            raw=evidence.read(name)
            actual=pin(raw);expected=inventory[name]
            assert all(actual[k] == expected[k] for k in actual)
            checked[name]=actual
            return raw
        delivery_manifest=json.loads(delivery.read('delivery-manifest.json'))
        with tarfile.open(fileobj=io.BytesIO(delivery.read('delivery.tar')),mode='r:') as tar:
            products={m.name:tar.extractfile(m).read() for m in tar.getmembers()}
        assert len(products)==13
        for name,raw in products.items():
            assert pin(raw)=={k:delivery_manifest['files'][name][k] for k in ('bytes','sha256','git_blob')}
        frontend_prefix='native/frontend/linux-x86_64/'
        bootstrap_prefix='native/bootstrap/linux-x86_64/'
        front_raw=products[frontend_prefix+'manifest.json'];front=json.loads(front_raw)
        boot_raw=products[bootstrap_prefix+'manifest.json'];boot=json.loads(boot_raw)
        assert short(boot_raw)==front['bootstrap']['manifest']
        assert front['target']=='linux-x86_64' and boot['target']=='linux-x86_64'
        assert front['whole_cold_qualified'] is False and front['whole_native_distribution_qualified'] is False
        names=(*ROOT_NAMES,'hia-cold-build');front_names=('hia-native-distribution','hia-subprocess-wheel')
        assert set(front['bootstrap']['executables'])==set(boot['executables'])==set(names)
        assert set(front['executables'])==set(front_names)
        binaries={};headers={}
        for name in (*names,*front_names):
            path=(bootstrap_prefix if name in names else frontend_prefix)+'bin/'+name
            raw=products[path]
            declared=(front['bootstrap']['executables'] if name in names else front['executables'])[name]
            assert short(raw)=={k:declared[k] for k in ('bytes','sha256')}
            if name in names:
                assert boot['executables'][name]['path']=='bin/'+name
                assert short(raw)=={k:boot['executables'][name][k] for k in ('bytes','sha256')}
            else:
                assert declared['path']=='bin/'+name and declared['mode']==0o500
            binaries[name]=raw;headers[name]=elf(raw)
        binding=front['entry_binding'];order=[*names,'hia-subprocess-wheel']
        digests=[hashlib.sha256(binaries[name]).hexdigest() for name in order]
        assert binding['order']==order and binding['sha256']==digests
        offset=binding['table_offset'];entry=binaries['hia-native-distribution']
        assert 176<=offset<=len(entry)-288
        assert entry[offset:offset+288]==b''.join(bytes.fromhex(value) for value in digests)
        assert offset==832
        for key in ('native_policy','native_sha','subprocess_policy'):
            assert 0<front[key]['bytes']<=1048576
        policy_bytes=front['native_policy']['bytes'];sha_bytes=front['native_sha']['bytes']
        assert offset+288<=len(entry)-policy_bytes-sha_bytes
        assert short(entry[-sha_bytes:])==front['native_sha']
        assert short(entry[-sha_bytes-policy_bytes:-sha_bytes])==front['native_policy']
        assert short(binaries['hia-subprocess-wheel'][-front['subprocess_policy']['bytes']:])==front['subprocess_policy']
        raw_sources=products[frontend_prefix+'sources.hiasxm']
        assert front['source_manifest']['path']=='sources.hiasxm'
        assert short(raw_sources)=={k:front['source_manifest'][k] for k in ('bytes','sha256')}
        sources=source_manifest(raw_sources)
        assert sources==front['native_sources'] and len(sources)==14
        original_sources=source_manifest(read('source-input/source-manifest.hiasxm'))
        assert all(original_sources[name]==value for name,value in sources.items())
        qualification=json.loads(read('frontend/qualification.json'))
        assert qualification['passed'] and qualification['independent_rebuilds']==2
        assert qualification['complete_product_bytes_equal'] and len(qualification['iterations'])==2
        iterations=[]
        for number,row in enumerate(qualification['iterations'],1):
            root=f'frontend/construction-{number}'
            report_raw=read(root+'/report.json')
            assert short(report_raw)=={k:row[k] for k in ('bytes','sha256')}
            assert short(report_raw)==front['construction']['receipts'][number-1]
            report=json.loads(report_raw)
            assert report['passed'] and report['bootstrap_root_count']==7
            assert report['target_or_successor_compiler_used_for_compilation'] is False
            assert report['native_distribution_execution_claimed'] is False
            assert report['source_inputs_preserved'] and report['native_packer_and_binder_executed']
            assert report['sources']==sources
            assert len(report['invocations'])==row['invocations']==55
            stream_count=0
            for index,call in enumerate(report['invocations']):
                assert call['returncode']==0
                for stream,key in (('stdin','input'),('stdout','stdout'),('stderr','stderr')):
                    raw=read(f"{root}/calls/{index:03d}-{call['label']}.{stream}.bin")
                    assert short(raw)==call[key]
                    stream_count+=1
                executable=call['executable'].removeprefix(PREFIX)
                assert executable!=call['executable']
                assert short(read(executable))==call['executable_pin']
            assert set(report['products'])==set(front_names)
            for name,record in report['products'].items():
                member=record['path'].removeprefix(PREFIX)
                raw=read(member)
                assert short(raw)=={k:record[k] for k in ('bytes','sha256')}==row['products'][name]
                assert raw==binaries[name]
            iterations.append({'number':number,'report':pin(report_raw),'original_calls':55,
                               'complete_original_stdin_stdout_stderr_streams':stream_count,
                               'both_complete_products_equal_final_delivery':True})
        result={'schema':'hepta.f26.original-derived-frontend-full-byte-binding-read.v1','passed':True,
                'source_commit':'3e09c2e943706e049a8bfdc65a85aaa705ce9e6b',
                'original_derivation_run':47348539893,'original_derivation_job':145094542134,
                'complete_original_data_custody':'76354535bdb109390a128d0aad1169163092396d',
                'entry_table_offset':offset,'complete_nine_companion_binding':binding,
                'three_complete_embedded_native_policy_images':{key:front[key] for key in ('native_policy','native_sha','subprocess_policy')},
                'fourteen_frontend_sources_equal_original_1897_input_manifest':True,
                'ten_original_native_elf_headers':headers,'independent_constructions':iterations,
                'all_110_original_calls_and_330_complete_streams_bound':True,
                'complete_final_thirteen_delivery_pins':{name:pin(raw) for name,raw in products.items()},
                'complete_additional_original_byte_reads':checked,
                'native_artifacts_executed_by_reader':False,'whole_cold_qualified':False,
                'whole_native_delivery_qualified':False,'ISA_semantic_proof_claimed':False,
                'later_public_cold_requires_clean_committed_delivery_manifest':True,
                'elapsed_ns':time.monotonic_ns()-start}
        (ROOT/'frontend-full-byte-binding-report.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
        print(json.dumps({'passed':True,'calls':110,'streams':330,'images':10,
                          'entry_table_offset':offset,'complete_reads':len(checked),'elapsed_ns':result['elapsed_ns']}))


if __name__=='__main__':
    main()
