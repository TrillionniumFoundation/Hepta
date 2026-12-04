"""Author only exact complete Slot source relations and retained data profile."""
from pathlib import Path
import ast, difflib, hashlib, json, shutil

BASE=Path("/tmp/hia-slot-current-source-a0c846c577cc-v1")
BEFORE=BASE/"before-source"
AFTER=BASE/"after-source"
HEAD="11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9"
NAMES=("tests/test_hia_slot_operations_native.py","tools/build_hia_slot_operations.py")
def pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def git(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
def frozen(raw):
    return {**pin(raw),"git_blob":git(raw)}
def records(old,new):
    left,right=old.splitlines(keepends=True),new.splitlines(keepends=True)
    def offsets(lines):
        values=[0]
        for line in lines:values.append(values[-1]+len(line))
        return values
    a,b=offsets(left),offsets(right)
    splices=[];hunks=[]
    for tag,i,j,k,l in difflib.SequenceMatcher(a=left,b=right,autojunk=False).get_opcodes():
        if tag=="equal":continue
        before,after=b"".join(left[i:j]),b"".join(right[k:l])
        splices.append({"offset":a[i],"before":before.decode(),"after":after.decode()})
        hunks.append({"old_offset":a[i],"new_offset":b[k],"old_hex":before.hex(),"new_hex":after.hex()})
    current=old
    for row in reversed(splices):
        at=row["offset"];x=row["before"].encode();y=row["after"].encode()
        assert current[at:at+len(x)]==x
        current=current[:at]+y+current[at+len(x):]
    assert current==new
    original=new
    for row in reversed(hunks):
        at=row["new_offset"];x=bytes.fromhex(row["old_hex"]);y=bytes.fromhex(row["new_hex"])
        assert original[at:at+len(y)]==y
        original=original[:at]+x+original[at+len(y):]
    assert original==old
    return {"current":pin(new),"original":pin(old),"splices":splices},{"old_bytes":len(old),"old_sha256":pin(old)["sha256"],"new_bytes":len(new),"new_sha256":pin(new)["sha256"],"hunks":hunks}
def replace_once(raw,old,new):
    assert raw.count(old)==1,old
    return raw.replace(old,new,1)
def write(name,raw):
    p=AFTER/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)

shutil.copytree(BEFORE,AFTER)
authority=json.loads((BEFORE/"tests/fixtures/slot_worker_terminal_v2.json").read_bytes())
relation={"schema":"hepta.slot.worker-terminal-current-source-relations.v1",
    "basis_commit":HEAD,"original_terminal_authority":pin((BEFORE/"tests/fixtures/slot_worker_terminal_v2.json").read_bytes()),
    "original_source_methods_modified":False,"physical_sources_rewritten":False,
    "native_qualification_transferred":False,"files":{}}
hunks={}
for name in NAMES:
    old=(BASE/"terminal-current"/name).read_bytes();new=(BEFORE/name).read_bytes()
    assert pin(old)==authority["source_successors"][name]["current"]
    relation["files"][name],hunks[name]=records(old,new)
relation_raw=(json.dumps(relation,indent=2,sort_keys=True)+"\n").encode()
(BASE/"current-relations.json").write_bytes(relation_raw)
relation_sha=hashlib.sha256(relation_raw).hexdigest()
literal="\n# Fixed complete current-source relations; comparison bytes never replace physical input.\nCURRENT_RELATIONS_JSON = (\n"+"".join("    "+repr(line)+"\n" for line in relation_raw.splitlines(keepends=True))+")\nCURRENT_RELATIONS_SHA256 = "+repr(relation_sha)+"\n"
keys="{'schema', 'basis_commit', 'original_terminal_authority', 'original_source_methods_modified', 'physical_sources_rewritten', 'native_qualification_transferred', 'files'}"
names=repr(set(NAMES))
producer=(BEFORE/"tests/hia_slot_worker_terminal.py").read_text()
producer=replace_once(producer,"AUTHORITY_SHA256 = '1808488c0fe6c66bf9424eb64f9fe7bef4a2ce6028b1ab41b7d3cefc7b5df580'\n",
    "AUTHORITY_SHA256 = '1808488c0fe6c66bf9424eb64f9fe7bef4a2ce6028b1ab41b7d3cefc7b5df580'\n"+literal)
old="        from tests.hia_installed_distribution_history import predecessor\n\n        self.originals = {}\n"
new="""        from tests.hia_installed_distribution_history import predecessor

        if (type(CURRENT_RELATIONS_JSON) is not bytes
                or sha256(CURRENT_RELATIONS_JSON).hexdigest() != CURRENT_RELATIONS_SHA256):
            raise ValueError('fixed current Slot source relation changed')
        relations = json.loads(CURRENT_RELATIONS_JSON, object_pairs_hook=unique_pairs)
        if (set(relations) != KEYS
                or relations['schema'] != 'hepta.slot.worker-terminal-current-source-relations.v1'
                or relations['basis_commit'] != HEAD
                or relations['original_terminal_authority'] != pin(authority_raw)
                or relations['original_source_methods_modified'] is not False
                or relations['physical_sources_rewritten'] is not False
                or relations['native_qualification_transferred'] is not False
                or set(relations['files']) != NAMES):
            raise ValueError('current Slot source relation scope changed')

        def captured_take(path):
            return self.read(Path(path).relative_to(self.root).as_posix())

        self.originals = {}
""".replace("KEYS",keys).replace("HEAD",repr(HEAD)).replace("NAMES",names)
producer=replace_once(producer,old,new)
producer=replace_once(producer,
"            self.originals[name] = inverse(predecessor(name, self.read(name), inverse), spec)\n",
"""            data = self.read(name)
            relation = relations['files'].get(name)
            if relation is not None:
                if relation['original'] != spec['current']:
                    raise ValueError('current Slot source relation has another terminal endpoint')
                if pin(data) == relation['current']:
                    data = inverse(data, relation)
            self.originals[name] = inverse(predecessor(
                name, data, inverse, root=self.root, take=captured_take), spec)
""")
write("tests/hia_slot_worker_terminal.py",producer.encode())
reader=(BEFORE/"tools/read_hia_slot_worker_terminal.py").read_text()
reader=replace_once(reader,"AUTHORITY_SHA256 = '1808488c0fe6c66bf9424eb64f9fe7bef4a2ce6028b1ab41b7d3cefc7b5df580'\n",
"AUTHORITY_SHA256 = '1808488c0fe6c66bf9424eb64f9fe7bef4a2ce6028b1ab41b7d3cefc7b5df580'\n"+literal)
reader=replace_once(reader,"    from tests.hia_installed_distribution_history import predecessor\n\n    originals, current = {}, {}\n",
"""    from tests.hia_installed_distribution_history import predecessor

    require(type(CURRENT_RELATIONS_JSON) is bytes
            and sha256(CURRENT_RELATIONS_JSON).hexdigest() == CURRENT_RELATIONS_SHA256,
            'fixed current terminal source relation differs')
    relations = json.loads(CURRENT_RELATIONS_JSON, object_pairs_hook=unique_pairs)
    require(set(relations) == KEYS
            and relations['schema'] == 'hepta.slot.worker-terminal-current-source-relations.v1'
            and relations['basis_commit'] == HEAD
            and relations['original_source_methods_modified'] is False
            and relations['physical_sources_rewritten'] is False
            and relations['native_qualification_transferred'] is False
            and set(relations['files']) == NAMES,
            'current terminal source relation scope differs')
    equal(relations['original_terminal_authority'], digest(raw))

    originals, current = {}, {}
""".replace("KEYS",keys).replace("HEAD",repr(HEAD)).replace("NAMES",names))
reader=replace_once(reader,"        originals[name] = digest(original_source(predecessor(name, data, original_source), specification))\n",
"""        prior = data
        relation = relations['files'].get(name)
        if relation is not None:
            equal(relation['original'], specification['current'])
            if digest(data) == relation['current']:
                prior = original_source(data, relation)
        originals[name] = digest(original_source(predecessor(
            name, prior, original_source, root=root, take=captured.raw), specification))
""")
write("tools/read_hia_slot_worker_terminal.py",reader.encode())
retained=json.loads((BEFORE/"tests/fixtures/hia_slot_terminal_source_fixture_v1.json").read_bytes())
retained["schema"]="hepta.hia.slot-terminal-source-fixture.v2"
for name in retained["physical_current"]:
    retained["physical_current"][name]=pin((AFTER/name).read_bytes())
for name in NAMES:
    retained["relations"][name]=hunks[name]
    retained["source_commits"][name]["current"]=HEAD
retained_raw=(json.dumps(retained,indent=2,sort_keys=True)+"\n").encode()
write("tests/fixtures/hia_slot_terminal_source_fixture_v2.json",retained_raw)
fixture=(BEFORE/"tests/hia_slot_terminal_source_fixture.py").read_text()
fixture=replace_once(fixture,"FIXTURE = 'tests/fixtures/hia_slot_terminal_source_fixture_v1.json'","FIXTURE = 'tests/fixtures/hia_slot_terminal_source_fixture_v2.json'")
fixture=replace_once(fixture,"FIXTURE_SHA256 = '528f6169f2652f13d46831e2a70aecf78315c956518df19cc42718ddfe2711ae'","FIXTURE_SHA256 = "+repr(hashlib.sha256(retained_raw).hexdigest()))
fixture=replace_once(fixture,"value['schema'] != 'hepta.hia.slot-terminal-source-fixture.v1'","value['schema'] != 'hepta.hia.slot-terminal-source-fixture.v2'")
fixture=replace_once(fixture,
"            self.bind('tests/hia_component_authoring_history.py', component)\n",
"""            self.bind('tests/hia_component_authoring_history.py', component)
            from tests import hia_slot_worker_terminal as terminal
            from tools import read_hia_slot_worker_terminal as terminal_reader
            self.bind('tests/hia_slot_worker_terminal.py', terminal)
            self.bind('tools/read_hia_slot_worker_terminal.py', terminal_reader)
""")
write("tests/hia_slot_terminal_source_fixture.py",fixture.encode())
changes=[]
all_names=sorted(set(p.relative_to(BEFORE).as_posix() for p in BEFORE.rglob("*") if p.is_file())|set(p.relative_to(AFTER).as_posix() for p in AFTER.rglob("*") if p.is_file()))
for name in all_names:
    prior=(BEFORE/name).read_bytes() if (BEFORE/name).exists() else None
    current=(AFTER/name).read_bytes()
    if prior==current:continue
    if name.endswith(".py"):ast.parse(current)
    diff="".join(difflib.unified_diff((prior or b"").decode().splitlines(keepends=True),current.decode().splitlines(keepends=True),fromfile="before/"+name,tofile="after/"+name))
    p=BASE/"diffs"/(name+".diff");p.parent.mkdir(parents=True,exist_ok=True);p.write_text(diff)
    changes.append({"path":name,"before":None if prior is None else frozen(prior),"after":frozen(current),"diff":frozen(diff.encode())})
assert len(changes)==4,changes
assert (BEFORE/"tests/test_hia_slot_worker_terminal.py").read_bytes()==(AFTER/"tests/test_hia_slot_worker_terminal.py").read_bytes()
assert (BEFORE/"tests/fixtures/slot_worker_terminal_v2.json").read_bytes()==(AFTER/"tests/fixtures/slot_worker_terminal_v2.json").read_bytes()
assert (BEFORE/"tests/fixtures/hia_slot_terminal_source_fixture_v1.json").read_bytes()==(AFTER/"tests/fixtures/hia_slot_terminal_source_fixture_v1.json").read_bytes()
for name in authority["source_successors"]:
    assert (BEFORE/name).read_bytes()==(AFTER/name).read_bytes(),name
report={"schema":"hepta.hia.slot-current-source-relation-candidate.v1","basis_commit":HEAD,
    "source_subset_only":True,"product_or_native_executed":False,"original_source4_test_file_unchanged":True,
    "all_eight_declared_terminal_sources_unchanged":True,"original_terminal_authority_unchanged":True,
    "original_retained_fixture_v1_unchanged":True,"current_relations":frozen(relation_raw),"changes":changes}
(BASE/"candidate.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
print(json.dumps(report,sort_keys=True))
