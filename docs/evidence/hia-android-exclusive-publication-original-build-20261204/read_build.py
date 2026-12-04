#!/usr/bin/env python3
"""Complete data-only readback of one normally built v3 Android APK."""
from pathlib import Path
from hashlib import sha1, sha256
import io
import json
import stat
import struct
import zipfile

ROOT = Path(__file__).resolve().parent
SOURCE = Path('/tmp/hia-android-listener-publication-v3-b1359-v1/source')
def need(ok, why):
    if not ok: raise ValueError(why)
def pin(raw): return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
def git(raw): return sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def canonical(value): return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()
def unzip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=z.infolist();need(len(rows)==len({r.filename for r in rows}), 'unique complete ZIP names')
        result={}
        for row in rows:
            need(not row.is_dir() and not row.filename.startswith('/') and '..' not in row.filename.split('/'), 'ordinary relative member')
            data=z.read(row);need(len(data)==row.file_size,'full member size/CRC');result[row.filename]=data
        return result
def manifest_attributes(raw):
    """Decode actual compiled XML string pool and start-element attribute values."""
    need(struct.unpack_from('<HHI',raw)==(3,8,len(raw)), 'complete compiled Android XML')
    strings=None;elements=[];at=8
    while at<len(raw):
        kind,header,size=struct.unpack_from('<HHI',raw,at)
        need(8<=header<=size and at+size<=len(raw),'bounded XML chunk')
        if kind==1:
            count,styles,flags,start,_=struct.unpack_from('<5I',raw,at+8)
            need(styles==0 and header>=28 and header+4*count<=size,'bounded original string pool')
            strings=[]
            for i in range(count):
                p=at+start+struct.unpack_from('<I',raw,at+header+4*i)[0]
                def length8(pos):
                    n=raw[pos];return (((n&127)<<8)|raw[pos+1],pos+2) if n&128 else (n,pos+1)
                if flags&256:
                    _,p=length8(p);n,p=length8(p);need(raw[p+n]==0,'UTF8 string terminator');s=raw[p:p+n].decode()
                else:
                    n=struct.unpack_from('<H',raw,p)[0];p+=2
                    if n&32768:n=((n&32767)<<16)|struct.unpack_from('<H',raw,p)[0];p+=2
                    need(raw[p+2*n:p+2*n+2]==b'\0\0','UTF16 string terminator');s=raw[p:p+2*n].decode('utf-16le')
                strings.append(s)
        elif kind==0x102:
            need(strings is not None and header==16,'start element after complete pool')
            _,name,attribute_start,attribute_size,attribute_count,_,_,_=struct.unpack_from('<II6H',raw,at+16)
            need(attribute_size==20 and 16+attribute_start+attribute_count*20<=size,'complete compiled attribute rows')
            attrs={}
            for i in range(attribute_count):
                p=at+16+attribute_start+i*20
                _,n,text,typed_size,res0,typ,value=struct.unpack_from('<IIIHBBI',raw,p)
                need(typed_size==8 and res0==0 and strings[n] not in attrs,'one exact typed attribute')
                attrs[strings[n]]={'type':typ,'value':strings[value] if typ==3 else value,
                                  'raw':None if text==0xffffffff else strings[text]}
            elements.append({'element':strings[name],'attributes':attrs})
        at+=size
    need(at==len(raw),'compiled XML full EOF')
    return elements

raw=(ROOT/'original-build-de3c.zip').read_bytes()
need(pin(raw)=={'bytes':550983,'sha256':'b0ed7cfa6361a1fda60c0519fe96aed5380c167e81deb0bdc1fc6807fa21bad4'},'exact whole original archive')
need(git(raw)=='e0ddf2e4d5573004364941b7e1947628bc38694a','original Git bytes')
members=unzip(raw);need(len(members)==110,'all 110 complete archive members')
inventory=json.loads(members['COLLECTION-MANIFEST.json'])
need(canonical(inventory)==members['COLLECTION-MANIFEST.json'] and len(inventory['files'])==109 and
     set(inventory['files'])==set(members)-{'COLLECTION-MANIFEST.json'},'closed actual original inventory')
need(sum(r['bytes'] for r in inventory['files'].values())==inventory['total_bytes']==1509787,'full original byte denominator')
for name,row in inventory['files'].items():
    need(pin(members[name])=={k:row[k] for k in ('bytes','sha256')} and git(members[name])==row['git_blob'],'every whole member pin')
    need(row['physical']['st_size']==len(members[name]) and row['physical']['st_nlink']==1 and
         stat.S_IMODE(row['physical']['st_mode'])==row['mode'],'original complete physical tuple')
report=json.loads(members['build-v1/REPORT.json'])
need(pin(members['build-v1/REPORT.json'])=={'bytes':206126,'sha256':'ce124fcac9a9c8014492b283b298cc41313d944d7eabc6a314746ae700d9d49a'},'original complete report')
need(report['schema']=='hepta.hia.android-listener-publication-apk-build.v3' and report['status']=='PASS_BUILD','actual build outcome')
for key in ('passed','built','debug_signed','sources_unchanged','tools_unchanged','complete_original_native_bytes_equal',
            'original_certificate_equal','original_key_unchanged','original_nine_recovery_only'):
    need(report[key] is True,'explicit complete build field '+key)
need(all(value is False for value in report['claims'].values()) and report['historical_authority_source_is_current'] is False,'no inherited device or authority claim')
labels=('preprocess-observer','compile-observer','preprocess-runtime','compile-runtime','link','readelf',
        'javac','d8','aapt2','zipalign','verify-original-apk','apksigner','verify-apk')
need(len(report['commands'])==13,'13 original commands')
commands=[]
for i,label in enumerate(labels):
    prefix='build-v1/commands/'+str(i).zfill(3)+'-'+label+'/'
    row=json.loads(members[prefix+'RESULT.json']);intent=json.loads(members[prefix+'INTENT.json'])
    need(row==report['commands'][i] and {k:row[k] for k in intent}==intent,'complete original command/intent relation')
    need(type(row['seconds']) is int and row['seconds']==120 and type(row['cleanup_seconds']) is int and row['cleanup_seconds']==3,'original bounds')
    need(type(row['returncode']) is int and row['returncode']==0 and row['terminal_echild'] is True and
         row['timed_out'] is False and row['cleanup_error'] is None,'original exit and ECHILD')
    need(type(row['elapsed_ns']) is int and 0<row['elapsed_ns']==row['ended_ns']-row['started_ns']<=120000000000,'original bounded actual interval')
    for stream in ('stdout','stderr'):need(pin(members[prefix+stream])==row[stream],'whole original output')
    commands.append({'label':label,'original_result':pin(members[prefix+'RESULT.json']),
                     'elapsed_ns':row['elapsed_ns'],'returncode':0,'terminal_echild':True,
                     'stdout':row['stdout'],'stderr':row['stderr']})
manifest_path='examples/hia_android_aarch64/listener_v3/APP_SOURCE_PINS.json'
manifest=json.loads(members['source/'+manifest_path])
need(manifest==report['source_manifest'] and len(manifest['files'])==13,'complete source selection')
need(pin(members['source/'+manifest_path])=={'bytes':3030,'sha256':'d82b0109ea3849c1b5f9499932761250237f1073b7e7b7dcecf4c9d4c86cd2e3'},'source manifest frozen')
for name,row in manifest['files'].items():
    data=members['source/'+name]
    need(pin(data)=={k:row[k] for k in ('bytes','sha256')} and git(data)==row['git_blob'] and row['mode']==420,'all selected Git source bytes')
    need(report['source']['files'][name]==inventory['files']['source/'+name],'actual source physical binding')
    need((SOURCE/name).read_bytes()==data,'published local whole source')
for name,row in report['generated'].items():need(pin(members['build-v1/'+name])==row,'all generated source/objects')
need(members['build-v1/MainActivity.java']==(SOURCE/'docs/evidence/hia-android-listener-exclusive-publication-20261204/GENERATED-MainActivity.java').read_bytes(),'actual generated Java equals frozen complete inverse result')
elf=members['build-v1/libhia_sha_v9.so']
need(pin(elf)=={'bytes':67992,'sha256':'275155d92514bdae86ed41ece696eeb713929b246d224e1517db403c4bf0c6a0'},'complete unchanged original ELF')
need(elf[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',elf,18)[0]==183,'actual ARM64 ELF')
image=report['image'];payload=elf[image['payload_file_offset']:image['payload_file_offset']+image['payload_bytes']]
need(pin(payload)=={'bytes':40472,'sha256':'697a9eb3e8d951e817b2bdb44bb4e8e2676fdf2df2da70c573ca7286928f8fe2'},'complete original HIA code payload')
apk=members['build-v1/hia-android-listener-recovery-v3.apk'];apk_members=unzip(apk)
need(pin(apk)=={'bytes':66240,'sha256':'8c53a3c28b7f53a428a01198286b8fc0f1085360ae0fa3a0f10d337558c30411'},'full new signed APK')
need({n:pin(b) for n,b in apk_members.items()}==report['apk_members'],'whole APK entries and CRC')
need(apk_members['lib/arm64-v8a/libhia_sha_v9.so']==elf,'complete packaged native code')
for name in ('android-manifest.json','listener-observer.json','recovery-inventory.json'):
    need(apk_members['assets/'+name]==members['build-v1/assets/'+name],'full packaged asset')
authority=apk_members['assets/android-manifest.json'];observer=json.loads(apk_members['assets/listener-observer.json'])
need(pin(authority)=={'bytes':13463,'sha256':'aa6678811737a97b7681e4ad8c1bd76a816e43391d16e2b0bed5a0adbd1289cc'},'historical authority unchanged')
need(observer['schema']=='hepta.hia.android-listener-observer.v3' and observer['android_version_code']==3 and
     observer['record_publication_profile']=='exclusive-framed-sync-readback-v3' and
     observer['native_reexecution_enabled'] is False and observer['original_sequence_24']=='UNKNOWN' and
     observer['partial_record_retry_permitted'] is False and observer['full_frame_is_durability_receipt'] is False and
     observer['separate_same_inode_sync_readback_required'] is True,'explicit v3 observation scope')
need(observer['current_source_manifest_sha256']==sha256(members['source/'+manifest_path]).hexdigest() and
     observer['current_main_activity']==pin(members['build-v1/MainActivity.java']) and
     observer['current_listener_state']==pin(members['build-v1/HiaListenerState.java']) and
     observer['current_publication_source']==pin(members['build-v1/HiaListenerPublication.java']),'current complete Java source identity')
xml=manifest_attributes(apk_members['AndroidManifest.xml'])
attributes=[r['attributes'] for r in xml if r['element']=='manifest'];need(len(attributes)==1,'one compiled package declaration')
need(attributes[0]['versionCode']['type']==16 and attributes[0]['versionCode']['value']==3 and
     attributes[0]['package']['value']=='org.hepta.directarm64.v9','actual compiled APK version and package')
applications=[r['attributes'] for r in xml if r['element']=='application'];need(len(applications)==1 and
     applications[0]['extractNativeLibs']['type']==18 and applications[0]['extractNativeLibs']['value']==0xffffffff,'actual native extraction declaration')
certificate='2a11172073c86d820df94b00c87fe0b2795471082acc5b100b5ea14e60fe801c'
for index,label in ((10,'verify-original-apk'),(12,'verify-apk')):
    output=members['build-v1/commands/'+str(index).zfill(3)+'-'+label+'/stdout'].decode()
    need(output.startswith('Verifies\n') and output.count('Signer #1 certificate SHA-256 digest: '+certificate)==1 and
         'Number of signers: 1\n' in output and 'Verified using v2 scheme (APK Signature Scheme v2): true\n' in output and
         'Verified using v3 scheme (APK Signature Scheme v3): true\n' in output,'actual old/new full signature verification')
need(report['signature']['certificate_sha256']==certificate and report['signature']['new_key_created'] is False,'same original signer')
result={'schema':'hepta.hia.android-exclusive-publication-original-build-readback.v1','passed_readback':True,
        'source':'de3cfa8693fafba5dc14f3d48ff0e49f20b28c9f','tree':'5c3ba6e9dd94e6c9d5e44392f1ca2e748b8bb47e',
        'original_job_id':'1a243567137-e37d-bf36','original_archive':{**pin(raw),'git_blob':git(raw)},
        'original_files':109,'original_bytes':1509787,'all_110_zip_members_complete':True,
        'report':pin(members['build-v1/REPORT.json']),'commands':commands,
        'sum_original_command_elapsed_ns':sum(r['elapsed_ns'] for r in commands),'sum_elapsed_is_whole_build_wall':False,
        'apk':{**pin(apk),'git_blob':git(apk)},'elf':pin(elf),'hia_payload':pin(payload),
        'original_certificate':certificate,'authority':pin(authority),'observer':pin(apk_members['assets/listener-observer.json']),
        'actual_compiled_version':3,'actual_package':'org.hepta.directarm64.v9','original_48_command_failure_retained':True,
        'reader_native_or_compiler_calls':0,'device_installed':False,'device_executed':False,'lan_qualified':False,'old_sequence_24':'UNKNOWN'}
(ROOT/'READBACK.json').write_bytes(json.dumps(result,sort_keys=True,indent=2).encode()+b'\n')
for name,b in [('BUILD-REPORT.json',members['build-v1/REPORT.json']),('hia-android-listener-recovery-v3.apk',apk),
               ('listener-observer.json',apk_members['assets/listener-observer.json']),('libhia_sha_v9.so',elf)]:
    (ROOT/name).write_bytes(b)
print(json.dumps({'passed_readback':True,'files':109,'commands':13,'apk':pin(apk),'actual_version':3,
                  'readback':pin((ROOT/'READBACK.json').read_bytes()),'device_qualified':False},sort_keys=True))
