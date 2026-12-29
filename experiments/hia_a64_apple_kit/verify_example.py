"""Validate an exact HIACombine example XCFramework ZIP with Python's standard library."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import plistlib
import sys
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from apple_check import TARGETS, need, read_library

ROOT = "HIACombine.xcframework/"
LIBRARY = "libHIACombine.a"
HEADERS = {
    "HIACombine.h":"d94b20804abcd47ee906c5669ce853d5cdad0859db64b0f32427be397b3e0371",
    "module.modulemap":"b2d315663a3e2f09eea649288792ad9141d45079b94012934af7713fa17403ce",
}
LIBS = {
    1:"0fd2ae405bd9ef838d6aa85659b4774c56297adcad48a6998c70ef4cbe0266b6",
    2:"80a34ef3af552f948dc81c6f9dc910780b6fe22ac30bd0b024a16f98dc57366a",
    7:"970cf1d0bd6538b2985fdc304a61e4a17613754b42b96f675ce5a15a3cf0268b",
}
ZIP = "ed4ae8a81931978af87054140dd4407690b0bd3ee566d7942257b2c8c7da47aa"
LEAF = bytes.fromhex("0000018b 001c4092 c0035fd6")


def digest(data):
    return sha256(data).hexdigest()


def metadata():
    libraries = []
    for target,(_,_,_,identifier) in TARGETS.items():
        entry = dict(LibraryIdentifier=identifier,LibraryPath=LIBRARY,HeadersPath="Headers",
                     SupportedArchitectures=["arm64"],SupportedPlatform="macos" if target==1 else "ios")
        if target==7:
            entry["SupportedPlatformVariant"] = "simulator"
        libraries.append(entry)
    return dict(AvailableLibraries=libraries,CFBundlePackageType="XFWK",XCFrameworkFormatVersion="1.0")


def archive(entries):
    out = BytesIO()
    with ZipFile(out,"w",allowZip64=False) as z:
        for name,data in sorted(entries.items()):
            item = ZipInfo(name,date_time=(1980,1,1,0,0,0))
            item.create_system = 3
            item.external_attr = 0o100644<<16
            z.writestr(item,data)
    return out.getvalue()


def build(libs,headers):
    need(set(libs)==set(TARGETS) and set(headers)==set(HEADERS),"complete slice inventory")
    files = {ROOT+"Info.plist":plistlib.dumps(metadata(),fmt=plistlib.FMT_XML)}
    for target,(_,_,_,identifier) in TARGETS.items():
        directory = ROOT+identifier+"/"
        body = read_library(libs[target],target)[1]
        need(body==LEAF and digest(libs[target])==LIBS[target],"locked platform and u8 addition")
        files[directory+LIBRARY] = libs[target]
        for name,expected in HEADERS.items():
            need(digest(headers[name])==expected,"header "+name)
            files[directory+"Headers/"+name] = headers[name]
    return archive(files)


def verify(raw):
    need(len(raw)<65536 and digest(raw)==ZIP,"unrecognized example ZIP")
    with ZipFile(BytesIO(raw)) as z:
        need(plistlib.loads(z.read(ROOT+"Info.plist"))==metadata(),"XCFramework slice definitions")
        libs,headers = {},{}
        for target,(_,_,_,identifier) in TARGETS.items():
            directory = ROOT+identifier+"/"
            libs[target] = z.read(directory+LIBRARY)
            for name in HEADERS:
                data = z.read(directory+"Headers/"+name)
                need(headers.setdefault(name,data)==data,"same public headers for all targets")
        need(build(libs,headers)==raw,"canonical ZIP")
        return libs,headers


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zipfile",type=Path)
    args = parser.parse_args()
    with args.zipfile.open("rb") as stream:
        raw = stream.read(65536)
    libs,_ = verify(raw)
    print(digest(raw),"HIACombine.xcframework.zip")
    for target,data in libs.items():
        print(digest(data),TARGETS[target][1])
