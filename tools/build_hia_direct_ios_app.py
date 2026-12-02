#!/usr/bin/env python3
"""Build unsigned device-only iOS apps from a pinned direct Apple object bundle.

Apple clang/linker build only the C caller, UIKit shell and final container.
The complete SHA business payload is the separately pinned directly emitted
Mach-O object. This command never signs, provisions, installs or launches an app.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import types
import json
from pathlib import Path
import platform
import plistlib
import struct
import subprocess
import sys

APP_SOURCE = r'''
#import <Foundation/Foundation.h>
#import <UIKit/UIKit.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/sysctl.h>
#include <unistd.h>

extern int hia_apple_cli_main(int, char **);

static void need(BOOL ok, NSString *why) {
    if (!ok) { fprintf(stderr, "HIA_IOS_CONTROL: %s\n", why.UTF8String); exit(125); }
}
static NSString *hex(NSData *data) {
    const unsigned char *bytes = data.bytes;
    NSMutableString *result = [NSMutableString stringWithCapacity:data.length * 2];
    for (NSUInteger i = 0; i < data.length; ++i) [result appendFormat:@"%02x", bytes[i]];
    return result;
}
static NSData *invoke(NSString *path, NSArray<NSString *> *args) {
    need(args.count == 1 || args.count == 2, @"finite caller argv");
    char *argv[4] = {"hia-direct-sha", NULL, NULL, NULL};
    for (NSUInteger i = 0; i < args.count; ++i) argv[i + 1] = (char *)args[i].UTF8String;
    need(fflush(stdout) == 0, @"flush before captured caller");
    int saved = dup(STDOUT_FILENO);
    int output = open(path.fileSystemRepresentation, O_CREAT | O_WRONLY | O_TRUNC, 0600);
    need(saved >= 0 && output >= 0 && dup2(output, STDOUT_FILENO) >= 0, @"capture caller output");
    close(output);
    int code = hia_apple_cli_main((int)args.count + 1, argv);
    need(fflush(stdout) == 0 && dup2(saved, STDOUT_FILENO) >= 0, @"restore caller output");
    close(saved); need(code == 0, @"direct caller failed");
    NSData *data = [NSData dataWithContentsOfFile:path];
    need(data != nil, @"complete captured caller bytes");
    return data;
}
static NSDictionary *run_requests(void) {
    NSFileManager *fs = NSFileManager.defaultManager;
    NSString *documents = [NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES) firstObject];
    need(documents != nil, @"Documents directory");
    NSError *error = nil;
    [fs createDirectoryAtPath:documents withIntermediateDirectories:YES attributes:nil error:&error];
    need(error == nil, @"create durable request directory");
    NSBundle *bundle = NSBundle.mainBundle;
    NSData *original = [NSData dataWithContentsOfFile:[bundle pathForResource:@"requests" ofType:@"json"]];
    NSDictionary *expected = [NSJSONSerialization JSONObjectWithData:
        [NSData dataWithContentsOfFile:[bundle pathForResource:@"expected" ofType:@"json"]] options:0 error:&error];
    need(original != nil && expected != nil && error == nil, @"bundled request oracle");
    NSString *savedPath = [documents stringByAppendingPathComponent:@"requests.json"];
    BOOL resumed = [fs fileExistsAtPath:savedPath];
    if (!resumed) need([original writeToFile:savedPath options:NSDataWritingAtomic error:&error], @"save original requests");
    NSData *saved = [NSData dataWithContentsOfFile:savedPath];
    need([saved isEqualToData:original], @"saved request identity differs from frozen business");
    NSArray *requests = [NSJSONSerialization JSONObjectWithData:saved options:0 error:&error];
    need([requests isKindOfClass:NSArray.class] && requests.count == 11 && error == nil, @"eleven saved requests");
    NSString *counterPath = [documents stringByAppendingPathComponent:@"launch-count.json"];
    NSNumber *previous = @0;
    if ([fs fileExistsAtPath:counterPath]) {
        id row = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:counterPath]
                                               options:NSJSONReadingFragmentsAllowed error:&error];
        need([row isKindOfClass:NSNumber.class] && error == nil, @"launch counter");
        previous = row;
    }
    unsigned long long count = previous.unsignedLongLongValue + 1;
    NSString *prefix = [NSString stringWithFormat:@"launch-%llu", count];
    NSString *inspectionPath = [documents stringByAppendingPathComponent:[prefix stringByAppendingString:@"-loaded.json"]];
    NSData *inspectionData = invoke(inspectionPath, @[@"--inspect"]);
    NSDictionary *inspection = [NSJSONSerialization JSONObjectWithData:inspectionData options:0 error:&error];
    need([inspection[@"readback_before_entry"] boolValue] && [inspection[@"protection"] intValue] == 5 &&
         [inspection[@"digest"] isEqual:expected[@"inspection_digest"]] && error == nil,
         @"complete before-entry readback and SHA result");
    NSMutableArray *results = [NSMutableArray array];
    for (NSDictionary *request in requests) {
        NSString *identifier = request[@"id"];
        need([identifier isKindOfClass:NSString.class] && [identifier hasPrefix:@"sha-"] &&
             identifier.length <= 16 && [identifier rangeOfString:@"/"].location == NSNotFound,
             @"closed saved request identifier");
        NSString *path = [documents stringByAppendingPathComponent:
                          [NSString stringWithFormat:@"%@-%@.bin", prefix, identifier]];
        NSData *result = invoke(path, @[[request[@"byte"] stringValue], [request[@"size"] stringValue]]);
        NSString *actual = hex(result);
        need(result.length == 32 && [actual isEqual:expected[@"digests"][identifier]], @"complete direct SHA digest");
        [results addObject:@{@"id":identifier, @"digest":actual}];
    }
    char model[128]; size_t modelBytes = sizeof(model);
    need(sysctlbyname("hw.machine", model, &modelBytes, NULL, 0) == 0, @"actual device model");
    NSDictionary *report = @{@"schema":@"hepta.hia.direct-ios-app-execution-component.v1",
       @"status":@"PASS_EXECUTION_COMPONENT", @"hardware_model":[NSString stringWithUTF8String:model],
       @"system_version":UIDevice.currentDevice.systemVersion, @"launch":@(count),
       @"resumed_saved_requests":@(resumed), @"build_version":[bundle objectForInfoDictionaryKey:@"CFBundleVersion"],
       @"core_sha256":[bundle objectForInfoDictionaryKey:@"HIACoreSHA256"],
       @"prepared_manifest_sha256":[bundle objectForInfoDictionaryKey:@"HIAPreparedManifestSHA256"],
       @"readback":inspection, @"results":results, @"network_recovery_qualified":@NO,
       @"hard_memory_budget_qualified":@NO, @"whole_native_delivery_qualified":@NO};
    NSData *reportData = [NSJSONSerialization dataWithJSONObject:report options:NSJSONWritingPrettyPrinted error:&error];
    need(reportData != nil && error == nil &&
         [reportData writeToFile:[documents stringByAppendingPathComponent:[prefix stringByAppendingString:@"-report.json"]]
                        options:NSDataWritingAtomic error:&error], @"save execution component report");
    NSData *counter = [NSJSONSerialization dataWithJSONObject:@(count) options:NSJSONWritingFragmentsAllowed error:&error];
    need(counter != nil && [counter writeToFile:counterPath options:NSDataWritingAtomic error:&error], @"save launch count");
    return report;
}

@interface HIAAppDelegate : UIResponder <UIApplicationDelegate>
@property(strong, nonatomic) UIWindow *window;
@end
@implementation HIAAppDelegate
- (BOOL)application:(UIApplication *)application didFinishLaunchingWithOptions:(NSDictionary *)options {
    self.window = [[UIWindow alloc] initWithFrame:UIScreen.mainScreen.bounds];
    UIViewController *view = [UIViewController new];
    view.view.backgroundColor = UIColor.systemBackgroundColor;
    UILabel *label = [[UILabel alloc] initWithFrame:CGRectInset(self.window.bounds, 24, 60)];
    label.numberOfLines = 0; label.text = @"Checking saved SHA requests...";
    [view.view addSubview:label]; self.window.rootViewController = view; [self.window makeKeyAndVisible];
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED, 0), ^{
        NSDictionary *report = run_requests();
        dispatch_async(dispatch_get_main_queue(), ^{
            label.text = [NSString stringWithFormat:@"SHA verification completed\n11 saved requests\nLaunch %@\nVersion %@",
                          report[@"launch"], report[@"build_version"]];
        });
    });
    return YES;
}
@end
int main(int argc, char **argv) {
    @autoreleasepool { return UIApplicationMain(argc, argv, nil, NSStringFromClass(HIAAppDelegate.class)); }
}
'''


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def build(bundle, expected, output):
    bundle, output = Path(bundle).resolve(), Path(output).resolve()
    if platform.system() != "Darwin":
        raise ValueError("Apple's installed device SDK is required")
    if output == bundle or bundle in output.parents:
        raise ValueError("app output must be outside the immutable prepared bundle")
    # Pin code bytes before importing the prepared helper; an unknown bundle must
    # never execute code merely to discover whether its manifest was authorized.
    manifest_raw = (bundle / "manifest.json").read_bytes()
    if len(expected) != 64 or sha256(manifest_raw).hexdigest() != expected:
        raise ValueError("the exact prepared manifest pin differs before helper import")
    pinned = json.loads(manifest_raw)
    helper = (bundle / "run_darwin.py").read_bytes()
    helper_pin = pinned["files"]["run_darwin.py"]
    if len(helper) != helper_pin["bytes"] or sha256(helper).hexdigest() != helper_pin["sha256"]:
        raise ValueError("prepared helper bytes differ before import")
    module = types.ModuleType("hia_apple_bundle_reader")
    module.__file__ = str(bundle / "run_darwin.py")
    exec(compile(helper, module.__file__, "exec"), module.__dict__)
    manifest, files = module.read_bundle(bundle, expected)
    if files["build_ios_app.py"] != Path(__file__).read_bytes():
        raise ValueError("executing iOS packager differs from the prepared source")
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.direct-ios-unsigned-build.v1", "status": "FAIL",
              "prepared_manifest_sha256": expected, "source": manifest["source"], "apps": [],
              "claims": {"signed": False, "provisioned": False, "installed": False, "executed": False,
                         "loaded_bytes_verified": False, "network_recovery_qualified": False,
                         "llvm_business_codegen_used": False, "apple_container_toolchain_used": True}}
    def command(label, argv):
        result = subprocess.run(argv, cwd=output, capture_output=True, timeout=60)
        (output / (label + ".stdout")).write_bytes(result.stdout)
        (output / (label + ".stderr")).write_bytes(result.stderr)
        (output / (label + ".command.json")).write_bytes(canonical({
            "argv": argv, "returncode": result.returncode,
            "stdout_sha256": sha256(result.stdout).hexdigest(), "stderr_sha256": sha256(result.stderr).hexdigest()}))
        if result.returncode:
            raise ValueError(label + " failed: " + result.stderr.decode(errors="replace")[:2000])
        return result.stdout
    try:
        sdk = command("sdk", ["/usr/bin/xcrun", "--sdk", "iphoneos", "--show-sdk-path"]).decode().strip()
        report["sdk"] = sdk
        report["compiler"] = command("compiler", ["/usr/bin/xcrun", "--sdk", "iphoneos", "clang", "--version"]).decode()
        (output / "caller.c").write_bytes(files["harness.c"])
        (output / "app.m").write_text(APP_SOURCE)
        clang = ["/usr/bin/xcrun", "--sdk", "iphoneos", "clang", "-target", "arm64-apple-ios16.0",
                 "-isysroot", sdk, "-O2"]
        command("caller", clang + ["-std=c11", "-D_DARWIN_C_SOURCE", "-Dmain=hia_apple_cli_main",
                                  "-c", str(output / "caller.c"), "-o", str(output / "caller.o")])
        command("app-shell", clang + ["-fobjc-arc", "-c", str(output / "app.m"), "-o", str(output / "app.o")])
        oracle = {"inspection_digest": sha256(b"aaa").hexdigest(),
                  "digests": {r["id"]: sha256(bytes([r["byte"]]) * r["size"]).hexdigest()
                              for r in json.loads(files["requests.json"])}}
        for metadata in manifest["objects"]:
            if metadata["target"] != "arm64-apple-ios16.0": continue
            version = metadata["version"]
            app = output / ("HiaDirectSHA-v" + str(version) + ".app"); app.mkdir()
            obj = output / metadata["name"]; obj.write_bytes(files[metadata["name"]])
            executable = app / "HiaDirectSHA"
            command("link-v" + str(version), clang + [str(output / "caller.o"), str(output / "app.o"),
                str(obj), "-framework", "UIKit", "-framework", "Foundation", "-framework", "CoreGraphics",
                "-Wl,-no_adhoc_codesign", "-o", str(executable)])
            raw = executable.read_bytes()
            cursor, signatures, platforms = 32, 0, []
            for _ in range(struct.unpack_from("<I", raw, 16)[0]):
                kind, size = struct.unpack_from("<II", raw, cursor)
                if kind == 0x1D: signatures += 1
                if kind == 0x32: platforms.append(struct.unpack_from("<I", raw, cursor + 8)[0])
                cursor += size
            if signatures or platforms != [2]:
                raise ValueError("unsigned device-only Mach-O boundary differs")
            file_check = module.validate_loaded_payload(raw, files[metadata["name"]], metadata)
            if file_check["complete_loaded_bytes_equal_final_file"]:
                raise AssertionError("unexecuted iOS file cannot claim a live readback")
            info = {"CFBundleIdentifier": "org.trillionnium.hia.directhash",
                    "CFBundleExecutable": "HiaDirectSHA", "CFBundleName": "HIA Direct SHA",
                    "CFBundleDisplayName": "HIA Direct SHA", "CFBundlePackageType": "APPL",
                    "CFBundleSupportedPlatforms": ["iPhoneOS"], "UIRequiredDeviceCapabilities": ["arm64"],
                    "CFBundleVersion": str(version), "CFBundleShortVersionString": "1.0",
                    "MinimumOSVersion": "16.0", "LSRequiresIPhoneOS": True,
                    "UIDeviceFamily": [1, 2], "UISupportedInterfaceOrientations": ["UIInterfaceOrientationPortrait"],
                    "UILaunchScreen": {}, "UIFileSharingEnabled": True,
                    "LSSupportsOpeningDocumentsInPlace": True,
                    "HIACoreSHA256": metadata["core_sha256"], "HIAPreparedManifestSHA256": expected}
            (app / "Info.plist").write_bytes(plistlib.dumps(info, sort_keys=True))
            (app / "requests.json").write_bytes(files["requests.json"])
            (app / "expected.json").write_bytes(canonical(oracle))
            report["apps"].append({"version": version, "path": str(app), "core_sha256": metadata["core_sha256"],
                "object_sha256": metadata["object_sha256"], "final_macho_sha256": sha256(raw).hexdigest(),
                "final_macho_bytes": len(raw), "file_payload_check": file_check,
                "files": {p.name: {"bytes": p.stat().st_size, "sha256": sha256(p.read_bytes()).hexdigest()}
                          for p in sorted(app.iterdir())}})
        if len(report["apps"]) != 2: raise ValueError("both v8/v9 device packages are required")
        module.read_bundle(bundle, expected)
        report["status"] = "UNSIGNED_DEVICE_PACKAGES_PREPARED_NOT_EXECUTED"
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    (output / "ios-build.json").write_bytes(canonical(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", required=True, type=Path)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    report = build(args.bundle, args.manifest_sha256, args.output)
    print(json.dumps({key: report[key] for key in report if key != "apps"}, sort_keys=True))
    return 0 if report["status"] == "UNSIGNED_DEVICE_PACKAGES_PREPARED_NOT_EXECUTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
