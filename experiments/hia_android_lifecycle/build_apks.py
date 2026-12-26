#!/usr/bin/env python3
"""Build two private lifecycle APKs; never install or contact a device."""
import time
START_NS = time.time_ns()
START = time.monotonic()
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import selectors
import signal
import stat
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

PACKAGE = 'org.trillionnium.hia.audit.cd368ef5a249'
ANDROID = '{http://schemas.android.com/apk/res/android}'
DEADLINE = START + 300
SOURCE_FILES = (
 'AndroidManifest-v1.xml','AndroidManifest-v2.xml','INPUT_PINS.json',
 'src/org/trillionnium/hia/NativeLeaf.java',
 'src/org/trillionnium/hia/audit/ProbeActivity.java',
 'src/org/trillionnium/hia/audit/CoverActivity.java',
 'src/org/trillionnium/hia/audit/NativeCheck.java',
 'src/org/trillionnium/hia/audit/ProbeState.java',
 'src/org/trillionnium/hia/audit/LifecycleInstrumentation.java',
 'lib/arm64-v8a/libhialeaf.so','lib/x86_64/libhialeaf.so')
NATIVE_PINS = {
 'arm64-v8a': {'bytes':49152,'sha256':'ddfd5dd8bd4ab6e4a53153d6cb9c5d1474bdfa9e12c53e2751b72402f9e962a8'},
 'x86_64': {'bytes':49152,'sha256':'c622b71eb42c186f3cfafe0e9f2d9496cde0e92e4032e31ac93cdffce2dac9c0'},
 'observer_sha256':'66d6e265ac2ae2badbc23735a6a4de5355d3558e9a625a5496cf2c05ca0a5ee9'}
SDK = Path('/opt/android-sdk')
BT = SDK/'build-tools/36.1.0'
TOOL_PATHS = {'java':'/usr/bin/java','javac':'/usr/bin/javac','keytool':'/usr/bin/keytool',
 'aapt2':str(BT/'aapt2'),'d8':str(BT/'d8'),'d8_jar':str(BT/'lib/d8.jar'),
 'apksigner':str(BT/'apksigner'),'apksigner_jar':str(BT/'lib/apksigner.jar'),
 'zipalign':str(BT/'zipalign'),'android_jar':str(SDK/'platforms/android-36/android.jar')}

class BuildInterrupted(BaseException): pass

def require(value,message):
    if not value: raise ValueError(message)

def remaining(deadline=DEADLINE):
    value=deadline-time.monotonic()
    if value<=0: raise TimeoutError('original build deadline expired')
    return value

def sha(raw): return hashlib.sha256(raw).hexdigest()

def encode(value): return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def decode(raw):
    def pairs(rows):
        value={}
        for key,item in rows:
            require(key not in value,'duplicate JSON key');value[key]=item
        return value
    def invalid(value): raise ValueError('nonfinite JSON: '+value)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)

def identity(s):
    return {'dev':s.st_dev,'ino':s.st_ino,'uid':s.st_uid,'gid':s.st_gid,'mode':stat.S_IMODE(s.st_mode),
            'nlink':s.st_nlink,'bytes':s.st_size,'mtime_ns':s.st_mtime_ns,'ctime_ns':s.st_ctime_ns}

def directory(path,own=False):
    path=Path(path)
    require(path.is_absolute() and path.resolve(strict=True)==path,'canonical directory required')
    for p in (path,*path.parents):
        s=p.lstat()
        require(stat.S_ISDIR(s.st_mode) and s.st_uid in (0,os.getuid()) and not s.st_mode & 0o022,
                'untrusted directory ancestor')
    if own: require(path.stat().st_uid==os.getuid(),'own task directory required')

def read_file(path,maximum=16*1024*1024,expected=None,single=True):
    path=Path(path);directory(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid in (0,os.getuid())
                and not before.st_mode & 0o022 and (not single or before.st_nlink==1)
                and 0<=before.st_size<=maximum,'bounded regular input required')
        data=bytearray()
        while True:
            remaining();block=os.read(fd,min(1048576,maximum+1-len(data)))
            if not block: break
            data.extend(block);require(len(data)<=maximum,'file grew past bound')
        require(identity(before)==identity(os.fstat(fd))==identity(path.lstat()) and len(data)==before.st_size,
                'file changed during read')
        raw=bytes(data);require(expected is None or sha(raw)==expected,'SHA differs: '+str(path))
        return raw,identity(before)
    finally: os.close(fd)

def write_file(path,raw):
    path=Path(path);directory(path.parent,True)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    try:
        with os.fdopen(fd,'wb',closefd=False) as stream:
            require(stream.write(raw)==len(raw),'short write');stream.flush();os.fsync(fd)
    finally: os.close(fd)
    fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)
    return {'path':str(path),'bytes':len(raw),'sha256':sha(raw)}

def source_inventory(root,pins):
    directory(root,True);actual=[]
    for p in root.rglob('*'):
        remaining();s=p.lstat()
        require(not stat.S_ISLNK(s.st_mode),'source symlink refused')
        if stat.S_ISREG(s.st_mode): actual.append(p.relative_to(root).as_posix())
        else: require(stat.S_ISDIR(s.st_mode),'source special entry refused')
    require(set(actual)==set(SOURCE_FILES)==set(pins),'exact source closure required')
    output={};bodies={}
    for name in SOURCE_FILES:
        pin=pins[name]
        require(set(pin)=={'bytes','sha256'} and type(pin['bytes']) is int and 0<=pin['bytes']<=16777216
                and re.fullmatch('[0-9a-f]{64}',pin['sha256']),'source pin shape')
        body,meta=read_file(root/name,expected=pin['sha256']);require(len(body)==pin['bytes'],'source length')
        bodies[name]=body;output[name]={**pin,'identity':meta}
    require(decode(bodies['INPUT_PINS.json'])==NATIVE_PINS,'original input pins differ')
    require(sha(bodies['src/org/trillionnium/hia/NativeLeaf.java'])==NATIVE_PINS['observer_sha256'],
            'NativeLeaf must remain byte-identical')
    for abi in ('arm64-v8a','x86_64'):
        body=bodies['lib/'+abi+'/libhialeaf.so']
        require({'bytes':len(body),'sha256':sha(body)}==NATIVE_PINS[abi],'library identity differs')
    return output,bodies

SDK_TOOL_OBSERVATIONS = {'/opt/android-sdk/build-tools/36.1.0/aapt2': {'identity': {'bytes': 7620984,
                                                            'ctime_ns': 1788382437116254632,
                                                            'dev': 2050,
                                                            'gid': 0,
                                                            'ino': 11405067,
                                                            'mode': 493,
                                                            'mtime_ns': 1778750251197668725,
                                                            'nlink': 1,
                                                            'uid': 0},
                                               'requested_lstat': {'bytes': 7620984,
                                                                   'ctime_ns': 1788382437116254632,
                                                                   'dev': 2050,
                                                                   'gid': 0,
                                                                   'ino': 11405067,
                                                                   'mode': 493,
                                                                   'mtime_ns': 1778750251197668725,
                                                                   'nlink': 1,
                                                                   'uid': 0},
                                               'resolved_path': '/opt/android-sdk/build-tools/36.1.0/aapt2',
                                               'sha256': '012764928a2e5ad747531f669fcda1cf2ccd2d0b6eb8bdb728807c17e3cf16d0'},
 '/opt/android-sdk/build-tools/36.1.0/apksigner': {'identity': {'bytes': 2959,
                                                                'ctime_ns': 1788382437116254632,
                                                                'dev': 2050,
                                                                'gid': 0,
                                                                'ino': 11405070,
                                                                'mode': 493,
                                                                'mtime_ns': 1778750251226667975,
                                                                'nlink': 1,
                                                                'uid': 0},
                                                   'requested_lstat': {'bytes': 2959,
                                                                       'ctime_ns': 1788382437116254632,
                                                                       'dev': 2050,
                                                                       'gid': 0,
                                                                       'ino': 11405070,
                                                                       'mode': 493,
                                                                       'mtime_ns': 1778750251226667975,
                                                                       'nlink': 1,
                                                                       'uid': 0},
                                                   'resolved_path': '/opt/android-sdk/build-tools/36.1.0/apksigner',
                                                   'sha256': 'b47549e373b895ce6ca620d0c7887e674d9615ffa837a86ac601dcfd04adb0f0'},
 '/opt/android-sdk/build-tools/36.1.0/d8': {'identity': {'bytes': 2678,
                                                         'ctime_ns': 1778750251229656259,
                                                         'dev': 2050,
                                                         'gid': 1000,
                                                         'ino': 11405074,
                                                         'mode': 509,
                                                         'mtime_ns': 1778750251228843775,
                                                         'nlink': 1,
                                                         'uid': 1000},
                                            'requested_lstat': {'bytes': 2678,
                                                                'ctime_ns': 1778750251229656259,
                                                                'dev': 2050,
                                                                'gid': 1000,
                                                                'ino': 11405074,
                                                                'mode': 509,
                                                                'mtime_ns': 1778750251228843775,
                                                                'nlink': 1,
                                                                'uid': 1000},
                                            'resolved_path': '/opt/android-sdk/build-tools/36.1.0/d8',
                                            'sha256': 'b773a721be3d4988dea9660815a9e441b76100e5b0f5c72b5893cfadadc76c6f'},
 '/opt/android-sdk/build-tools/36.1.0/lib/apksigner.jar': {'identity': {'bytes': 1109763,
                                                                        'ctime_ns': 1788382437180254590,
                                                                        'dev': 2050,
                                                                        'gid': 0,
                                                                        'ino': 11405078,
                                                                        'mode': 420,
                                                                        'mtime_ns': 1778750251259667122,
                                                                        'nlink': 1,
                                                                        'uid': 0},
                                                           'requested_lstat': {'bytes': 1109763,
                                                                               'ctime_ns': 1788382437180254590,
                                                                               'dev': 2050,
                                                                               'gid': 0,
                                                                               'ino': 11405078,
                                                                               'mode': 420,
                                                                               'mtime_ns': 1778750251259667122,
                                                                               'nlink': 1,
                                                                               'uid': 0},
                                                           'resolved_path': '/opt/android-sdk/build-tools/36.1.0/lib/apksigner.jar',
                                                           'sha256': '71e18adf733f5e112d1f062dbe6b0c2eb439a4d7c773d083c42a703c66f56df1'},
 '/opt/android-sdk/build-tools/36.1.0/lib/d8.jar': {'identity': {'bytes': 18288458,
                                                                 'ctime_ns': 1778750251402663422,
                                                                 'dev': 2050,
                                                                 'gid': 1000,
                                                                 'ino': 11405079,
                                                                 'mode': 436,
                                                                 'mtime_ns': 1778750251402663422,
                                                                 'nlink': 1,
                                                                 'uid': 1000},
                                                    'requested_lstat': {'bytes': 18288458,
                                                                        'ctime_ns': 1778750251402663422,
                                                                        'dev': 2050,
                                                                        'gid': 1000,
                                                                        'ino': 11405079,
                                                                        'mode': 436,
                                                                        'mtime_ns': 1778750251402663422,
                                                                        'nlink': 1,
                                                                        'uid': 1000},
                                                    'resolved_path': '/opt/android-sdk/build-tools/36.1.0/lib/d8.jar',
                                                    'sha256': 'e0c2803fbf9a1258051c3202daad46a2e00f33a0eb91258ac9fd373df0a832ce'},
 '/opt/android-sdk/build-tools/36.1.0/zipalign': {'identity': {'bytes': 253080,
                                                               'ctime_ns': 1778750252335570849,
                                                               'dev': 2050,
                                                               'gid': 1000,
                                                               'ino': 11405259,
                                                               'mode': 509,
                                                               'mtime_ns': 1778750252334639311,
                                                               'nlink': 1,
                                                               'uid': 1000},
                                                  'requested_lstat': {'bytes': 253080,
                                                                      'ctime_ns': 1778750252335570849,
                                                                      'dev': 2050,
                                                                      'gid': 1000,
                                                                      'ino': 11405259,
                                                                      'mode': 509,
                                                                      'mtime_ns': 1778750252334639311,
                                                                      'nlink': 1,
                                                                      'uid': 1000},
                                                  'resolved_path': '/opt/android-sdk/build-tools/36.1.0/zipalign',
                                                  'sha256': '3975cdfd5379e72edbe01c6fb0a0cdc3fdb2badd9e219d0b3fe4fc35f521362a'},
 '/opt/android-sdk/platforms/android-36/android.jar': {'identity': {'bytes': 27768026,
                                                                    'ctime_ns': 1778750269938183793,
                                                                    'dev': 2050,
                                                                    'gid': 1000,
                                                                    'ino': 11405461,
                                                                    'mode': 436,
                                                                    'mtime_ns': 1778750269938183793,
                                                                    'nlink': 1,
                                                                    'uid': 1000},
                                                       'requested_lstat': {'bytes': 27768026,
                                                                           'ctime_ns': 1778750269938183793,
                                                                           'dev': 2050,
                                                                           'gid': 1000,
                                                                           'ino': 11405461,
                                                                           'mode': 436,
                                                                           'mtime_ns': 1778750269938183793,
                                                                           'nlink': 1,
                                                                           'uid': 1000},
                                                       'resolved_path': '/opt/android-sdk/platforms/android-36/android.jar',
                                                       'sha256': 'd9eb9da824d9e247a352f570f01e1169e725b2954bca9e283a71786c59b59f9a'},
 '/usr/bin/java': {'identity': {'bytes': 14456,
                                'ctime_ns': 1795089359528803252,
                                'dev': 2050,
                                'gid': 0,
                                'ino': 37227260,
                                'mode': 493,
                                'mtime_ns': 1794978238000000000,
                                'nlink': 1,
                                'uid': 0},
                   'requested_lstat': {'bytes': 22,
                                       'ctime_ns': 1775990684393444737,
                                       'dev': 2050,
                                       'gid': 0,
                                       'ino': 36475572,
                                       'mode': 511,
                                       'mtime_ns': 1769375167000000000,
                                       'nlink': 1,
                                       'uid': 0},
                   'resolved_path': '/usr/lib/jvm/java-21-openjdk-amd64/bin/java',
                   'sha256': '8fa62e1fd852e1b127dd3298ef276cb7ee12ad9d07f6c311dae1ae28ce896a5b'},
 '/usr/bin/javac': {'identity': {'bytes': 14512,
                                 'ctime_ns': 1795089356945896687,
                                 'dev': 2050,
                                 'gid': 0,
                                 'ino': 37232451,
                                 'mode': 493,
                                 'mtime_ns': 1794978238000000000,
                                 'nlink': 1,
                                 'uid': 0},
                    'requested_lstat': {'bytes': 23,
                                        'ctime_ns': 1777377598355265382,
                                        'dev': 2050,
                                        'gid': 0,
                                        'ino': 36477001,
                                        'mode': 511,
                                        'mtime_ns': 1769125583000000000,
                                        'nlink': 1,
                                        'uid': 0},
                    'resolved_path': '/usr/lib/jvm/java-21-openjdk-amd64/bin/javac',
                    'sha256': '45a2127b1d26700d7a9dda4e471f62e6503b1411292230be1311069f3d8ee178'},
 '/usr/bin/keytool': {'identity': {'bytes': 14480,
                                   'ctime_ns': 1795089359528803252,
                                   'dev': 2050,
                                   'gid': 0,
                                   'ino': 37227262,
                                   'mode': 493,
                                   'mtime_ns': 1794978238000000000,
                                   'nlink': 1,
                                   'uid': 0},
                      'requested_lstat': {'bytes': 25,
                                          'ctime_ns': 1775990684405444401,
                                          'dev': 2050,
                                          'gid': 0,
                                          'ino': 36475574,
                                          'mode': 511,
                                          'mtime_ns': 1769375167000000000,
                                          'nlink': 1,
                                          'uid': 0},
                      'resolved_path': '/usr/lib/jvm/java-21-openjdk-amd64/bin/keytool',
                      'sha256': '846199a6bc67779b060d49ac476ff81eda713b646c7a4e1ed7891d9ee63c734c'}}

SDK_TOOL_ANCESTOR_OBSERVATIONS = {'/': {'bytes': 4096,
       'ctime_ns': 1798203984510701539,
       'dev': 2050,
       'gid': 0,
       'ino': 2,
       'mode': 493,
       'mtime_ns': 1798203984510701539,
       'nlink': 26,
       'uid': 0},
 '/opt': {'bytes': 4096,
          'ctime_ns': 1795695339010644339,
          'dev': 2050,
          'gid': 0,
          'ino': 52166657,
          'mode': 493,
          'mtime_ns': 1795695339010644339,
          'nlink': 58,
          'uid': 0},
 '/opt/android-sdk': {'bytes': 4096,
                      'ctime_ns': 1788382437116254632,
                      'dev': 2050,
                      'gid': 0,
                      'ino': 11404248,
                      'mode': 493,
                      'mtime_ns': 1780546957401968324,
                      'nlink': 11,
                      'uid': 0},
 '/opt/android-sdk/build-tools': {'bytes': 4096,
                                  'ctime_ns': 1788383250431575959,
                                  'dev': 2050,
                                  'gid': 0,
                                  'ino': 11404598,
                                  'mode': 493,
                                  'mtime_ns': 1780480051218369288,
                                  'nlink': 5,
                                  'uid': 0},
 '/opt/android-sdk/build-tools/36.1.0': {'bytes': 4096,
                                         'ctime_ns': 1788382437116254632,
                                         'dev': 2050,
                                         'gid': 0,
                                         'ino': 11405064,
                                         'mode': 493,
                                         'mtime_ns': 1778750252349776629,
                                         'nlink': 6,
                                         'uid': 0},
 '/opt/android-sdk/build-tools/36.1.0/lib': {'bytes': 4096,
                                             'ctime_ns': 1788382437116254632,
                                             'dev': 2050,
                                             'gid': 0,
                                             'ino': 11405077,
                                             'mode': 493,
                                             'mtime_ns': 1778750251259667122,
                                             'nlink': 2,
                                             'uid': 0},
 '/opt/android-sdk/platforms': {'bytes': 4096,
                                'ctime_ns': 1780480766546745932,
                                'dev': 2050,
                                'gid': 1000,
                                'ino': 11404603,
                                'mode': 509,
                                'mtime_ns': 1780480766546745932,
                                'nlink': 6,
                                'uid': 1000},
 '/opt/android-sdk/platforms/android-36': {'bytes': 4096,
                                           'ctime_ns': 1778750272168018991,
                                           'dev': 2050,
                                           'gid': 1000,
                                           'ino': 11405459,
                                           'mode': 509,
                                           'mtime_ns': 1778750272168018991,
                                           'nlink': 6,
                                           'uid': 1000},
 '/usr': {'bytes': 4096,
          'ctime_ns': 1790967329035939921,
          'dev': 2050,
          'gid': 0,
          'ino': 36438017,
          'mode': 493,
          'mtime_ns': 1790967329035939921,
          'nlink': 18,
          'uid': 0},
 '/usr/lib': {'bytes': 4096,
              'ctime_ns': 1798285800944437059,
              'dev': 2050,
              'gid': 0,
              'ino': 36438021,
              'mode': 493,
              'mtime_ns': 1798285800944437059,
              'nlink': 146,
              'uid': 0},
 '/usr/lib/jvm': {'bytes': 4096,
                  'ctime_ns': 1795260175975312343,
                  'dev': 2050,
                  'gid': 0,
                  'ino': 37227142,
                  'mode': 493,
                  'mtime_ns': 1795260175975312343,
                  'nlink': 5,
                  'uid': 0},
 '/usr/lib/jvm/java-21-openjdk-amd64': {'bytes': 4096,
                                        'ctime_ns': 1795089359582801299,
                                        'dev': 2050,
                                        'gid': 0,
                                        'ino': 37249527,
                                        'mode': 493,
                                        'mtime_ns': 1795089359582801299,
                                        'nlink': 9,
                                        'uid': 0},
 '/usr/lib/jvm/java-21-openjdk-amd64/bin': {'bytes': 4096,
                                            'ctime_ns': 1795089359578135679,
                                            'dev': 2050,
                                            'gid': 0,
                                            'ino': 37249528,
                                            'mode': 493,
                                            'mtime_ns': 1795089359578135679,
                                            'nlink': 2,
                                            'uid': 0}}

def observe_tool_ancestors(parent):
    """Closed existing tool directories, including their observed writable modes."""
    parent=Path(parent);require(parent.is_absolute() and parent.resolve(strict=True)==parent,
                                'canonical tool ancestor path required')
    result={}
    for path in (parent,*parent.parents):
        expected=SDK_TOOL_ANCESTOR_OBSERVATIONS.get(str(path))
        require(expected is not None,'unobserved tool ancestor refused')
        before=path.lstat()
        require(stat.S_ISDIR(before.st_mode) and before.st_uid in (0,os.getuid())
                and identity(before)==expected and path.resolve(strict=True)==path
                and identity(path.lstat())==expected,'existing tool ancestor changed')
        result[str(path)]=identity(before)
    return result

def read_existing_sdk_tool(original, resolved):
    """Observe ten exact existing tools; this is not immutable-tool custody."""
    original=Path(original);path=Path(resolved)
    expected=SDK_TOOL_OBSERVATIONS.get(str(original))
    require(expected is not None and str(original) in TOOL_PATHS.values()
            and str(path)==expected['resolved_path'] and path==original.resolve(strict=True)
            and identity(original.lstat())==expected['requested_lstat'],
            'fixed tool path or request identity differs')
    ancestors=observe_tool_ancestors(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_uid in (0,os.getuid())
                and identity(before)==expected['identity']
                and 0<=before.st_size<=268435456,'existing tool identity changed')
        data=bytearray()
        while True:
            remaining();block=os.read(fd,min(1048576,268435457-len(data)))
            if not block:break
            data.extend(block);require(len(data)<=268435456,'tool file grew past bound')
        require(identity(before)==identity(os.fstat(fd))==identity(path.lstat())
                and len(data)==before.st_size and path==original.resolve(strict=True)
                and identity(original.lstat())==expected['requested_lstat'],
                'tool changed during observation')
        require(observe_tool_ancestors(path.parent)==ancestors,'tool ancestor changed during read')
        raw=bytes(data);require(sha(raw)==expected['sha256'],'pinned existing tool bytes differ')
        return raw,identity(before)
    finally:os.close(fd)

def tool_inventory():
    result={}
    for name,original in TOOL_PATHS.items():
        path=Path(original);resolved=path.resolve(strict=True);ancestors=observe_tool_ancestors(resolved.parent)
        raw,meta=read_existing_sdk_tool(path,resolved)
        result[name]={'requested_path':original,'resolved_path':str(resolved),'sha256':sha(raw),
                      'identity':meta,'requested_lstat':identity(path.lstat()),'ancestor_observations':ancestors,
                      'observation_scope':'ten exact existing tool bytes and identities; not immutable tool custody'}
        if not name.endswith('_jar'): require(meta['mode'] & 0o111,'tool not executable')
    return result

def manifest_contract(raw,version):
    require(b'<!DOCTYPE' not in raw.upper() and b'<!ENTITY' not in raw.upper(),'XML entity refused')
    root=ET.fromstring(raw)
    require(root.tag=='manifest' and root.get('package')==PACKAGE
            and root.get(ANDROID+'versionCode')==str(version),'manifest package/version')
    forbidden={'uses-permission','uses-permission-sdk-23','uses-permission-sdk-m','permission','permission-group','permission-tree'}
    require(not any(n.tag in forbidden for n in root.iter()),'no requested or custom permissions allowed')
    sdk=root.findall('uses-sdk');apps=root.findall('application');instrument=root.findall('instrumentation')
    require(len(sdk)==len(apps)==len(instrument)==1,'one SDK/application/instrumentation required')
    require(sdk[0].get(ANDROID+'minSdkVersion')=='30' and sdk[0].get(ANDROID+'targetSdkVersion')=='36','API30/36')
    app=apps[0]
    require(app.get(ANDROID+'debuggable')=='true' and app.get(ANDROID+'extractNativeLibs')=='true'
            and app.get(ANDROID+'allowBackup')=='false','private app manifest attributes')
    require(instrument[0].get(ANDROID+'targetPackage')==PACKAGE,'instrumentation target')
    require(not root.findall('.//intent-filter'),'no launcher or intent filter')
    require({a.get(ANDROID+'name') for a in app.findall('activity')}=={
        'org.trillionnium.hia.audit.ProbeActivity','org.trillionnium.hia.audit.CoverActivity'},'activity closure')
    require(instrument[0].get(ANDROID+'name')=='org.trillionnium.hia.audit.LifecycleInstrumentation','instrumentation name')
    require(all(a.get(ANDROID+'allowEmbedded')=='true' and a.get(ANDROID+'exported')=='false'
                for a in app.findall('activity')),'own embedded non-exported Activities required')
    root.attrib.pop(ANDROID+'versionCode')
    return ET.tostring(root,encoding='utf-8')

class Build:
    def __init__(self,out,tools):
        self.out=out;self.tools=tools;self.commands=[]
        java=Path(tools['java']['resolved_path'])
        require(Path(tools['javac']['resolved_path']).parent==java.parent
                and Path(tools['keytool']['resolved_path']).parent==java.parent,'one observed JDK required')
        self.env={'PATH':'/usr/bin:/bin','JAVA_HOME':str(java.parent.parent),
                  'TMPDIR':str(out/'tmp'),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8'}
        for name in ('tmp','commands','classes','dex','key-private','source'):
            (out/name).mkdir(mode=0o700)

    def tool(self,name): return self.tools[name]['resolved_path']

    def command(self,label,argv,seconds=30):
        require(re.fullmatch('[a-z0-9-]+',label) is not None,'unsafe command label')
        deadline=min(DEADLINE,time.monotonic()+seconds);remaining(deadline)
        proc=None;issue=None;cleanup=[];selector=selectors.DefaultSelector()
        streams={k:bytearray() for k in ('stdout','stderr')};seen={k:0 for k in streams}
        eof={k:False for k in streams};limit=8*1024*1024;begin=time.time_ns();waited=False
        def pump(timeout,closing=False):
            for key,_ in selector.select(timeout):
                name=key.data
                try: data=os.read(key.fileobj.fileno(),65536)
                except BlockingIOError: continue
                if not data:
                    eof[name]=True;selector.unregister(key.fileobj);key.fileobj.close();continue
                seen[name]+=len(data);available=limit-len(streams[name])
                if available>0: streams[name].extend(data[:available])
                if seen[name]>limit and not closing: raise ValueError('command stream exceeds 8MiB')
        try:
            remaining(deadline)
            proc=subprocess.Popen(argv,cwd=self.out,env=self.env,stdin=subprocess.DEVNULL,
                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,umask=0o077)
            for name in streams:
                stream=getattr(proc,name);os.set_blocking(stream.fileno(),False)
                selector.register(stream,selectors.EVENT_READ,name)
            while proc.poll() is None or selector.get_map():
                remaining(deadline);pump(min(0.05,max(0,deadline-time.monotonic())))
            remaining(deadline);proc.wait(timeout=min(1,remaining(deadline)));waited=True
            remaining(deadline);require(proc.returncode==0,'command failed: '+label)
        except BaseException as exc:
            issue=exc;signal.setitimer(signal.ITIMER_REAL,0)
        finally:
            if proc is not None and (proc.poll() is None or selector.get_map()):
                end=time.monotonic()+6
                for sig,until in ((signal.SIGTERM,end-3),(signal.SIGKILL,end)):
                    try: os.killpg(proc.pid,sig)
                    except ProcessLookupError: pass
                    except BaseException as exc: cleanup.append(repr(exc))
                    while time.monotonic()<until and (proc.poll() is None or selector.get_map()):
                        try: pump(min(0.05,max(0,until-time.monotonic())),True)
                        except BaseException as exc: cleanup.append(repr(exc));break
                    if proc.poll() is not None and not selector.get_map(): break
                try:
                    proc.wait(timeout=max(0.001,end-time.monotonic()));waited=True
                except BaseException as exc: cleanup.append(repr(exc))
            if proc is not None:
                for name in streams:
                    stream=getattr(proc,name)
                    if stream is not None and not stream.closed: stream.close()
            selector.close()
            records={}
            for name in streams:
                records[name]={**write_file(self.out/'commands'/(label+'.'+name+'.raw'),bytes(streams[name])),
                  'seen':seen[name],'stored':len(streams[name]),'discarded':seen[name]-len(streams[name]),'eof':eof[name]}
            row={'label':label,'argv':argv,'cwd':str(self.out),'environment':self.env,
                 'started_unix_ns':begin,'completed_unix_ns':time.time_ns(),'local_timeout_seconds':seconds,
                 'pid':None if proc is None else proc.pid,'exit_code':None if proc is None else proc.returncode,
                 'wait_confirmed':waited,'cleanup_errors':cleanup,'streams':records,
                 'error':None if issue is None else {'type':type(issue).__name__,'message':str(issue)}}
            self.commands.append(row);write_file(self.out/'commands'/(label+'.json'),encode(row))
        if issue is not None: raise issue
        require(waited and all(eof.values()) and not cleanup and all(seen[k]==len(streams[k]) for k in streams),
                'command cleanup/capture incomplete')
        remaining(deadline)
        return bytes(streams['stdout'])

def zip_payload(path,expected):
    raw,meta=read_file(path)
    with zipfile.ZipFile(path) as archive:
        infos=archive.infolist();names=[x.filename for x in infos]
        require(len(names)==len(set(names)) and set(names)==set(expected),'APK member closure')
        require(archive.testzip() is None,'APK CRC failure')
        rows=[]
        for info in infos:
            remaining();body=archive.read(info)
            require(body==expected[info.filename],'APK payload changed: '+info.filename)
            offset=info.header_offset
            require(raw[offset:offset+4]==b'PK\x03\x04','local ZIP header')
            n,e=struct.unpack_from('<HH',raw,offset+26);data_offset=offset+30+n+e
            if info.filename.endswith('.so'):
                require(info.compress_type==zipfile.ZIP_STORED and data_offset%16384==0,
                        'native APK payload is not stored/aligned to 16KiB')
            rows.append({'name':info.filename,'bytes':len(body),'sha256':sha(body),
                         'compression':info.compress_type,'data_offset':data_offset})
    return {'path':str(path),'bytes':len(raw),'sha256':sha(raw),'identity':meta,'members':rows}

def compile_and_package(build,bodies):
    out=build.out;copied=out/'source'
    for name,body in bodies.items():
        dest=copied/name;dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700);write_file(dest,body)
    build.command('javac-version',[build.tool('javac'),'-version'])
    build.command('java-version',[build.tool('java'),'-version'])
    build.command('d8-version',[build.tool('d8'),'--version'])
    build.command('aapt2-version',[build.tool('aapt2'),'version'])
    build.command('apksigner-version',[build.tool('apksigner'),'version'])
    java_files=[str(copied/name) for name in SOURCE_FILES if name.endswith('.java')]
    build.command('compile-java',[build.tool('javac'),'--release','8','-Xlint:all,-options','-g:none',
                  '-classpath',build.tool('android_jar'),'-d',str(out/'classes'),*java_files],60)
    classes=sorted((out/'classes').rglob('*.class'))
    require(6<=len(classes)<=128,'bounded actual Java class closure required')
    class_rows=[]
    for p in classes:
        raw,meta=read_file(p);class_rows.append({'path':str(p),'bytes':len(raw),'sha256':sha(raw),'identity':meta})
    write_file(out/'CLASS_FILES.json',encode(class_rows))
    build.command('compile-dex',[build.tool('d8'),'--release','--min-api','30','--lib',build.tool('android_jar'),
                  '--output',str(out/'dex'),*[str(p) for p in classes]],60)
    require([p.name for p in (out/'dex').iterdir()]==['classes.dex'],'one exact classes.dex required')
    dex,_=read_file(out/'dex/classes.dex')
    password=out/'key-private/password.txt';key=out/'key-private/test-signing.p12';cert=out/'key-private/certificate.der'
    write_file(password,((secrets.token_urlsafe(48)+'\n')*2).encode())
    build.command('generate-test-key',[build.tool('keytool'),'-genkeypair','-alias','hia-cd368e-lifecycle',
                  '-keyalg','RSA','-keysize','2048','-validity','30','-dname','CN=HIA CD368E Lifecycle Audit,O=Local Audit,C=US',
                  '-storetype','PKCS12','-keystore',str(key),'-storepass:file',str(password),
                  '-keypass:file',str(password),'-noprompt'],30)
    build.command('export-public-certificate',[build.tool('keytool'),'-exportcert','-alias','hia-cd368e-lifecycle',
                  '-keystore',str(key),'-storepass:file',str(password),'-file',str(cert)])
    cert_raw,_=read_file(cert);certificate_sha=sha(cert_raw)
    write_file(out/'signing-certificate.der',cert_raw)
    key_raw,key_meta=read_file(key)
    require(key_meta['uid']==os.getuid() and key_meta['mode'] & 0o077==0,'private test key permissions')
    results=[]
    for version in (1,2):
        remaining();work=out/('version-'+str(version));work.mkdir(mode=0o700)
        base=work/'base.apk';raw_apk=work/'raw.apk';aligned=work/'aligned.apk';signed=work/('hia-lifecycle-v'+str(version)+'.apk')
        prefix='v'+str(version)+'-'
        build.command(prefix+'link-manifest',[build.tool('aapt2'),'link','-I',build.tool('android_jar'),
            '--manifest',str(copied/('AndroidManifest-v'+str(version)+'.xml')),
            '--min-sdk-version','30','--target-sdk-version','36','-o',str(base)])
        expected={}
        with zipfile.ZipFile(base) as archive:
            names=archive.namelist()
            require(len(names)==len(set(names)) and 'AndroidManifest.xml' in names
                    and set(names)<={'AndroidManifest.xml','resources.arsc'},'unexpected base APK member')
            for name in names: expected[name]=archive.read(name)
        expected['classes.dex']=dex
        for abi in ('arm64-v8a','x86_64'): expected['lib/'+abi+'/libhialeaf.so']=bodies['lib/'+abi+'/libhialeaf.so']
        with zipfile.ZipFile(raw_apk,'x',compression=zipfile.ZIP_STORED) as archive:
            for name,body in expected.items():
                info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_STORED
                info.create_system=3;info.external_attr=(0o100755 if name.endswith('.so') else 0o100644)<<16
                archive.writestr(info,body)
        build.command(prefix+'align',[build.tool('zipalign'),'-P','16','-v','4',str(raw_apk),str(aligned)])
        build.command(prefix+'sign',[build.tool('apksigner'),'sign','--ks',str(key),'--ks-key-alias','hia-cd368e-lifecycle',
            '--ks-pass','file:'+str(password),'--key-pass','file:'+str(password),'--min-sdk-version','30',
            '--v1-signing-enabled','false','--v2-signing-enabled','true','--v3-signing-enabled','true',
            '--v4-signing-enabled','false','--out',str(signed),str(aligned)])
        build.command(prefix+'alignment-check',[build.tool('zipalign'),'-c','-P','16','-v','4',str(signed)])
        signature=build.command(prefix+'signature-check',[build.tool('apksigner'),'verify','--verbose','--print-certs',
                      '--min-sdk-version','30',str(signed)]).decode('utf-8')
        certs=re.findall(r'^Signer #([0-9]+) certificate SHA-256 digest: ([0-9a-fA-F]{64})$',signature,re.M)
        require(certs==[('1',certificate_sha)],'one same public signing certificate required')
        require(re.search(r'^Verified using v3 scheme .*: true$',signature,re.M),
                'required APK v3 signature missing in application API range')
        # Explicit scheme verification domain; the application still requires API 30.
        v2_signature=build.command(prefix+'signature-v2-compatibility-check',
            [build.tool('apksigner'),'verify','--verbose','--print-certs',
             '--min-sdk-version','24','--max-sdk-version','27',str(signed)]).decode('utf-8')
        v2_certs=re.findall(r'^Signer #([0-9]+) certificate SHA-256 digest: ([0-9a-fA-F]{64})$',v2_signature,re.M)
        require(v2_certs==[('1',certificate_sha)],'one same v2 public signing certificate required')
        require(re.search(r'^Verified using v2 scheme .*: true$',v2_signature,re.M),
                'required APK v2 signature missing in explicit scheme verification range')
        badging=build.command(prefix+'badging',[build.tool('aapt2'),'dump','badging',str(signed)]).decode('utf-8')
        require(re.search(r"^package: name='"+re.escape(PACKAGE)+r"' versionCode='"+str(version)+r"'",badging,re.M),
                'actual compiled package/version differs')
        require("minSdkVersion:'30'" in badging and "targetSdkVersion:'36'" in badging
                and 'application-debuggable' in badging,'actual compiled API/debug flags differ')
        native=re.findall(r'^native-code:(.*)$',badging,re.M)
        require(len(native)==1 and set(re.findall(r"'([^']+)'",native[0]))=={'arm64-v8a','x86_64'},'actual ABI set differs')
        permissions=build.command(prefix+'permissions',[build.tool('aapt2'),'dump','permissions',str(signed)]).decode('utf-8')
        require(all(re.fullmatch(r'package:\s*'+re.escape(PACKAGE),line) for line in permissions.splitlines() if line.strip()),
                'compiled APK requests permission')
        build.command(prefix+'compiled-manifest',[build.tool('aapt2'),'dump','xmltree',str(signed),'--file','AndroidManifest.xml'])
        apk=zip_payload(signed,expected);apk.update(version_code=version,application_id=PACKAGE,certificate_sha256=certificate_sha)
        results.append(apk);remaining()
    require(results[0]['certificate_sha256']==results[1]['certificate_sha256'],'upgrade signing identity differs')
    password_raw,password_meta=read_file(password)
    return {'apks':results,'certificate_sha256':certificate_sha,'certificate_der_sha256':certificate_sha,
            'private_key':{'path':str(key),'sha256':sha(key_raw),'identity':key_meta,'must_not_transfer':True},
            'private_password_file':{'path':str(password),'sha256':sha(password_raw),'identity':password_meta,
                                     'must_not_transfer':True},
            'native_inputs_rebuilt':False,'device_install_performed':False,'device_lifecycle_qualified':False}

def cleanup_test_secrets(out,built):
    parent=out/'key-private';directory(parent,True)
    fd=os.open(parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    intended=[];removed=[]
    try:
        for field,name in (('private_key','test-signing.p12'),('private_password_file','password.txt')):
            row=built[field];path=parent/name
            require(row['path']==str(path) and row['must_not_transfer'] is True,'closed own secret path')
            raw,meta=read_file(path,expected=row['sha256'])
            require(meta==row['identity'] and meta['uid']==os.getuid() and meta['nlink']==1
                    and meta['mode'] & 0o077==0,'own unchanged secret required for cleanup')
            intended.append({'name':name,'sha256':sha(raw),'identity':meta})
        write_file(out/'TEST_KEY_CLEANUP_INTENT.json',encode({'only_task_generated_files':True,'files':intended}))
        for row in intended:
            remaining();require(identity(os.stat(row['name'],dir_fd=fd,follow_symlinks=False))==row['identity'],
                                'secret identity changed before unlink')
            os.unlink(row['name'],dir_fd=fd)
            try: os.stat(row['name'],dir_fd=fd,follow_symlinks=False)
            except FileNotFoundError: removed.append(row)
            else: raise ValueError('secret still present after unlink')
        os.fsync(fd)
    finally: os.close(fd)
    result={'status':'OWN_GENERATED_KEY_AND_PASSWORD_REMOVED','files':removed,
            'private_bytes_transferred':False,'public_certificate_retained':True}
    write_file(out/'TEST_KEY_CLEANUP.json',encode(result));remaining()
    return result

def public_archive(out):
    # Explicit public subtrees: never key-private, HOME or temporary tool files.
    selected=[out/'RESULT.json',out/'PLAN.original.json',out/'SOURCE_FREEZE.original.json',out/'CLASS_FILES.json',
              out/'signing-certificate.der',out/'TEST_KEY_CLEANUP_INTENT.json',out/'TEST_KEY_CLEANUP.json']
    for name in ('commands','classes','dex','source','version-1','version-2'):
        selected.extend(sorted(p for p in (out/name).rglob('*') if p.is_file()))
    rows=[];bodies={}
    for p in selected:
        remaining();name=p.relative_to(out).as_posix()
        require('key-private' not in name and not name.endswith('.p12') and 'password.txt' not in name,
                'private key material may not enter transfer archive')
        raw,meta=read_file(p);require(name not in bodies,'duplicate archive input')
        bodies[name]=raw;rows.append({'name':name,'bytes':len(raw),'sha256':sha(raw),'identity':meta})
    manifest={'schema':'hia.audit.android-build-public-archive.v1','files':rows,
              'private_signing_key_and_password_excluded':True,'device_executed':False}
    bodies['ARCHIVE_MANIFEST.json']=encode(manifest)
    destination=out/'Android_Lifecycle_Two_APKs_And_Build_Originals.zip'
    with zipfile.ZipFile(destination,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for name,raw in bodies.items():
            remaining();info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0))
            info.create_system=3;info.external_attr=0o100600<<16;info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,raw)
    fd=os.open(destination,os.O_RDONLY|os.O_NOFOLLOW)
    try: os.fsync(fd)
    finally: os.close(fd)
    with zipfile.ZipFile(destination) as archive:
        require(archive.namelist()==list(bodies),'archive member order/closure')
        for name,raw in bodies.items():
            remaining();require(archive.read(name)==raw,'archive member mismatch')
    raw,meta=read_file(destination)
    result={'path':str(destination),'bytes':len(raw),'sha256':sha(raw),'identity':meta,
            'members':len(bodies),'all_members_verified':True,'key_and_password_transferred':False}
    write_file(out/'PUBLIC_ARCHIVE.json',encode(result));remaining()
    return result

def main():
    parser=argparse.ArgumentParser();parser.add_argument('plan');args=parser.parse_args()
    plan_raw,_=read_file(Path(args.plan),maximum=1048576);plan=decode(plan_raw)
    require(set(plan)=={'schema','ready','task_root','source_root','output_root','source_freeze','driver_sha256','nonce'},
            'exact build plan fields')
    require(plan['schema']=='hia.audit.android-lifecycle-build-plan.v1' and plan['ready'] is True,
            'source/driver not yet admitted for build')
    require(type(plan['nonce']) is str and re.fullmatch('[0-9a-f]{32}',plan['nonce']),'new task nonce')
    require(sha(Path(__file__).read_bytes())==plan['driver_sha256'],'actual build driver differs')
    task=Path(plan['task_root']);source=Path(plan['source_root']);out=Path(plan['output_root'])
    require(str(task).startswith('/home/qian-qi/hia-audit-cd368e-android-lifecycle-build-')
            and task.name.endswith(plan['nonce']) and source==task/'input/app-source-v3' and out==task/'build',
            'fixed own private task layout required')
    directory(task,True);directory(source,True)
    freeze_pin=plan['source_freeze']
    require(freeze_pin=={'path':str(task/'input/SOURCE_FREEZE.json'),'bytes':3862,
      'sha256':'374fc44fd3a6df66ac85f53477b285cfba70d0160b03bf1e51b4d5ee7143c75c'},'Root source freeze differs')
    freeze_raw,_=read_file(Path(freeze_pin['path']),expected=freeze_pin['sha256'])
    require(len(freeze_raw)==freeze_pin['bytes'],'freeze length')
    freeze=decode(freeze_raw)
    require(freeze['state']=='FROZEN_UNBUILT_DIAGNOSTIC_CANDIDATE' and freeze['application_id']==PACKAGE
            and freeze['versions']==[1,2] and freeze['build_observed'] is False,'freeze scope')
    pins={row['path']:{k:row[k] for k in ('bytes','sha256')} for row in freeze['files']}
    require(len(pins)==len(freeze['files'])==11,'source closure count')
    require(not out.exists(),'new build output must not exist')
    os.umask(0o077);out.mkdir(mode=0o700)
    result={'schema':'hia.audit.android-lifecycle-build-result.v1','status':'RUNNING','started_unix_ns':START_NS,
            'inner_seconds':300,'outer_seconds_required':360,'package':PACKAGE,'versions':[1,2],
            'device_install_performed':False,'device_lifecycle_qualified':False,
            'current_hepta_or_runtime_pair_qualified':False,'private_key_or_password_transfer_allowed':False}
    build=None;code=1
    def interrupted(signum,frame): raise BuildInterrupted('signal '+str(signum))
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGALRM,interrupted)
    signal.setitimer(signal.ITIMER_REAL,remaining())
    try:
        write_file(out/'PLAN.original.json',plan_raw);write_file(out/'SOURCE_FREEZE.original.json',freeze_raw)
        before,bodies=source_inventory(source,pins);result['source_before']=before
        require(manifest_contract(bodies['AndroidManifest-v1.xml'],1)==manifest_contract(bodies['AndroidManifest-v2.xml'],2),
                'the manifests must differ only in versionCode')
        tools=tool_inventory();result['tools_before']=tools
        build=Build(out,tools);result['build']=compile_and_package(build,bodies)
        after,_=source_inventory(source,pins);require(after==before,'original source changed')
        copied,_=source_inventory(out/'source',pins)
        result['source_after']=after;result['copied_source_after']=copied
        tools_after=tool_inventory();require(tools_after==tools,'tool bytes or identity changed')
        result['tools_after']=tools_after
        result['test_key_cleanup']=cleanup_test_secrets(out,result['build'])
        require(all(c['exit_code']==0 and c['wait_confirmed'] and not c['cleanup_errors']
                    and all(s['eof'] and s['seen']==s['stored'] and s['discarded']==0 for s in c['streams'].values())
                    for c in build.commands),'command completion not fully retained')
        remaining();result['status']='PASS_BUILD_ONLY';code=0
    except BaseException as exc:
        result.update(status='BUILD_FAILED',error={'type':type(exc).__name__,'message':str(exc)})
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        result.update(commands=[] if build is None else build.commands,
                      ended_unix_ns=time.time_ns(),elapsed_seconds=time.monotonic()-START)
        write_file(out/'RESULT.json',encode(result))
    if code==0:
        try:
            remaining();archive=public_archive(out);remaining()
            print(json.dumps({'status':result['status'],'result':str(out/'RESULT.json'),'public_archive':archive}),flush=True)
            remaining()
        except BaseException as exc:
            code=1;write_file(out/'FINAL_PUBLICATION_REFUSAL.json',encode({
                'status':'BUILD_PUBLICATION_FAILED','type':type(exc).__name__,'message':str(exc),
                'complete_build_accepted':False,'elapsed_seconds':time.monotonic()-START}))
    else:
        print(json.dumps({'status':result['status'],'result':str(out/'RESULT.json')}),flush=True)
    return code

if __name__=='__main__': raise SystemExit(main())


