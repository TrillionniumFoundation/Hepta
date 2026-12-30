"""Build unsigned phone packages and run the shared test entry locally on Apple Silicon."""
import argparse
import json
from pathlib import Path
import platform
import plistlib
import struct
import sys
import tempfile
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE, collect, flags, inputs, need, runner, setup, sha, verify

PACKAGE = "io.hepta.portable"
APP = "HeptaCheck"
ENTRY = "Java_io_hepta_portable_AppKernel_receipt"


def archive(path, entries):
    with zipfile.ZipFile(path,"x") as z:
        for label,data,mode,method in entries:
            info = zipfile.ZipInfo(label)
            info.external_attr=(0o100000|mode)<<16
            z.writestr(info,data,compress_type=method)


def apple_tools(run, key, triple):
    xcrun = ("/usr/bin/xcrun","--no-cache","--sdk",key)
    cc = run(*xcrun,"--find","clang").decode().strip()
    root = run(*xcrun,"--show-sdk-path").decode().strip()
    version = run(*xcrun,"--show-sdk-version").decode().strip()
    return cc,["-target",triple,"-isysroot",root],version


def macos(work,run,body,out):
    cc,options,version = apple_tools(run,"macosx","arm64-apple-macos13.0")
    run(cc,*options,*flags("macos-arm64"),"probe.c","console.c","macos.o","-o","check")
    image = (work/"check").read_bytes()
    symbols, _ = verify.inspect(image,"macosx",2)
    need(symbols["_mix_bytes"].startswith(body) and "_main" in symbols, "Mac executable symbols")
    raw = run(work/"check",*collect.CODES)
    collect.check_batch(raw,"macos-arm64")
    for bad in ("","0123456789abcdeG","0123456789abcdeff"):
        need(run(work/"check",bad,expected=3)==b"","invalid challenge accepted")
    (out/"macos-arm64.json").write_bytes(raw.splitlines()[0]+b"\n")
    return dict(sdk=version, image_sha256=sha(image), receipts_sha256=sha(raw), rejected=3,
                checks=9*len(collect.CODES), arm64_text=sha(body))


def java_args(work,jdk):
    return [jdk/"bin/java","-XX:-UsePerfData","-Duser.home="+str(work),"-Djava.io.tmpdir="+str(work)]


def ios(work,run,body,out):
    cc,options,version = apple_tools(run,"iphoneos","arm64-apple-ios16.0")
    run(cc,*options,*flags("ios-arm64"),"-c","probe.c","-o","ios-probe.o")
    run(cc,*options,"-O2","-fobjc-arc","-Wall","-Werror","App.m","ios-probe.o","ios.o",
        "-framework","Foundation","-framework","UIKit","-Wl,-no_adhoc_codesign,-fatal_warnings","-o",APP)
    image = (work/APP).read_bytes()
    symbols, details = verify.inspect(image,"iphoneos",2)
    need("_main" in symbols and "_hia_probe" in symbols and symbols["_mix_bytes"].startswith(body),
         "app entry and HIA symbols")
    need(not details["has_signature_command"] and b"_UIApplicationMain\0" in image and
         b"UIKit.framework/UIKit" in image, "unsigned UIKit executable")
    plist = dict(CFBundleExecutable=APP,CFBundleIdentifier=PACKAGE,CFBundleName=APP,
                 CFBundleDisplayName="HIA local check",CFBundlePackageType="APPL",
                 CFBundleInfoDictionaryVersion="6.0",CFBundleShortVersionString="1.0",
                 CFBundleVersion="1",CFBundleDevelopmentRegion="en",LSRequiresIPhoneOS=True,
                 MinimumOSVersion="16.0",UIDeviceFamily=[1],UILaunchScreen={},
                 CFBundleSupportedPlatforms=["iPhoneOS"],UIRequiredDeviceCapabilities=["arm64"],
                 UISupportedInterfaceOrientations=["UIInterfaceOrientationPortrait"],
                 UIApplicationSceneManifest=dict(UIApplicationSupportsMultipleScenes=False,
                   UISceneConfigurations=dict(UIWindowSceneSessionRoleApplication=[
                     dict(UISceneConfigurationName="Check",UISceneDelegateClassName="TestScene")])))
    prefix = APP+".app/"
    dest = out/(APP+"-unsigned.app.zip")
    archive(dest,[(prefix+APP,image,0o755,zipfile.ZIP_DEFLATED),
                  (prefix+"Info.plist",plistlib.dumps(plist),0o644,zipfile.ZIP_DEFLATED)])
    with zipfile.ZipFile(dest) as z:
        need(len(z.infolist())==2 and z.read(prefix+APP)==image and
             z.getinfo(prefix+APP).external_attr>>16&0o111==0o111 and
             plistlib.loads(z.read(prefix+"Info.plist"))==plist,"app archive readback")
    return dict(details,sdk_version=version, archive_sha256=sha(dest.read_bytes()),
                arm64_text=sha(body), execution=None)


def check_dex(data):
    """Read the DEX class_data and verify that the bridge is a static native method."""
    def uleb(pos):
        val=0
        for shift in range(0,35,7):
            x=data[pos]
            pos+=1
            val|=(x&127)<<shift
            if not x&128:
                return val,pos
        raise ValueError("DEX ULEB")
    def words(at,n=1):
        return struct.unpack_from("<"+"I"*n,data,at)

    need(data[:4]==b"dex\n" and words(32)[0]==len(data),"DEX magic and length")
    ns, strings, nt, types = words(56,4)
    nm,methods,nc,classes = words(88,4)
    def label(i):
        need(i<ns,"DEX string")
        start=uleb(words(strings+4*i)[0])[1]
        return data[start:data.index(0,start)]
    def typename(i):
        need(i<nt,"DEX type")
        return label(words(types+4*i)[0])

    found=set()
    for i in range(nc):
        idx,_,_,_,_,_,items,_=words(classes+32*i,8)
        t=typename(idx)
        if t==b"Lio/hepta/portable/MainActivity;":
            found.add("activity")
        if t!=b"Lio/hepta/portable/AppKernel;":
            continue
        static,items=uleb(items)
        instance,items=uleb(items)
        direct,items=uleb(items)
        _,items=uleb(items)
        for _ in range(2*(static+instance)):
            _,items=uleb(items)
        method=0
        for _ in range(direct):
            delta,items=uleb(items)
            method+=delta
            flags_,items=uleb(items)
            code,items=uleb(items)
            need(method<nm,"DEX method index")
            cls,proto,ni=struct.unpack_from("<HHI",data,methods+8*method)
            if label(ni)==b"receipt":
                np,protos=words(72,2)
                need(proto<np and cls==idx and flags_&0x109==0x109 and code==0,"native method")
                _,ret,args=words(protos+12*proto,3)
                param=struct.unpack_from("<H",data,args+4)[0]
                need(words(args)[0]==1 and typename(ret)==typename(param)==b"Ljava/lang/String;",
                     "JNI signature")
                found.add("native")
    need(found=={"activity","native"},"DEX inventory")


def android(work,run,sdk,jdk,ndk,body,out):
    bt = sdk/"build-tools/34.0.0"
    jar = sdk/"platforms/android-34/android.jar"
    clang = ndk/"toolchains/llvm/prebuilt/darwin-x86_64/bin/aarch64-linux-android24-clang"
    run(clang,*flags("android-arm64"),"-fPIC","-shared","probe.c","bridge.c","android.o",
        "-Wl,-soname,libhia_example.so,-z,defs,-z,relro,-z,now,-z,noexecstack,-z,max-page-size=16384",
        "-o","libhia_example.so")
    image = (work/"libhia_example.so").read_bytes()
    syms,_,info = verify.android_elf.parse(image,["mix_bytes","hia_probe",ENTRY],shared=True)
    need(syms["mix_bytes"]==body,"linked Android text")
    run(jdk/"bin/javac","-J-XX:-UsePerfData","-J-Duser.home="+str(work),"--release","8",
        "-classpath",jar,"-d","mobile","AppKernel.java","MainActivity.java")
    classes = sorted((work/"mobile").rglob("*.class"))
    run(*java_args(work,jdk),"-cp",bt/"lib/d8.jar","com.android.tools.r8.D8","--release",
        "--min-api","24","--lib",jar,"--output","dex",*classes)
    dex=(work/"dex/classes.dex").read_bytes()
    check_dex(dex)
    run(bt/"aapt2","link","-I",jar,"--manifest","AndroidManifest.xml","-o","base.apk")
    lib="lib/arm64-v8a/libhia_example.so"
    with zipfile.ZipFile(work/"base.apk") as base:
        entries = [(p.filename,base.read(p),0o644,p.compress_type) for p in base.infolist()]
    archive(work/"packed.apk",entries+[("classes.dex",dex,0o644,zipfile.ZIP_DEFLATED),
                                       (lib,image,0o644,zipfile.ZIP_DEFLATED)])
    dest = out/(APP+"-unsigned.apk")
    run(bt/"zipalign","4","packed.apk",dest)
    run(bt/"zipalign","-c","4",dest)
    with zipfile.ZipFile(dest) as z:
        need(z.testzip() is None and z.read(lib)==image and z.read("classes.dex")==dex,
             "APK entry readback")
        need(set(z.namelist())=={"classes.dex",lib,"AndroidManifest.xml","resources.arsc"} and
             len(z.infolist())==4 and b"APK Sig Block 42" not in dest.read_bytes(),"unexpected APK entry")
    meta = run(bt/"aapt","dump","badging",dest).decode()
    for text in ("package: name='"+PACKAGE+"'","sdkVersion:'24'","targetSdkVersion:'34'",
                 "launchable-activity: name='"+PACKAGE+".MainActivity'","native-code: 'arm64-v8a'"):
        need(text in meta,"manifest "+text)
    need("uses-permission:" not in meta,"expected zero requested permissions")
    return dict(info,min_api=24,target_sdk=34,build_tools="34.0.0",abi="arm64-v8a",
                signed=False,requested_permissions=[],dex_native_method="AppKernel.receipt(String)",
                native_symbol=ENTRY,dex_sha256=sha(dex),arm64_text=sha(body),
                so_sha256=sha(image),apk_sha256=sha(dest.read_bytes()),execution=None)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("sdk","ndk","jdk","packet","out"):
        p.add_argument("--"+arg,type=Path,required=True)
    opts = p.parse_args()
    need(sys.platform=="darwin" and platform.machine()=="arm64","Apple Silicon host")
    files,body=inputs(opts.packet)
    out = opts.out.resolve()
    out.mkdir(mode=0o700)
    sdk,jdk,ndk=opts.sdk.resolve(),opts.jdk.resolve(),opts.ndk.resolve()
    with tempfile.TemporaryDirectory(prefix="hia-mobileapp-") as tmp:
        work=setup(tmp,files)
        for name in ("bridge.c","App.m","AppKernel.java","console.c","MainActivity.java","AndroidManifest.xml"):
            (work/name).write_bytes((HERE/name).read_bytes())
        for d in ("mobile","dex"):
            (work/d).mkdir()
        run=runner(work,jdk)
        print("local macOS",file=sys.stderr)
        mac=macos(work,run,body,out)
        print("device iOS",file=sys.stderr)
        ios_result=ios(work,run,body,out)
        print("Android",file=sys.stderr)
        apk=android(work,run,sdk,jdk,ndk,body,out)
        report = dict(android=apk,ios=ios_result,mac=mac,source=collect.SOURCE,
                      packet=collect.PACKET,mobile_executed=False,deployed=False)
        print(json.dumps(report,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
