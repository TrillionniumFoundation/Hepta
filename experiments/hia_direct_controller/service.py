"""Use a fresh v26 installation with the privately built direct HIA service."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys

SERVICE = "00de8bf92a036a1dcc17d4016b8f79e6c2543ec0eaa96dcec54838d56eecb84a"
PACKAGE = "2fa9a1555c83ef0a483d7776b3cf57a856e9a95a509f472d9717a262c2c94d5e"
MANIFEST = "9a9e77ad95c8ef1211b41888d9b16630ea3099d20ea0eba6f426149172c7cf7e"
DRIVER = "d50b60cf518d1d2c48fa0c0a120bdd0f9deb73c190850b9ae9f92fbb290b565e"
REFERENCE = "fbbb0d446dd19f284f246890a066c156c46075750967689c38c5c34f0db886e9"


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def need(value, label):
    if not value:
        raise ValueError(label)


def main(root, observer, controller, artifact, work):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"use -IB")
    os.umask(0o077)
    need(pin(observer)==DRIVER, "observer")
    test=runpy.run_path(str(observer))
    need(pin(test["REFERENCE"])==REFERENCE, "original requests")
    prior=json.loads(test["REFERENCE"].read_bytes())
    need(pin(test["DRIVER"])==prior["driver"], "configuration")
    fixture=runpy.run_path(str(test["DRIVER"]))
    manifest=controller/"hia-controller.json"

    def inputs():
        need(controller.name==PACKAGE and pin(manifest)==MANIFEST, "installed package")
        files=json.loads(manifest.read_bytes())["files"]
        need(len(files)==19 and all(pin(controller/k)==v for k,v in files.items()), "installed members")
        need(files["HIA_AGENT_NATIVE_TOOL_CATALOG.json"]==prior["catalog"], "service catalog")
        need(pin(artifact)==SERVICE, "service")

    inputs()
    work.mkdir(mode=0o700)
    config=fixture["private_config"](root,work,controller)
    settings=(config,pin(config),manifest,MANIFEST)
    cases=test["observe"](artifact,work/"launches",settings,dict(prior,service=SERVICE),fixture["encode"])
    inputs()
    need(pin(config)==settings[1] and len(cases)==7, "recovery")
    doc=dict(controller=MANIFEST,package=PACKAGE,service=SERVICE,script=pin(Path(__file__)),
             observer=DRIVER,reference=REFERENCE,cases=cases,remote_worker=False,production=False)
    out=work/"service.json"
    out.write_text(json.dumps(doc,sort_keys=True,indent=2)+"\n")
    print("CONTROLLER_SERVICE_PASS",pin(out))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
