"""Install and test only a fresh, pinned HIA lifecycle audit package."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import time
import traceback
import xml.etree.ElementTree as ET
import zipfile

PACKAGE = 'org.trillionnium.hia.audit.cd368ef5a249'
COMPONENT = PACKAGE + '/org.trillionnium.hia.audit.LifecycleInstrumentation'
PROFILES = {
    'ai395': ('/usr/bin/adb', 'ZY22LS7WZT', 36, 'arm64-v8a'),
    'pocket4': ('/home/alex/.local/bin/adb', '10.177.0.2:5555', 37, 'x86_64'),
}
LIBRARIES = {
    'arm64-v8a': 'ddfd5dd8bd4ab6e4a53153d6cb9c5d1474bdfa9e12c53e2751b72402f9e962a8',
    'x86_64': 'c622b71eb42c186f3cfafe0e9f2d9496cde0e92e4032e31ac93cdffce2dac9c0',
}
START = time.monotonic()
DEADLINE = START + 900
rows = []
results = []
installed_attempted = False
accepted_hashes = set()
root = None
cleanup_deadline = None

def require(value, label):
    if not value:
        raise RuntimeError(label)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def save(name, value):
    raw = value if isinstance(value, bytes) else (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    path = root / name
    with path.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(0o600)
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha(raw)}

def run(label, arguments, limit=15, allowed=(0,), cleanup=False):
    remaining = DEADLINE - time.monotonic()
    require(cleanup or remaining > 0, 'Whole device test deadline')
    bound = min(limit, cleanup_deadline-time.monotonic() if cleanup else remaining)
    require(bound > 0, 'Cleanup or execution deadline')
    begin = time.monotonic()
    command_deadline = begin + bound
    process = None
    error = None
    reaped = False
    cleanup_errors = []
    selector = selectors.DefaultSelector()
    streams = {name:bytearray() for name in ('stdout','stderr')}
    seen = {name:0 for name in streams}
    eof = {name:False for name in streams}
    def pump(timeout, closing=False):
        for key,events in selector.select(timeout):
            name=key.data
            try: data=os.read(key.fileobj.fileno(),65536)
            except BlockingIOError: continue
            if not data:
                eof[name]=True;selector.unregister(key.fileobj);key.fileobj.close();continue
            seen[name]+=len(data)
            available=1048576-len(streams[name])
            if available>0: streams[name].extend(data[:available])
            if sum(seen.values())>1048576 and not closing:
                raise RuntimeError('ADB evidence stream bound exceeded')
    try:
        process = subprocess.Popen([adb, '-s', serial, *arguments], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        for name in streams:
            stream=getattr(process,name);os.set_blocking(stream.fileno(),False)
            selector.register(stream,selectors.EVENT_READ,name)
        while process.poll() is None or selector.get_map():
            require(time.monotonic()<command_deadline,'ADB local deadline')
            pump(min(0.05,max(0,command_deadline-time.monotonic())))
        require(time.monotonic()<command_deadline,'ADB child completed after its local deadline')
        process.wait(timeout=max(0.001,command_deadline-time.monotonic()));reaped=True
        require(time.monotonic()<command_deadline,'ADB wait completed after its local deadline')
    except BaseException as caught:
        error = {'type': type(caught).__name__, 'message': str(caught)}
    finally:
        if process is not None and (process.poll() is None or selector.get_map()):
            end=time.monotonic()+6
            for sig,until in ((signal.SIGTERM,end-3),(signal.SIGKILL,end)):
                try: os.killpg(process.pid,sig)
                except ProcessLookupError: pass
                except BaseException as caught: cleanup_errors.append(repr(caught))
                while time.monotonic()<until and (process.poll() is None or selector.get_map()):
                    try: pump(min(0.05,max(0,until-time.monotonic())),closing=True)
                    except BaseException as caught: cleanup_errors.append(repr(caught));break
                if process.poll() is not None and not selector.get_map(): break
            try: process.wait(timeout=max(0.001,end-time.monotonic()));reaped=True
            except BaseException as caught: cleanup_errors.append(repr(caught))
        if process is not None:
            for name in streams:
                stream=getattr(process,name)
                if stream is not None and not stream.closed: stream.close()
        selector.close()
        records={}
        for name in streams:
            records[name]={**save(label+'.'+name+'.raw',bytes(streams[name])),
                'seen':seen[name],'stored':len(streams[name]),'discarded':seen[name]-len(streams[name]),'eof':eof[name]}
        row = {'label':label,'argv':[adb,'-s',serial,*arguments],
            'returncode':None if process is None else process.returncode,'elapsed_seconds':time.monotonic()-begin,
            'effective_timeout_seconds':bound,'error':error,'child_reaped':reaped,'cleanup_errors':cleanup_errors,
            'stdout':records['stdout'],'stderr':records['stderr']}
        rows.append(row);save(label+'.COMMAND.json',row)
    print(json.dumps({'label':label,'returncode':row['returncode'],'stdout_bytes':seen['stdout'],
        'stderr_bytes':seen['stderr'],'error':error}),flush=True)
    require(error is None and row['returncode'] in allowed, 'ADB command failed: '+label)
    require(reaped and all(eof.values()) and not cleanup_errors and sum(seen.values())<=1048576
        and all(seen[k]==len(streams[k]) for k in streams), 'ADB capture or cleanup incomplete')
    require(time.monotonic() < command_deadline, 'ADB evidence completed after the local deadline: '+label)
    return bytes(streams['stdout']).decode('utf-8','strict'),bytes(streams['stderr']).decode('utf-8','strict'),row['returncode']

def package_path(label, cleanup=False):
    stdout, stderr, code = run(label, ['shell','pm','path',PACKAGE], allowed=(0,1), cleanup=cleanup)
    require(not stderr, 'Unexpected package lookup diagnostics')
    if not stdout:
        return None
    lines = stdout.splitlines()
    require(code == 0 and len(lines) == 1 and lines[0].startswith('package:'), 'Unexpected package splits')
    path = lines[0][8:]
    require(re.fullmatch(r'/data/app/[A-Za-z0-9_/=~.\-]+/base\.apk', path), 'Unexpected installed APK path')
    return path

def installed_identity(label, cleanup=False):
    path = package_path(label+'-path', cleanup)
    if path is None:
        return None
    stdout, stderr, code = run(label+'-sha', ['shell','sha256sum',path], cleanup=cleanup)
    fields = stdout.strip().split()
    require(not stderr and len(fields) == 2 and fields[1] == path, 'Incomplete installed APK identity')
    require(fields[0] in accepted_hashes, 'Installed package differs from both owned APKs; removal refused')
    return {'path': path, 'sha256': fields[0]}

def force_stop(label):
    run(label+'-stop', ['shell','am','force-stop',PACKAGE])
    stdout, stderr, code = run(label+'-pid', ['shell','pidof',PACKAGE], allowed=(0,1))
    require(not stdout.strip() and not stderr, 'Owned application process remained after force-stop')

def parse_observer_stdout(text):
    require(isinstance(text,str) and text.endswith('\n') and len(text)<16384, 'Original JNI stdout framing')
    lines=text.splitlines()
    require(2<=len(lines)<=65 and re.fullmatch(r'HIA_JNI_OK 12 65536 786432 [0-9a-f]+',lines[-1]), 'Unique final JNI completion line')
    mappings=[]
    for line in lines[:-1]:
        match=re.fullmatch(r'HIA_MAP ([r-][w-][x-][ps]) ([0-9a-f]{8,16})',line)
        require(match is not None,'Unexpected original JNI observer output')
        mappings.append({'permissions':match.group(1),'offset':int(match.group(2),16)})
    return mappings,lines[-1]

def validate_application(value, token, mode, previous, version):
    require(value['schema'] == 1 and value['run_id'] == token and value['mode'] == mode, 'Application result identity')
    require(value['package'] == PACKAGE and value['version_code'] == version, 'Application package/version identity')
    require(value['sdk'] == sdk and value['is_64_bit'] is True and value['page_size'] == 4096, 'Actual device profile')
    require(value['cleanup_complete'] is True and 0 <= value['elapsed_ms'] < 90000, 'Application deadline or cleanup')
    if mode == 'negative':
        control = value['negative_control']
        require(value['status'] == 'EXPECTED_REJECTION' and value['native_calls'] == 0 and value['events'] == [], 'Negative application control')
        require(control['status'] == 'EXPECTED_ARTIFACT_IDENTITY_REJECTION' and control['native_suite_invoked'] is False and control['native_calls'] == 0, 'Negative admission must precede JNI')
        require(control['abi'] == abi and control['library_sha256'] == LIBRARIES[abi], 'Negative native artifact pin')
        require(value['persisted_state_changed'] is False, 'Negative control changed persistent state')
        return
    require(value['status'] == 'PASS' and value['native_calls'] == 3145728, 'Positive JNI application result')
    require(value['previous_generation'] == previous and value['generation'] == previous+1 and value['persisted_state_changed'] is True, 'Persistent generation transition')
    require(value['original_observer_unchanged'] is True and value['primary_display_used'] is False and value['display_id'] > 0, 'Observer/display scope')
    require(value['embedding_permission_adoptions']==2 and value['embedding_permission_drops']==2
        and value['embedding_permission_scope']=='ACTIVITY_EMBEDDING during instrumentation launch only'
        and value['accessibility_subsystem_used'] is False, 'Instrumentation display permission scope and cleanup')
    suites = value['jni_suites']
    labels = ['initial_resumed','stopped_under_own_cover','resumed_after_cover','recreated_with_saved_state']
    require(len(suites) == 4 and [s['lifecycle_phase'] for s in suites] == labels, 'Lifecycle coverage')
    require([s['observed_activity_state'] for s in suites] == ['RESUME','STOP','RESUME','RESUME'], 'Observed lifecycle states')
    for suite in suites:
        require(suite['status'] == 'PASS' and suite['native_suite_invoked'] is True, 'JNI observer status')
        require((suite['functions'],suite['cases_per_function'],suite['native_calls']) == (12,65536,786432), 'Original JNI observer selection')
        require(suite['abi'] == abi and suite['library_sha256'] == LIBRARIES[abi] and suite['library_bytes'] == 49152, 'Executed native identity')
        observed_maps,completion=parse_observer_stdout(suite['original_observer_stdout'])
        maps = suite['mappings']
        require(observed_maps==maps,'Original observer and second mapping read differ')
        require(any(m['offset']==16384 and 'x' in m['permissions'] and 'w' not in m['permissions'] for m in maps), 'Native executable segment')
        require(any(m['offset']==32768 and 'w' not in m['permissions'] for m in maps), 'Native RELRO segment')
        require(all(not ('w' in m['permissions'] and 'x' in m['permissions']) for m in maps), 'Native W+X mapping')
    require(len({s['original_observer_stdout'] for s in suites}) == 1, 'JNI arithmetic result changed between lifecycle phases')
    first, final = suites[0]['activity_instance'], suites[-1]['activity_instance']
    require(first != final and all(s['activity_instance'] == first for s in suites[:3]), 'Activity recreation identity')
    events = value['events']
    require(0 < len(events) <= 100 and [e['sequence'] for e in events] == list(range(len(events))), 'Lifecycle event sequence')
    require(all(e['display'] == value['display_id'] and e['component'] in ('ProbeActivity','CoverActivity') for e in events), 'Owned component/display events')
    first_events = [e for e in events if e['component']=='ProbeActivity' and e['instance']==first]
    final_events = [e for e in events if e['component']=='ProbeActivity' and e['instance']==final]
    require(any(e['phase']=='SAVE' for e in first_events) and first_events[-1]['phase']=='DESTROY', 'Original activity saved and destroyed')
    require(final_events[0]['phase']=='CREATE' and final_events[0]['restored'] is True and final_events[-1]['phase']=='DESTROY', 'Recreated activity restored and destroyed')
    require(all(e['token']==token for e in first_events+final_events), 'Saved token continuity')

def read_persisted_from_app(label, token, version, application_pid):
    force_stop(label+'-snapshot')
    stdout, stderr, code = run(label+'-snapshot-instrument', ['shell','am','instrument','-w','-r',
        '-e','run_id',token,'-e','mode','read-persisted',COMPONENT], limit=30)
    marker = 'HIA_LIFECYCLE_PERSISTED '
    values = [line.split(marker,1)[1] for line in stdout.splitlines() if marker in line]
    require(not stderr and len(values)==1 and 'INSTRUMENTATION_CODE: -1' in stdout.splitlines(),
        'Read-only app snapshot was not completely acknowledged')
    value = json.loads(values[0])
    require(value['schema']==1 and value['status']=='READ_ONLY_SNAPSHOT' and value['run_id']==token
        and value['package']==PACKAGE and value['version_code']==version and value['read_only'] is True
        and value['native_calls']==0 and value['activities_started']==0 and value['pid']!=application_pid
        and 0 <= value['elapsed_ms'] < 90000, 'Fresh read-only app snapshot identity or scope')
    save(label+'.persisted-observation.json', value)
    def decode_file(item, limit, required):
        require(type(item) is dict and type(item['exists']) is bool, 'Private file existence framing')
        if not item['exists']:
            require(not required and set(item)=={'exists'}, 'Required private file is absent')
            return None
        raw = base64.b64decode(item['base64'], validate=True)
        require(len(raw)==item['bytes'] and len(raw)<=limit and sha(raw)==item['sha256']
            and item['uid']==value['uid'], 'Private file extent, identity or owner')
        return raw.decode('utf-8','strict')
    persisted = decode_file(value['result_file'], 65536, True)
    preferences = decode_file(value['preferences_file'], 16384, False)
    return persisted, preferences, value

def application_case_original(label, mode, previous, version):
    identity = installed_identity(label+'-before-identity')
    require(identity is not None and identity['sha256']==artifacts[version]['sha256'], 'Unexpected package before force-stop')
    force_stop(label+'-before')
    token = nonce+'_'+label
    stdout, stderr, code = run(label+'-instrument', ['shell','am','instrument','-w','-r',
        '-e','run_id',token,'-e','mode',mode,'-e','expected_previous',str(previous),COMPONENT], limit=150)
    marker = 'HIA_LIFECYCLE_RESULT '
    emitted = [line.split(marker,1)[1] for line in stdout.splitlines() if marker in line]
    require(len(emitted) == 1, 'Instrumentation did not emit one complete application result')
    value = json.loads(emitted[0])
    save(label+'.application.json', value)
    snapshot_preferences = None
    if host == 'pocket4':
        persisted, snapshot_preferences, observation = read_persisted_from_app(label, token, version, value['pid'])
        require(observation['uid']==value['uid'], 'Snapshot application UID differs')
        require(mode != 'negative' or snapshot_preferences is None, 'Negative control created persisted state')
        diagnostics = ''
    else:
        persisted, diagnostics, status = run(label+'-result-file', ['exec-out','run-as',PACKAGE,'cat','files/lifecycle-result.json'])
    require(not diagnostics and json.loads(persisted)==value, 'Instrumentation and app-private file differ')
    validate_application(value, token, mode, previous, version)
    require('INSTRUMENTATION_CODE: -1' in stdout.splitlines(), 'Instrumentation did not finish successfully')
    publication = re.findall(r'^INSTRUMENTATION_RESULT: publication_completed_elapsed_ms=([0-9]+)$',stdout,re.M)
    require(len(publication)==1 and value['elapsed_ms'] <= int(publication[0]) < 90000, 'Application report publication exceeded its original deadline')
    if mode == 'positive':
        if host == 'pocket4':
            require(snapshot_preferences is not None, 'Positive persisted preferences are absent')
            data, diagnostics = snapshot_preferences, ''
        else:
            data, diagnostics, status = run(label+'-preferences', ['exec-out','run-as',PACKAGE,'cat','shared_prefs/hia_lifecycle.xml'])
        require(not diagnostics, 'Persistent preferences diagnostics')
        state = ET.fromstring(data)
        require(state.tag=='map', 'Persistent preferences map')
        generation = [x for x in state if x.tag=='int' and x.attrib.get('name')=='generation']
        token_rows = [x for x in state if x.tag=='string' and x.attrib.get('name')=='run_id']
        require(len(generation)==1 and generation[0].attrib['value']==str(previous+1), 'On-disk generation')
        require(len(token_rows)==1 and token_rows[0].text==token, 'On-disk run id')
    identity = installed_identity(label+'-installed')
    require(identity is not None and identity['sha256']==artifacts[version]['sha256'], 'Installed APK changed during the test')
    results.append({'label':label,'mode':mode,'previous_generation':previous,'version':version,
        'application':value,'installed_identity':identity})


def failure_package_uid(label):
    stdout, stderr, code = run(label, ['shell','cmd','package','list','packages','-U',
        '--user','current',PACKAGE], limit=10)
    match = re.fullmatch(r'package:'+re.escape(PACKAGE)+r' uid:([0-9]+)\r?\n', stdout)
    require(not stderr and match is not None, 'Exact installed package UID observation')
    uid = int(match.group(1))
    require(10000 <= uid <= 2147483647, 'Unexpected installed application UID')
    return uid

def validate_failed_snapshot(application, observation, token, mode, version, uid):
    # Evidence validation only: the original host case always remains failed.
    require(type(application) is dict and type(observation) is dict, 'Failure snapshot objects')
    require(type(application.get('schema')) is int and application['schema'] == 1,
        'Failure snapshot schema')
    require(application.get('run_id') == token and application.get('package') == PACKAGE
        and application.get('mode') == mode, 'Failure snapshot exact case identity')
    require(type(application.get('version_code')) is int and application['version_code'] == version
        and type(application.get('sdk')) is int and application['sdk'] == sdk,
        'Failure snapshot version or SDK')
    require(type(uid) is int and type(application.get('uid')) is int and application['uid'] == uid
        and type(observation.get('uid')) is int and observation['uid'] == uid,
        'Failure snapshot independent package UID and private-file owner')
    require(type(application.get('pid')) is int and application['pid'] > 0
        and type(observation.get('pid')) is int and observation['pid'] > 0
        and application['pid'] != observation['pid'], 'Failure snapshot must use a fresh app process')
    require(type(observation.get('schema')) is int and observation['schema'] == 1
        and observation.get('status') == 'READ_ONLY_SNAPSHOT' and observation.get('run_id') == token
        and observation.get('package') == PACKAGE and type(observation.get('version_code')) is int
        and observation['version_code'] == version and observation.get('read_only') is True
        and type(observation.get('native_calls')) is int and observation['native_calls'] == 0
        and type(observation.get('activities_started')) is int and observation['activities_started'] == 0,
        'Failure snapshot read-only scope')
    require(application.get('status') in ('FAIL','PASS','EXPECTED_REJECTION'),
        'Unknown declared application status in failure evidence')
    item = observation.get('framework_failure_file')
    require(type(item) is dict and type(item.get('exists')) is bool, 'Secondary failure framing')
    secondary = None
    if item['exists']:
        raw = base64.b64decode(item['base64'], validate=True)
        require(type(item['bytes']) is int and 0 < len(raw) == item['bytes'] <= 65536
            and sha(raw) == item['sha256'] and type(item['uid']) is int and item['uid'] == uid,
            'Secondary failure private-file bytes or owner')
        secondary = json.loads(raw.decode('utf-8','strict'))
        require(type(secondary) is dict and type(secondary.get('schema')) is int
            and secondary['schema'] == 1 and secondary.get('status') == 'FRAMEWORK_FINISH_FAILED'
            and secondary.get('qualification_pass') is False and secondary.get('run_id') == token
            and secondary.get('package') == PACKAGE and type(secondary.get('version_code')) is int
            and secondary['version_code'] == version and type(secondary.get('uid')) is int
            and secondary['uid'] == uid and type(secondary.get('pid')) is int
            and secondary['pid'] == application['pid'] and type(secondary.get('finish_error')) is str,
            'Secondary framework failure identity')
    else:
        require(set(item) == {'exists'}, 'Absent secondary failure contains unexpected data')
    return {'identity_validated':True,'qualification_pass':False,
        'declared_application_status_only':application['status'],
        'original_case_remains_failed':True,'framework_failure':secondary}

def capture_failed_application(label, mode, version):
    require(time.monotonic() < DEADLINE, 'No execution time remains for failure custody')
    identity = installed_identity(label+'-failure-before-identity')
    require(identity is not None and identity['sha256'] == artifacts[version]['sha256'],
        'Failure custody refused for a different installed APK')
    uid = failure_package_uid(label+'-failure-before-uid')
    token = nonce+'_'+label
    require(re.fullmatch(r'[A-Za-z0-9_-]{8,80}',token) is not None, 'Exact failure nonce framing')
    # The existing read-only mode verifies lstat/fstat identity, owner, bounds and
    # SHA. It starts no Activity/JNI, calls no UiAutomation and stops only this
    # just-verified package. None here means the original PID is not yet known;
    # the validator below checks the two actual PIDs from the returned evidence.
    persisted, preferences, observation = read_persisted_from_app(
        label+'-failure', token, version, None)
    application = json.loads(persisted)
    validation = validate_failed_snapshot(application, observation, token, mode, version, uid)
    after = installed_identity(label+'-failure-after-identity')
    require(after == identity and failure_package_uid(label+'-failure-after-uid') == uid,
        'Installed package identity changed during failure read')
    evidence = save(label+'.failure-private-custody.json', {
        'schema':'hia.android.failed-case-private-custody.v1','case':label,'mode':mode,'version':version,
        'run_id':token,'qualification_pass':False,'original_case_remains_failed':True,
        'snapshot_validation':validation,'installed_before':identity,'installed_after':after,
        'application':application,'observation':observation,
        'result_file_sha256':sha(persisted.encode('utf-8')),
        'preferences_file_sha256':None if preferences is None else sha(preferences.encode('utf-8'))})
    require(time.monotonic() < DEADLINE, 'Failure custody completed after the original deadline')
    report.setdefault('failed_case_private_custody',[]).append(evidence)

def application_case(label, mode, previous, version):
    try:
        return application_case_original(label, mode, previous, version)
    except Exception as primary:
        primary_record = {'case':label,'type':type(primary).__name__,'message':str(primary),
            'traceback':traceback.format_exc(),'qualification_pass':False}
        report.setdefault('failed_case_primary_errors',[]).append(primary_record)
        try:
            save(label+'.host-primary-failure.json',primary_record)
            capture_failed_application(label,mode,version)
        except BaseException as custody_error:
            report.setdefault('failed_case_private_custody_errors',[]).append({
                'case':label,'type':type(custody_error).__name__,'message':str(custody_error),
                'traceback':traceback.format_exc(),'qualification_pass':False})
            if not isinstance(custody_error, Exception):
                raise
        # Retain the original exception even if diagnostic read/write failed.
        raise

def install(version, upgrade=False):
    label = 'install-v'+str(version)
    arguments = ['install','--no-streaming','-t']
    if upgrade:
        arguments.append('-r')
    arguments.append(str(artifacts[version]['path']))
    stdout, stderr, code = run(label, arguments, limit=90)
    require('Success' in stdout.splitlines(), 'APK installation was not acknowledged')
    identity = installed_identity(label+'-identity')
    require(identity is not None and identity['sha256']==artifacts[version]['sha256'], 'Installed APK does not match the signed input')

require(len(sys.argv)==2 and sys.argv[1] in PROFILES, 'Configured device profile required')
host = sys.argv[1]
adb, serial, sdk, abi = PROFILES[host]
packet_raw = sys.stdin.buffer.read(1048577)
require(0 < len(packet_raw) <= 1048576, 'Input packet bound')
packet = json.loads(packet_raw)
nonce = packet['nonce']
require(re.fullmatch(r'[a-z0-9]{16,32}', nonce), 'Fresh bounded nonce required')
require(packet['host']==host and packet['package']==PACKAGE, 'Input package/device binding')
root = Path.home()/('hia-audit-cd368e-android-lifecycle-'+host+'-'+nonce)
root.mkdir(mode=0o700, exist_ok=False)
require(stat.S_ISDIR(root.lstat().st_mode) and root.lstat().st_uid==os.getuid(), 'Owned host output directory')
artifacts = {}
for item in packet['apks']:
    version = item['version']
    require(version in (1,2) and version not in artifacts, 'Exact version pair required')
    data = base64.b64decode(item['base64'], validate=True)
    require(0 < len(data) <= 524288 and len(data)==item['bytes'] and sha(data)==item['sha256'], 'APK input byte identity')
    row = save('hia-lifecycle-v'+str(version)+'.apk', data)
    artifacts[version] = row
    accepted_hashes.add(row['sha256'])
require(set(artifacts)=={1,2} and len(accepted_hashes)==2, 'Distinct signed version pair required')
save('INPUT_IDENTITIES.json', {'packet_sha256':sha(packet_raw),'host':host,'serial':serial,'package':PACKAGE,
    'source_freeze':packet['source_freeze'],'build_result':packet['build_result'],'apks':artifacts,'nonce':nonce})
report = {'schema':1,'scope':'Finite 12-function HIA JNI profile in a Java observed Android application',
    'host':host,'serial':serial,'package':PACKAGE,'sdk_expected':sdk,'abi_expected':abi,
    'source_freeze':packet['source_freeze'],'started_unix_ns':str(time.time_ns()),
    'execution_budget_seconds':900,'cleanup_budget_seconds':60,'custody_budget_seconds':30,'status':'RUNNING'}
try:
    stdout, stderr, code = run('device-state', ['get-state'])
    require(stdout.strip()=='device' and not stderr, 'Device unavailable')
    stdout, stderr, code = run('device-sdk', ['shell','getprop','ro.build.version.sdk'])
    require(stdout.strip()==str(sdk) and not stderr, 'Device SDK differs from fresh discovery')
    stdout, stderr, code = run('device-abis', ['shell','getprop','ro.product.cpu.abilist64'])
    require(stdout.strip().split(',')[0]==abi and not stderr, 'Device preferred 64-bit ABI differs')
    stdout, stderr, code = run('device-pages', ['shell','getconf','PAGESIZE'])
    require(stdout.strip()=='4096' and not stderr, 'Device page size differs')
    stdout, stderr, code = run('device-secondary-feature', ['shell','cmd','package','has-feature','android.software.activities_on_secondary_displays'])
    require(stdout.strip()=='true' and not stderr, 'Secondary display feature absent')
    require(package_path('initial-package-absence') is None, 'Exact test package already exists; installation refused')
    report['initial_test_package_absent'] = True
    installed_attempted = True
    install(1)
    application_case('negative_v1','negative',0,1)
    application_case('fresh_v1','positive',0,1)
    application_case('relaunch_v1','positive',1,1)
    force_stop('before-upgrade')
    install(2, upgrade=True)
    application_case('upgrade_v2','positive',2,2)
    require(time.monotonic() < DEADLINE, 'Whole device execution deadline')
    report['status'] = 'PASS'
    report['positive_application_runs'] = 3
    report['negative_application_runs'] = 1
    report['native_calls'] = 9437184
except BaseException as error:
    report['status'] = 'FAIL'
    report['error'] = {'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
finally:
    report['execution_finished_elapsed_seconds'] = time.monotonic()-START
    cleanup_deadline = time.monotonic()+60
    try:
        if installed_attempted:
            identity = installed_identity('cleanup-owned-identity', cleanup=True)
            if identity is not None:
                run('cleanup-owned-stop',['shell','am','force-stop',PACKAGE],cleanup=True)
                stdout, stderr, code = run('cleanup-owned-uninstall',['uninstall',PACKAGE],limit=30,cleanup=True)
                require('Success' in stdout.splitlines(), 'Owned package removal was not acknowledged')
            require(package_path('cleanup-package-absence',cleanup=True) is None, 'Owned package remained after cleanup')
        require(time.monotonic() < cleanup_deadline, 'Cleanup completed after its original deadline')
        report['cleanup_complete'] = True
    except BaseException as error:
        report['status'] = 'FAIL'
        report['cleanup_complete'] = False
        report['cleanup_error'] = {'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
    report['commands'] = rows
    report['application_runs'] = results
    report['cleanup_finished_elapsed_seconds'] = time.monotonic()-START
    report['elapsed_seconds'] = time.monotonic()-START
    report['finished_unix_ns'] = str(time.time_ns())
    custody_deadline = min(START+990, time.monotonic()+30)
    result_ref = save('RESULT.json',report)
    files = []
    for path in sorted(root.iterdir()):
        require(time.monotonic() < custody_deadline, 'Evidence inventory deadline')
        require(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1, 'Unexpected evidence member')
        data = path.read_bytes()
        require(len(data)<=1048576,'Evidence member bound')
        files.append({'path':path.name,'bytes':len(data),'sha256':sha(data)})
    require(len(files)<=300 and sum(x['bytes'] for x in files)<=4194304,'Evidence archive bound')
    save('CAPTURE_MANIFEST.json',files)
    archive = root/'EVIDENCE.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as output:
        for row in files:
            require(time.monotonic() < custody_deadline, 'Evidence archive deadline')
            output.write(root/row['path'],row['path'])
        output.write(root/'CAPTURE_MANIFEST.json','CAPTURE_MANIFEST.json')
    archive.chmod(0o600)
    raw = archive.read_bytes()
    custody = {'status':report['status'],'result':result_ref,'archive':{'path':str(archive),'bytes':len(raw),'sha256':sha(raw)},
        'cleanup_complete':report['cleanup_complete'],'elapsed_seconds':time.monotonic()-START}
    require(time.monotonic() < custody_deadline, 'Evidence checksum completed after custody deadline')
    save('CUSTODY_RECEIPT.json',custody)
    require(time.monotonic() < custody_deadline, 'Evidence receipt completed after custody deadline')
    print(json.dumps(custody),flush=True)
    require(time.monotonic() < custody_deadline, 'Final observation completed after custody deadline')
sys.exit(0 if report['status']=='PASS' else 1)
