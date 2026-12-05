
import json,pathlib,sys
sys.path.insert(0,sys.argv[1])
from tools import hia_maintenance_current_coordinator as coordinator
from tools import hia_maintenance_current_runner as runner
selected=json.loads(pathlib.Path(sys.argv[2]).read_bytes())
files=coordinator.boundary._OriginalFiles()
environment,observation=coordinator._normal_environment({"provider":selected},files)
original=json.loads(pathlib.Path(selected["normal_environment"]["path"]).read_bytes())
assert environment=={**original["variables"],"PYTHONDONTWRITEBYTECODE":"1"}
if sys.argv[3]=="replace":
 path=pathlib.Path(selected["normal_environment"]["path"])
 raw=path.read_bytes();path.rename(path.with_name("displaced-original"))
 path.write_bytes(raw);path.chmod(0o600)
 files.check()
else:
 files.check()
print(json.dumps({"environment_sha256":observation["environment_sha256"],
 "environment_names":observation["environment_names"],"same_original_HOME":True,
 "credential_files_read":observation["credential_files_read"],
 "credential_values_copied":observation["credential_values_copied"],
 "model_calls":0,"parent_qualified":False,"actual_study":False},sort_keys=True))
