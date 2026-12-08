python3 - <<'PY'
import hashlib, json, os, pathlib, shutil, subprocess, tarfile

root = pathlib.Path.cwd()
output = pathlib.Path(os.environ["HEPTA_RELEASE_OUTPUT"])
bundle = output / "bundle"
bundle.mkdir(parents=True)
source_commit = subprocess.check_output(
    ["git", "rev-parse", "HEAD"], text=True).strip()
subprocess.run(
    ["git", "diff", "--quiet", "HEAD", "--",
     "Cargo.toml", "Cargo.lock", "src", "deploy"], check=True)

def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

files = {}
def stage(relative_source, relative_target):
    source = root / relative_source
    target = bundle / relative_target
    if source.is_symlink() or not source.is_file():
        raise RuntimeError("Release input is not a regular file: " + relative_source)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    files[relative_target] = {
        "sha256": sha256(target),
        "bytes": target.stat().st_size,
        "mode": format(target.stat().st_mode & 0o777, "04o"),
    }

for name in ("hepta-runtime", "hepta-runtime-jobctl"):
    stage("target/release/" + name, "bin/" + name)
deploy_paths = subprocess.check_output(
    ["git", "ls-files", "-z", "--", "deploy"]).split(b"\0")
for raw_path in deploy_paths:
    if raw_path:
        path = os.fsdecode(raw_path)
        stage(path, path)
manifest = {
    "schema": "hepta-runtime-release-manifest-v1",
    "source_commit": source_commit,
    "source_tree": subprocess.check_output(
        ["git", "rev-parse", "HEAD^{tree}"], text=True).strip(),
    "cargo_lock_sha256": sha256(root / "Cargo.lock"),
    "rustc_version": subprocess.check_output(
        ["rustc", "+1.95.0", "-vV"], text=True).strip(),
    "cargo_version": subprocess.check_output(
        ["cargo", "+1.95.0", "--version"], text=True).strip(),
    "build_command": "cargo +1.95.0 build --locked --release",
    "files": files,
}
manifest_path = bundle / "manifest.json"
manifest_path.write_text(
    json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
shutil.copy2(manifest_path, output / "manifest.json")
# A tar archive preserves executable bits that an artifact ZIP does not.
with tarfile.open(output / "hepta-runtime-release.tar.gz", "w:gz") as archive:
    archive.add(bundle, arcname="hepta-runtime")
PY
