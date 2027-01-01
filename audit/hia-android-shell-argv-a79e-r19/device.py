"""Independent private test APK A->B->exact-A observation. No Android Worker claim."""
from __future__ import annotations
import argparse, hashlib, importlib.util, io, json, os, re, shlex, stat, sys, time, zipfile
from pathlib import Path
SCHEMA = "hepta.audit.android-private-version-restore.v1"
SCHEMA_SDK34 = "hepta.audit.android-private-version-restore.v2"
DUMP_SDK34 = "aapt2-build-tools-34.0.0-xmltree.v1"
PROBE_AFTER_SHA = "c090a94354920944fe2c9fc417f85a15ad4fb8d6459175a7033722524d1dd293"
WHOLE_SECONDS, CLEANUP_RESERVE, APK_LIMIT = 900, 90, 32 * 1024 * 1024
PACKAGE = re.compile(r"org\.hepta\.qualification\.run[0-9a-f]{20}\Z")
STAGE = re.compile(r"/data/local/tmp/hia-private-restore-[0-9a-f]{24}\Z")
DIGEST, GIT = re.compile(r"[0-9a-f]{64}\Z"), re.compile(r"[0-9a-f]{40}\Z")
class Refused(ValueError): pass
class UnknownEffect(RuntimeError): pass
def require(value, message):
    if not value: raise Refused(message)
def exact(value, keys, label):
    require(type(value) is dict and set(value) == set(keys), label + ": closed fields")
def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                       allow_nan=False) + "\n").encode()
def digest(raw): return hashlib.sha256(raw).hexdigest()
def same(a, b): return wire(a) == wire(b)
def document(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def reject(_): raise Refused("nonfinite JSON")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=reject)
def fresh_file(path, raw, mode=0o600):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, "short evidence write")
            view = view[count:]
        os.fsync(fd)
    finally: os.close(fd)

PHYSICAL = ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")
def ordinary_bytes(path, limit):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, "canonical absolute file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= limit, "bounded single-link regular file")
        chunks, total = [], 0
        while block := os.read(fd, min(1 << 20, limit + 1 - total)):
            chunks.append(block); total += len(block)
            require(total <= limit, "file growth exceeded bound")
        after = os.fstat(fd)
        a, b = ([getattr(s, key) for key in PHYSICAL] for s in (before, after))
        final = path.lstat()
        require(a == b and total == before.st_size
                and b == [getattr(final, key) for key in PHYSICAL], "file identity changed")
        return b"".join(chunks), dict(zip(PHYSICAL, b))
    finally: os.close(fd)

def publication_result(output, report, started, whole_seconds, success_statuses, summary, clock):
    """Admit success only after the immutable report, FINAL and stdout publication.

    REPORT retains the original observation even if publication crosses the
    original deadline.  FINAL must be consumed together with the actual zero
    process exit: a late FINAL or stdout write cannot grant success.
    """
    raw, physical = ordinary_bytes(output/"REPORT.json",32*1024*1024)
    require(raw == wire(report),"complete published report differs")
    after_report = clock()-started
    status = report["status"] if after_report < whole_seconds else "FAIL"
    final = {"schema":"hepta.audit.android-report-publication.v1",
             "status":status,"reported_status":report["status"],
             "whole_seconds":whole_seconds,"elapsed_after_report":after_report,
             "report":{"path":str(output/"REPORT.json"),"bytes":len(raw),"sha256":digest(raw)},
             "report_physical":physical,"requires_actual_zero_process_exit":True}
    expected_final = wire(final)
    fresh_file(output/"FINAL.json",expected_final)
    actual_final,_ = ordinary_bytes(output/"FINAL.json",1024*1024)
    require(actual_final == expected_final,"complete published FINAL differs")
    after_final = clock()-started
    failure_written = False
    if after_report >= whole_seconds or after_final >= whole_seconds:
        status = "FAIL"
        fresh_file(output/"PUBLICATION_FAILURE.json",wire({
            "schema":"hepta.audit.android-report-publication-failure.v1",
            "status":"FAIL","whole_deadline_expired":True,
            "whole_seconds":whole_seconds,"elapsed_after_report":after_report,
            "elapsed_after_final":after_final,"reported_status":report["status"],
            "final_sha256":digest(actual_final)}))
        failure_written = True
    print(json.dumps({**summary,"status":status,"report":str(output/"REPORT.json")},
                     sort_keys=True),flush=True)
    after_stdout = clock()-started
    if after_stdout >= whole_seconds:
        if not failure_written:
            fresh_file(output/"PUBLICATION_FAILURE.json",wire({
                "schema":"hepta.audit.android-report-publication-failure.v1",
                "status":"FAIL","whole_deadline_expired":True,
                "whole_seconds":whole_seconds,"elapsed_after_report":after_report,
                "elapsed_after_final":after_final,"elapsed_after_stdout":after_stdout,
                "reported_status":report["status"],"final_sha256":digest(actual_final)}))
        return 1
    return 0 if status in success_statuses else 1

def ref_shape(ref, limit):
    exact(ref, {"path","bytes","sha256"}, "pin")
    require(type(ref["path"]) is str and Path(ref["path"]).is_absolute()
            and ".." not in Path(ref["path"]).parts
            and type(ref["bytes"]) is int and 0 <= ref["bytes"] <= limit
            and type(ref["sha256"]) is str and DIGEST.fullmatch(ref["sha256"]), "typed full-file pin")

def pinned(ref, limit=APK_LIMIT):
    ref_shape(ref, limit)
    exact(ref, {"path","bytes","sha256"}, "pin")
    require(type(ref["bytes"]) is int and 0 <= ref["bytes"] <= limit
            and type(ref["sha256"]) is str and DIGEST.fullmatch(ref["sha256"]), "typed file pin")
    raw, physical = ordinary_bytes(ref["path"], limit)
    require(len(raw) == ref["bytes"] and digest(raw) == ref["sha256"], "full file pin differs")
    return raw, physical
def checked_plan(p):
    sdk34 = type(p) is dict and p.get("schema") == SCHEMA_SDK34
    keys = {"schema","ready","operation_key","source","tools","device","package",
            "signer_sha256","generations","device_directory","tool_dependencies","build_evidence","java_home"}
    if sdk34: keys.add("manifest_dump_profile")
    exact(p, keys, "plan")
    require(p["schema"] in (SCHEMA, SCHEMA_SDK34) and p["ready"] is True, "explicit ready plan required")
    if sdk34:
        require(p["manifest_dump_profile"] == DUMP_SDK34, "explicit SDK34 manifest profile")
    require(type(p["operation_key"]) is str and
            re.fullmatch(r"android-private-[a-z0-9-]{16,100}", p["operation_key"]), "stable operation key")
    require(type(p["package"]) is str and PACKAGE.fullmatch(p["package"]), "private package namespace")
    require(type(p["device_directory"]) is str and STAGE.fullmatch(p["device_directory"]), "private stage")
    require(type(p["signer_sha256"]) is str and DIGEST.fullmatch(p["signer_sha256"]), "one signer")
    s = p["source"]
    exact(s, {"commit","tree","root","raw_commit","manifest"}, "source")
    require(type(s["commit"]) is str and GIT.fullmatch(s["commit"])
            and type(s["tree"]) is str and GIT.fullmatch(s["tree"]), "actual source commit/tree")
    exact(p["tools"], {"adb","aapt2","apksigner","java"}, "tools")
    for row in p["tools"].values():
        exact(row, {"invocation_path","resolved_binary","sha256"}, "tool")
        require(type(row["sha256"]) is str and DIGEST.fullmatch(row["sha256"]), "tool digest")
    require(type(p["java_home"]) is str and Path(p["java_home"]).is_absolute(), "explicit Java home")
    d = p["device"]
    exact(d, {"transport_id","binding_sha256","user_id","api","abi"}, "device")
    require(type(d["transport_id"]) is int and d["transport_id"] > 0
            and type(d["user_id"]) is int and 0 <= d["user_id"] <= 21474
            and type(d["api"]) is int and d["api"] == 36 and d["abi"] == "arm64-v8a"
            and type(d["binding_sha256"]) is str and DIGEST.fullmatch(d["binding_sha256"]),
            "explicit actual API36 transport/user/boot")
    exact(p["generations"], {"A","B"}, "generations")
    for name, version in (("A",1),("B",2)):
        g = p["generations"][name]
        exact(g, {"apk","version_code","version_name","marker","members","manifest_dump","build_record"}, "generation")
        require(type(g["version_code"]) is int and g["version_code"] == version
                and g["marker"] == name and g["version_name"] == "hia-private-" + name, "version binding")
        require(type(g["members"]) is dict and 1 <= len(g["members"]) <= 128, "APK members")
        for member, sha in g["members"].items():
            require(type(member) is str and member and not member.startswith("/")
                    and ".." not in Path(member).parts and type(sha) is str and DIGEST.fullmatch(sha),
                    "ordinary APK member pin")
    for g in p["generations"].values():
        for key in ("apk","manifest_dump","build_record"): ref_shape(g[key],APK_LIMIT)
    for key in ("raw_commit","manifest"): ref_shape(s[key],8*1024*1024)
    require(type(s["root"]) is str and Path(s["root"]).is_absolute(), "explicit source root")
    ref_shape(p["build_evidence"],APK_LIMIT)
    require(p["generations"]["A"]["apk"]["sha256"] != p["generations"]["B"]["apk"]["sha256"],
            "different exact APK versions")
    require(type(p["tool_dependencies"]) is list and 1 <= len(p["tool_dependencies"]) <= 10000,
            "explicit tool dependency closure")
    for row in p["tool_dependencies"]: ref_shape(row,512*1024*1024)
    for row in p["tools"].values():
        require(all(type(row[k]) is str and Path(row[k]).is_absolute()
                    for k in ("invocation_path","resolved_binary")), "absolute tool paths")
    return p

def apk_members(raw, expected):
    require(0 < len(raw) <= APK_LIMIT, "bounded APK")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        require(len(entries) == len({x.filename for x in entries}) <= 128, "duplicate APK member")
        require(all(not x.is_dir() and not x.flag_bits & 1 for x in entries), "ordinary APK members")
        require(sum(x.file_size for x in entries) <= APK_LIMIT, "APK expanded extent")
        actual = {x.filename: digest(archive.read(x)) for x in entries}
    require(same(actual, expected), "complete APK member bytes differ")
    require({"classes.dex","AndroidManifest.xml","lib/arm64-v8a/libhia_probe.so"} <= set(actual),
            "actual Android payload missing")
    return actual

def signer_from_output(text):
    require("Verified using v2 scheme (APK Signature Scheme v2): true" in text
            and "Verified using v3 scheme (APK Signature Scheme v3): true" in text, "v2/v3 signatures required")
    rows = re.findall(r"^Signer #([0-9]+) certificate SHA-256 digest: ([0-9a-fA-F]{64})$", text, re.M)
    require(len(rows) == 1 and rows[0][0] == "1", "exactly one APK signer")
    require(not re.search(r"^Signer #[2-9]|^Source Stamp Signer", text, re.M), "extra signer")
    return rows[0][1].lower()

def sdk34_manifest_dump(text):
    """Map the explicit build-tools 34.0.0 XML-tree syntax to the legacy grammar.

    The original semantic parser below remains the authority. The complete raw
    command output is retained separately and is never replaced by this view.
    """
    namespace = "http://schemas.android.com/apk/res/android"
    fields = {
        "versionCode": ("0101021b", "int"),
        "versionName": ("0101021c", "string"),
        "compileSdkVersion": ("01010572", "int"),
        "compileSdkVersionCodename": ("01010573", "string"),
        "minSdkVersion": ("0101020c", "int"),
        "targetSdkVersion": ("01010270", "int"),
        "label": ("01010001", "string"),
        "allowBackup": ("01010280", "bool"),
        "hasCode": ("0101000c", "bool"),
        "testOnly": ("01010272", "bool"),
        "extractNativeLibs": ("010104ea", "bool"),
        "debuggable": ("0101000f", "bool"),
        "name": ("01010003", "string"),
        "theme": ("01010000", "reference"),
        "excludeFromRecents": ("01010017", "bool"),
        "exported": ("01010010", "bool"),
        "targetPackage": ("01010021", "string"),
    }
    ordinary = {"package": "string", "platformBuildVersionCode": "int",
                "platformBuildVersionName": "int"}
    result, declared, elements = [], False, 0
    for line in text.splitlines():
        require("\t" not in line and "\r" not in line, "SDK34 ordinary XML-tree whitespace")
        value = line.strip()
        if not value:
            result.append(line)
            continue
        indent = line[:len(line)-len(line.lstrip(" "))]
        if value.startswith("N: "):
            require(not declared and elements == 0 and not indent
                    and re.fullmatch(r"N: android=" + re.escape(namespace)
                                     + r" \(line=[0-9]+\)", value) is not None,
                    "SDK34 one exact initial Android namespace")
            declared = True
            result.append("N: android=" + namespace)
            continue
        require(declared, "SDK34 namespace must precede every XML element")
        if value.startswith("E: "):
            require(re.fullmatch(r"E: [A-Za-z][A-Za-z0-9-]* \(line=[0-9]+\)", value),
                    "SDK34 complete element syntax")
            elements += 1
            result.append(line)
            continue
        require(elements > 0 and value.startswith("A: "), "SDK34 complete attribute syntax")
        found = re.fullmatch(r"A: ([^= ]+)=(.*)", value)
        require(found is not None, "SDK34 attribute delimiter")
        key, literal = found[1], found[2]
        if key.startswith(namespace + ":"):
            attr = re.fullmatch(re.escape(namespace) + r":([A-Za-z][A-Za-z0-9]*)\(0x([0-9a-fA-F]{8})\)", key)
            require(attr is not None and attr[1] in fields, "SDK34 closed Android attributes")
            resource_id, kind = fields[attr[1]]
            require(attr[2].lower() == resource_id, "SDK34 exact Android resource identifier")
            key = "android:" + attr[1] + "(0x" + resource_id + ")"
        else:
            require(key in ordinary, "SDK34 closed ordinary attributes and namespace")
            kind = ordinary[key]
        if kind == "int":
            require(re.fullmatch(r"0|[1-9][0-9]{0,9}", literal)
                    and int(literal) <= 0x7fffffff, "SDK34 ordinary unsigned integer")
            literal = "(type 0x10)0x%x" % int(literal)
        elif kind == "bool":
            require(literal in ("true", "false"), "SDK34 explicit boolean")
            literal = "(type 0x12)0x" + ("1" if literal == "true" else "0")
        elif kind == "reference":
            require(re.fullmatch(r"@0x[0-9a-fA-F]{8}", literal), "SDK34 exact resource reference")
        else:
            require(literal.startswith('"'), "SDK34 explicit string")
        result.append(indent + "A: " + key + "=" + literal)
    require(declared and elements > 0, "SDK34 complete XML-tree output")
    return "\n".join(result) + "\n"


def manifest_shape(text, package, version, name, *, dump_profile=None):
    """Read aapt2's complete XML-tree output; refuse unknown nodes and attributes."""
    if dump_profile is not None:
        require(dump_profile == DUMP_SDK34, "supported explicit manifest dump profile")
        text = sdk34_manifest_dump(text)
    nodes, current, stack = [], None, []
    for line in text.splitlines():
        if not line.strip(): continue
        indent = len(line) - len(line.lstrip())
        value = line.strip()
        if value.startswith("N: "):
            require(value == "N: android=http://schemas.android.com/apk/res/android", "unexpected XML namespace")
            continue
        found = re.fullmatch(r"E: ([A-Za-z][A-Za-z0-9-]*) \(line=[0-9]+\)", value)
        if found:
            while stack and stack[-1][0] >= indent: stack.pop()
            parent = stack[-1][1] if stack else None
            current = {"tag":found[1], "parent":parent, "attrs":{}}
            nodes.append(current); stack.append((indent, len(nodes)-1)); continue
        require(value.startswith("A: ") and current is not None, "unknown XML dump line")
        found = re.fullmatch(r"A: ([A-Za-z0-9_:.-]+)(?:\(0x[0-9a-fA-F]+\))?=(.*)", value)
        require(found is not None, "attribute dump syntax")
        key, literal = found[1], found[2]
        require(key not in current["attrs"], "duplicate XML attribute")
        if literal.startswith('"'):
            decoder = json.JSONDecoder()
            decoded, end = decoder.raw_decode(literal)
            suffix = literal[end:]
            require(not suffix or suffix.startswith(' (Raw: "') and suffix.endswith('")'), "string suffix")
            if suffix:
                require(json.loads(suffix[7:-1]) == decoded, "raw string differs")
            current["attrs"][key] = decoded
        elif re.fullmatch(r"@0x[0-9a-fA-F]{1,8}", literal):
            current["attrs"][key] = "@0x%08x" % int(literal[3:], 16)
        else:
            item = re.fullmatch(r"\(type 0x(01|10|12)\)0x([0-9a-fA-F]+)", literal)
            require(item is not None, "unexpected manifest attribute type")
            number = int(item[2],16)
            current["attrs"][key] = ("@0x%08x" % number if item[1] == "01" else
                                     bool(number) if item[1] == "12" else number)
            if item[1] == "12": require(number in (0,1,0xffffffff), "ordinary bool")
    require([(n["tag"],n["parent"]) for n in nodes] ==
            [("manifest",None),("uses-sdk",0),("application",0),("activity",2),("service",2),("instrumentation",0)],
            "complete private manifest node topology")
    attrs = nodes[0]["attrs"].copy()
    optional = {"android:compileSdkVersion","android:compileSdkVersionCodename",
                "platformBuildVersionCode","platformBuildVersionName"}
    require(set(attrs) - optional == {"package","android:versionCode","android:versionName"}, "manifest fields")
    require(attrs["package"] == package and type(attrs["android:versionCode"]) is int
            and attrs["android:versionCode"] == version and attrs["android:versionName"] == name, "APK package/version")
    require(same(nodes[1]["attrs"],{"android:minSdkVersion":26,"android:targetSdkVersion":34}), "SDK policy")
    require(same(nodes[2]["attrs"],{"android:label":"HIA private verification","android:allowBackup":False,
            "android:hasCode":True,"android:testOnly":True,"android:extractNativeLibs":True,
            "android:debuggable":True}), "test-only debuggable no-backup app")
    require(same(nodes[3]["attrs"],{"android:name":"org.hepta.qualification.Probe$Screen",
            "android:theme":"@0x01030055","android:excludeFromRecents":True,
            "android:exported":False}), "private activity")
    require(same(nodes[4]["attrs"],{"android:name":"org.hepta.qualification.Probe$Counter",
            "android:exported":False}), "private service")
    require(same(nodes[5]["attrs"],{"android:name":"org.hepta.qualification.Probe",
            "android:targetPackage":package}), "self instrumentation")
    return nodes


def complete_source(plan, deadline):
    root = Path(plan["root"])
    require(root.is_absolute() and root.resolve(strict=True) == root and root.is_dir(),
            "canonical source root")
    manifest_raw, _ = pinned(plan["manifest"], 8 * 1024 * 1024)
    manifest = document(manifest_raw)
    require(type(manifest) is dict and 1 <= len(manifest) <= 10000, "complete source manifest")
    raw, _ = pinned(plan["raw_commit"], 1024 * 1024)
    object_id = hashlib.sha1(b"commit " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    require(object_id == plan["commit"] and raw.split(b"\n",1)[0] == b"tree " + plan["tree"].encode(),
            "actual complete commit/tree binding")
    found = set()
    for path in root.rglob("*"):
        relative = path.relative_to(root)
        if relative.parts[0] == ".git": continue
        require(not path.is_symlink(), "ordinary source topology")
        if path.is_file(): found.add(relative.as_posix())
        else: require(path.is_dir(), "unexpected source object")
    require(found == set(manifest), "complete source names differ")
    nodes, physical = {}, {}
    for name, expected in sorted(manifest.items()):
        require(time.monotonic() < deadline, "source capture deadline")
        require(type(name) is str and name and not Path(name).is_absolute()
                and ".." not in Path(name).parts and type(expected) is str and DIGEST.fullmatch(expected),
                "ordinary source entry")
        data, identity = ordinary_bytes(root / name, 256 * 1024 * 1024)
        require(digest(data) == expected, "source bytes differ: " + name)
        physical[name] = identity
        node = nodes
        for part in Path(name).parts[:-1]:
            node = node.setdefault(part,{})
            require(type(node) is dict, "source topology differs")
        mode = b"100755" if identity["st_mode"] & 0o100 else b"100644"
        node[Path(name).name] = (mode, hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).digest())
    def tree(node):
        data = bytearray()
        for name, value in sorted(node.items(), key=lambda row: row[0].encode() +
                                  (b"/" if type(row[1]) is dict else b"")):
            mode, oid = (b"40000",tree(value)) if type(value) is dict else value
            data.extend(mode+b" "+name.encode()+b"\0"+oid)
        return hashlib.sha1(b"tree "+str(len(data)).encode()+b"\0"+data).digest()
    require(tree(nodes).hex() == plan["tree"], "complete source Git tree differs")
    return {"manifest_sha256":digest(manifest_raw), "files":len(manifest),
            "tree":plan["tree"], "commit":plan["commit"], "physical":physical}

def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, "module loader")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

class BoundInputs:
    def __init__(self, plan, deadline):
        self.plan, self.deadline = plan, deadline
        self.source_before = complete_source(plan["source"], deadline)
        self.saved = {}
        refs = list(plan["tool_dependencies"]) + [plan["build_evidence"]]
        evidence_raw,_ = pinned(plan["build_evidence"],APK_LIMIT)
        build_inputs = document(evidence_raw).get("build_inputs")
        exact(build_inputs,{"build.py","device.py","Probe.java","AndroidManifest.xml","original_input"}, "build sources")
        refs.extend(build_inputs.values())
        for g in plan["generations"].values():
            refs.extend(g[k] for k in ("apk","manifest_dump","build_record"))
        for ref in refs:
            raw, physical = pinned(ref, 512 * 1024 * 1024)
            key = ref["path"]
            require(key not in self.saved or self.saved[key][0] == raw, "duplicate input differs")
            self.saved[key] = (raw, physical)
        self.aliases = {}
        for label, row in plan["tools"].items():
            invocation = Path(row["invocation_path"])
            resolved = invocation.resolve(strict=True)
            require(invocation.is_absolute() and str(resolved) == row["resolved_binary"], "tool alias")
            raw, physical = ordinary_bytes(resolved, 512 * 1024 * 1024)
            require(digest(raw) == row["sha256"], "tool bytes")
            self.saved[str(resolved)] = (raw, physical)
            self.aliases[label] = (str(invocation), str(resolved))
        require(str(Path(sys.executable).resolve()) in self.saved, "explicit Python interpreter capture")
    def recheck(self):
        for label, (invocation, resolved) in self.aliases.items():
            require(str(Path(invocation).resolve(strict=True)) == resolved, "tool alias changed")
        for path, (raw, before) in self.saved.items():
            require(time.monotonic() < self.deadline, "input recheck deadline")
            current, after = ordinary_bytes(path, 512 * 1024 * 1024)
            require(current == raw and same(after,before), "captured input changed: " + path)
    def close(self):
        self.recheck()
        after = complete_source(self.plan["source"], self.deadline)
        require(same(after,self.source_before), "complete source physical identity changed")
        return after


class Device:
    def __init__(self, plan, output, bound):
        self.plan, self.output, self.bound = plan, Path(output), bound
        self.deadline, self.serial = bound.deadline, 0
        self.cleanup = False
        self.staged = set()
        self.directory_identity = None
        root = Path(plan["source"]["root"])
        sys.path.insert(0, str(root))
        from hepta.clang_capture import run_bounded
        self.run_bounded = run_bounded
        self.adb = plan["tools"]["adb"]["invocation_path"]
        self.transport = str(plan["device"]["transport_id"])
        self.user = str(plan["device"]["user_id"])
        self.package = plan["package"]
        self.users = None
        require(os.environ.get("JAVA_HOME") == plan["java_home"]
                and str((Path(plan["java_home"])/"bin/java").resolve(strict=True)) ==
                    plan["tools"]["java"]["resolved_binary"], "explicit captured Java launcher")
    def command(self, argv, *, timeout=25, mutation=False, label="read"):
        if mutation: self.bind()
        reserve = 0 if self.cleanup else CLEANUP_RESERVE
        effective = min(timeout, self.deadline-time.monotonic()-reserve-3)
        require(effective > 0, "whole deadline leaves no original command/cleanup budget")
        self.serial += 1
        stem = self.output / ("%04d-%s" % (self.serial,label))
        request = {"argv":argv, "timeout":timeout, "effective_timeout":effective,
                   "mutation":mutation, "status":"STARTED", "operation_key":self.plan["operation_key"]}
        fresh_file(str(stem)+".request.json",wire(request))
        out, err, result = b"", b"", {"status":"UNKNOWN"}
        started = time.monotonic()
        try:
            actual = self.run_bounded(argv, cwd=self.output, timeout=effective,
                                      stdout_limit=2*1024*1024, stderr_limit=65536)
            out = actual.raw_stdout if actual.raw_stdout is not None else actual.stdout.encode()
            err = actual.raw_stderr if actual.raw_stderr is not None else actual.stderr.encode()
            require(time.monotonic()-started <= effective+3 and time.monotonic() < self.deadline,
                    "command or whole budget expired")
            result = {"status":"COMPLETED", "returncode":actual.returncode,
                      "stdout_total_bytes":len(out),"stderr_total_bytes":len(err)}
            return actual.returncode, out.decode("utf-8"), err.decode("utf-8")
        except BaseException as error:
            capture = getattr(error,"capture",None)
            if capture is not None:
                out, err = capture.stdout, capture.stderr
                result.update(returncode=capture.returncode,
                              stdout_total_bytes=capture.stdout_total_bytes,
                              stderr_total_bytes=capture.stderr_total_bytes)
            result["error"] = type(error).__name__ + ": " + str(error)
            if mutation: raise UnknownEffect("uncertain device mutation; observe original operation only") from error
            raise
        finally:
            fresh_file(str(stem)+".stdout",out)
            fresh_file(str(stem)+".stderr",err)
            result.update(elapsed=time.monotonic()-started,stdout_sha256=digest(out),stderr_sha256=digest(err))
            fresh_file(str(stem)+".result.json",wire(result))
    def adb_call(self, *args, **kw):
        return self.command([self.adb,"-t",self.transport,*args],**kw)
    def shell(self, *args, **kw):
        return self.adb_call("shell",shlex.join(args),**kw)
    def read(self, *args):
        rc,out,err = self.shell(*args)
        require(rc == 0 and not err, "device read rejected")
        return out.strip()
    def bind(self):
        self.bound.recheck()
        rc,out,err = self.command([self.adb,"devices","-l"],label="devices")
        require(rc == 0 and not err, "device enumeration")
        rows = [x.split() for x in out.splitlines() if len(x.split())>1 and x.split()[1]=="device"]
        require(len(rows)==1 and "transport_id:"+self.transport in rows[0], "unique actual transport")
        identity = "\0".join((rows[0][0],self.read("cat","/proc/sys/kernel/random/boot_id"),
                              self.read("getprop","ro.build.fingerprint")))
        require(digest(identity.encode()) == self.plan["device"]["binding_sha256"], "device boot/build changed")
        require(self.read("am","get-current-user") == self.user, "Android user changed")
        require(self.read("getprop","ro.product.cpu.abi") == "arm64-v8a"
                and self.read("getprop","ro.build.version.sdk") == "36"
                and self.read("getprop","ro.kernel.qemu") != "1", "real API36 ARM64 device")
        return identity
    def user_ids(self):
        lines = self.read("pm","list","users").splitlines()
        require(lines and lines[0] == "Users:", "user enumeration")
        ids = []
        for line in lines[1:]:
            found = re.fullmatch(r"\s*UserInfo\{([0-9]+):[^\r\n]*\}(?:\s+[a-z ]+)?",line)
            require(found is not None, "complete Android user line")
            ids.append(str(int(found[1])))
        require(ids and len(ids)==len(set(ids)) and self.user in ids, "complete Android users")
        if self.users is None: self.users = ids
        else: require(ids == self.users, "Android users changed")
        return ids
    def listed(self, user, *, include_uninstalled=False):
        args = ["pm","list","packages"]
        if include_uninstalled: args.append("-u")
        text = self.read(*args,"--user",user,self.package)
        require(text in ("","package:"+self.package), "unexpected package query result")
        return bool(text)
    def absent(self):
        self.user_ids()
        return not any(self.listed(u,include_uninstalled=True) for u in self.users)
    def current(self):
        self.user_ids()
        present = [u for u in self.users if self.listed(u)]
        if not present:
            require(self.absent(), "uninstalled/other-user package is not absent")
            return None
        require(present == [self.user], "private package installed for unexpected user")
        text = self.read("pm","path","--user",self.user,self.package)
        lines = text.splitlines()
        require(len(lines)==1 and re.fullmatch(r"package:/data/app/[A-Za-z0-9_./=+-]+/base\.apk",lines[0]),
                "one ordinary installed base APK; no splits")
        remote = lines[0][8:]
        require(".." not in remote.split("/"), "ordinary installed APK path")
        target = self.output / ("installed-%04d.apk" % self.serial)
        require(not target.exists(), "fresh installed readback")
        rc,out,err = self.adb_call("pull",remote,str(target),label="read-installed")
        require(rc == 0, "installed APK readback failed")
        raw,_ = ordinary_bytes(target,APK_LIMIT)
        matches = [name for name,g in self.plan["generations"].items()
                   if raw == self.bound.saved[g["apk"]["path"]][0]]
        require(len(matches)==1, "installed APK is not the exact private A/B")
        return matches[0]

    def setup(self):
        self.bind()
        rc,out,err = self.adb_call("features")
        require(rc == 0 and not err and "shell_v2" in out.splitlines(), "remote exit-status transport")
        help_text = self.read("pm","help")
        require("-R: disallow replacement of existing application" in help_text
                and "-d: allow version code downgrade" in help_text, "explicit install options")
        require(self.absent(), "private package already exists, including retained user metadata")
    def directory(self):
        text = self.read("stat","-c","%F|%u|%a|%i|%d",self.plan["device_directory"])
        fields = text.split("|")
        require(len(fields)==5 and fields[0]=="directory" and fields[1:3]==["2000","700"]
                and all(x.isdecimal() for x in fields[3:]), "private ordinary shell directory")
        require(self.directory_identity is None or fields == self.directory_identity,
                "owned device directory changed")
        return fields
    def staged_file(self, name):
        require(name in self.staged, "unacknowledged staged file")
        self.directory()
        path = self.plan["device_directory"]+"/"+name+".apk"
        fields = self.read("stat","-c","%F|%u|%a|%h",path).split("|")
        require(fields == ["regular file","2000","600","1"], "private ordinary staged APK")
        target = self.output / ("staged-%s-%04d.apk" % (name,self.serial))
        rc,out,err = self.adb_call("pull",path,str(target),label="read-staged")
        require(rc == 0, "staged readback")
        raw,_ = ordinary_bytes(target,APK_LIMIT)
        require(raw == self.bound.saved[self.plan["generations"][name]["apk"]["path"]][0],
                "full staged APK differs")
        return path
    def stage(self):
        self.bind()
        folder = self.plan["device_directory"]
        rc,out,err = self.shell("mkdir","-m","700",folder,mutation=True,label="mkdir")
        if (rc,out.strip(),err.strip()) != (0,"",""):
            raise UnknownEffect("directory creation not acknowledged; no replacement or retry")
        self.directory_identity = self.directory()
        for name in ("A","B"):
            local = self.plan["generations"][name]["apk"]["path"]
            target = folder+"/"+name+".apk"
            rc,out,err = self.adb_call("push",local,target,mutation=True,label="push-"+name)
            if rc != 0: raise UnknownEffect("APK push not acknowledged")
            rc,out,err = self.shell("chmod","600",target,mutation=True,label="mode-"+name)
            if (rc,out.strip(),err.strip()) != (0,"",""): raise UnknownEffect("APK mode not acknowledged")
            self.staged.add(name)
            self.staged_file(name)
    def install(self, name, *, replace, downgrade=False):
        require(name in ("A","B") and type(replace) is bool and type(downgrade) is bool
                and (not downgrade or name == "A" and replace), "explicit restore flags")
        path = self.staged_file(name)
        flags = ["-r"] if replace else ["-R"]
        if downgrade: flags.append("-d")
        return self.shell("pm","install",*flags,"-t","--user",self.user,path,
                          timeout=90,mutation=True,label="install-"+name)
    def trial(self, number):
        rc,out,err = self.shell("am","force-stop","--user",self.user,self.package,
                               mutation=True,label="stop-%d"%number)
        if (rc,out.strip(),err.strip()) != (0,"",""): raise UnknownEffect("force-stop not acknowledged")
        return self.shell("am","instrument","--user",self.user,"-w","-r","-e","trial",str(number),
                          self.package+"/org.hepta.qualification.Probe",timeout=75,
                          mutation=True,label="trial-%d"%number)
    def uninstall(self):
        self.cleanup = True
        return self.shell("pm","uninstall",self.package,timeout=55,mutation=True,label="uninstall")
    def remove_stage(self):
        self.cleanup = True
        if self.directory_identity is None: return
        for name in ("A","B"):
            if name not in self.staged: continue
            path = self.staged_file(name)
            rc,out,err = self.shell("rm",path,mutation=True,label="remove-"+name)
            if (rc,out.strip(),err.strip()) != (0,"",""): raise UnknownEffect("staged deletion not acknowledged")
            self.staged.remove(name)
        self.directory()
        rc,out,err = self.shell("rmdir",self.plan["device_directory"],mutation=True,label="rmdir")
        if (rc,out.strip(),err.strip()) != (0,"",""): raise UnknownEffect("directory deletion not acknowledged")
        self.directory_identity = None

def acknowledged(result):
    rc,out,err = result
    if rc != 0 or out.strip() != "Success" or err.strip():
        raise UnknownEffect("installation/uninstallation result not an exact acknowledgement")
def replacement_refused(result):
    rc,out,err = result
    lines = [x for x in (out+"\n"+err).splitlines() if x]
    if rc not in (0,1) or len(lines)!=1 or not re.fullmatch(
            r"Failure \[INSTALL_FAILED_ALREADY_EXISTS(?:: [^\r\n\]]+)?\]",lines[0]):
        raise UnknownEffect("original -R refusal was not observed; inspect package before any further mutation")
def instrumentation(result, *, number, generation, commit, package):
    rc,out,err = result
    require(rc == 0 and not err, "instrumentation command rejected")
    lines = out.splitlines()
    require(lines and lines[-1] == "INSTRUMENTATION_CODE: -1", "instrumentation failed")
    fields = {}
    for line in lines[:-1]:
        found = re.fullmatch(r"INSTRUMENTATION_RESULT: ([a-z_]+)=(.*)",line)
        require(found is not None and found[1] not in fields, "complete instrumentation result")
        fields[found[1]] = found[2]
    exact(fields, {"verified","generation","version","source","package","previous","uid","pid"}, "instrumentation")
    previous = ("","A","A","B","B","A")[number-1]
    require(fields["verified"] == "round-%d-checks-936"%number
            and fields["generation"] == generation and fields["version"] == ("1" if generation=="A" else "2")
            and fields["source"] == commit and fields["package"] == package
            and fields["previous"] == previous, "current byte/version/source/state relation")
    require(fields["uid"].isdecimal() and int(fields["uid"])>=10000
            and fields["pid"].isdecimal() and int(fields["pid"])>0, "actual application UID/PID")
    return fields


class Controller:
    """No mutation is retried. A failed/uncertain transition leaves a read-only handoff."""
    def __init__(self, plan, device, record):
        self.plan, self.device, self.record = plan, device, record
        self.steps, self.rounds = [], []
        self.record.update(status="STARTED",steps=self.steps,rounds=self.rounds,
                           package_removed=False,stage_removed=False,unknown_effect=False)
    def ensure(self, expected):
        self.device.bind()
        require(self.device.current() == expected, "package changed before next operation")
    def transition(self, name, action, validate):
        row = {"name":name,"status":"STARTED"}
        self.steps.append(row)
        try:
            value = action()
            validate(value)
            row["status"] = "COMPLETE"
            return value
        except BaseException as error:
            row.update(status="INCOMPLETE",error=type(error).__name__+": "+str(error))
            raise
    def rounds_for(self, generation, numbers):
        for number in numbers:
            self.ensure(generation)
            value = self.transition("trial-%d"%number, lambda: self.device.trial(number),
                lambda value: instrumentation(value,number=number,generation=generation,
                    commit=self.plan["source"]["commit"],package=self.plan["package"]))
            fields = instrumentation(value,number=number,generation=generation,
                                      commit=self.plan["source"]["commit"],package=self.plan["package"])
            if self.rounds:
                require(fields["uid"] == self.rounds[0]["uid"]
                        and fields["pid"] not in {x["pid"] for x in self.rounds},
                        "same application UID and distinct reopened processes")
            self.ensure(generation)
            self.rounds.append(fields)
    def install(self, name, previous, *, downgrade=False):
        self.ensure(previous)
        self.transition("install-"+name,
            lambda: self.device.install(name,replace=previous is not None,downgrade=downgrade),acknowledged)
        self.ensure(name)
    def run(self):
        try:
            self.device.setup()
            self.device.stage()
            self.install("A",None)
            self.rounds_for("A",(1,2))
            self.ensure("A")
            self.transition("original-R-refusal",
                            lambda: self.device.install("B",replace=False),replacement_refused)
            self.ensure("A")
            self.record["original_R_refusal"] = True
            self.install("B","A")
            self.rounds_for("B",(3,4))
            self.install("A","B",downgrade=True)
            self.rounds_for("A",(5,6))
            self.ensure("A")
            self.record["restored_exact_A"] = True
            self.transition("uninstall",self.device.uninstall,acknowledged)
            self.ensure(None)
            self.record["package_removed"] = True
            self.device.remove_stage()
            self.record["stage_removed"] = True
            self.record.update(status="PASS",checks=6*936,processes=6,
                               final_core=self.plan["source"]["commit"],
                               android_worker_supported=False,whole_android_release_qualified=False)
        except BaseException as error:
            self.record.update(status="UNKNOWN" if isinstance(error,UnknownEffect) else "FAIL",
                               error=type(error).__name__+": "+str(error),
                               unknown_effect=isinstance(error,UnknownEffect),
                               next_action="read-only observe with original plan; no mutation retry")
            raise
        return self.record


def expected_native(root):
    """Fresh current-C emit, never an old receipt as authority."""
    suite = load_module(root/"experiments/hia_scan_mobile/suite.py","hia_private_current_suite")
    expected, objects = {}, {}
    for label, program, exports in suite.programs():
        image = suite.emit_scan_object(program,target=suite.ANDROID,foreign_buffer_exports=exports)
        objects[label] = {"core_sha256":program.sha256,"object_sha256":digest(image.data),
                          "exports":[list(x) for x in exports]}
        for name, raw in image.functions:
            require(name not in expected, "one current HIA function")
            expected[name] = {"bytes":len(raw),"sha256":digest(raw)}
    require(len(expected)==18 and set(objects)=={"neon128","varied"}, "original finite 18-function domain")
    return expected,objects

def admit_apks(plan, device, bound):
    root = Path(plan["source"]["root"])
    expected, objects = expected_native(root)
    audit = load_module(root/"experiments/hia_android_lifecycle/audit.py","hia_private_elf_inspector")
    evidence = document(bound.saved[plan["build_evidence"]["path"]][0])
    evidence_keys = {"schema","source","package","signer_sha256","objects","generations",
                     "build_inputs","commands","signing_key_removed"}
    sdk34 = plan["schema"] == SCHEMA_SDK34
    if sdk34: evidence_keys.add("manifest_dump_profile")
    exact(evidence,evidence_keys,"build evidence")
    if sdk34:
        original = document(bound.saved[evidence["build_inputs"]["original_input"]["path"]][0])
        require(evidence["manifest_dump_profile"] == plan["manifest_dump_profile"] == DUMP_SDK34
                and original.get("schema") == "hepta.audit.android-private-apk-build-input.v2"
                and original.get("manifest_dump_profile") == DUMP_SDK34,
                "actual original build and consumer SDK34 profile relation")
    expected_commands = ["native-library","fresh-signer"] + [name+"-"+generation
        for generation in ("A","B") for name in ("javac","dex","package","align","sign","verify","manifest")]
    require(type(evidence["commands"]) is list and [r.get("name") for r in evidence["commands"]] == expected_commands
            and all(r.get("status")=="COMPLETE" and type(r.get("returncode")) is int
                    and r["returncode"]==0 for r in evidence["commands"]), "complete original build commands")
    require(digest(bound.saved[evidence["build_inputs"]["Probe.java"]["path"]][0]) == PROBE_AFTER_SHA,
            "reviewed complete Java consumer")
    require(evidence["schema"] == ("hepta.audit.android-private-apk-build.v2" if sdk34 else
                                   "hepta.audit.android-private-apk-build.v1")
            and same(evidence["source"],plan["source"])
            and evidence["package"] == plan["package"]
            and evidence["signer_sha256"] == plan["signer_sha256"]
            and same(evidence["objects"],objects)
            and evidence["signing_key_removed"] is True, "fresh build/source/signing relation")
    exact(evidence["generations"],{"A","B"},"two actual builds")
    for name, g in plan["generations"].items():
        raw = bound.saved[g["apk"]["path"]][0]
        apk_members(raw,g["members"])
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            audit.inspect(archive.read("lib/arm64-v8a/libhia_probe.so"),expected)
        rc,out,err = device.command([plan["tools"]["apksigner"]["invocation_path"],"verify",
                                     "--verbose","--print-certs",g["apk"]["path"]],timeout=45,label="signer-"+name)
        require(rc==0 and not err and signer_from_output(out)==plan["signer_sha256"],"actual same signer")
        rc,out,err = device.command([plan["tools"]["aapt2"]["invocation_path"],"dump","xmltree",
                                     g["apk"]["path"],"--file","AndroidManifest.xml"],
                                    timeout=25,label="manifest-"+name)
        require(rc==0 and not err and out.encode()==bound.saved[g["manifest_dump"]["path"]][0],
                "complete actual compiled manifest changed")
        manifest_shape(out,plan["package"],g["version_code"],g["version_name"],
                       dump_profile=plan.get("manifest_dump_profile"))
        record = document(bound.saved[g["build_record"]["path"]][0])
        require(same(evidence["generations"][name],record)
                and same(record.get("apk"),g["apk"]) and same(record.get("members"),g["members"])
                and record.get("marker")==name and record.get("version_code")==g["version_code"]
                and record.get("version_name")==g["version_name"]
                and same(record.get("manifest_dump"),g["manifest_dump"]),
                "whole actual build generation differs")
    return {"objects":objects,"functions":expected}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--observe-original",type=Path)
    args = parser.parse_args(argv)
    require(sys.flags.isolated and sys.dont_write_bytecode, "run with actual Python -I -B")
    started = time.monotonic()
    raw,plan_physical = ordinary_bytes(args.plan,2*1024*1024)
    self_raw,self_physical = ordinary_bytes(Path(__file__).resolve(),1024*1024)
    plan = checked_plan(document(raw))
    output = args.output
    require(output.is_absolute() and output.parent.resolve(strict=True)==output.parent,
            "new canonical output parent")
    require(not output.is_relative_to(Path(plan["source"]["root"])), "evidence outside frozen source")
    output.mkdir(mode=0o700)
    fresh_file(output/"PLAN.json",raw)
    report = {"schema":plan["schema"],"operation_key":plan["operation_key"],"status":"STARTED",
              "whole_seconds":WHOLE_SECONDS,"cleanup_reserve":CLEANUP_RESERVE,
              "observe_only":args.observe_original is not None,"device_consumer_started":False}
    bound = None
    old_java = os.environ.get("JAVA_HOME")
    try:
        os.environ["JAVA_HOME"] = plan["java_home"]
        bound = BoundInputs(plan,started+WHOLE_SECONDS)
        device = Device(plan,output,bound)
        report["source_before"] = bound.source_before
        report["native_relation"] = admit_apks(plan,device,bound)
        if args.observe_original is not None:
            original = args.observe_original
            previous,_ = ordinary_bytes(original/"PLAN.json",2*1024*1024)
            require(previous == raw, "observe must retain exact original input and operation key")
            require(any(original.glob("*.request.json")), "original durable command evidence required")
            device.bind()
            current = device.current()
            report.update(status="OBSERVED",observed_private_generation=current,
                          observation_grants_retry=False,observation_grants_success=False)
        else:
            report["device_consumer_started"] = True
            Controller(plan,device,report).run()
    except BaseException as error:
        if report["status"] not in ("UNKNOWN","FAIL"):
            report.update(status="UNKNOWN" if isinstance(error,UnknownEffect) else "FAIL",
                          error=type(error).__name__+": "+str(error))
    finally:
        try:
            if bound is not None: report["source_after"] = bound.close()
            actual,physical = ordinary_bytes(args.plan,2*1024*1024)
            require(actual==raw and same(physical,plan_physical),"original consumer input changed")
            actual,physical = ordinary_bytes(Path(__file__).resolve(),1024*1024)
            require(actual==self_raw and same(physical,self_physical),"consumer source changed")
        except BaseException as error:
            report["closure_error"] = type(error).__name__+": "+str(error)
            report["status"] = "FAIL"
        if old_java is None: os.environ.pop("JAVA_HOME",None)
        else: os.environ["JAVA_HOME"] = old_java
        report["elapsed"] = time.monotonic()-started
        if report["elapsed"] >= WHOLE_SECONDS:
            report.update(status="FAIL",whole_deadline_expired=True)
        fresh_file(output/"REPORT.json",wire(report))
    return publication_result(output,report,started,WHOLE_SECONDS,("PASS","OBSERVED"),
                              {"operation_key":plan["operation_key"],"elapsed":report["elapsed"]},
                              time.monotonic)

if __name__ == "__main__": raise SystemExit(main())
