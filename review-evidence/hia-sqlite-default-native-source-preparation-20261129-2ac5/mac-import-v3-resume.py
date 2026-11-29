from pathlib import Path
import hashlib,json,os,stat,subprocess,sys
os.umask(0o022)
s=Path('/Users/qianqi/work/hia-sqlite-original-831110-20261129-2ac5/current-source');w=s.parent
o=w/'sqlite-default-native-preparation-mac-commit-v3';o.mkdir(mode=0o700)
prior=w/'sqlite-default-native-preparation-mac-readback-v1';proof=s/'review-evidence/hia-sqlite-default-native-source-preparation-20261129-2ac5'
env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'}
def enc(x):return (json.dumps(x,indent=2,sort_keys=True)+'\n').encode()
def git(*a):
 p=subprocess.run(['/usr/bin/git','-c','gc.auto=0','-c','maintenance.auto=false','-c','pack.threads=2','-C',str(s),*a],env=env,capture_output=True)
 if p.returncode:raise RuntimeError((a,p.returncode,p.stderr.decode(errors='replace')))
 return p.stdout
assert git('rev-parse','HEAD').decode().strip()=='2d9b73a382d1f050f60ea090362c5d0118e711c9'
changes=json.loads((prior/'originals/preparation/changed-source-pins.json').read_bytes())
expected_proofs={'complete.tar.gz','manifest.json','result.json','mac-readback.json','scp-calls.json','preparation-driver.py','archive-driver.py','mac-import-v1-driver.py','mac-import-v1-terminal.log','mac-import-v1-terminal.json','mode-reconcile.json','mode-boundary.json','mac-import-v2-driver.py','README.md'}
assert {p.name for p in proof.iterdir()}==expected_proofs
prefix=proof.relative_to(s).as_posix()+'/'
assert set(git('diff','--cached','--name-only').decode().splitlines())==set(changes)|{prefix+n for n in expected_proofs}
assert git('diff','--name-only')==b''
for name,row in changes.items():
 p=s/name;raw=p.read_bytes();assert len(raw)==row['after']['bytes']and hashlib.sha256(raw).hexdigest()==row['after']['sha256']and stat.S_IMODE(p.stat().st_mode)==row['after']['mode']
terminal=json.loads("{\"archive_path\":\"/Users/qianqi/.local/state/hepta-runtime-mac-worker/terminals/dpty-b018dac22576c16443ac11dd0b244e7ac152be4834970c5230a7a6f32350e455/output.log\",\"available_end\":726,\"chunk_sha256\":\"b2c8f35a1ba809ce813db4ec1c161aabfeb7c67c38960ff366fb02f75df68a62\",\"host\":\"mac\",\"next_offset\":726,\"offset\":0,\"output_complete\":true,\"persistent_across_runtime_restart\":true,\"session_id\":\"dpty-b018dac22576c16443ac11dd0b244e7ac152be4834970c5230a7a6f32350e455\",\"status\":{\"boot\":\"{ sec = 1794536757, usec = 129037 } Fri Nov 13 10:25:57 2026\",\"bytes_seen\":726,\"bytes_stored\":726,\"capture_error\":null,\"closed\":false,\"created_unix_ms\":1795926463598,\"exit_code\":1,\"output_complete\":true,\"owner_pid\":60397,\"pid\":60398,\"state\":\"exited\"},\"storage\":\"target_archive\",\"text\":\"Traceback (most recent call last):\\r\\n  File \\u001b[35m\\\"<string>\\\"\\u001b[0m, line \\u001b[35m5\\u001b[0m, in \\u001b[35m<module>\\u001b[0m\\r\\n    \\u001b[31mexec\\u001b[0m\\u001b[1;31m(compile(s,str(p),'exec'),{'__name__':'__main__','__file__':str(p)})\\u001b[0m\\r\\n    \\u001b[31m~~~~\\u001b[0m\\u001b[1;31m^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^\\u001b[0m\\r\\n  File \\u001b[35m\\\"/Users/qianqi/work/hia-sqlite-original-831110-20261129-2ac5/sqlite-default-native-preparation-mac-import-v2.py\\\"\\u001b[0m, line \\u001b[35m53\\u001b[0m, in \\u001b[35m<module>\\u001b[0m\\r\\n    paths=git('diff','--cached','--name-only').decode().splitlines();assert \\u001b[1;31mlen(paths)==33\\u001b[0m,len(paths)\\r\\n                                                                            \\u001b[1;31m^^^^^^^^^^^^^^\\u001b[0m\\r\\n\\u001b[1;35mAssertionError\\u001b[0m: \\u001b[35m32\\u001b[0m\\r\\n\",\"text_is_lossy\":false,\"truncated_before_offset\":false,\"utf8_pending\":false}")
assert terminal['status']['exit_code']==1 and 'len(paths)==33' in terminal['text']
raw=Path(terminal['archive_path']).read_bytes()
assert len(raw)==terminal['available_end'] and hashlib.sha256(raw).hexdigest()==terminal['chunk_sha256']
(proof/'mac-import-v2-terminal.log').write_bytes(raw)
(proof/'mac-import-v2-terminal.json').write_bytes(enc(terminal))
(proof/'mac-import-v3-resume.py').write_bytes(Path(__file__).read_bytes())
with(proof/'README.md').open('a')as f:f.write('\nThe second import completed the exact source copy and staging, then its new observer wrongly expected 33 staged paths where the explicit inventory contains 32. That assertion failure is retained. The third step checks the complete named inventory and all copied bytes/modes, and only performs the not-yet-executed ordinary commit and bundle. No source generator or product gate is repeated.\n')
for p in proof.iterdir():p.chmod(0o644)
git('add','--',proof.relative_to(s).as_posix())
paths=git('diff','--cached','--name-only').decode().splitlines()
expected=set(changes)|{prefix+p.name for p in proof.iterdir()};assert set(paths)==expected
git('diff','--cached','--check')
out=git('commit','-m','Freeze all 1495 native inputs for the ordinary SQLite package');(o/'git-commit.stdout').write_bytes(out)
head=git('rev-parse','HEAD').decode().strip();tree=git('rev-parse','HEAD^{tree}').decode().strip();parent=git('rev-parse','HEAD^').decode().strip()
assert parent=='2d9b73a382d1f050f60ea090362c5d0118e711c9'and not git('status','--porcelain=v1')
bundle=o/'sqlite-default-native-prepared.bundle'
git('bundle','create',str(bundle),'refs/heads/codex/hia-sqlite-default-package-20261129-2ac5','^'+parent)
verification=git('bundle','verify',str(bundle));(o/'bundle-verify.stdout').write_bytes(verification)
report={'status':'NATIVE_PREPARED_SOURCE_COMMITTED','head':head,'tree':tree,'parent':parent,'paths':paths,'source_files':len(git('ls-files','-z').split(b'\0'))-1,'bundle':{'bytes':bundle.stat().st_size,'sha256':hashlib.sha256(bundle.read_bytes()).hexdigest(),'path':str(bundle)},'whole_cold_qualified':False,'default_qualified':False,'v1_and_v2_import_failures_preserved':True}
(o/'source-commit.json').write_bytes(enc(report));print(json.dumps(report,sort_keys=True),flush=True)
