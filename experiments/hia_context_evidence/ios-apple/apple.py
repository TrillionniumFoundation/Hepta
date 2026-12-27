"""Build an unsigned static XCFramework from two checked Mach-O members."""
from pathlib import Path
import base64, hashlib, json, os, plistlib, re, struct, subprocess, sys, tempfile, zipfile, io

def digest(x):
    return hashlib.sha256(x).hexdigest()

PINS = {
    "Paired.h":"700d875df0c63d7f8a45582b21c7de9d094c50027fa3c92cf4acfb8ecfee33a8",
    "Probe.swift":"bee2cea585ed6ae5db14f2f8e139abe877903aba728927c2eea2f9d8b640eead",
    "HIAWeighted.h":"e2619b5ec6564764a9eeb1488dee673200a09da0a0f1b09778e05f06dfd8805b",
    "module.modulemap":"2f1eae5954f0da70c2f32c7f702a62e1cba3a36fbaa6021cf9684426b354eac5",
    "Probe.c":"e010ec844cda3055487bf89fec09a0f510250757bd64b73a9fdfb7184c85830a",
    "device.o":"6d1c42db72a308c3fdb891e05dd268c755432da2fe66eef0c99d3eb00949f92b",
    "sim.o":"7e35e20fa9de3df7b119222e140fd1defddbdd69a2611075fe4f7c5747442de4",
    "libHIAWeighted.a":"d7811e1ec6c8d52972afa4b0e23fa9715fb316d90ef6c2b77ebc131df7aa5d3c",
}

def check(x, reason):
    if not x:
        raise ValueError(reason)

def platform(raw, ident, kind):
    magic,cpu,sub,filetype,n,total = struct.unpack_from('<6I', raw)
    check((magic,cpu,sub,filetype)==(0xfeedfacf,0x100000c,0,kind),'arm64 header')
    p=32
    platforms=[]
    for _ in range(n):
        op,size=struct.unpack_from('<II',raw,p)
        check(8<=size<=len(raw)-p and size%8==0,'command')
        if op==0x32:
            platforms.append(struct.unpack_from('<II',raw,p+8))
        p+=size
    check(p==32+total and platforms==[(ident,16<<16)],'wrong platform or minimum OS')

def build(src):
    env={'PATH':'/usr/bin:/bin:/usr/sbin:/sbin','HOME':os.path.expanduser('~'),
         'LANG':'C','LC_ALL':'C','ZERO_AR_DATE':'1','TMPDIR':str(Path.cwd()),
         'CLANG_MODULE_CACHE_PATH':str(Path.cwd()/'modules')}
    def run(*args,refuse=False):
        ret=subprocess.run(['/usr/bin/xcrun',*args],capture_output=True,text=True,timeout=150,env=env)
        if refuse:
            check(ret.returncode!=0 and 'HIAWeighted requires' in ret.stderr,'device header mismatch')
        elif ret.returncode!=0:
            brief=ret.stderr.replace(str(Path.cwd()),'BUILD').replace(str(Path.home()),'HOME')
            raise RuntimeError(' '.join(args[:3])+' '+brief[:430])
        return ret.stdout.strip()
    for name,pin in PINS.items():
        check(digest(src[name])==pin,name)
        Path(name).write_bytes(src[name])
    Path('inc').mkdir()
    Path('inc/HIAWeighted.h').write_bytes(src['Paired.h'])
    Path('inc/module.modulemap').write_bytes(src['module.modulemap'])
    Path('inc/Probe.c').write_bytes(src['Probe.c'])
    Path('Client.swift').write_bytes(src['Probe.swift'].replace(b'func checkWeighted()',b'public func checkWeighted()'))
    out=dict(swift=run('swiftc','--version').splitlines()[0],clang=run('clang','--version').splitlines()[0],
             execution=False,device_run=False,simulator_run=False,targets={},device_header_refusals=[])
    args=['xcodebuild','-create-xcframework']
    for label,sdk,triple,ident in [('device','iphoneos','arm64-apple-ios16.0',2),
                                  ('sim','iphonesimulator','arm64-apple-ios16.0-simulator',7)]:
        base=['--sdk',sdk]
        path=run(*base,'--show-sdk-path')
        print(label,'SDK',file=sys.stderr,flush=True)
        obj=src[label+'.o']
        platform(obj,ident,1)
        try: platform(obj,9-ident,1)
        except ValueError as e: check(str(e)=='wrong platform or minimum OS','unexpected diagnostic')
        else: raise ValueError('crossed target')
        dst=Path(label)
        dst.mkdir()
        archive=str(dst/'libHIAWeighted.a')
        run(*base,'libtool','-static','-o',archive,label+'.o')
        check(obj in Path(archive).read_bytes(),'archive content')
        args.extend(['-library',archive,'-headers','inc-public'])
        cflags=[*base,'clang','-target',triple,'-isysroot',path]
        run(*cflags,'-std=c11','-Werror','-c','inc/Probe.c','-o','caller.o')
        platform(Path('caller.o').read_bytes(),ident,1)
        run(*cflags,'-dynamiclib','-Wl,-no_uuid,-no_adhoc_codesign','caller.o',archive,'-o','C.dylib')
        platform(Path('C.dylib').read_bytes(),ident,6)
        if ident==2:
            run(*cflags,'-std=c11','-Werror','-c','Probe.c','-o','deviceOnly.o')
            run(*cflags,'-dynamiclib','-Wl,-no_uuid,-no_adhoc_codesign','deviceOnly.o','libHIAWeighted.a','-o','bsd.dylib')
            platform(Path('bsd.dylib').read_bytes(),2,6)
            out['bsd_archive_linked']=True
        swift=[*base,'swiftc','-parse-as-library','-target',triple,'-sdk',path,'-I','inc',
               '-module-cache-path','modules','-module-name','WeightedCheck']
        run(*swift,'-emit-object','Client.swift','-o','client.o')
        platform(Path('client.o').read_bytes(),ident,1)
        run(*swift,'-emit-library','client.o',archive,'-Xlinker','-no_adhoc_codesign','-o','Swift.dylib')
        platform(Path('Swift.dylib').read_bytes(),ident,6)
        for name in ['C.dylib','Swift.dylib']:
            text=run(*base,'nm','-gU',name)
            check(len(re.findall(r' T _weighted$',text,re.M))==1,'missing linked symbol')
        out['targets'][label]=dict(target=triple,sdk=run(*base,'--show-sdk-version'),
            platform=ident,minimum_os='16.0',object_sha256=digest(obj),archive_sha256=digest(Path(archive).read_bytes()),
            c_compile_link=True,swift_compile_link=True,linked_export_checked=True,crossed_platform_refused=True)
    for sdk,target in [('iphoneos','arm64-apple-ios15.0'),('iphonesimulator','arm64-apple-ios16.0-simulator'),
                       ('macosx','arm64-apple-macos13.0')]:
        run('--sdk',sdk,'clang','-target',target,'-std=c11','-fsyntax-only','Probe.c',refuse=True)
        out['device_header_refusals'].append(target)
    Path('inc-public').mkdir()
    for name in ['module.modulemap','HIAWeighted.h']:
        (Path('inc-public')/name).write_bytes((Path('inc')/name).read_bytes())
    root=Path('HIAWeighted.xcframework')
    run(*args,'-output',str(root))
    plist=plistlib.loads((root/'Info.plist').read_bytes())
    items=plist['AvailableLibraries']
    check(len(items)==2 and {x.get('SupportedPlatformVariant') for x in items}=={None,'simulator'},'variants')
    for row in items:
        label='sim' if row.get('SupportedPlatformVariant') else 'device'
        check(row['SupportedPlatform']=='ios' and row['SupportedArchitectures']==['arm64'],'platform')
        d=root/row['LibraryIdentifier']
        check((d/row['LibraryPath']).read_bytes()==(Path(label)/'libHIAWeighted.a').read_bytes(),'library')
        for name in ['module.modulemap','HIAWeighted.h']:
            check((d/row['HeadersPath']/name).read_bytes()==(Path('inc-public')/name).read_bytes(),'header')
    # Xcode may return the two library records in either order.
    items.sort(key=lambda e:e['LibraryIdentifier'])
    (root/'Info.plist').write_bytes(plistlib.dumps(plist,fmt=plistlib.FMT_XML,sort_keys=True))
    check(plist==plistlib.loads((root/'Info.plist').read_bytes()),'normalized metadata')
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w') as z:
        for f in sorted(p for p in root.rglob('*') if p.is_file()):
            check(not f.is_symlink(),'symlink')
            info=zipfile.ZipInfo(str(f))
            info.external_attr=0o100644<<16
            z.writestr(info,f.read_bytes())
    out.update(xcframework_bytes=len(buf.getvalue()),sha256=digest(buf.getvalue()))
    return out,buf.getvalue()

if __name__=='__main__':
    os.umask(0o077)
    inputs={k:base64.b64decode(v,validate=True) for k,v in json.load(sys.stdin).items()}
    old=Path.cwd()
    with tempfile.TemporaryDirectory(prefix="hia-apple-") as tmp:
        os.chdir(Path(tmp).resolve())
        try:
            observation,payload=build(inputs)
        finally:
            os.chdir(old)
    print(json.dumps(observation,sort_keys=True))
    print(base64.b64encode(payload).decode())
