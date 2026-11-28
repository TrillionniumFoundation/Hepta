from pathlib import Path
import hashlib,json,os,subprocess,time
W=Path("/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5");N=W/"native-package-source"
P=N/"review-evidence/hia-ndu-package-source-closure-20261129-2ac5"
assert (P/"README.md").read_text()==json.loads("\"# NDU source-resource package closure\\n\\nThe original 388a PEP517 run completed a fresh native cold build, then refused its base wheel because the fixed NDU rank contract and source resources were missing. The first source-staging successor added the 69 absent entries from the complete fixed 91-resource domain. Its real native policy, ZIP, RECORD and pip stages passed, but the original installed gate reported 14 passes and 3 errors because the policy adapter's self-source resource was still missing.\\n\\nThe production successor preserves both fixed native contracts, all 89 native source bytes, the native 99-record input policy and native authority 1488. A separate host source stage requires the actual ordinary policy module to equal the same captured Git source before adding its self-source copy. Existing mismatched members remain errors. Both stages execute before the original native admission and wheel RECORD generation.\\n\\nActual verification retained here:\\n\\n- Original 52 source controls, the 8 native source staging controls, and 5 host self-source controls: 65 passed, zero skipped.\\n- Fresh component base wheel, native 99-record policy, original native ZIP/RECORD writer and actual pip: passed.\\n- Original installed gate: 17 methods, 3 default entries and 97 mutation refusals passed; the retained runner is unchanged.\\n- New wheel: 801 members; actual pip installation: 804 members; all original member bytes and installation modes were reread.\\n- Prior preparation failures and the 14-pass/3-error installed run remain complete.\\n\\nThis is a component qualification using the complete captured 388a native construction. It does not claim a fresh native construction for the changed host source, a whole worker qualification, public facade completion or MachineObject 112 success. Those remain separate gates.\\n\\nThe packet's 514 logical files reconstruct the full 15,222-member original archive and all candidate/source-control records. Run verify_complete_originals.py with a new --report path to verify every CAS object, every logical file, every archived member and all five candidate sources. CAS files use the explicit ordinary Git 0644 storage mode; original file permissions remain in the records and archive and are checked separately.\\n\"")
F=N/"review-evidence/hia-strict-wheel-388a-full-failure-20261129-2ac5"
assert (F/"git-copy-readback.json").read_bytes()==(W/"strict388a-git-packet-copy.json").read_bytes()
Q=P/"supplemental-commit-preparation-v1";Q.mkdir(mode=0o700)
(Q/"driver.py").write_bytes((W/"ndu-package-source-closure-commit-driver.py").read_bytes())
(Q/"original-pty.log").write_bytes(Path("/Users/qianqi/.local/state/hepta-runtime-mac-worker/terminals/dpty-7c1276e4a1c935a3680e12c2bf608d810cbddb48b08f7ed7c07da57aa0c67abf/output.log").read_bytes())
(Q/"terminal.json").write_text(json.dumps({"status":"PRECOMMIT_OBSERVER_REFUSAL","cause":"counted all appended manifest lines as include lines; actual unchanged delta has one blank and one exact comment","git_add_called":False,"git_commit_called":False,"product_executed":False})+"\n")
env={**os.environ,"GIT_NO_LAZY_FETCH":"1","GIT_OPTIONAL_LOCKS":"0","PYTHONDONTWRITEBYTECODE":"1"}
def git(*args):return subprocess.check_output(["git","-C",str(N),*args],env=env)
def sha(b):return hashlib.sha256(b).hexdigest()
parent=git("rev-parse","HEAD").decode().strip();assert parent=="388ab2a578e7ed3be00bd3849ca22705edc9bfab"
names=("tools/hia_ndu_package.py","tools/build_hia_default_release.py","tools/hia_selfhost_contract.py","MANIFEST.in","tests/test_hia_ndu_package_sources.py")
assert set(git("diff","--name-only").decode().splitlines())==set(names)-{"tests/test_hia_ndu_package_sources.py"}
old={n:git("show","HEAD:"+n)for n in names if n!="tests/test_hia_ndu_package_sources.py"}
new={n:(N/n).read_bytes()for n in names}
raw=new["tools/hia_ndu_package.py"];a=raw.index(b"def source_members(");b=raw.index(b"def package_input(")
assert raw[:a]+raw[b:]==old["tools/hia_ndu_package.py"]
extended=b"        from tools.hia_ndu_package import host_source_members, source_members, stage_native_members\n        files.update(source_members(captured, files))\n        files.update(host_source_members(captured, files))\n"
prior=b"        from tools.hia_ndu_package import stage_native_members\n"
assert new["tools/build_hia_default_release.py"].count(extended)==1
assert new["tools/build_hia_default_release.py"].replace(extended,prior)==old["tools/build_hia_default_release.py"]
entry=b"    'tests/test_hia_ndu_package_sources.py',\n"
assert new["tools/hia_selfhost_contract.py"].count(entry)==1
assert new["tools/hia_selfhost_contract.py"].replace(entry,b"")==old["tools/hia_selfhost_contract.py"]
assert new["MANIFEST.in"].startswith(old["MANIFEST.in"])
delta=new["MANIFEST.in"][len(old["MANIFEST.in"]):]
assert len(delta)==4308 and sha(delta)=="0dbd278f84c5b3c6de9922ac6db9a97e9afcc56fd59c61182df525a2a5051f51"
lines=delta.splitlines();assert lines[:2]==[b"",b"# Complete fixed NDU contracts and source members for the native wheel."]
added=lines[2:];assert len(added)==70 and len(set(added))==70 and all(x.startswith(b"include ")for x in added)
untracked={n.decode()for n in git("ls-files","--others","--exclude-standard","-z").split(b"\0")if n}
prefixes=("review-evidence/hia-strict-wheel-388a-full-failure-20261129-2ac5/","review-evidence/hia-ndu-package-source-closure-20261129-2ac5/")
assert all(n=="tests/test_hia_ndu_package_sources.py"or n.startswith(prefixes)for n in untracked),sorted(n for n in untracked if n!="tests/test_hia_ndu_package_sources.py"and not n.startswith(prefixes))
for n in untracked:
 assert (N/n).stat().st_size<100<<20,n
audit={"scope":"EXACT_WHOLE_SOURCE_INVERSES","parent":parent,"helper_original_entire_bytes_recovered":True,"builder_original_entire_bytes_recovered":True,"selfhost_original_entire_bytes_recovered":True,"manifest_preserves_entire_original_prefix":True,"manifest_additions":70,"production_and_test_paths":{n:{"bytes":len(raw),"sha256":sha(raw)}for n,raw in new.items()},"original_52_methods_and_setup_and_native99_and_authority_unchanged":True}
(P/"source-inverse.json").write_text(json.dumps(audit,sort_keys=True,indent=2)+"\n")
message=W/"ndu-package-source-closure-commit-message.txt"
message.write_text("Package the complete NDU source domain and bound policy self-source\n\nStage both fixed native contracts and all 89 required source files before the\nunchanged 99-record native member admission and original wheel RECORD writer.\nAdd the policy self-source only when it equals the captured ordinary module.\nKeep setup duplicate guards, native source authority, contracts and limits exact.\n\nRetain the complete 388a whole-build failure and every source-staging component\nfailure and successor. Actual 65 source controls and component pip 17 + 3 + 97\npass. A fresh whole PEP517/cold qualification for this host successor is pending.\n")
t=time.monotonic()
git("add","--",*names,*[p.rstrip("/")for p in prefixes])
git("diff","--cached","--check")
staged=git("diff","--cached","--name-only","-z").split(b"\0");staged=[x.decode()for x in staged if x]
assert all(n in names or n.startswith(prefixes)for n in staged)
print(json.dumps({"event":"EXACT_SOURCE_AND_COMPLETE_EVIDENCE_STAGED","paths":len(staged),"seconds":time.monotonic()-t}),flush=True)
result=subprocess.run(["git","-C",str(N),"commit","--file",str(message)],env=env,capture_output=True)
(W/"ndu-package-source-closure-commit.stdout").write_bytes(result.stdout);(W/"ndu-package-source-closure-commit.stderr").write_bytes(result.stderr)
print(json.dumps({"git_commit_returncode":result.returncode,"stdout_bytes":len(result.stdout),"stderr_bytes":len(result.stderr)}),flush=True);result.check_returncode()
head=git("rev-parse","HEAD").decode().strip();tree=git("rev-parse","HEAD^{tree}").decode().strip()
assert git("rev-parse","HEAD^").decode().strip()==parent
assert git("status","--porcelain=v1")==b""
mode_changes=[]
for prefix in prefixes:
 actual={p.relative_to(N).as_posix()for p in(N/prefix).rglob("*")if p.is_file()}
 tracked={v.decode()for v in git("ls-files","-z","--",prefix).split(b"\0")if v}
 assert actual==tracked,(prefix,sorted(actual-tracked),sorted(tracked-actual))
 for name in sorted(actual):
  path=N/name;st=path.lstat()
  assert st.st_nlink==1 and st.st_mode&0o170000==0o100000
  if st.st_mode&0o777!=0o644:
   mode_changes.append({"path":name,"from":st.st_mode&0o777,"to":0o644})
   path.chmod(0o644)
assert git("status","--porcelain=v1")==b""
(W/"ndu-package-source-git-representation.json").write_text(json.dumps({"head":head,"original_archives_and_cas_sources_unchanged":True,"explicit_git_checkout_permissions":mode_changes},sort_keys=True,indent=2)+"\n")
report={"status":"NORMAL_SOURCE_AND_COMPLETE_EVIDENCE_COMMIT","head":head,"tree":tree,"parent":parent,"branch":git("branch","--show-current").decode().strip(),"paths":len(staged),"source_inverse":audit,"source_controls":65,"component_17_plus_3_plus_97":True,"whole_native_delivery_qualified":False,"machine112_qualified":False,"seconds":time.monotonic()-t}
(W/"ndu-package-source-closure-commit.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report),flush=True)
