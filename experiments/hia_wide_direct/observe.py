"""Measure a direct package on the private reference controller and wire corpus."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

SERVICE = "00de8bf92a036a1dcc17d4016b8f79e6c2543ec0eaa96dcec54838d56eecb84a"
PACKAGE = "bdb1ed8b5c4cadd150f18b0042a92d84febd65f144c649a6ef831f68f078129b"
DRIVER = "d50b60cf518d1d2c48fa0c0a120bdd0f9deb73c190850b9ae9f92fbb290b565e"
REFERENCE = "fbbb0d446dd19f284f246890a066c156c46075750967689c38c5c34f0db886e9"


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def need(condition, why):
    if not condition:
        raise ValueError(why)


def run(root, reference_driver, controller, package, artifact, work):
    os.umask(0o077)
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use -IB")
    need(all(p.is_absolute() and p.resolve() == p for p in
             (root, reference_driver, controller, package, artifact, work)), "absolute paths required")
    need(pin(package) == PACKAGE and pin(reference_driver) == DRIVER, "package and reference driver")
    spec = json.loads(package.read_bytes())["products"]["service"]
    need(spec["product"] == pin(artifact) == SERVICE and spec["size"] == artifact.stat().st_size,
         "different direct product")
    test = runpy.run_path(str(reference_driver))
    need(pin(test["REFERENCE"]) == REFERENCE, "original wire observations")
    prior = json.loads(test["REFERENCE"].read_bytes())
    need(pin(test["DRIVER"]) == prior["driver"], "original configuration")
    fixture = runpy.run_path(str(test["DRIVER"]))
    manifest = controller/"hia-controller.json"

    def inputs():
        def git(*cmd):
            return subprocess.check_output(["git","--no-replace-objects",*cmd], cwd=root, text=True).strip()
        need(git("rev-parse","HEAD") == "f94386a753e5812a18f73afab68d749010ac271d"
             and not git("status","--porcelain"), "configuration source")
        need(controller.name == fixture["PACKAGE"] and pin(manifest) == prior["controller_manifest"]
             and pin(controller/"HIA_AGENT_NATIVE_TOOL_CATALOG.json") == prior["catalog"], "private controller")
        files = json.loads(manifest.read_bytes())["files"]
        need(len(files) == 19 and all(pin(controller/k) == v for k,v in files.items()), "controller roles")
        need(pin(artifact) == SERVICE and pin(package) == PACKAGE, "direct inputs")

    inputs()
    work.mkdir(mode=0o700)
    service = work/"hia-mcp-service"
    service.write_bytes(artifact.read_bytes())
    need(pin(service) == SERVICE, "service readback")
    service.chmod(0o500)
    config = fixture["private_config"](root, work, controller)
    settings = (config, pin(config), manifest, prior["controller_manifest"])
    # Change the executable under test. All seven requests, expected
    # response hashes, exit statuses and process observations stay fixed.
    results = test["observe"](service, work/"runs", settings, dict(prior, service=SERVICE), fixture["encode"])
    inputs()
    need(len(results) == 7 and pin(service) == SERVICE and pin(config) == settings[1], "final readback")
    record = dict(service=SERVICE, package=PACKAGE, controller=prior["controller_manifest"], script=pin(Path(__file__)),
                  response_reference=REFERENCE, cases=results, network_connections=0, worker_exercised=False,
                  production_activated=False)
    out = work/"observation.json"
    out.write_text(json.dumps(record, sort_keys=True, indent=2)+"\n")
    print("DIRECT_DISCOVERY_PASS", pin(out))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
