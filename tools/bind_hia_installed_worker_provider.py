"""Bind an existing Rust MCP runtime configuration to an installed HIA Worker."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile


def read_runtime(path):
    def unique(items):
        value = {}
        for key, item in items:
            if key in value:
                raise ValueError('duplicate MCP runtime configuration key')
            value[key] = item
        return value
    config = json.loads(path.read_bytes(), object_pairs_hook=unique)
    worker = config['hia_worker']
    hosts = config['hosts']
    host = hosts[worker['host']]
    if not isinstance(worker, dict) or not isinstance(host, dict):
        raise ValueError('runtime requires a configured HIA Worker and host')
    return config


def artifact_roots(config):
    roots = config['hia_worker'].get('artifact_roots', [])
    if not isinstance(roots, list) or len(roots)>32 or any(type(p) is not str or not Path(p).is_absolute() for p in roots):
        raise ValueError('invalid artifact roots in the existing HIA Worker configuration')
    return tuple(map(Path,roots))


def bind(installation, source, destination):
    installation = Path(installation).resolve(strict=True)
    profile = installation/'worker.json'
    executable = installation/'hia-agent-worker'
    config = read_runtime(source)
    worker = config['hia_worker']
    # Query the installed native executable, independently of the process
    # running this installer, and bind its original public installation pins.
    digest = sha256(profile.read_bytes()).hexdigest()
    result = subprocess.run([executable,'-B','-E','-s','-m','hepta.hia_agent_worker',
                             '--installation-manifest','--native-helpers-manifest',profile,
                             '--expected-native-helpers-sha256',digest],env={'PATH':''},
                            capture_output=True,check=True,timeout=15)
    pins = json.loads(result.stdout)
    fields = ('worker_sha256','backend_sha256','catalog_sha256','native_helpers_sha256')
    if (result.stderr or set(pins)!=set(fields) or pins['native_helpers_sha256']!=digest
        or any(not isinstance(pins[k],str) or len(pins[k])!=64 or any(c not in '0123456789abcdef' for c in pins[k]) for k in fields)):
        raise ValueError('native Worker installation identity differs from its profile')
    selected = {k:v for k,v in worker.items()}
    selected.update(pins, python_executable=str(executable), native_helpers_manifest=str(profile))
    # The companion entry checks all these exact options at execution. Detect
    # mismatched independently rebound artifact roots without touching the Store.
    descriptor = json.loads((installation/'evaluate-full-worker.json').read_bytes())
    if descriptor.get('capsule')!='evaluate-full-worker-capsule.bin':
        raise ValueError('invalid installed native Worker capsule name')
    capsule = (installation/'evaluate-full-worker-capsule.bin').read_bytes()
    if sha256(capsule).hexdigest()!=descriptor['capsule_sha256']:
        raise ValueError('native Worker capsule differs from its installed descriptor')
    from tools.generate_hia_readonly_worker_capsule import ARTIFACT_CONFIG
    import struct
    magic, version, count, dossier, base, docs, artifact = struct.unpack_from('<8s6Q',capsule)
    start=56+48*count+dossier+base+docs
    if version!=1 or start+artifact!=len(capsule) or capsule[start:start+8]!=ARTIFACT_CONFIG:
        raise ValueError('invalid native Worker artifact scope')
    size, configured = struct.unpack_from('<2Q',capsule,start+72)
    pos=start+88+size
    expected=[]
    for _ in range(configured):
        if pos+8>len(capsule):
            raise ValueError('truncated native Worker artifact roots')
        n=struct.unpack_from('<Q',capsule,pos)[0]
        if n>4095 or pos+8+n>len(capsule):
            raise ValueError('truncated native Worker artifact root')
        expected.append(os.fsdecode(capsule[pos+8:pos+8+n]))
        pos+=8+n
    if pos!=len(capsule) or list(map(str,artifact_roots(config)))!=expected:
        raise ValueError('configured artifact roots differ from the installed native Worker')
    config['hia_worker']=selected
    data=(json.dumps(config,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    with NamedTemporaryFile(dir=destination.parent,prefix='.hia-runtime-config-') as tmp:
        tmp.write(data)
        tmp.flush()
        os.fchmod(tmp.fileno(),0o600)
        os.link(tmp.name,destination)
    return destination




LEDGER_INPUTS_SCHEMA = "hepta.hia.worker-release-ledger-inputs.v1"


def _release_ledger_authority(config):
    """Use the six explicit fields serialized by Runtime Authority::capture."""
    from tools import hia_installed_release_ledger_helper as ledger
    worker = config["hia_worker"]
    host = config["hosts"][worker["host"]]
    fields = {
        "host": worker["host"],
        "ssh_target": host.get("ssh_target"),
        "remote_state_dir": host.get("remote_state_dir"),
        "execution_mode": host.get("execution_mode"),
        "controller_state_dir": config.get("state_dir"),
        "worker_state_root": worker.get("state_root"),
    }
    if (any(type(value) is not str or not value for value in fields.values())
            or fields["execution_mode"] != "operator"
            or host.get("platform") != "linux"):
        raise ValueError("explicit Linux operator authority fields are required")
    for key in ("remote_state_dir", "controller_state_dir", "worker_state_root"):
        ledger._path(fields[key])
    return sha256(ledger._wire(fields)[:-1]).hexdigest()


class _ReleaseLedgerInputs:
    """Capture data for the existing helper; never initialize or invoke it."""

    def __init__(self, path, expected, original_path, original, config,
                 installation, subject_output, ledger_output, config_output,
                 deadline):
        from contextlib import ExitStack
        from tools import hia_installed_release_ledger_helper as ledger
        self.ledger = ledger
        self.stack = ExitStack()
        self.captures = []
        self.deadline = deadline
        self.subject_path = ledger._path(str(subject_output))
        self.output_path = ledger._path(str(ledger_output))
        self.config_output = ledger._path(str(config_output))
        self.authority_sha256 = _release_ledger_authority(config)
        self.config = config
        self.host = config["hosts"][config["hia_worker"]["host"]]
        try:
            explicit = config["hia_worker"]
            if any(value is not None for name, value in explicit.items()
                   if name.startswith(("selfhost_", "hosted_scalar_", "typed_scalar_workspace_"))):
                raise ValueError("selected native release does not admit another producer")
            ledger._pin(expected)
            item = self._capture({"path": ledger._path(str(path)), "sha256": expected}, 65536)
            self.inputs_sha256 = expected
            value = ledger._json(item.raw)
            keys = {"schema", "policy_image", "policy_source", "helper", "modules", "journal_root"}
            if (type(value) is not dict or set(value) != keys
                    or value["schema"] != LEDGER_INPUTS_SCHEMA
                    or ledger._wire(value) != item.raw
                    or type(value["modules"]) is not dict
                    or set(value["modules"]) != set(ledger.MODULES)):
                raise ValueError("complete canonical ledger inputs and seven-module closure required")
            self.value = value
            self.journal_root = ledger._path(value["journal_root"])
            self._capture({"path": ledger._path(str(original_path)),
                           "sha256": sha256(original).hexdigest()}, 1 << 20)
            rows = [value["policy_image"], value["policy_source"], value["helper"],
                    *value["modules"].values()]
            for row in rows:
                self._capture(row, 1 << 20)
            immutable = [capture.path for capture in self.captures]
            runtime_sources = [self.subject_path] + [
                row["path"] for row in rows]
            if len(set(immutable)) != len(immutable):
                raise ValueError("ledger input paths overlap")
            identities = [(capture.stat.st_dev, capture.stat.st_ino) for capture in self.captures]
            if len(set(identities)) != len(identities):
                raise ValueError("ledger immutable inputs alias the same physical file")
            outputs = [self.subject_path, self.output_path, self.config_output]
            if len(set(outputs)) != 3 or set(outputs) & set(immutable):
                raise ValueError("release outputs overlap each other or captured inputs")
            root = ledger._path(str(installation))
            state = config["hia_worker"]["state_root"]
            if self._overlap(root, self.journal_root) or self._overlap(state, self.journal_root):
                raise ValueError("private release journal overlaps installation or Worker state")
            for output in outputs:
                if (self._inside(output, root) or self._inside(output, self.journal_root)
                        or self._inside(output, state)):
                    raise ValueError("release outputs must be outside installation and mutable state")
                if os.path.lexists(output):
                    raise ValueError("release outputs must not already exist")
            for path_value in [*immutable, self.subject_path, self.output_path]:
                if self._inside(path_value, self.journal_root):
                    raise ValueError("immutable input or output is inside the private journal")
            for path_value in [*runtime_sources, self.output_path]:
                self._permitted(path_value, "allowed_read_path_prefixes")
                if self._inside(path_value, state):
                    raise ValueError("release helper immutable source is inside Worker state")
            self._permitted(self.journal_root, "allowed_write_path_prefixes")
            self.check()
        except BaseException:
            self.stack.close()
            raise

    def _capture(self, row, maximum):
        item = self.stack.enter_context(self.ledger.Capture(row, maximum, self.deadline))
        self.captures.append(item)
        return item

    @staticmethod
    def _inside(path, root):
        return Path(path).is_relative_to(Path(root))

    @classmethod
    def _overlap(cls, first, second):
        return cls._inside(first, second) or cls._inside(second, first)

    def _permitted(self, path, field):
        roots = self.host.get(field)
        protected = self.host.get("protected_path_prefixes")
        if (type(roots) is not list or type(protected) is not list
                or any(type(root) is not str for root in [*roots, *protected])):
            raise ValueError("explicit Runtime read/write and protected path policies required")
        for root in [*roots, *protected]:
            # Runtime prefix policy permits the filesystem root.
            if root != "/":
                self.ledger._path(root)
        if (not any(self._inside(path, root) for root in roots)
                or any(self._inside(path, root) for root in protected)):
            raise ValueError("release helper path is outside the original Runtime policy")

    def bind(self, subject_raw, updated):
        if _release_ledger_authority(updated) != self.authority_sha256:
            raise ValueError("release preparation changed original Runtime authority")
        value = {
            "schema": self.ledger.CONFIG_SCHEMA,
            "subject": {"path": self.subject_path, "sha256": sha256(subject_raw).hexdigest()},
            "policy_image": self.value["policy_image"],
            "policy_source": self.value["policy_source"],
            "helper": self.value["helper"],
            "authority_sha256": self.authority_sha256,
            "journal_root": self.journal_root,
            "modules": self.value["modules"],
        }
        raw = self.ledger._wire(value)
        if len(raw) > 65536:
            raise ValueError("complete helper configuration exceeds its original bound")
        self.check()
        return raw

    def check(self):
        for item in self.captures:
            item.check()

    def close(self):
        self.stack.close()

def bind_release_subject(installation, source, destination, subject_output,
                         package, installation_receipt, installation_receipt_sha256,
                         preparation_deadline_seconds=120, *, ledger_inputs=None,
                         ledger_inputs_sha256=None, ledger_output=None):
    """Prepare an operator-pinned release; do not switch a running Runtime."""
    from tools import hia_worker_release_subject as release
    import time
    source = Path(release._absolute(source))
    destination = Path(release._absolute(destination))
    subject_output = Path(release._absolute(subject_output))
    installation = Path(release._absolute(installation))
    if (destination == subject_output or destination == source or subject_output == source
            or destination.is_relative_to(installation)
            or subject_output.is_relative_to(installation)):
        raise ValueError("release/configuration outputs must be new and outside the installation")
    if (type(preparation_deadline_seconds) not in (int, float)
            or isinstance(preparation_deadline_seconds, bool)
            or not 0 < preparation_deadline_seconds <= 120):
        raise ValueError("release preparation deadline must be within 120 seconds")
    deadline = time.monotonic() + preparation_deadline_seconds
    with release.directory(str(source.parent)) as parent:
        with release.ordinary(parent, source.name) as fd:
            _, original, _ = release._read(fd, release.MAX_SUBJECT_BYTES, deadline)
    # Require the original ordinary runtime/host relationship before preparing
    # any native observation. No caller-controlled MCP tool field reaches here.
    config = release._json(original)
    worker = config.get("hia_worker")
    hosts = config.get("hosts")
    if (type(worker) is not dict or type(hosts) is not dict
            or type(worker.get("host")) is not str
            or type(hosts.get(worker["host"])) is not dict):
        raise ValueError("runtime requires a configured HIA Worker and host")
    explicit = (ledger_inputs, ledger_inputs_sha256, ledger_output)
    if any(value is not None for value in explicit) and not all(
            value is not None for value in explicit):
        raise ValueError("ledger inputs, exact input pin and new output are required together")
    ledger = None
    if all(value is not None for value in explicit):
        ledger = _ReleaseLedgerInputs(
            ledger_inputs, ledger_inputs_sha256, source, original, config,
            installation, subject_output, ledger_output, destination, deadline)
    try:
        raw, updated = release.prepare(
            installation, original, package, installation_receipt,
            install_receipt_sha256=installation_receipt_sha256,
            deadline_seconds=release._remaining(deadline))
        pin = sha256(raw).hexdigest()
        selected = updated["hia_worker"]
        selected.update(worker_release_manifest=str(subject_output),
                        worker_release_sha256=pin)
        ledger_raw = None
        if ledger is not None:
            ledger_raw = ledger.bind(raw, updated)
            selected.update(worker_release_ledger_config=ledger.output_path,
                            worker_release_ledger_sha256=sha256(ledger_raw).hexdigest())
        data = (json.dumps(updated, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")

        def publish(path, contents, mode):
            # Both products are reviewable files. The configuration is published
            # last, so a failure can leave only an unused pinned manifest, never a
            # configuration pointing at an unpublished subject. No file is replaced.
            with release.directory(str(path.parent)) as directory_fd:
                with NamedTemporaryFile(dir=path.parent, prefix=".hia-worker-release-") as tmp:
                    tmp.write(contents)
                    tmp.flush()
                    os.fchmod(tmp.fileno(), mode)
                    os.fsync(tmp.fileno())
                    name = Path(tmp.name).name
                    opened = os.fstat(tmp.fileno())
                    named = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
                    if release._stamp(opened) != release._stamp(named):
                        raise ValueError("release publication parent or temporary input changed")
                    os.link(name, path.name, src_dir_fd=directory_fd,
                            dst_dir_fd=directory_fd, follow_symlinks=False)
                    os.fsync(directory_fd)
        if ledger is not None:
            ledger.check()
        publish(subject_output, raw, 0o400)
        if ledger is not None:
            ledger.check()
            publish(Path(ledger.output_path), ledger_raw, 0o400)
            ledger.check()
        publish(destination, data, 0o600)
        result = {"schema": "hepta.hia.worker-release-binding.v1",
                "worker_release_manifest": str(subject_output),
                "worker_release_sha256": pin,
                "runtime_config": str(destination),
                "runtime_config_sha256": sha256(data).hexdigest(),
                "production_activated": False,
                "business_request_executed": False,
                "retirement_authorized": False}
        if ledger is not None:
            result.update(worker_release_ledger_config=ledger.output_path,
                          worker_release_ledger_sha256=sha256(ledger_raw).hexdigest(),
                          ledger_inputs_sha256=ledger.inputs_sha256,
                          journal_initialization_performed=False,
                          journal_state_observed=False)
        return result
    finally:
        if ledger is not None:
            ledger.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installation',required=True,type=Path)
    parser.add_argument('--runtime-config',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--worker-release-output',type=Path)
    parser.add_argument('--package',type=Path)
    parser.add_argument('--installation-receipt',type=Path)
    parser.add_argument('--installation-receipt-sha256')
    parser.add_argument('--preparation-deadline-seconds',type=float,default=120)
    parser.add_argument('--worker-release-ledger-inputs', type=Path)
    parser.add_argument('--worker-release-ledger-inputs-sha256')
    parser.add_argument('--worker-release-ledger-output', type=Path)
    args=parser.parse_args()
    explicit=(args.worker_release_output,args.package,args.installation_receipt,
              args.installation_receipt_sha256)
    if any(value is not None for value in explicit):
        if not all(value is not None for value in explicit):
            parser.error('release output, package and paired original installation receipt are required together')
        print(json.dumps(bind_release_subject(
            args.installation,args.runtime_config,args.output,args.worker_release_output,
            args.package,args.installation_receipt,args.installation_receipt_sha256,
            args.preparation_deadline_seconds,
            ledger_inputs=args.worker_release_ledger_inputs,
            ledger_inputs_sha256=args.worker_release_ledger_inputs_sha256,
            ledger_output=args.worker_release_ledger_output),sort_keys=True))
    else:
        if any(value is not None for value in (
                args.worker_release_ledger_inputs,
                args.worker_release_ledger_inputs_sha256,
                args.worker_release_ledger_output)):
            parser.error('ledger preparation requires explicit Worker release preparation')
        if args.preparation_deadline_seconds != 120:
            parser.error('preparation deadline requires explicit Worker release preparation')
        print(bind(args.installation,args.runtime_config,args.output))


if __name__=='__main__':
    main()
