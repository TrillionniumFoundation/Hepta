from pathlib import Path
import sys,hashlib,json
from tools.build_hia_source_build import build as source_build
from tools.build_hia_cli_native import build as cli_build
root=Path.cwd();out=Path('/tmp/hia1943-current-cli')
cold=Path('/tmp/hia24d-current/1943-cold.json');compiler=Path('/tmp/hia24d-current/1943-cold.cold/qualification.evidence/B3.image.bin')
assert hashlib.sha256(cold.read_bytes()).hexdigest()=='311af23ff0f7214a846276b9e4def558a0a240d1ae471a0c022fa76a8ac520ee'
assert hashlib.sha256(compiler.read_bytes()).hexdigest()=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
exe=source_build(out/'source-builder',compiler,cold);manifest=out/'source-builder/build.json';pin=hashlib.sha256(manifest.read_bytes()).hexdigest()
print(exe,pin,flush=True)
built=cli_build(out/'cli-native',compiler,cold,source_builder_manifest=manifest,source_builder_manifest_sha256=pin)
print(built,flush=True)
