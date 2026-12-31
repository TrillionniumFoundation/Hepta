import os,subprocess,json
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{1})
r=Path(os.environ['HIA_SOURCE117_REPOSITORY']);out=Path(str(Path(os.environ['HIA_SOURCE117_OUTPUT']) / 'normal-main9a-reconstruction-v1'));out.mkdir(exist_ok=False)
def git(*args):return subprocess.run(['git',*args],cwd=r,capture_output=True)
assert git('rev-parse','HEAD').stdout.decode().strip()=='4674035adabe4377de6556ba0cd76153fc16a6b5'
assert git('status','--porcelain=v1').stdout==b''
p=git('merge','--no-commit','--no-ff','9a26894ff9da20a9da97e616205b28c9f58c65ad')
(out/'merge.stdout').write_bytes(p.stdout);(out/'merge.stderr').write_bytes(p.stderr)
conflicts=git('diff','--name-only','--diff-filter=U').stdout.decode().splitlines()
assert p.returncode==1 and set(conflicts)=={'.github/workflows/hia-core.yml','docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json','docs/HIA_SELFHOST_CORE_SUPPORT.json','docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json'},(p.returncode,conflicts)
for n in conflicts:
 q=out/'initial-conflicts'/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes((r/n).read_bytes())
(out/'initial-status.txt').write_bytes(git('status','--porcelain=v1').stdout)
(out/'conflict-diff.patch').write_bytes(git('diff','--cc').stdout)
report={'base':'4674035adabe4377de6556ba0cd76153fc16a6b5','incoming':'9a26894ff9da20a9da97e616205b28c9f58c65ad','merge_rc':p.returncode,'conflicts':conflicts,'native_qualified':False}
(out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
